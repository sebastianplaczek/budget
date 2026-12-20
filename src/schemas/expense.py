from pydantic import BaseModel, Field, validator
from datetime import date, datetime
from typing import Optional
from decimal import Decimal


class ExpenseBase(BaseModel):
    amount: Decimal = Field(..., gt=0, decimal_places=2)
    category_id: int
    date: date
    description: Optional[str] = None

    @validator('amount')
    def validate_amount(cls, v):
        if v <= 0:
            raise ValueError('Amount must be greater than 0')
        return v


class ExpenseCreate(ExpenseBase):
    pass


class ExpenseUpdate(BaseModel):
    amount: Optional[Decimal] = Field(None, gt=0, decimal_places=2)
    category_id: Optional[int] = None
    date: Optional[date] = None
    description: Optional[str] = None

    @validator('amount')
    def validate_amount(cls, v):
        if v is not None and v <= 0:
            raise ValueError('Amount must be greater than 0')
        return v


class ExpenseInDB(ExpenseBase):
    id: int
    user_id: int
    created_at: Optional[datetime]

    class Config:
        from_attributes = True


class Expense(ExpenseInDB):
    pass