
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models.customer import Customer


def normalize_name(name: str) -> str:
    return " ".join(name.strip().lower().split())


def match_customer(db: Session, customer_name: str):

    normalized_name = normalize_name(customer_name)

    matches = (
        db.query(Customer)
        .filter(
            func.lower(func.trim(Customer.name)) == normalized_name
        )
        .all()
    )

    if len(matches) == 1:
        return {
            "status": "MATCHED",
            "customer": matches[0]
        }

    if len(matches) == 0:
        return {
            "status": "NOT_FOUND",
            "customer": None
        }

    return {
        "status": "MULTIPLE_MATCHES",
        "customer": matches
    }
