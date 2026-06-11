from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.research import (
    ResearchRunCreate,
    ResearchRunCreateResponse,
    ResearchRunDetail,
    ResearchRunListItem,
)
from app.services.research_service import ResearchService
from app.services.run_logger import RunLogger

router = APIRouter(prefix="/research", tags=["research"])


@router.post("/runs", response_model=ResearchRunCreateResponse)
async def create_research_run(
    payload: ResearchRunCreate,
    db: Session = Depends(get_db),
) -> ResearchRunCreateResponse:
    service = ResearchService(db)
    run = await service.run(payload.question, payload.depth)
    return ResearchRunCreateResponse(
        run_id=run.id,
        status=run.status,
        report_markdown=run.final_report_markdown,
    )


@router.get("/runs", response_model=list[ResearchRunListItem])
def list_research_runs(db: Session = Depends(get_db)) -> list[ResearchRunListItem]:
    return RunLogger(db).list_runs()


@router.get("/runs/{run_id}", response_model=ResearchRunDetail)
def get_research_run(
    run_id: str,
    db: Session = Depends(get_db),
) -> ResearchRunDetail:
    run = RunLogger(db).get_detail(run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Research run not found")
    return run
