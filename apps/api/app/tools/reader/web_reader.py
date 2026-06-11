from __future__ import annotations

import logging

import httpx
from bs4 import BeautifulSoup

from app.schemas.research import SearchResult, SourceDocument
from app.utils.time import utc_now_iso

logger = logging.getLogger(__name__)


MOCK_DOCUMENTS: dict[str, dict[str, str | None]] = {
    "mock://mcp-security-overview": {
        "title": "MCP 安全风险概览",
        "author": "Research Agent Mock Corpus",
        "published_at": "2026-01-10",
        "content_text": (
            "Model Context Protocol 让 AI 应用可以连接工具、数据源和上下文服务。"
            "它的主要风险集中在工具权限过宽、敏感数据进入上下文、server 与 host 的信任边界不清晰，"
            "以及日志中保存了不该保存的用户数据。降低风险的关键做法包括最小权限、显式授权、"
            "工具调用审计、输入输出过滤和对高风险操作设置人工确认。"
        ),
    },
    "mock://enterprise-knowledge-agent": {
        "title": "AI Agent 企业知识库应用模式",
        "author": "Research Agent Mock Corpus",
        "published_at": "2026-02-03",
        "content_text": (
            "企业知识库中的 AI Agent 通常承担语义检索、问答、资料摘要、引用定位和流程建议。"
            "相比单纯 RAG，Agent 可以根据问题拆解检索步骤，并在多个内部系统之间组合信息。"
            "但企业落地需要关注数据权限继承、答案可追溯、知识更新频率和用户反馈闭环。"
        ),
    },
    "mock://ai-agent-governance": {
        "title": "Agent 工具调用治理与审计",
        "author": "Research Agent Mock Corpus",
        "published_at": "2026-03-15",
        "content_text": (
            "Agent 调用外部工具时，应把工具看作明确的安全边界。"
            "治理策略包括按工具定义权限、按用户身份执行授权、记录参数和结果摘要、"
            "为写操作配置审批，以及对异常调用模式进行告警。"
            "如果没有审计和回滚机制，自动化工具调用可能放大误操作和数据泄露的影响。"
        ),
    },
    "mock://research-methodology": {
        "title": "研究报告写作中的证据规则",
        "author": "Research Agent Mock Corpus",
        "published_at": "2026-04-01",
        "content_text": (
            "可靠研究报告需要区分搜索结果摘要、实际读取的原文证据和作者推断。"
            "搜索 snippet 只能用于筛选来源，不能作为强证据。"
            "当来源不足、来源之间冲突或缺少一手资料时，报告应明确写出资料不足和不确定性。"
        ),
    },
    "mock://model-context-protocol-security": {
        "title": "MCP 与企业 Agent 集成注意事项",
        "author": "Research Agent Mock Corpus",
        "published_at": "2026-05-20",
        "content_text": (
            "MCP 集成时需要分别审视 client、host 和 server 的职责。"
            "server 不应默认获得全部数据访问权，host 应限制可用工具范围，并向用户展示高风险调用。"
            "企业部署还需要关注密钥管理、网络隔离、server 来源验证和审计日志保留策略。"
        ),
    },
}


class WebReader:
    async def read(self, result: SearchResult) -> SourceDocument:
        if result.url.startswith("mock://"):
            return self._read_mock(result)

        try:
            async with httpx.AsyncClient(
                follow_redirects=True,
                timeout=20,
                headers={"User-Agent": "ResearchAgent/0.1"},
            ) as client:
                response = await client.get(result.url)
                response.raise_for_status()
        except Exception as exc:
            logger.warning("Failed to fetch %s: %s", result.url, exc)
            return self._failed(result, f"Fetch failed: {exc}")

        try:
            soup = BeautifulSoup(response.text, "html.parser")
            title = _extract_title(soup) or result.title
            author = _extract_meta(soup, ["author", "article:author"])
            published_at = _extract_meta(
                soup,
                ["article:published_time", "datePublished", "date"],
            )
            content = _extract_content_text(soup)
            if not content:
                return self._failed(result, "No readable text found")

            return SourceDocument(
                source_id=result.id,
                title=title,
                url=result.url,
                author=author,
                published_at=published_at,
                content_text=content[:18000],
                retrieved_at=utc_now_iso(),
                read_status="success",
            )
        except Exception as exc:
            logger.warning("Failed to parse %s: %s", result.url, exc)
            return self._failed(result, f"Parse failed: {exc}")

    def _read_mock(self, result: SearchResult) -> SourceDocument:
        document = MOCK_DOCUMENTS.get(result.url)
        if not document:
            return self._failed(result, "Mock document not found")
        return SourceDocument(
            source_id=result.id,
            title=str(document["title"] or result.title),
            url=result.url,
            author=document.get("author"),
            published_at=document.get("published_at"),
            content_text=str(document["content_text"] or ""),
            retrieved_at=utc_now_iso(),
            read_status="success",
        )

    def _failed(self, result: SearchResult, error: str) -> SourceDocument:
        return SourceDocument(
            source_id=result.id,
            title=result.title,
            url=result.url,
            content_text="",
            retrieved_at=utc_now_iso(),
            read_status="failed",
            error=error,
        )


def _extract_title(soup: BeautifulSoup) -> str | None:
    if soup.title and soup.title.string:
        return soup.title.string.strip()
    heading = soup.find("h1")
    if heading:
        return heading.get_text(" ", strip=True)
    return None


def _extract_meta(soup: BeautifulSoup, names: list[str]) -> str | None:
    for name in names:
        tag = soup.find("meta", attrs={"name": name})
        if not tag:
            tag = soup.find("meta", attrs={"property": name})
        if tag and tag.get("content"):
            return str(tag["content"]).strip()
    return None


def _extract_content_text(soup: BeautifulSoup) -> str:
    for tag in soup(["script", "style", "noscript", "svg"]):
        tag.decompose()

    container = soup.find("article") or soup.find("main") or soup.body or soup
    paragraphs = [
        element.get_text(" ", strip=True)
        for element in container.find_all(["p", "li", "h2", "h3"])
    ]
    text = "\n".join(part for part in paragraphs if len(part) > 30)
    if text:
        return text
    return container.get_text("\n", strip=True)
