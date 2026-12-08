
from sqlalchemy import (
    Column,
    Integer,
    String,
    Numeric,
    DateTime,
    Text,
    ForeignKey,
    CheckConstraint
)
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from app.db.database import Base


class Transaction(Base):

    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True, index=True)

    customer_id = Column(
        Integer,
        ForeignKey("customers.id", ondelete="RESTRICT"),
        nullable=False,
        index=True
    )

    idempotency_key = Column(
        String(100),
        unique=True,
        nullable=False
    )

    type = Column(String(30), nullable=False)

    amount = Column(
        Numeric(10, 2),
        nullable=False
    )

    raw_input = Column(Text, nullable=True)

    confidence_flag = Column(
        String(40),
        nullable=False,
        default="VERIFIED",
        server_default="VERIFIED"
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    __table_args__ = (
        CheckConstraint(
            "amount > 0",
            name="check_transaction_amount_positive"
        ),
        CheckConstraint(
            "type IN ('CREDIT_GIVEN', 'PAYMENT_RECEIVED')",
            name="check_transaction_type"
        ),
        CheckConstraint(
            "confidence_flag IN ('VERIFIED', 'FLAGGED_MATH_MISMATCH')",
            name="check_confidence_flag"
        ),
    )

    customer = relationship(
        "Customer",
        back_populates="transactions"
    )

    items = relationship(
        "TransactionItem",
        back_populates="transaction"
    )
