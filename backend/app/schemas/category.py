from pydantic import BaseModel, Field
from typing import Literal


class CategoryCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    type: Literal["INCOME", "EXPENSE"]

class CategoryUpdate(BaseModel):
    name: str = Field(min_length=1, max_length=100)