from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from app.schemas.category import CategoryCreate

from app.db.dependencies import get_db

router = APIRouter(
    prefix="/api/v1/categories",
    tags=["Categories"]
)

@router.get("/")
def get_categories(db: Session = Depends(get_db)):
    try:
        result = db.execute(
            text("SELECT * FROM get_categories(:user_id)"),
            {"user_id": 1}
        )

        categories = result.mappings().all()

        return categories

    except SQLAlchemyError:
        raise HTTPException(
            status_code=500,
            detail="Failed to fetch categories"
        )

@router.post("/", status_code=201)
def create_category(
    category: CategoryCreate,
    db: Session = Depends(get_db)
):
    try:
        result = db.execute(
            text("""
                SELECT * FROM create_category(
                    :user_id,
                    :name,
                    :type
                )
            """),
            {
                "user_id": 1,
                "name": category.name,
                "type": category.type
            }
        )

        new_category = result.mappings().first()

        if not new_category:
            raise HTTPException(
                status_code=400,
                detail="Category could not be created"
            )

        db.commit()

        return new_category

    except SQLAlchemyError:
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Database operation failed"
        )