
from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from decimal import Decimal

from app.db.database import get_db
from app.models.customer import Customer
from app.models.transaction import Transaction
from app.schemas.transaction import (
    TransactionCreate,
    TransactionResponse
)

from app.schemas.text_parser import (
    TextParseRequest,
    TextParseResponse,
    CustomerMatch
)

from app.services.text_parser import parse_shopkeeper_text
from app.services.customer_matcher import match_customer

router = APIRouter(
    prefix="/transactions",
    tags=["Transactions"]
)



@router.post(
    "/manual",
    response_model=TransactionResponse,
    status_code=201
)
def create_transaction(
    data: TransactionCreate,
    response: Response,
    db: Session = Depends(get_db)
):

    def same_request(existing):
        return (
            existing.customer_id == data.customer_id
            and existing.type == data.type
            and existing.amount == data.amount
            and existing.raw_input == data.raw_input
        )

    # 1. Check whether this request was already processed
    existing = db.query(Transaction).filter(
        Transaction.idempotency_key == data.idempotency_key
    ).first()

    if existing:
        if same_request(existing):
            response.status_code = 200
            return existing

        raise HTTPException(
            status_code=409,
            detail="Idempotency key already used with different data"
        )

    # 2. Lock the customer row
    customer = (
        db.query(Customer)
        .filter(Customer.id == data.customer_id)
        .with_for_update()
        .first()
    )

    if not customer:
        raise HTTPException(
            status_code=404,
            detail="Customer not found"
        )

    # 3. Check again after acquiring the lock
    # Another request may have processed this key while we waited.
    existing = db.query(Transaction).filter(
        Transaction.idempotency_key == data.idempotency_key
    ).first()

    if existing:
        if same_request(existing):
            response.status_code = 200
            return existing

        raise HTTPException(
            status_code=409,
            detail="Idempotency key already used with different data"
        )

    # 4. Validate payment
    if data.type == "PAYMENT_RECEIVED":
        if data.amount > customer.current_balance:
            raise HTTPException(
                status_code=400,
                detail="Payment cannot exceed outstanding balance"
            )

    # 5. Create transaction
    transaction = Transaction(
        customer_id=data.customer_id,
        idempotency_key=data.idempotency_key,
        type=data.type,
        amount=data.amount,
        raw_input=data.raw_input,
        confidence_flag="VERIFIED"
    )

    # 6. Update balance
    if data.type == "CREDIT_GIVEN":
        customer.current_balance += data.amount

    else:
        customer.current_balance -= data.amount

    db.add(transaction)

    # 7. Save everything atomically
    try:
        db.commit()
        db.refresh(transaction)

    except IntegrityError:
        db.rollback()

        # Handle a duplicate key submitted concurrently
        existing = db.query(Transaction).filter(
            Transaction.idempotency_key == data.idempotency_key
        ).first()

        if existing and same_request(existing):
            response.status_code = 200
            return existing

        raise HTTPException(
            status_code=409,
            detail="Duplicate idempotency key or database constraint violation"
        )

    return transaction



@router.post(
    "/parse-text",
    response_model=TextParseResponse
)
def parse_text_transaction(
    data: TextParseRequest,
    db: Session = Depends(get_db)
):

    result = parse_shopkeeper_text(data.text)

    if not result.customer_name:
        return result

    match_result = match_customer(
        db,
        result.customer_name
    )


    result.customer_match_status = match_result["status"]

    if match_result["status"] == "MATCHED":
        result.customer_id = match_result["customer"].id

    elif match_result["status"] == "MULTIPLE_MATCHES":
        result.customer_matches = [
            CustomerMatch(
            id=customer.id,
            name=customer.name,
            phone=customer.phone
            )
        for customer in match_result["customer"]
        ]

    return result
