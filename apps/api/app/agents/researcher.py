from __future__ import annotations

import json
import logging
import re
from typing import Any

from app.agents.prompts import (
    REPORT_WRITER_PROMPT,
    RESEARCH_PLANNER_PROMPT,
    SOURCE_NOTE_PROMPT,
)
from app.config import Settings, get_settings
from app.schemas.research import ResearchDepth, ResearchPlan, SourceDocument, SourceNote
from app.utils.markdown import format_reference_list

logger = logging.getLogger(__name__)


class ResearcherAgent:
    """LLM boundary for Research Agent.

    V0.1 uses the OpenAI API when configured and deterministic fallback logic
    otherwise. This keeps the orchestration boundary ready for a future
    migration to OpenAI Agents SDK tools/tracing.
    """

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()

    async def create_research_plan(
        self,
        question: str,
        depth: ResearchDepth,
    ) -> ResearchPlan:
        payload = {"question": question, "depth": depth}
        if self.settings.openai_api_key:
            try:
                data = await self._complete_json(RESEARCH_PLANNER_PROMPT, payload)
                return ResearchPlan.model_validate(data)
            except Exception as exc:
                logger.warning("OpenAI planner failed, using fallback: %s", exc)

        return self._fallback_plan(question, depth)

    async def create_source_note(
        self,
        source: SourceDocument,
        question: str,
    ) -> SourceNote:
        payload = {
            "question": question,
            "source": source.model_dump(mode="json"),
        }
        if self.settings.openai_api_key:
            try:
                data = await self._complete_json(SOURCE_NOTE_PROMPT, payload)
                return SourceNote.model_validate({"source_id": source.source_id, **data})
            except Exception as exc:
                logger.warning(
                    "OpenAI source note failed for %s, using fallback: %s",
                    source.source_id,
                    exc,
                )

        return self._fallback_source_note(source, question)

    async def write_report(
        self,
        question: str,
        plan: ResearchPlan,
        notes: list[SourceNote],
        sources: list[SourceDocument],
    ) -> str:
        payload = {
            "question": question,
            "plan": plan.model_dump(mode="json"),
            "notes": [note.model_dump(mode="json") for note in notes],
            "sources": [
                source.model_dump(mode="json")
                for source in sources
                if source.read_status == "success"
            ],
        }
        if self.settings.openai_api_key:
            try:
                report = await self._complete_text(REPORT_WRITER_PROMPT, payload)
                return self._sanitize_report_urls(report, sources)
            except Exception as exc:
                logger.warning("OpenAI report writer failed, using fallback: %s", exc)

        return self._fallback_report(question, plan, notes, sources)

    async def _complete_json(self, system_prompt: str, payload: dict[str, Any]) -> dict:
        text = await self._complete_text(system_prompt, payload, json_mode=True)
        return _extract_json_object(text)

    async def _complete_text(
        self,
        system_prompt: str,
        payload: dict[str, Any],
        json_mode: bool = False,
    ) -> str:
        from openai import AsyncOpenAI

        client = AsyncOpenAI(api_key=self.settings.openai_api_key)
        response_format = {"type": "json_object"} if json_mode else None
        response = await client.chat.completions.create(
            model=self.settings.openai_model,
            messages=[
                {"role": "system", "content": system_prompt},
                {
                    "role": "user",
                    "content": json.dumps(payload, ensure_ascii=False),
                },
            ],
            temperature=0.2,
            response_format=response_format,
        )
        return response.choices[0].message.content or ""

    def _fallback_plan(self, question: str, depth: ResearchDepth) -> ResearchPlan:
        extra_queries = {
            "quick": [],
            "standard": [
                f"{question} 风险 案例",
                f"{question} 最佳实践",
            ],
            "deep": [
                f"{question} 风险 案例",
                f"{question} 最佳实践",
                f"{question} 技术架构",
                f"{question} 治理 合规",
            ],
        }
        queries = [
            question,
            f"{question} overview",
            *extra_queries[depth],
        ]
        return ResearchPlan(
            research_question=question,
            objectives=[
                "澄清问题背景和核心概念",
                "识别主要事实、风险、机会和争议点",
                "产出可追溯来源的中文研究报告",
            ],
            sub_questions=[
                "这个问题的背景是什么？",
                "已有资料支持哪些关键发现？",
                "哪些地方证据不足或存在分歧？",
                "后续还需要追踪哪些问题？",
            ],
            search_queries=list(dict.fromkeys(queries)),
            expected_output_structure=[
                "结论摘要",
                "背景",
                "关键发现",
                "争议点与不确定性",
                "后续值得追踪的问题",
                "参考来源",
            ],
        )

    def _fallback_source_note(
        self,
        source: SourceDocument,
        question: str,
    ) -> SourceNote:
        sentences = _split_sentences(source.content_text)
        evidence = sentences[:3] or [source.content_text[:240]]
        key_points = [item for item in evidence if item][:3]
        summary = key_points[0] if key_points else "该来源内容较少，无法提取充分摘要。"
        relevance_score = _simple_relevance_score(question, source.content_text)

        return SourceNote(
            source_id=source.source_id,
            summary=summary,
            key_points=key_points,
            claims=key_points,
            evidence_snippets=evidence,
            limitations=[
                "该笔记由本地 fallback 逻辑生成，未进行深层语义核验。",
                "需要结合更多独立来源验证关键结论。",
            ],
            relevance_score=relevance_score,
        )

    def _fallback_report(
        self,
        question: str,
        plan: ResearchPlan,
        notes: list[SourceNote],
        sources: list[SourceDocument],
    ) -> str:
        successful_sources = [
            source for source in sources if source.read_status == "success"
        ]
        source_index = {
            source.source_id: index
            for index, source in enumerate(successful_sources, start=1)
        }
        source_by_id = {source.source_id: source for source in successful_sources}

        if not notes:
            return (
                f"# {question}\n\n"
                "## 1. 结论摘要\n"
                "目前资料不足，不能得出强结论。研究流程没有成功读取到可用于证据分析的来源。\n\n"
                "## 2. 背景\n"
                f"本次研究问题是：{plan.research_question}。\n\n"
                "## 3. 关键发现\n"
                "- 暂无可追溯来源支持关键发现。\n\n"
                "## 4. 争议点与不确定性\n"
                "- 目前资料不足，不能判断不同来源之间是否存在冲突。\n\n"
                "## 5. 后续值得追踪的问题\n"
                + "\n".join(f"- {item}" for item in plan.sub_questions)
                + "\n\n"
                "## 6. 参考来源\n"
                + format_reference_list(successful_sources)
            )

        findings: list[str] = []
        for note in notes:
            source = source_by_id.get(note.source_id)
            if not source:
                continue
            citation = f"[来源 {source_index[note.source_id]}: {source.title}]({source.url})"
            claim = note.claims[0] if note.claims else note.summary
            findings.append(f"- {claim}（{citation}）")

        uncertainties = [
            "- 当前版本主要基于已读取网页正文生成笔记，尚未实现严格的逐 claim 证据映射。",
            "- 如果来源之间存在时间、范围或定义差异，需要在后续研究中继续核对。",
        ]
        if len(successful_sources) < 2:
            uncertainties.append(
                "- 成功读取的独立来源较少，目前资料不足，不能得出强结论。"
            )

        return (
            f"# {question}\n\n"
            "## 1. 结论摘要\n"
            "本报告基于已成功读取的来源生成。可以形成初步判断，但对证据不足的部分保持保守表述。\n\n"
            "## 2. 背景\n"
            f"研究问题为：{plan.research_question}。本次计划关注："
            + "、".join(plan.objectives)
            + "。\n\n"
            "## 3. 关键发现\n"
            + "\n".join(findings)
            + "\n\n"
            "## 4. 争议点与不确定性\n"
            + "\n".join(uncertainties)
            + "\n\n"
            "## 5. 后续值得追踪的问题\n"
            + "\n".join(f"- {item}" for item in plan.sub_questions)
            + "\n\n"
            "## 6. 参考来源\n"
            + format_reference_list(successful_sources)
        )

    def _sanitize_report_urls(
        self,
        report: str,
        sources: list[SourceDocument],
    ) -> str:
        allowed_urls = {
            source.url for source in sources if source.read_status == "success"
        }

        def replace_link(match: re.Match[str]) -> str:
            label = match.group(1)
            url = match.group(2)
            if url in allowed_urls:
                return match.group(0)
            return label

        return re.sub(r"\[([^\]]+)\]\((https?://[^)]+)\)", replace_link, report)


def _extract_json_object(text: str) -> dict:
    stripped = text.strip()
    if stripped.startswith("```"):
        stripped = re.sub(r"^```(?:json)?", "", stripped).strip()
        stripped = re.sub(r"```$", "", stripped).strip()
    try:
        return json.loads(stripped)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", stripped, flags=re.DOTALL)
        if not match:
            raise
        return json.loads(match.group(0))


def _split_sentences(text: str) -> list[str]:
    normalized = re.sub(r"\s+", " ", text).strip()
    if not normalized:
        return []
    parts = re.split(r"(?<=[。！？.!?])\s+", normalized)
    return [part.strip() for part in parts if len(part.strip()) > 20]


def _simple_relevance_score(question: str, content: str) -> float:
    question_terms = {
        term.lower()
        for term in re.findall(r"[\w\u4e00-\u9fff]+", question)
        if len(term) > 1
    }
    content_lower = content.lower()
    if not question_terms:
        return 0.5
    hits = sum(1 for term in question_terms if term in content_lower)
    return round(min(1.0, max(0.2, hits / len(question_terms))), 2)
