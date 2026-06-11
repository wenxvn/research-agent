from __future__ import annotations

import json
from typing import Any

from pydantic import BaseModel
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.models.research_run import ResearchRun
from app.schemas.research import (
    ResearchRunDetail,
    ResearchRunListItem,
    ResearchStatus,
)
from app.utils.ids import new_run_id
from app.utils.time import utc_now


class RunLogger:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create_run(self, question: str, depth: str) -> ResearchRun:
        run = ResearchRun(
            id=new_run_id(),
            question=question,
            depth=depth,
            status="running",
            created_at=utc_now(),
            updated_at=utc_now(),
        )
        self.db.add(run)
        self.db.commit()
        self.db.refresh(run)
        return run

    def update_run(self, run: ResearchRun, **fields: Any) -> ResearchRun:
        for key, value in fields.items():
            if key.endswith("_json"):
                value = _to_json(value)
            setattr(run, key, value)
        run.updated_at = utc_now()
        self.db.add(run)
        self.db.commit()
        self.db.refresh(run)
        return run

    def get_model(self, run_id: str) -> ResearchRun | None:
        return self.db.get(ResearchRun, run_id)

    def list_runs(self) -> list[ResearchRunListItem]:
        rows = self.db.scalars(
            select(ResearchRun).order_by(desc(ResearchRun.created_at))
        ).all()
        return [
            ResearchRunListItem(
                id=row.id,
                question=row.question,
                depth=row.depth,  # type: ignore[arg-type]
                status=row.status,  # type: ignore[arg-type]
                created_at=row.created_at,
                updated_at=row.updated_at,
            )
            for row in rows
        ]

    def get_detail(self, run_id: str) -> ResearchRunDetail | None:
        row = self.get_model(run_id)
        if not row:
            return None
        return ResearchRunDetail(
            id=row.id,
            question=row.question,
            depth=row.depth,  # type: ignore[arg-type]
            status=row.status,  # type: ignore[arg-type]
            created_at=row.created_at,
            updated_at=row.updated_at,
            plan=_from_json(row.plan_json, {}),
            search_results=_from_json(row.search_results_json, []),
            sources=_from_json(row.sources_json, []),
            notes=_from_json(row.notes_json, []),
            final_report_markdown=row.final_report_markdown,
            errors=_from_json(row.errors_json, []),
        )


def _to_json(value: Any) -> str:
    if isinstance(value, str):
        return value
    if isinstance(value, BaseModel):
        value = value.model_dump(mode="json")
    if isinstance(value, list):
        value = [
            item.model_dump(mode="json") if isinstance(item, BaseModel) else item
            for item in value
        ]
    return json.dumps(value, ensure_ascii=False, default=str)


def _from_json(value: str, fallback: Any) -> Any:
    try:
        return json.loads(value)
    except (TypeError, json.JSONDecodeError):
        return fallback


def as_research_status(value: str) -> ResearchStatus:
    if value in {"running", "completed", "failed"}:
        return value  # type: ignore[return-value]
    return "failed"
