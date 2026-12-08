import os
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

import app.models

from app.models.user import User
from app.repositories.user import UserRepository


@pytest.fixture(scope="session")
def test_database_url():
    url = os.environ["TEST_DATABASE_URL"]

    # Prevent accidentally testing against the development database
    parsed_url = make_url(url)

    if parsed_url.database != "expense_tracker_test":
        raise RuntimeError(
            "Tests must use the expense_tracker_test database"
        )

    if parsed_url == make_url(os.environ["DATABASE_URL"]):
        raise RuntimeError(
            "Test and development databases must be different"
        )

    return url


@pytest.fixture(scope="session")
def engine(test_database_url):
    backend_dir = Path(__file__).resolve().parents[1]

    # Apply all migrations to the test database
    alembic_cfg = Config(str(backend_dir / "alembic.ini"))

    alembic_cfg.set_main_option(
        "script_location",
        str(backend_dir / "migrations")
    )

    alembic_cfg.attributes["database_url"] = test_database_url

    command.upgrade(alembic_cfg, "head")

    # Create the test database engine
    test_engine = create_engine(
        test_database_url,
        pool_pre_ping=True
    )

    try:
        yield test_engine
    finally:
        test_engine.dispose()


@pytest.fixture(scope="function")
def db(engine):
    connection = engine.connect()

    transaction = connection.begin()

    session = Session(
        bind=connection,
        autoflush=False,
        expire_on_commit=False,
        join_transaction_mode="create_savepoint"
    )

    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()

@pytest.fixture
def user(db):
    repo = UserRepository(db)

    return repo.create(
        User(
            name="Test User",
            email="test@example.com",
            password_hash="test_hash"
        )
    )


@pytest.fixture
def another_user(db):
    repo = UserRepository(db)

    return repo.create(
        User(
            name="Another User",
            email="another@example.com",
            password_hash="test_hash"
        )
    )
