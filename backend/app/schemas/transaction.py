from pydantic import BaseModel, Field
from datetime import date
from typing import Literal


class TransactionCreate(BaseModel):
    category_id: int
    amount: float = Field(gt=0)
    type: Literal["INCOME", "EXPENSE"]
    description: str | None = None
    transaction_date: date