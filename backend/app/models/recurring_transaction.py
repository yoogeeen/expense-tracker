import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    String,
    Numeric,
    Date,
    DateTime,
    ForeignKey,
    CheckConstraint,
    func
)
from sqlalchemy import Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.models.enums import (
    TransactionType,
    RecurringFrequency
)


class RecurringTransaction(Base):
    __tablename__ = "recurring_transactions"

    __table_args__ = (
        CheckConstraint(
            "amount > 0",
            name="ck_recurring_positive_amount"
        ),
        CheckConstraint(
            "end_date IS NULL OR end_date >= start_date",
            name="ck_recurring_valid_dates"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4
    )

    account_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("accounts.id"),
        nullable=False,
        index=True
    )

    category_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("categories.id"),
        nullable=False,
        index=True
    )

    amount: Mapped[Decimal] = mapped_column(
        Numeric(14, 2),
        nullable=False
    )

    description: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True
    )

    frequency: Mapped[RecurringFrequency] = mapped_column(
        SQLEnum(
            RecurringFrequency,
            name="recurring_frequency"
        ),
        nullable=False
    )

    start_date: Mapped[date] = mapped_column(
        Date,
        nullable=False
    )

    end_date: Mapped[date | None] = mapped_column(
        Date,
        nullable=True
    )

    next_occurrence: Mapped[date] = mapped_column(
        Date,
        nullable=False,
        index=True
    )

    is_active: Mapped[bool] = mapped_column(
        default=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    # Relationships
    account: Mapped["Account"] = relationship(
        back_populates="recurring_transactions"
    )

    category: Mapped["Category"] = relationship(
        back_populates="recurring_transactions"
    )

    transactions: Mapped[list["Transaction"]] = relationship(
        back_populates="recurring_transaction"
    )