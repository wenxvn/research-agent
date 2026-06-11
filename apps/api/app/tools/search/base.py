from abc import ABC, abstractmethod

from app.schemas.research import SearchResult


class SearchProvider(ABC):
    name: str

    @abstractmethod
    async def search(self, query: str, max_results: int) -> list[SearchResult]:
        """Return search results for one query."""
