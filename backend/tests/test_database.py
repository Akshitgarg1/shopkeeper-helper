
from app.models.customer import Customer


def test_customer_database_operations(db_session):

    customer = Customer(
        name="Test Customer",
        phone="9876543210"
    )

    db_session.add(customer)
    db_session.commit()

    saved_customer = (
        db_session.query(Customer)
        .filter(Customer.phone == "9876543210")
        .first()
    )

    assert saved_customer is not None
    assert saved_customer.name == "Test Customer"
    assert saved_customer.current_balance == 0
