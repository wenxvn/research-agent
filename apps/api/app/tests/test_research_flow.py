import asyncio

from fastapi.testclient import TestClient

from app.agents.researcher import ResearcherAgent
from app.config import get_settings
from app.database import initialize_database
from app.main import app
from app.tools.search.mock_search import MockSearchProvider


def configure_test_database(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path}/research-agent-test.db")
    monkeypatch.setenv("SEARCH_PROVIDER", "mock")
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    get_settings.cache_clear()
    initialize_database()


def test_create_research_plan_returns_structured_fields(monkeypatch) -> None:
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    get_settings.cache_clear()
    agent = ResearcherAgent(get_settings())

    plan = asyncio.run(agent.create_research_plan("帮我研究一下 MCP 的安全风险", "quick"))

    assert plan.research_question
    assert plan.objectives
    assert plan.sub_questions
    assert plan.search_queries
    assert plan.expected_output_structure


def test_mock_search_returns_results() -> None:
    provider = MockSearchProvider()

    results = asyncio.run(provider.search("MCP security", max_results=2))

    assert len(results) == 2
    assert results[0].title
    assert results[0].url.startswith("mock://")
    assert results[0].snippet


def test_research_run_executes_and_saves(tmp_path, monkeypatch) -> None:
    configure_test_database(tmp_path, monkeypatch)
    client = TestClient(app)

    create_response = client.post(
        "/research/runs",
        json={"question": "帮我研究一下 MCP 的安全风险", "depth": "quick"},
    )

    assert create_response.status_code == 200
    payload = create_response.json()
    assert payload["status"] == "completed"
    assert payload["report_markdown"].startswith("# ")

    detail_response = client.get(f"/research/runs/{payload['run_id']}")
    assert detail_response.status_code == 200
    detail = detail_response.json()
    assert detail["question"] == "帮我研究一下 MCP 的安全风险"
    assert detail["plan"]["search_queries"]
    assert detail["search_results"]
    assert detail["sources"]
    assert detail["notes"]
    assert detail["final_report_markdown"]

    list_response = client.get("/research/runs")
    assert list_response.status_code == 200
    assert any(item["id"] == payload["run_id"] for item in list_response.json())
