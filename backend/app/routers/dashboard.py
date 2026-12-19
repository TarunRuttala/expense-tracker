from fastapi import APIRouter
from datetime import date
from fastapi import Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.core.auth import get_current_user

from app.db.dependencies import get_db

router = APIRouter(
    prefix="/api/v1/dashboard",
    tags=["Dashboard"]
)

@router.get("/summary")
def dashboard_summary(
    start_date: date,
    end_date: date,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    if start_date > end_date:
        raise HTTPException(
            status_code=400,
            detail="Start date cannot be after end date"
        )

    result = db.execute(
        text("""
            SELECT * FROM get_dashboard_summary(
                :user_id,
                :start_date,
                :end_date
            )
        """),
        {
            "user_id": current_user["id"],
            "start_date": start_date,
            "end_date": end_date
        }
    )

    summary = result.mappings().first()

    return summary