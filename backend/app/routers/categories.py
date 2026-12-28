from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from app.schemas.category import CategoryCreate, CategoryUpdate
from app.core.auth import get_current_user
from app.db.dependencies import get_db

router = APIRouter(
    prefix="/api/v1/categories",
    tags=["Categories"]
)

@router.get("/")
def get_categories(db: Session = Depends(get_db), user: dict = Depends(get_current_user)):
    try:
        result = db.execute(
            text("SELECT * FROM get_categories(:user_id)"),
            {"user_id": user["sub"]}
        )

        categories = result.mappings().all()

        return categories

    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Failed to fetch categories"
        )

@router.post("/", status_code=201)
def create_category(
    category: CategoryCreate,
    db: Session = Depends(get_db),
    user: dict = Depends(get_current_user)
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
                "user_id": user["sub"],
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

@router.put("/{category_id}")
def update_category(category_id: int, category: CategoryUpdate, db: Session = Depends(get_db), user: dict = Depends(get_current_user)):
    try:

        result = db.execute(text("""
            SELECT * FROM update_category(:user_id, :category_id, :name)
            """),{"user_id":user["sub"],"category_id": category_id, "name":category.name})
        updated_category = result.mappings().first()
        
        if not updated_category:
            raise HTTPException(status_code=404, detail="category not found")
        db.commit()
    except SQLAlchemyError:
        db.rollback()
        raise
    
    return updated_category

@router.delete("/{category_id}")
def delete_category(category_id: int, db: Session = Depends(get_db), user: dict = Depends(get_current_user)):
    try:
        result = db.execute(text("""
            SELECT * FROM delete_category(:user_id, :category_id)
        """),{"user_id":user["sub"], "category_id":category_id})
        deleted_category = result.mappings().first()
        if not deleted_category:
            raise HTTPException(status_code=404, detail="category not found")
        db.commit()
    except SQLAlchemyError:
        db.rollback()
        raise
    return {"message":"deleted successfully"}

    
    
