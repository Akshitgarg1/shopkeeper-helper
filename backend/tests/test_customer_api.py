
from decimal import Decimal

from app.models.customer import Customer
from app.models.transaction import Transaction


# 1. Create customer successfully
def test_create_customer(client, db_session):

    response = client.post(
        "/customers",
        json={
            "name": "Ramesh Kumar",
            "phone": "9876543210"
        }
    )

    assert response.status_code == 201

    data = response.json()

    assert data["name"] == "Ramesh Kumar"
    assert data["phone"] == "9876543210"
    assert Decimal(data["current_balance"]) == Decimal("0.00")


# 2. Create customer without optional phone
def test_create_customer_without_phone(client):

    response = client.post(
        "/customers",
        json={"name": "Amit Kumar"}
    )

    assert response.status_code == 201
    assert response.json()["phone"] is None


# 3. Reject duplicate phone number
def test_duplicate_customer_phone(client):

    payload = {
        "name": "Ramesh",
        "phone": "9876543210"
    }

    response1 = client.post("/customers", json=payload)
    response2 = client.post(
        "/customers",
        json={
            "name": "Amit",
            "phone": "9876543210"
        }
    )

    assert response1.status_code == 201
    assert response2.status_code == 409


# 4. Reject invalid customer name
def test_invalid_customer_name(client):

    response = client.post(
        "/customers",
        json={
            "name": "A",
            "phone": "9876543210"
        }
    )

    assert response.status_code == 422


# 5. Reject invalid phone length
def test_invalid_customer_phone(client):

    response = client.post(
        "/customers",
        json={
            "name": "Ramesh",
            "phone": "123"
        }
    )

    assert response.status_code == 422


# 6. Get all customers
def test_get_all_customers(client):

    client.post(
        "/customers",
        json={"name": "Ramesh", "phone": "9876543210"}
    )

    client.post(
        "/customers",
        json={"name": "Amit", "phone": "9876543211"}
    )

    response = client.get("/customers")

    assert response.status_code == 200
    assert len(response.json()) == 2


# 7. Get customer by ID
def test_get_customer_by_id(client):

    create_response = client.post(
        "/customers",
        json={
            "name": "Ramesh",
            "phone": "9876543210"
        }
    )

    customer_id = create_response.json()["id"]

    response = client.get(f"/customers/{customer_id}")

    assert response.status_code == 200
    assert response.json()["name"] == "Ramesh"


# 8. Reject nonexistent customer ID
def test_get_missing_customer(client):

    response = client.get("/customers/999999")

    assert response.status_code == 404
    assert response.json()["detail"] == "Customer not found"


# 9. Get customer balance
def test_get_customer_balance(client, db_session):

    customer = Customer(
        name="Ramesh",
        phone="9876543210",
        current_balance=Decimal("500.00")
    )

    db_session.add(customer)
    db_session.commit()
    db_session.refresh(customer)

    response = client.get(
        f"/customers/{customer.id}/balance"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["customer_id"] == customer.id
    assert data["customer_name"] == "Ramesh"
    assert Decimal(data["current_balance"]) == Decimal("500.00")


# 10. Get customer ledger
def test_get_customer_ledger(client, db_session):

    customer = Customer(
        name="Ramesh",
        phone="9876543210"
    )

    db_session.add(customer)
    db_session.commit()
    db_session.refresh(customer)

    # Create two transactions through the API
    for key, amount, transaction_type in [
        ("ledger-001", "500.00", "CREDIT_GIVEN"),
        ("ledger-002", "200.00", "PAYMENT_RECEIVED")
    ]:

        response = client.post(
            "/transactions/manual",
            json={
                "customer_id": customer.id,
                "idempotency_key": key,
                "type": transaction_type,
                "amount": amount
            }
        )

        assert response.status_code == 201

    response = client.get(
        f"/customers/{customer.id}/ledger"
    )

    assert response.status_code == 200

    ledger = response.json()

    assert len(ledger) == 2
    assert ledger[0]["id"] > ledger[1]["id"]

    assert ledger[0]["type"] == "PAYMENT_RECEIVED"
    assert ledger[1]["type"] == "CREDIT_GIVEN"

    db_session.refresh(customer)

    assert customer.current_balance == Decimal("300.00")


# 11. Reject ledger request for missing customer
def test_missing_customer_ledger(client):

    response = client.get("/customers/999999/ledger")

    assert response.status_code == 404
