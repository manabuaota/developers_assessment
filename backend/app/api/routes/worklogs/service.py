import uuid
from datetime import date
from typing import Any, List

from fastapi import HTTPException
from sqlmodel import Session, select, func

from app.models import WorkLog, Remittance


class WorkLogService:
    @staticmethod
    def list_worklogs(session: Session, current_user: Any, remittance_status: str | None = None, skip: int = 0, limit: int = 100) -> dict:
        stmt = select(WorkLog)
        if not current_user.is_superuser:
            stmt = stmt.where(WorkLog.user_id == current_user.id)
        if remittance_status:
            stmt = stmt.where(WorkLog.status == remittance_status)

        total = session.exec(select(func.count()).select_from(stmt.subquery())).one()
        worklogs = session.exec(stmt.offset(skip).limit(limit)).all()
        return {"data": worklogs, "count": total}

    @staticmethod
    def generate_remittances_for_all_users(session: Session, current_user: Any, period_start: date, period_end: date) -> List[Remittance]:
        if not current_user.is_superuser:
            raise HTTPException(status_code=403, detail="Not enough permissions")

        stmt = select(WorkLog).where(WorkLog.status == "UNREMITTED")
        stmt = stmt.where(WorkLog.created_at >= period_start).where(WorkLog.created_at <= period_end)
        worklogs = session.exec(stmt).all()

        by_user: dict[uuid.UUID, list[WorkLog]] = {}
        for w in worklogs:
            by_user.setdefault(w.user_id, []).append(w)

        remittances: List[Remittance] = []
        for user_id, wls in by_user.items():
            total = sum(w.amount for w in wls)
            rem = Remittance.model_validate(
                {
                    "user_id": user_id,
                    "period_start": period_start,
                    "period_end": period_end,
                    "total_amount": total,
                    "status": "REMITTED",
                }
            )
            session.add(rem)
            for w in wls:
                w.status = "REMITTED"
                session.add(w)
            session.commit()
            session.refresh(rem)
            remittances.append(rem)

        return remittances
