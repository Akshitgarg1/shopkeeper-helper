
from sqlalchemy import (
    Column,
    Integer,
    String,
    Numeric,
    ForeignKey,
    CheckConstraint
)
from sqlalchemy.orm import relationship

from app.db.database import Base


class TransactionItem(Base):

    __tablename__ = "transaction_items"

    id = Column(Integer, primary_key=True, index=True)

    transaction_id = Column(
        Integer,
        ForeignKey("transactions.id", ondelete="RESTRICT"),
        nullable=False,
        index=True
    )

    item_name = Column(String(100), nullable=False)

    quantity = Column(
        Numeric(10, 3),
        nullable=False
    )

    unit_price = Column(
        Numeric(10, 2),
        nullable=False
    )

    line_total = Column(
        Numeric(10, 2),
        nullable=False
    )

    __table_args__ = (
        CheckConstraint(
            "quantity > 0",
            name="check_quantity_positive"
        ),
        CheckConstraint(
            "unit_price >= 0",
            name="check_unit_price_nonnegative"
        ),
        CheckConstraint(
            "line_total >= 0",
            name="check_line_total_nonnegative"
        ),
    )

    transaction = relationship(
        "Transaction",
        back_populates="items"
    )
