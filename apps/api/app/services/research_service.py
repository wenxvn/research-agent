from __future__ import annotations

import logging

from sqlalchemy.orm import Session

from app.agents.researcher import ResearcherAgent
from app.config import Settings, get_settings
from app.models.research_run import ResearchRun
from app.schemas.research import (
    ResearchDepth,
    ResearchPlan,
    SearchResult,
    SourceDocument,
    SourceNote,
)
from app.services.run_logger import RunLogger
from app.tools.reader.web_reader import WebReader
from app.tools.search.base import SearchProvider
from app.tools.search.factory import build_search_provider
from app.utils.time import utc_now_iso

logger = logging.getLogger(__name__)


DEPTH_LIMITS = {
    "quick": {"queries": 2, "sources": 3, "per_query": 2},
    "standard": {"queries": 4, "sources": 6, "per_query": 3},
    "deep": {"queries": 6, "sources": 10, "per_query": 4},
}


class ResearchService:
    def __init__(self, db: Session, settings: Settings | None = None) -> None:
        self.db = db
        self.settings = settings or get_settings()
        self.logger = RunLogger(db)
        self.agent = ResearcherAgent(self.settings)
        self.search_provider = build_search_provider(self.settings)
        self.web_reader = WebReader()

    async def run(self, question: str, depth: ResearchDepth) -> ResearchRun:
        run = self.logger.create_run(question, depth)
        errors: list[str] = []
        plan: ResearchPlan | None = None
        search_results: list[SearchResult] = []
        sources: list[SourceDocument] = []
        notes: list[SourceNote] = []
        report = ""

        try:
            plan = await create_research_plan(question, depth, self.agent)
            persist_run(self.logger, run, plan_json=plan)

            queries = generate_search_queries(plan, depth)
            search_results = await search_sources(
                queries,
                depth,
                self.search_provider,
            )
            persist_run(self.logger, run, search_results_json=search_results)

            sources = await read_sources(search_results, depth, self.web_reader)
            errors.extend(
                f"读取失败: {source.title} ({source.url}) - {source.error}"
                for source in sources
                if source.read_status == "failed"
            )
            persist_run(
                self.logger,
                run,
                sources_json=sources,
                errors_json=errors,
            )

            notes = await summarize_sources(sources, question, self.agent)
            persist_run(self.logger, run, notes_json=notes)

            report = await synthesize_report(
                question,
                plan,
                notes,
                sources,
                self.agent,
            )
            persist_run(
                self.logger,
                run,
                status="completed",
                final_report_markdown=report,
                errors_json=errors,
            )
        except Exception as exc:
            logger.exception("Research run failed: %s", exc)
            errors.append(str(exc))
            fallback_plan = plan or ResearchPlan(
                research_question=question,
                objectives=[],
                sub_questions=[],
                search_queries=[],
                expected_output_structure=[],
            )
            report = await self.agent.write_report(question, fallback_plan, notes, sources)
            persist_run(
                self.logger,
                run,
                status="failed",
                plan_json=fallback_plan,
                search_results_json=search_results,
                sources_json=sources,
                notes_json=notes,
                final_report_markdown=report,
                errors_json=errors,
            )

        return run


async def create_research_plan(
    question: str,
    depth: ResearchDepth,
    agent: ResearcherAgent,
) -> ResearchPlan:
    logger.info("Creating research plan")
    try:
        return await agent.create_research_plan(question, depth)
    except Exception:
        logger.exception("Failed to create research plan")
        raise


def generate_search_queries(plan: ResearchPlan, depth: ResearchDepth) -> list[str]:
    logger.info("Generating search queries")
    limit = DEPTH_LIMITS[depth]["queries"]
    queries = [query.strip() for query in plan.search_queries if query.strip()]
    if not queries:
        queries = [plan.research_question]
    return list(dict.fromkeys(queries))[:limit]


async def search_sources(
    queries: list[str],
    depth: ResearchDepth,
    provider: SearchProvider,
) -> list[SearchResult]:
    logger.info("Searching sources with provider=%s", provider.name)
    per_query = DEPTH_LIMITS[depth]["per_query"]
    max_sources = DEPTH_LIMITS[depth]["sources"]
    by_url: dict[str, SearchResult] = {}

    for query in queries:
        try:
            results = await provider.search(query, per_query)
        except Exception as exc:
            logger.warning("Search failed for query=%s: %s", query, exc)
            continue
        for result in results:
            if result.url not in by_url:
                by_url[result.url] = result
            if len(by_url) >= max_sources:
                break
        if len(by_url) >= max_sources:
            break

    return list(by_url.values())


async def read_sources(
    search_results: list[SearchResult],
    depth: ResearchDepth,
    reader: WebReader,
) -> list[SourceDocument]:
    logger.info("Reading source documents")
    max_sources = DEPTH_LIMITS[depth]["sources"]
    documents: list[SourceDocument] = []
    for result in search_results[:max_sources]:
        try:
            documents.append(await reader.read(result))
        except Exception as exc:
            logger.warning("Reader crashed for %s: %s", result.url, exc)
            documents.append(
                SourceDocument(
                    source_id=result.id,
                    title=result.title,
                    url=result.url,
                    content_text="",
                    retrieved_at=utc_now_iso(),
                    read_status="failed",
                    error=str(exc),
                )
            )
    return documents


async def summarize_sources(
    sources: list[SourceDocument],
    question: str,
    agent: ResearcherAgent,
) -> list[SourceNote]:
    logger.info("Summarizing sources")
    notes: list[SourceNote] = []
    for source in sources:
        if source.read_status != "success" or not source.content_text:
            continue
        try:
            notes.append(await agent.create_source_note(source, question))
        except Exception as exc:
            logger.warning("Source note failed for %s: %s", source.source_id, exc)
    return notes


async def synthesize_report(
    question: str,
    plan: ResearchPlan,
    notes: list[SourceNote],
    sources: list[SourceDocument],
    agent: ResearcherAgent,
) -> str:
    logger.info("Synthesizing final report")
    try:
        return await agent.write_report(question, plan, notes, sources)
    except Exception:
        logger.exception("Failed to synthesize report")
        raise


def persist_run(logger_: RunLogger, run: ResearchRun, **fields) -> ResearchRun:
    logger.info("Persisting research run update: %s", ", ".join(fields.keys()))
    return logger_.update_run(run, **fields)
