import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.account import Account
from app.repositories.base import BaseRepository


class AccountRepository(BaseRepository[Account]):
    def __init__(self, db: Session):
        super().__init__(db, Account)

    def get_by_user(
        self,
        user_id: uuid.UUID,
        include_archived: bool = False
    ) -> list[Account]:

        stmt = select(Account).where(
            Account.user_id == user_id
        )

        if not include_archived:
            stmt = stmt.where(
                Account.is_archived.is_(False)
            )

        stmt = stmt.order_by(Account.name)

        return list(self.db.scalars(stmt).all())

    def get_by_id_and_user(
        self,
        account_id: uuid.UUID,
        user_id: uuid.UUID
    ) -> Account | None:

        stmt = select(Account).where(
            Account.id == account_id,
            Account.user_id == user_id
        )

        return self.db.scalar(stmt)
