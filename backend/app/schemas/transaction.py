
from pydantic import BaseModel, Field, ConfigDict
from decimal import Decimal
from datetime import datetime
from typing import Literal
from app.services.customer_matcher import match_customer


class TransactionCreate(BaseModel):

    customer_id: int = Field(gt=0)

    idempotency_key: str = Field(
        min_length=1,
        max_length=100
    )

    type: Literal["CREDIT_GIVEN", "PAYMENT_RECEIVED"]

    amount: Decimal = Field(
        gt=0,
        max_digits=10,
        decimal_places=2
    )

    raw_input: str | None = None


class TransactionResponse(BaseModel):

    id: int
    customer_id: int
    idempotency_key: str
    type: str
    amount: Decimal
    raw_input: str | None
    confidence_flag: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
