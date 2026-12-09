import uuid
from datetime import date
from decimal import Decimal

from sqlalchemy import select, func
from sqlalchemy.orm import Session, selectinload

from app.models.transaction import Transaction
from app.models.account import Account
from app.models.category import Category
from app.models.enums import TransactionType
from app.repositories.base import BaseRepository


class TransactionRepository(BaseRepository[Transaction]):
    def __init__(self, db: Session):
        super().__init__(db, Transaction)

    def get_by_id_and_user(
        self,
        transaction_id: uuid.UUID,
        user_id: uuid.UUID
    ) -> Transaction | None:

        stmt = (
            select(Transaction)
            .join(Transaction.account)
            .where(
                Transaction.id == transaction_id,
                Account.user_id == user_id
            )
        )

        return self.db.scalar(stmt)

    def get_by_user(
        self,
        user_id: uuid.UUID,
        account_id: uuid.UUID | None = None,
        category_id: uuid.UUID | None = None,
        transaction_type: TransactionType | None = None,
        start_date: date | None = None,
        end_date: date | None = None,
        limit: int = 50,
        offset: int = 0
    ) -> list[Transaction]:

        stmt = (
            select(Transaction)
            .join(Transaction.account)
            .where(Account.user_id == user_id)
            .options(
                selectinload(Transaction.category),
                selectinload(Transaction.account)
            )
        )

        if account_id is not None:
            stmt = stmt.where(
                Transaction.account_id == account_id
            )

        if category_id is not None:
            stmt = stmt.where(
                Transaction.category_id == category_id
            )

        if transaction_type is not None:
            stmt = stmt.join(
                Transaction.category
            ).where(
                Category.type == transaction_type
            )

        if start_date is not None:
            stmt = stmt.where(
                Transaction.transaction_date >= start_date
            )

        if end_date is not None:
            stmt = stmt.where(
                Transaction.transaction_date <= end_date
            )

        stmt = (
            stmt.order_by(
                Transaction.transaction_date.desc(),
                Transaction.created_at.desc(),
                Transaction.id.desc()
            )
            .limit(limit)
            .offset(offset)
        )

        return list(self.db.scalars(stmt).all())

    def get_total_by_type(
        self,
        account_id: uuid.UUID,
        user_id: uuid.UUID,
        transaction_type: TransactionType
    ) -> Decimal:

        stmt = (
            select(
                func.coalesce(
                    func.sum(Transaction.amount), 0
                )
            )
            .join(Transaction.category)
            .join(Transaction.account)
            .where(
                Transaction.account_id == account_id,
                Account.user_id == user_id,
                Category.type == transaction_type
            )
        )

        return self.db.scalar(stmt)
