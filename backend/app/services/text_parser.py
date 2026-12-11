
import re
from decimal import Decimal

from app.schemas.text_parser import TextParseResponse


def parse_shopkeeper_text(text: str) -> TextParseResponse:

    text = text.lower().strip()

    negation_keywords = [
    "nahi",
    "nahin",
    "mat",
    "not",
    "cancel",
    "cancelled"
]

    if any(word in text.split() for word in negation_keywords):
        return TextParseResponse(
            status="NEEDS_REVIEW",
            message="Negation detected. Manual review required"
        )

    customer_name = None

    credit_keywords = [
        "udhaar diya",
        "udhar diya",
        "credit diya",
        "credit kare",
        "maal diya",
        "lena hai",
        "lene hain",
        "samaan diya",
        "saaman diya"
    ]

    payment_keywords = [
        "paise diye",
        "rupaye diye",
        "jama hua",
        "jama kiya",
        "jama kiye",
        "payment mila",
        "payment received",
        "wapas kiya",
        "wapas kiye"
    ]

    # 1. Extract customer name
    patterns = [
        r"^(?:₹\s*)?\d+(?:\.\d{1,2})?\s*(?:(?:rupaye|rupees|rs\.?)\s*)?(.+?)\s+ko\b",
        r"^(.+?)\s+ko\b",
        r"^(.+?)\s+ne\b",
        r"^(.+?)\s+se\b",
        r"^(.+?)\s+ka\b"
    ]

    customer_name = None
    customer_name_span = None

    for pattern in patterns:
        match = re.search(pattern, text)

        if match:
            customer_name = match.group(1).strip(" ,.-").title()
            customer_name_span = match.span(1)
            break

    # 2. Detect transaction intent
    is_credit = any(word in text for word in credit_keywords)
    is_payment = any(word in text for word in payment_keywords)

    transaction_type = None

    if is_credit and not is_payment:
        transaction_type = "CREDIT_GIVEN"

    elif is_payment and not is_credit:
        transaction_type = "PAYMENT_RECEIVED"

    # 3. Reject negative amounts
    if re.search(r"(?<!\w)-\s*\d", text):
        return TextParseResponse(
            customer_name=customer_name,
            type=transaction_type,
            status="NEEDS_REVIEW",
            message="Negative amounts are not allowed"
        )

    # 4. Extract valid numeric amounts

    amount_text = text

    if customer_name_span:
        start, end = customer_name_span
        amount_text = text[:start] + (" " * (end - start)) + text[end:]

    amount_pattern = (
    r"(?<![\w.-])"
    r"(?:₹\s*|rs\.?\s*|rupees?\s*)?"
    r"("
    r"\d{1,3}(?:,\d{2})*,\d{3}(?:\.\d{1,2})?"
    r"|"
    r"\d+(?:\.\d{1,2})?"
    r")"
    r"(?![\w.])"
    )

    amounts = [
    amount.replace(",", "")
    for amount in re.findall(amount_pattern, amount_text)
]

    # 5. Handle multiple amounts
    if len(amounts) > 1:
        return TextParseResponse(
            customer_name=customer_name,
            type=transaction_type,
            status="NEEDS_REVIEW",
            message="Multiple amounts found. Manual review required"
        )

    # 6. Handle missing amount
    if not amounts:
        if customer_name or transaction_type:
            return TextParseResponse(
                customer_name=customer_name,
                type=transaction_type,
                status="NEEDS_REVIEW",
                message="Transaction amount not found"
            )

        return TextParseResponse(
            status="UNSUPPORTED",
            message="Input is not a supported transaction"
        )

    amount = Decimal(amounts[0])

    # 7. Validate amount
    if amount <= 0:
        return TextParseResponse(
            customer_name=customer_name,
            type=transaction_type,
            amount=amount,
            status="NEEDS_REVIEW",
            message="Amount must be greater than zero"
        )

    # 8. Handle unclear transaction intent
    if is_credit == is_payment:

        return TextParseResponse(
            customer_name=customer_name,
            amount=amount,
            status="NEEDS_REVIEW",
            message="Transaction type is unclear"
        )

    # 9. Validate customer name
    if not customer_name:

        return TextParseResponse(
            type=transaction_type,
            amount=amount,
            status="NEEDS_REVIEW",
            message="Customer name not found"
        )

    # 10. Return successfully parsed transaction
    return TextParseResponse(
        customer_name=customer_name,
        type=transaction_type,
        amount=amount,
        status="PARSED",
        message="Transaction details extracted successfully"
    )
