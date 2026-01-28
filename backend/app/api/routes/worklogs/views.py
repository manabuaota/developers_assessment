from datetime import date
from typing import Any

from fastapi import APIRouter, Query

from app.api.deps import CurrentUser, SessionDep
from app.api.routes.worklogs.service import WorkLogService

router = APIRouter(prefix="/worklogs", tags=["worklogs"])


@router.get("/", response_model=Any)
def list_worklogs(session: SessionDep, current_user: CurrentUser, remittanceStatus: str | None = Query(None)) -> Any:
    """
    List all worklogs. Supports filtering by remittanceStatus (REMITTED/UNREMITTED).
    """
    return WorkLogService.list_worklogs(session, current_user, remittanceStatus)


@router.post("/generate-remittances", response_model=Any)
def generate_remittances(session: SessionDep, current_user: CurrentUser, period_start: date, period_end: date) -> Any:
    """
    Generate remittances for all users for a given period.
    """
    return WorkLogService.generate_remittances_for_all_users(session, current_user, period_start, period_end)
