
from decimal import Decimal

from app.models.customer import Customer
from app.models.transaction import Transaction


# 1. Parse text and match existing customer
def test_parse_text_customer_matched(client, db_session):

    customer = Customer(
        name="Ramesh",
        phone="9876543210"
    )

    db_session.add(customer)
    db_session.commit()
    db_session.refresh(customer)

    response = client.post(
        "/transactions/parse-text",
        json={
            "text": "Ramesh ko 500 udhaar diya"
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["customer_name"] == "Ramesh"
    assert data["customer_id"] == customer.id
    assert data["customer_match_status"] == "MATCHED"
    assert data["type"] == "CREDIT_GIVEN"
    assert Decimal(data["amount"]) == Decimal("500.00")
    assert data["status"] == "PARSED"


# 2. Customer not found
def test_parse_text_customer_not_found(client):

    response = client.post(
        "/transactions/parse-text",
        json={
            "text": "Unknown ko 500 udhaar diya"
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["customer_name"] == "Unknown"
    assert data["customer_id"] is None
    assert data["customer_match_status"] == "NOT_FOUND"


# 3. Multiple customers with same name
def test_parse_text_multiple_customer_matches(client, db_session):

    customer1 = Customer(
        name="Amit Kumar",
        phone="9876543210"
    )

    customer2 = Customer(
        name="Amit Kumar",
        phone="9876543211"
    )

    db_session.add_all([customer1, customer2])
    db_session.commit()

    response = client.post(
        "/transactions/parse-text",
        json={
            "text": "Amit Kumar ko 500 udhaar diya"
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["customer_match_status"] == "MULTIPLE_MATCHES"
    assert data["customer_id"] is None
    assert len(data["customer_matches"]) == 2


# 4. Negation detection
def test_parse_text_negation(client):

    response = client.post(
        "/transactions/parse-text",
        json={
            "text": "Ramesh ko 500 udhaar diya nahi"
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "NEEDS_REVIEW"
    assert data["customer_match_status"] == "NOT_CHECKED"


# 5. Unsupported text
def test_parse_text_unsupported(client):

    response = client.post(
        "/transactions/parse-text",
        json={
            "text": "Hello how are you"
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "UNSUPPORTED"
    assert data["customer_name"] is None


# 6. Parsing must not create ledger transactions
def test_parse_text_does_not_create_transaction(client, db_session):

    customer = Customer(
        name="Ramesh",
        phone="9876543210"
    )

    db_session.add(customer)
    db_session.commit()
    db_session.refresh(customer)

    response = client.post(
        "/transactions/parse-text",
        json={
            "text": "Ramesh ko 500 udhaar diya"
        }
    )

    assert response.status_code == 200
    assert response.json()["status"] == "PARSED"

    transaction_count = db_session.query(Transaction).count()

    assert transaction_count == 0

    db_session.refresh(customer)

    assert customer.current_balance == Decimal("0.00")


# 7. Reject text shorter than minimum length
def test_parse_text_invalid_short_input(client):

    response = client.post(
        "/transactions/parse-text",
        json={
            "text": "Hi"
        }
    )

    assert response.status_code == 422


# 8. Reject text longer than maximum length
def test_parse_text_invalid_long_input(client):

    response = client.post(
        "/transactions/parse-text",
        json={
            "text": "A" * 501
        }
    )

    assert response.status_code == 422
