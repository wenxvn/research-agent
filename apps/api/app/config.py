from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Research Agent API"
    environment: str = "local"
    openai_api_key: str | None = Field(default=None, alias="OPENAI_API_KEY")
    openai_model: str = Field(default="gpt-4.1-mini", alias="OPENAI_MODEL")
    database_url: str = Field(
        default="sqlite:///./data/research_agent.db",
        alias="DATABASE_URL",
    )
    search_provider: Literal["mock", "tavily", "exa", "brave", "serpapi"] = Field(
        default="mock",
        alias="SEARCH_PROVIDER",
    )
    tavily_api_key: str | None = Field(default=None, alias="TAVILY_API_KEY")
    exa_api_key: str | None = Field(default=None, alias="EXA_API_KEY")
    brave_search_api_key: str | None = Field(
        default=None,
        alias="BRAVE_SEARCH_API_KEY",
    )
    serpapi_api_key: str | None = Field(default=None, alias="SERPAPI_API_KEY")
    cors_origins: list[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]


@lru_cache
def get_settings() -> Settings:
    return Settings()
