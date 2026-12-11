
from decimal import Decimal

from app.models.customer import Customer
from app.models.transaction import Transaction


def create_customer(db_session, name="Test Customer", phone="9876543210", balance=Decimal("0.00")):

    customer = Customer(
        name=name,
        phone=phone,
        current_balance=balance
    )

    db_session.add(customer)
    db_session.commit()
    db_session.refresh(customer)

    return customer


# 1. Successfully create a credit transaction
def test_create_credit_transaction(client, db_session):

    customer = create_customer(db_session)

    response = client.post(
        "/transactions/manual",
        json={
            "customer_id": customer.id,
            "idempotency_key": "credit-001",
            "type": "CREDIT_GIVEN",
            "amount": "500.00",
            "raw_input": "Test Customer ko 500 udhaar diya"
        }
    )

    assert response.status_code == 201

    data = response.json()

    assert data["customer_id"] == customer.id
    assert data["type"] == "CREDIT_GIVEN"
    assert Decimal(data["amount"]) == Decimal("500.00")
    assert data["confidence_flag"] == "VERIFIED"

    db_session.refresh(customer)

    assert customer.current_balance == Decimal("500.00")


# 2. Duplicate request must not create another transaction
def test_duplicate_transaction_is_not_created(client, db_session):

    customer = create_customer(db_session)

    payload = {
        "customer_id": customer.id,
        "idempotency_key": "duplicate-001",
        "type": "CREDIT_GIVEN",
        "amount": "500.00",
        "raw_input": "Test Customer ko 500 udhaar diya"
    }

    response1 = client.post("/transactions/manual", json=payload)
    response2 = client.post("/transactions/manual", json=payload)

    assert response1.status_code == 201
    assert response2.status_code == 200

    assert response1.json()["id"] == response2.json()["id"]

    transactions = (
        db_session.query(Transaction)
        .filter(Transaction.idempotency_key == "duplicate-001")
        .all()
    )

    assert len(transactions) == 1

    db_session.refresh(customer)

    assert customer.current_balance == Decimal("500.00")


# 3. Same idempotency key with different data must return 409
def test_conflicting_idempotency_key(client, db_session):

    customer = create_customer(db_session)

    payload = {
        "customer_id": customer.id,
        "idempotency_key": "conflict-001",
        "type": "CREDIT_GIVEN",
        "amount": "500.00",
        "raw_input": "Test Customer ko 500 udhaar diya"
    }

    response1 = client.post("/transactions/manual", json=payload)

    payload["amount"] = "700.00"

    response2 = client.post("/transactions/manual", json=payload)

    assert response1.status_code == 201
    assert response2.status_code == 409

    assert response2.json()["detail"] == (
        "Idempotency key already used with different data"
    )

    db_session.refresh(customer)

    assert customer.current_balance == Decimal("500.00")


# 4. Successfully receive payment
def test_create_payment_transaction(client, db_session):

    customer = create_customer(
        db_session,
        balance=Decimal("500.00")
    )

    response = client.post(
        "/transactions/manual",
        json={
            "customer_id": customer.id,
            "idempotency_key": "payment-001",
            "type": "PAYMENT_RECEIVED",
            "amount": "200.00",
            "raw_input": "Test Customer ne 200 rupaye diye"
        }
    )

    assert response.status_code == 201

    data = response.json()

    assert data["type"] == "PAYMENT_RECEIVED"
    assert Decimal(data["amount"]) == Decimal("200.00")

    db_session.refresh(customer)

    assert customer.current_balance == Decimal("300.00")


# 5. Payment equal to outstanding balance
def test_payment_equal_to_balance(client, db_session):

    customer = create_customer(
        db_session,
        balance=Decimal("500.00")
    )

    response = client.post(
        "/transactions/manual",
        json={
            "customer_id": customer.id,
            "idempotency_key": "payment-full-001",
            "type": "PAYMENT_RECEIVED",
            "amount": "500.00"
        }
    )

    assert response.status_code == 201

    db_session.refresh(customer)

    assert customer.current_balance == Decimal("0.00")


