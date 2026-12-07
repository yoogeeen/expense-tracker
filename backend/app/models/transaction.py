import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    String,
    Text,
    Numeric,
    Date,
    DateTime,
    ForeignKey,
    UniqueConstraint,
    CheckConstraint,
    Index,
    func
)
from sqlalchemy import Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.models.enums import TransactionType


class Transaction(Base):
    __tablename__ = "transactions"

    __table_args__ = (
        UniqueConstraint(
            "recurring_transaction_id",
            "scheduled_date",
            name="uq_transaction_recurring_occurrence"
        ),
        CheckConstraint(
            "amount > 0",
            name="ck_transaction_positive_amount"

        ),
        CheckConstraint(
            """
            (recurring_transaction_id IS NULL AND scheduled_date IS NULL)
            OR
            (recurring_transaction_id IS NOT NULL AND scheduled_date IS NOT NULL)
            """,
            name="ck_transaction_recurring_occurrence"
        ),
        Index(
            "ix_transactions_account_date",
            "account_id",
            "transaction_date"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4
    )

    account_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("accounts.id"),
        nullable=False
    )

    category_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("categories.id"),
        nullable=False,
        index=True
    )

    recurring_transaction_id: Mapped[
        uuid.UUID | None
    ] = mapped_column(
        ForeignKey("recurring_transactions.id"),
        nullable=True,
        index=True
    )

    scheduled_date: Mapped[date | None] = mapped_column(
        Date,
        nullable=True
    )

    amount: Mapped[Decimal] = mapped_column(
        Numeric(14, 2),
        nullable=False
    )

    description: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True
    )

    notes: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    transaction_date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
        default=date.today
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now()
    )

    # Relationships
    account: Mapped["Account"] = relationship(
        back_populates="transactions"
    )

    category: Mapped["Category"] = relationship(
        back_populates="transactions"
    )

    recurring_transaction: Mapped[
        "RecurringTransaction | None"
    ] = relationship(
        back_populates="transactions"
    )