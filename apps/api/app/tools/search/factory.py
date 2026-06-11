import logging

from app.config import Settings
from app.tools.search.base import SearchProvider
from app.tools.search.mock_search import MockSearchProvider
from app.tools.search.tavily_search import build_tavily_or_none

logger = logging.getLogger(__name__)


def build_search_provider(settings: Settings) -> SearchProvider:
    if settings.search_provider == "tavily":
        provider = build_tavily_or_none(settings.tavily_api_key)
        if provider:
            return provider
        logger.warning("Falling back to mock search provider")

    if settings.search_provider in {"exa", "brave", "serpapi"}:
        logger.warning(
            "Search provider %s is reserved for future adapters; using mock",
            settings.search_provider,
        )

    return MockSearchProvider()
