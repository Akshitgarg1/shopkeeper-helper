
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from decimal import Decimal

from sqlalchemy.orm import sessionmaker
from fastapi.testclient import TestClient

from app.main import app
from app.db.database import get_db
from app.models.customer import Customer
from app.models.transaction import Transaction


def run_concurrent_requests(test_engine, payloads):

    TestingSessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=test_engine
    )

    barrier = Barrier(len(payloads))

    def override_get_db():

        db = TestingSessionLocal()

        try:
            yield db
        finally:
            db.close()

    def send_request(payload):

        with TestClient(app) as client:

            barrier.wait(timeout=15)

            return client.post(
                "/transactions/manual",
                json=payload
            )

    app.dependency_overrides[get_db] = override_get_db

    try:

        with ThreadPoolExecutor(
            max_workers=len(payloads)
        ) as executor:

            futures = [
                executor.submit(send_request, payload)
                for payload in payloads
            ]

            return [
                future.result(timeout=45)
                for future in futures
            ]

    finally:
        app.dependency_overrides.pop(get_db, None)


def create_test_customer(db_session, balance):

    customer = Customer(
        name="Concurrency Customer",
        phone="9876543210",
        current_balance=Decimal(balance)
    )

    db_session.add(customer)
    db_session.commit()
    db_session.refresh(customer)

    return customer


# Test 1: Two simultaneous credits should both succeed.
def test_concurrent_credit_transactions(
    db_session,
    test_engine
):

    customer = create_test_customer(
        db_session,
        "0.00"
    )

    payloads = [
        {
            "customer_id": customer.id,
            "idempotency_key": "concurrent-credit-001",
            "type": "CREDIT_GIVEN",
            "amount": "100.00"
        },
        {
            "customer_id": customer.id,
            "idempotency_key": "concurrent-credit-002",
            "type": "CREDIT_GIVEN",
            "amount": "100.00"
        }
    ]

    responses = run_concurrent_requests(
        test_engine,
        payloads
    )

    assert [response.status_code for response in responses] == [
        201, 201
    ]

    db_session.expire_all()

    updated_customer = db_session.query(Customer).filter(
        Customer.id == customer.id
    ).first()

    assert updated_customer.current_balance == Decimal("200.00")

    transactions = db_session.query(Transaction).filter(
        Transaction.customer_id == customer.id
    ).all()

    assert len(transactions) == 2


# Test 2: Two simultaneous payments must not overpay.
def test_concurrent_payments_cannot_exceed_balance(
    db_session,
    test_engine
):

    customer = create_test_customer(
        db_session,
        "200.00"
    )

    payloads = [
        {
            "customer_id": customer.id,
            "idempotency_key": "concurrent-payment-001",
            "type": "PAYMENT_RECEIVED",
            "amount": "150.00"
        },
        {
            "customer_id": customer.id,
            "idempotency_key": "concurrent-payment-002",
            "type": "PAYMENT_RECEIVED",
            "amount": "150.00"
        }
    ]

    responses = run_concurrent_requests(
        test_engine,
        payloads
    )

    status_codes = sorted(
        response.status_code for response in responses
    )

    assert status_codes == [201, 400]

    db_session.expire_all()

    updated_customer = db_session.query(Customer).filter(
        Customer.id == customer.id
    ).first()

    assert updated_customer.current_balance == Decimal("50.00")

    transactions = db_session.query(Transaction).filter(
        Transaction.customer_id == customer.id
    ).all()

    assert len(transactions) == 1
