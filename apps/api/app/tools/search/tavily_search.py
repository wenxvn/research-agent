import logging

import httpx

from app.schemas.research import SearchResult
from app.tools.search.base import SearchProvider
from app.utils.ids import new_source_id

logger = logging.getLogger(__name__)


class TavilySearchProvider(SearchProvider):
    name = "tavily"

    def __init__(self, api_key: str) -> None:
        self.api_key = api_key

    async def search(self, query: str, max_results: int) -> list[SearchResult]:
        payload = {
            "api_key": self.api_key,
            "query": query,
            "max_results": max_results,
            "include_answer": False,
            "include_raw_content": False,
        }
        async with httpx.AsyncClient(timeout=20) as client:
            response = await client.post("https://api.tavily.com/search", json=payload)
            response.raise_for_status()
            data = response.json()

        results: list[SearchResult] = []
        for item in data.get("results", []):
            url = item.get("url")
            if not url:
                continue
            results.append(
                SearchResult(
                    id=new_source_id(),
                    title=item.get("title") or url,
                    url=url,
                    snippet=item.get("content") or "",
                    source_type="web",
                    score=float(item.get("score") or 0),
                    query=query,
                )
            )
        return results


def build_tavily_or_none(api_key: str | None) -> TavilySearchProvider | None:
    if not api_key:
        logger.warning("SEARCH_PROVIDER=tavily but TAVILY_API_KEY is missing")
        return None
    return TavilySearchProvider(api_key)
