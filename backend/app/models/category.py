import uuid
from datetime import datetime

from sqlalchemy import (
    String,
    ForeignKey,
    DateTime,
    CheckConstraint,
    func
)
from sqlalchemy import Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.models.enum import TransactionType

class Category(Base):
    __tablename__ = "categories"

    __table_args__ = (
        CheckConstraint(
            "id <> parent_id",
            namne="ck_category_nott_self_parent"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id"),
        nullable=False,
        index=True
    )

    parent_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("categories.id"),
        nullable=True,
        index=True
    )

    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    type: Mapped[TransactionType] = mapped_column(
        SQLEnum(TransactionType, name="transaction_type"),
        nullable=False
    )

    icon: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True
    )

    colour: Mapped[str | None] = mapped_column(
        String(7),
        nullable=True
    )

    is_archived: Mapped[bool] = mapped_column(
        default=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    # Relationships
    user: Mapped["User"] = relationship(
        back_populates="categories"
    )

    parent: Mapped["Category | None"] = relationship(
        back_populates="children",
        remote_side=[id]
    )

    children: Mapped[list["Category"]] = relationship(
        back_populates="parent"
    )

    transactions: Mapped[list["Transaction"]] = relationship(
        back_populates="category"
    )

    budgets: Mapped[list["Budget"]] = relationship(
        back_populates="category"
    )

    recurring_transactions: Mapped[
        list["RecurringTransaction"]
    ] = relationship(
        back_populates="category"
    )