import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.category import Category
from app.models.enums import TransactionType
from app.repositories.base import BaseRepository


class CategoryRepository(BaseRepository[Category]):
    def __init__(self, db: Session):
        super().__init__(db, Category)

    def get_by_user(
        self,
        user_id: uuid.UUID,
        category_type: TransactionType | None = None,
        include_archived: bool = False
    ) -> list[Category]:

        stmt = select(Category).where(
            Category.user_id == user_id
        )

        if category_type is not None:
            stmt = stmt.where(
                Category.type == category_type
            )

        if not include_archived:
            stmt = stmt.where(
                Category.is_archived.is_(False)
            )

        return list(
            self.db.scalars(
                stmt.order_by(Category.name)
            ).all()
        )

    def get_by_id_and_user(
        self,
        category_id: uuid.UUID,
        user_id: uuid.UUID
    ) -> Category | None:

        stmt = select(Category).where(
            Category.id == category_id,
            Category.user_id == user_id
        )

        return self.db.scalar(stmt)

    def get_root_categories(
        self,
        user_id: uuid.UUID
    ) -> list[Category]:

        stmt = select(Category).where(
            Category.user_id == user_id,
            Category.parent_id.is_(None),
            Category.is_archived.is_(False)
        )

        return list(
            self.db.scalars(
                stmt.order_by(Category.name)
            ).all()
        )

    def get_children(
        self,
        parent_id: uuid.UUID,
        user_id: uuid.UUID
    ) -> list[Category]:

        stmt = select(Category).where(
            Category.parent_id == parent_id,
            Category.user_id == user_id,
            Category.is_archived.is_(False)
        )

        return list(
            self.db.scalars(
                stmt.order_by(Category.name)
            ).all()
        )
