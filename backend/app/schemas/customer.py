
from pydantic import BaseModel, Field, ConfigDict
from datetime import datetime
from decimal import Decimal


class CustomerCreate(BaseModel):

    name: str = Field(min_length=2, max_length=100)

    phone: str | None = Field(
        default=None,
        min_length=10,
        max_length=15
    )


class CustomerResponse(BaseModel):

    id: int
    name: str
    phone: str | None
    current_balance: Decimal
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
