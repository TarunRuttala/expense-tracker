from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.schemas.transaction import TransactionCreate
from app.core.auth import get_current_user
from app.db.dependencies import get_db

router = APIRouter(prefix="/api/v1/transactions",tags=["Transactions"])

@router.get("/")
def get_transactions(db: Session=Depends(get_db), current_user: dict = Depends(get_current_user)):
    result = db.execute(text("SELECT * FROM get_transactions(:user_id)"),{"user_id": current_user["id"]})

    transactions = result.mappings().all()
    return transactions

@router.get("/{transaction_id}")
def get_transaction_by_id(
    transaction_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    result = db.execute(
        text("""
            SELECT * FROM get_transaction_by_id(
                :user_id,
                :transaction_id
            )
        """),
        {
            "user_id": current_user["id"],
            "transaction_id": transaction_id
        }
    )

    transaction = result.mappings().first()

    if not transaction:
        raise HTTPException(
            status_code=404,
            detail="Transaction not found"
        )

    return transaction

@router.post("/", status_code=201)
def create_transaction(
    transaction: TransactionCreate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    result = db.execute(
        text("""
            SELECT * FROM create_transaction(
                :user_id,
                :category_id,
                :amount,
                :type,
                :description,
                :transaction_date
            )
        """),
        {
            "user_id": current_user["id"],
            "category_id": transaction.category_id,
            "amount": transaction.amount,
            "type": transaction.type,
            "description": transaction.description,
            "transaction_date": transaction.transaction_date
        }
    )

    new_transaction = result.mappings().first()
    db.commit()

    return new_transaction

@router.put("/{transaction_id}")
def update_transaction(
    transaction_id: int,
    transaction: TransactionCreate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    result = db.execute(
        text("""
            SELECT * FROM update_transaction(
                :user_id,
                :transaction_id,
                :category_id,
                :amount,
                :type,
                :description,
                :transaction_date
            )
        """),
        {
            "user_id": current_user["id"],
            "transaction_id": transaction_id,
            "category_id": transaction.category_id,
            "amount": transaction.amount,
            "type": transaction.type,
            "description": transaction.description,
            "transaction_date": transaction.transaction_date
        }
    )

    updated_transaction = result.mappings().first()

    if not updated_transaction:
        raise HTTPException(
            status_code=404,
            detail="Transaction not found"
        )

    db.commit()

    return updated_transaction

@router.delete("/{transaction_id}")
def delete_transaction(
    transaction_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    result = db.execute(
        text("""
            SELECT * FROM delete_transaction(
                :user_id,
                :transaction_id
            )
        """),
        {
            "user_id": current_user["id"],
            "transaction_id": transaction_id
        }
    )

    deleted_transaction = result.mappings().first()

    if not deleted_transaction:
        raise HTTPException(
            status_code=404,
            detail="Transaction not found"
        )

    db.commit()

    return {
        "message": "Transaction deleted successfully",
        "deleted_transaction": deleted_transaction
    }