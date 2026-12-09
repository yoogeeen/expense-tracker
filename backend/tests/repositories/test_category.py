import uuid

import pytest
from sqlalchemy.exc import IntegrityError

from app.models.category import Category
from app.models.enums import TransactionType
from app.repositories.category import CategoryRepository


def test_create_category(db, user):
    repo = CategoryRepository(db)

    result = repo.create(
        Category(
            user_id=user.id,
            name="Entertainment",
            type=TransactionType.EXPENSE,
            icon="gamepad",
            colour="#FF5733"
        )
    )

    assert result.id is not None
    assert result.user_id == user.id
    assert result.name == "Entertainment"
    assert result.type == TransactionType.EXPENSE
    assert result.parent_id is None
    assert result.icon == "gamepad"
    assert result.colour == "#FF5733"
    assert result.is_archived is False


def test_create_subcategory(db, user, parent_category):
    repo = CategoryRepository(db)

    result = repo.create(
        Category(
            user_id=user.id,
            parent_id=parent_category.id,
            name="Mortgage",
            type=TransactionType.EXPENSE
        )
    )

    assert result.id is not None
    assert result.parent_id == parent_category.id
    assert result.parent.id == parent_category.id
    assert result.type == parent_category.type


def test_get_category_by_id(db, expense_category):
    repo = CategoryRepository(db)

    result = repo.get_by_id(expense_category.id)

    assert result is not None
    assert result.id == expense_category.id


def test_get_nonexistent_category(db):
    repo = CategoryRepository(db)

    result = repo.get_by_id(uuid.uuid4())

    assert result is None


def test_get_category_by_id_and_user(
    db, user, expense_category
):
    repo = CategoryRepository(db)

    result = repo.get_by_id_and_user(
        expense_category.id,
        user.id
    )

    assert result is not None
    assert result.id == expense_category.id


def test_get_category_with_wrong_user(
    db, another_user, expense_category
):
    repo = CategoryRepository(db)

    result = repo.get_by_id_and_user(
        expense_category.id,
        another_user.id
    )

    assert result is None


def test_get_categories_by_user(
    db,
    user,
    expense_category,
    income_category,
    another_expense_category
):
    repo = CategoryRepository(db)

    results = repo.get_by_user(user.id)

    assert len(results) == 2

    assert {result.id for result in results} == {
        expense_category.id,
        income_category.id
    }


def test_get_categories_empty(db, user):
    repo = CategoryRepository(db)

    results = repo.get_by_user(user.id)

    assert results == []


def test_filter_expense_categories(
    db, user, expense_category, income_category
):
    repo = CategoryRepository(db)

    results = repo.get_by_user(
        user.id,
        category_type=TransactionType.EXPENSE
    )

    assert len(results) == 1
    assert results[0].id == expense_category.id


def test_filter_income_categories(
    db, user, expense_category, income_category
):
    repo = CategoryRepository(db)

    results = repo.get_by_user(
        user.id,
        category_type=TransactionType.INCOME
    )

    assert len(results) == 1
    assert results[0].id == income_category.id


def test_get_root_categories(
    db, user, parent_category, subcategory
):
    repo = CategoryRepository(db)

    results = repo.get_root_categories(user.id)

    assert len(results) == 1
    assert results[0].id == parent_category.id
    assert results[0].parent_id is None


def test_get_children(
    db, user, parent_category, subcategory
):
    repo = CategoryRepository(db)

    results = repo.get_children(
        parent_category.id,
        user.id
    )

    assert len(results) == 1
    assert results[0].id == subcategory.id


def test_get_children_empty(db, user, expense_category):
    repo = CategoryRepository(db)

    results = repo.get_children(
        expense_category.id,
        user.id
    )

    assert results == []


def test_get_children_with_wrong_user(
    db, another_user, parent_category, subcategory
):
    repo = CategoryRepository(db)

    results = repo.get_children(
        parent_category.id,
        another_user.id
    )

    assert results == []


def test_category_relationships(
    db, parent_category, subcategory
):
    db.expire_all()

    assert subcategory.parent.id == parent_category.id
    assert len(parent_category.children) == 1
    assert parent_category.children[0].id == subcategory.id


def test_update_category(db, expense_category):
    repo = CategoryRepository(db)

    expense_category.name = "Food Shopping"
    expense_category.colour = "#00FF00"

    repo.update(expense_category)

    db.expire_all()

    result = repo.get_by_id(expense_category.id)

    assert result.name == "Food Shopping"
    assert result.colour == "#00FF00"


def test_archive_category(db, expense_category):
    repo = CategoryRepository(db)

    expense_category.is_archived = True
    repo.update(expense_category)

    db.expire_all()

    result = repo.get_by_id(expense_category.id)

    assert result.is_archived is True


def test_exclude_archived_categories(
    db, user, expense_category
):
    repo = CategoryRepository(db)

    expense_category.is_archived = True
    repo.update(expense_category)

    results = repo.get_by_user(user.id)

    assert results == []


def test_include_archived_categories(
    db, user, expense_category
):
    repo = CategoryRepository(db)

    expense_category.is_archived = True
    repo.update(expense_category)

    results = repo.get_by_user(
        user.id,
        include_archived=True
    )

    assert len(results) == 1
    assert results[0].id == expense_category.id


def test_exclude_archived_root_categories(
    db, user, parent_category
):
    repo = CategoryRepository(db)

    parent_category.is_archived = True
    repo.update(parent_category)

    results = repo.get_root_categories(user.id)

    assert results == []


def test_exclude_archived_children(
    db, user, parent_category, subcategory
):
    repo = CategoryRepository(db)

    subcategory.is_archived = True
    repo.update(subcategory)

    results = repo.get_children(
        parent_category.id,
        user.id
    )

    assert results == []


def test_delete_category(db, expense_category):
    repo = CategoryRepository(db)

    category_id = expense_category.id

    repo.delete(expense_category)

    assert repo.get_by_id(category_id) is None


def test_create_category_invalid_user(db):
    repo = CategoryRepository(db)

    with pytest.raises(IntegrityError):
        repo.create(
            Category(
                user_id=uuid.uuid4(),
                name="Invalid Category",
                type=TransactionType.EXPENSE
            )
        )

    db.rollback()


def test_create_category_invalid_parent(db, user):
    repo = CategoryRepository(db)

    with pytest.raises(IntegrityError):
        repo.create(
            Category(
                user_id=user.id,
                parent_id=uuid.uuid4(),
                name="Invalid Subcategory",
                type=TransactionType.EXPENSE
            )
        )

    db.rollback()


def test_category_cannot_reference_itself(
    db, expense_category
):
    repo = CategoryRepository(db)

    expense_category.parent_id = expense_category.id

    with pytest.raises(IntegrityError):
        repo.update(expense_category)

    db.rollback()
