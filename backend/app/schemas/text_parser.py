from pydantic import BaseModel, Field
from decimal import Decimal
from typing import Literal


class TextParseRequest(BaseModel):
    text: str = Field(
        min_length=3,
        max_length=500
    )


class CustomerMatch(BaseModel):
    id: int
    name: str
    phone: str | None = None


class TextParseResponse(BaseModel):

    customer_name: str | None = None

    customer_id: int | None = None

    customer_match_status: Literal[
        "MATCHED",
        "NOT_FOUND",
        "MULTIPLE_MATCHES",
        "NOT_CHECKED"
    ] = "NOT_CHECKED"

    customer_matches: list[CustomerMatch] | None = None

    type: Literal[
        "CREDIT_GIVEN",
        "PAYMENT_RECEIVED"
    ] | None = None

    amount: Decimal | None = None

    status: Literal[
        "PARSED",
        "NEEDS_REVIEW",
        "UNSUPPORTED"
    ]

    message: str