# 6. Reject payment greater than outstanding balance
def test_payment_exceeds_balance(client, db_session):

    customer = create_customer(
        db_session,
        balance=Decimal("500.00")
    )

    response = client.post(
        "/transactions/manual",
        json={
            "customer_id": customer.id,
            "idempotency_key": "payment-invalid-001",
            "type": "PAYMENT_RECEIVED",
            "amount": "600.00"
        }
    )

    assert response.status_code == 400

    assert response.json()["detail"] == (
        "Payment cannot exceed outstanding balance"
    )

    db_session.refresh(customer)

    assert customer.current_balance == Decimal("500.00")

    transaction_count = db_session.query(Transaction).count()

    assert transaction_count == 0


# 7. Reject transaction for a nonexistent customer
def test_transaction_customer_not_found(client, db_session):

    response = client.post(
        "/transactions/manual",
        json={
            "customer_id": 999999,
            "idempotency_key": "missing-customer-001",
            "type": "CREDIT_GIVEN",
            "amount": "500.00"
        }
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Customer not found"


# 8. Reject zero transaction amount
def test_zero_transaction_amount_rejected(client, db_session):

    customer = create_customer(db_session)

    response = client.post(
        "/transactions/manual",
        json={
            "customer_id": customer.id,
            "idempotency_key": "zero-amount-001",
            "type": "CREDIT_GIVEN",
            "amount": "0"
        }
    )

    assert response.status_code == 422

    db_session.refresh(customer)

    assert customer.current_balance == Decimal("0.00")


# 9. Reject negative transaction amount
def test_negative_transaction_amount_rejected(client, db_session):

    customer = create_customer(db_session)

    response = client.post(
        "/transactions/manual",
        json={
            "customer_id": customer.id,
            "idempotency_key": "negative-amount-001",
            "type": "CREDIT_GIVEN",
            "amount": "-100"
        }
    )

    assert response.status_code == 422

    db_session.refresh(customer)

    assert customer.current_balance == Decimal("0.00")


# 10. Reject invalid transaction type
def test_invalid_transaction_type_rejected(client, db_session):

    customer = create_customer(db_session)

    response = client.post(
        "/transactions/manual",
        json={
            "customer_id": customer.id,
            "idempotency_key": "invalid-type-001",
            "type": "INVALID_TYPE",
            "amount": "100.00"
        }
    )

    assert response.status_code == 422

    db_session.refresh(customer)

    assert customer.current_balance == Decimal("0.00")


from sqlalchemy.exc import IntegrityError


def test_database_integrity_error_returns_409(
    client,
    db_session,
    monkeypatch
):
    customer = create_customer(db_session)

    def fail_commit():
        raise IntegrityError(
            "Simulated database failure",
            {},
            Exception("Simulated constraint violation")
        )

    monkeypatch.setattr(db_session, "commit", fail_commit)

    response = client.post(
        "/transactions/manual",
        json={
            "customer_id": customer.id,
            "idempotency_key": "integrity-error-001",
            "type": "CREDIT_GIVEN",
            "amount": "500.00"
        }
    )

    assert response.status_code == 409

    assert response.json()["detail"] == (
        "Duplicate idempotency key or database constraint violation"
    )

    db_session.refresh(customer)

    assert customer.current_balance == Decimal("0.00")
    assert db_session.query(Transaction).count() == 0



def test_integrity_error_returns_existing_transaction(
    client,
    db_session,
    monkeypatch
):
    customer = create_customer(db_session)

    real_commit = db_session.commit

    def simulate_concurrent_insert():

        # Roll back the transaction currently being processed.
        db_session.rollback()

        # Simulate another request inserting the same transaction.
        existing = Transaction(
            customer_id=customer.id,
            idempotency_key="race-001",
            type="CREDIT_GIVEN",
            amount=Decimal("500.00"),
            raw_input="Test Customer ko 500 udhaar diya",
            confidence_flag="VERIFIED"
        )

        db_session.add(existing)
        real_commit()

        # Simulate the original request losing the unique-key race.
        raise IntegrityError(
            "Simulated duplicate key",
            {},
            Exception("Unique constraint violation")
        )

    monkeypatch.setattr(
        db_session,
        "commit",
        simulate_concurrent_insert
    )

    response = client.post(
        "/transactions/manual",
        json={
            "customer_id": customer.id,
            "idempotency_key": "race-001",
            "type": "CREDIT_GIVEN",
            "amount": "500.00",
            "raw_input": "Test Customer ko 500 udhaar diya"
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["id"] is not None
    assert data["idempotency_key"] == "race-001"
    assert data["type"] == "CREDIT_GIVEN"
    assert Decimal(data["amount"]) == Decimal("500.00")

    assert db_session.query(Transaction).count() == 1
