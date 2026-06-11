from app.schemas.research import SearchResult
from app.tools.search.base import SearchProvider
from app.utils.ids import new_source_id


MOCK_SEARCH_CORPUS = [
    {
        "title": "MCP 安全风险概览",
        "url": "mock://mcp-security-overview",
        "snippet": "介绍 Model Context Protocol 在工具调用、权限边界和数据泄露方面的常见风险。",
        "source_type": "mock",
        "score": 0.94,
    },
    {
        "title": "AI Agent 企业知识库应用模式",
        "url": "mock://enterprise-knowledge-agent",
        "snippet": "梳理 AI Agent 在企业知识库检索、问答、自动摘要和流程辅助中的应用。",
        "source_type": "mock",
        "score": 0.9,
    },
    {
        "title": "Agent 工具调用治理与审计",
        "url": "mock://ai-agent-governance",
        "snippet": "讨论 agent 调用外部工具时的授权、最小权限、审计日志和风险隔离。",
        "source_type": "mock",
        "score": 0.88,
    },
    {
        "title": "研究报告写作中的证据规则",
        "url": "mock://research-methodology",
        "snippet": "说明研究报告如何区分搜索摘要、原文证据、推断和不确定结论。",
        "source_type": "mock",
        "score": 0.82,
    },
    {
        "title": "MCP 与企业 Agent 集成注意事项",
        "url": "mock://model-context-protocol-security",
        "snippet": "聚焦 MCP server、host、client 集成时的信任边界和部署检查清单。",
        "source_type": "mock",
        "score": 0.8,
    },
]


class MockSearchProvider(SearchProvider):
    name = "mock"

    async def search(self, query: str, max_results: int) -> list[SearchResult]:
        lower_query = query.lower()
        scored = sorted(
            MOCK_SEARCH_CORPUS,
            key=lambda item: _score_item(lower_query, item),
            reverse=True,
        )
        return [
            SearchResult(
                id=new_source_id(),
                query=query,
                **item,
            )
            for item in scored[:max_results]
        ]


def _score_item(query: str, item: dict) -> float:
    haystack = f"{item['title']} {item['snippet']} {item['url']}".lower()
    overlap = sum(1 for token in query.split() if token in haystack)
    return float(item["score"]) + overlap * 0.03
