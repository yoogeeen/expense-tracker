import uuid

import pytest
from sqlalchemy.exc import IntegrityError

from app.models.user import User
from app.repositories.user import UserRepository


def test_create_user(db):
    repo = UserRepository(db)

    result = repo.create(
        User(
            name="New User",
            email="new@example.com",
            password_hash="test_hash"
        )
    )

    assert result.id is not None
    assert result.name == "New User"
    assert result.email == "new@example.com"
    assert result.created_at is not None


def test_get_user_by_id(db, user):
    repo = UserRepository(db)

    result = repo.get_by_id(user.id)

    assert result is not None
    assert result.id == user.id


def test_get_user_by_email(db, user):
    repo = UserRepository(db)

    result = repo.get_by_email(user.email)

    assert result is not None
    assert result.id == user.id


def test_get_nonexistent_user_by_id(db):
    repo = UserRepository(db)

    result = repo.get_by_id(uuid.uuid4())

    assert result is None


def test_get_nonexistent_user_by_email(db):
    repo = UserRepository(db)

    result = repo.get_by_email("missing@example.com")

    assert result is None


def test_update_user(db, user):
    repo = UserRepository(db)

    user.name = "Updated Name"

    result = repo.update(user)

    assert result.name == "Updated Name"

    db.expire_all()

    assert repo.get_by_id(user.id).name == "Updated Name"


def test_delete_user(db, user):
    repo = UserRepository(db)

    user_id = user.id

    repo.delete(user)

    assert repo.get_by_id(user_id) is None


def test_duplicate_email(db, user):
    repo = UserRepository(db)

    with pytest.raises(IntegrityError):
        repo.create(
            User(
                name="Duplicate User",
                email=user.email,
                password_hash="test_hash"
            )
        )

    db.rollback()