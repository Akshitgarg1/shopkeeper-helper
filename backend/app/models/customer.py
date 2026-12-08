
from sqlalchemy import Column, Integer, String, Numeric, DateTime, CheckConstraint
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from app.db.database import Base


class Customer(Base):

    __tablename__ = "customers"

    __table_args__ = (
        CheckConstraint(
        "current_balance >= 0",
        name="check_customer_balance_nonnegative"
        ),
    )

    id = Column(Integer, primary_key=True, index=True)

    name = Column(String(100), nullable=False, index=True)

    phone = Column(String(15), unique=True, nullable=True)

    current_balance = Column(
        Numeric(10, 2),
        nullable=False,
        default=0.00,
        server_default="0.00"
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    transactions = relationship(
        "Transaction",
        back_populates="customer"
    )
    
    