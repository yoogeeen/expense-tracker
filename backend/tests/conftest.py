import os
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

import app.models

from datetime import date
from decimal import Decimal

from app.models.user import User
from app.models.account import Account
from app.models.category import Category
from app.models.transaction import Transaction
from app.models.recurring_transaction import RecurringTransaction
from app.models.enums import (
    AccountType,
    TransactionType,
    RecurringFrequency,
)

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
    user = User(
        name="Test User",
        email="test@example.com",
        password_hash="test_hash"
    )

    db.add(user)
    db.flush()

    return user


@pytest.fixture
def another_user(db):
    user = User(
        name="Another User",
        email="another@example.com",
        password_hash="test_hash"
    )

    db.add(user)
    db.flush()

    return user


@pytest.fixture
def account(db, user):
    account = Account(
        user_id=user.id,
        name="Everyday Account",
        type=AccountType.CHECKING,
        opening_balance=Decimal("1000.00"),
    )

    db.add(account)
    db.flush()

    return account


@pytest.fixture
def another_account(db, another_user):
    account = Account(
        user_id=another_user.id,
        name="Another User Account",
        type=AccountType.SAVINGS,
        opening_balance=Decimal("500.00"),
    )

    db.add(account)
    db.flush()

    return account


@pytest.fixture
def expense_category(db, user):
    category = Category(
        user_id=user.id,
        name="Groceries",
        type=TransactionType.EXPENSE
    )

    db.add(category)
    db.flush()

    return category


@pytest.fixture
def income_category(db, user):
    category = Category(
        user_id=user.id,
        name="Salary",
        type=TransactionType.INCOME
    )

    db.add(category)
    db.flush()

    return category


@pytest.fixture
def another_expense_category(db, another_user):
    category = Category(
        user_id=another_user.id,
        name="Transport",
        type=TransactionType.EXPENSE
    )

    db.add(category)
    db.flush()

    return category


@pytest.fixture
def parent_category(db, user):
    category = Category(
        user_id=user.id,
        name="Housing",
        type=TransactionType.EXPENSE
    )

    db.add(category)
    db.flush()

    return category


@pytest.fixture
def subcategory(db, user, parent_category):
    category = Category(
        user_id=user.id,
        parent_id=parent_category.id,
        name="Rent",
        type=TransactionType.EXPENSE
    )

    db.add(category)
    db.flush()

    return category


@pytest.fixture
def transaction(db, account, expense_category):
    transaction = Transaction(
        account_id=account.id,
        category_id=expense_category.id,
        amount=Decimal("85.50"),
        description="Groceries",
        transaction_date=date(2026, 12, 1)
    )

    db.add(transaction)
    db.flush()

    return transaction


@pytest.fixture
def recurring_transaction(db, account, subcategory):
    recurring = RecurringTransaction(
        account_id=account.id,
        category_id=subcategory.id,
        amount=Decimal("450.00"),
        description="Weekly rent",
        frequency=RecurringFrequency.WEEKLY,
        start_date=date(2026, 12, 7),
        next_occurrence=date(2026, 12, 7),
        is_active=True
    )

    db.add(recurring)
    db.flush()

    return recurring
