
import pytest
from decimal import Decimal

from app.services.text_parser import parse_shopkeeper_text


@pytest.mark.parametrize(
    "text, expected_name, expected_type, expected_amount, expected_status",
    [
        # Valid transactions
        ("Ramesh ko 500 udhaar diya", "Ramesh", "CREDIT_GIVEN", Decimal("500"), "PARSED"),
        ("Ramesh ne 500 rupaye diye", "Ramesh", "PAYMENT_RECEIVED", Decimal("500"), "PARSED"),
        ("Ramesh ko 250.50 udhaar diya", "Ramesh", "CREDIT_GIVEN", Decimal("250.50"), "PARSED"),
        ("Ramesh ko Rs. 750 udhaar diya", "Ramesh", "CREDIT_GIVEN", Decimal("750"), "PARSED"),
        ("Ramesh ko ₹1200 udhaar diya", "Ramesh", "CREDIT_GIVEN", Decimal("1200"), "PARSED"),
        ("500 rupaye Ramesh ko udhaar diya", "Ramesh", "CREDIT_GIVEN", Decimal("500"), "PARSED"),
        ("Amit Kumar ko 850 udhaar diya", "Amit Kumar", "CREDIT_GIVEN", Decimal("850"), "PARSED"),
        ("rAmEsH kO 500 UdHaAr DiYa", "Ramesh", "CREDIT_GIVEN", Decimal("500"), "PARSED"),
        ("Ramesh 2 ko 500 udhaar diya", "Ramesh 2", "CREDIT_GIVEN", Decimal("500"), "PARSED"),
        ("Ramesh ko 1,50,000 udhaar diya", "Ramesh", "CREDIT_GIVEN", Decimal("150000"), "PARSED"),

        # Cases requiring review
        ("Ramesh ko 500 diya", "Ramesh", None, Decimal("500"), "NEEDS_REVIEW"),
        ("Ramesh ko 500 aur 200 udhaar diya", "Ramesh", "CREDIT_GIVEN", None, "NEEDS_REVIEW"),
        ("Ramesh ko udhaar diya", "Ramesh", "CREDIT_GIVEN", None, "NEEDS_REVIEW"),
        ("Ramesh ko -500 udhaar diya", "Ramesh", "CREDIT_GIVEN", None, "NEEDS_REVIEW"),
        ("Ramesh ko 500 udhaar diya aur 200 rupaye diye", "Ramesh", None, None, "NEEDS_REVIEW"),
        ("Ramesh ko 0 udhaar diya", "Ramesh", "CREDIT_GIVEN", Decimal("0"), "NEEDS_REVIEW"),
        ("Ramesh ko 500 udhaar diya nahi", None, None, None, "NEEDS_REVIEW"),

        # Unsupported input
        ("Hello, how are you?", None, None, None, "UNSUPPORTED"),
    ],
)
def test_parse_shopkeeper_text(
    text,
    expected_name,
    expected_type,
    expected_amount,
    expected_status,
):
    result = parse_shopkeeper_text(text)

    assert result.customer_name == expected_name
    assert result.type == expected_type
    assert result.amount == expected_amount
    assert result.status == expected_status
