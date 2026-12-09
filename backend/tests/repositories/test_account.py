import uuid
from decimal import Decimal

import pytest
from sqlalchemy.exc import IntegrityError

from app.models.account import Account
from app.models.enums import AccountType
from app.repositories.account import AccountRepository


def test_create_account(db, user):
    repo = AccountRepository(db)

    result = repo.create(
        Account(
            user_id=user.id,
            name="Savings Account",
            type=AccountType.SAVINGS,
            opening_balance=Decimal("2500.00"),
        )
    )

    assert result.id is not None
    assert result.user_id == user.id
    assert result.name == "Savings Account"
    assert result.type == AccountType.SAVINGS
    assert result.opening_balance == Decimal("2500.00")
    assert result.is_archived is False
    assert result.created_at is not None


def test_get_account_by_id(db, account):
    repo = AccountRepository(db)

    result = repo.get_by_id(account.id)

    assert result is not None
    assert result.id == account.id


def test_get_nonexistent_account(db):
    repo = AccountRepository(db)

    result = repo.get_by_id(uuid.uuid4())

    assert result is None


def test_get_account_by_id_and_user(db, user, account):
    repo = AccountRepository(db)

    result = repo.get_by_id_and_user(
        account.id,
        user.id
    )

    assert result is not None
    assert result.id == account.id


def test_get_account_with_wrong_user(
    db, account, another_user
):
    repo = AccountRepository(db)

    result = repo.get_by_id_and_user(
        account.id,
        another_user.id
    )

    assert result is None


def test_get_accounts_by_user(
    db, user, account, another_account
):
    repo = AccountRepository(db)

    results = repo.get_by_user(user.id)

    assert len(results) == 1
    assert results[0].id == account.id
    assert another_account.id not in [
        result.id for result in results
    ]


def test_get_multiple_accounts(db, user, account):
    repo = AccountRepository(db)

    savings = repo.create(
        Account(
            user_id=user.id,
            name="Savings Account",
            type=AccountType.SAVINGS
        )
    )

    results = repo.get_by_user(user.id)

    assert len(results) == 2
    assert {result.id for result in results} == {
        account.id,
        savings.id
    }


def test_get_accounts_empty(db, user):
    repo = AccountRepository(db)

    results = repo.get_by_user(user.id)

    assert results == []


def test_get_accounts_ordered_by_name(db, user):
    repo = AccountRepository(db)

    for name in ["Savings", "Everyday", "Cash"]:
        repo.create(
            Account(
                user_id=user.id,
                name=name,
                type=AccountType.CASH
            )
        )

    results = repo.get_by_user(user.id)

    assert [result.name for result in results] == [
        "Cash",
        "Everyday",
        "Savings"
    ]


def test_update_account(db, account):
    repo = AccountRepository(db)

    account.name = "Updated Account"
    account.opening_balance = Decimal("1500.00")

    repo.update(account)

    db.expire_all()

    result = repo.get_by_id(account.id)

    assert result.name == "Updated Account"
    assert result.opening_balance == Decimal("1500.00")


def test_archive_account(db, account):
    repo = AccountRepository(db)

    account.is_archived = True
    repo.update(account)

    db.expire_all()

    result = repo.get_by_id(account.id)

    assert result.is_archived is True


def test_exclude_archived_accounts(db, user, account):
    repo = AccountRepository(db)

    account.is_archived = True
    repo.update(account)

    results = repo.get_by_user(user.id)

    assert results == []


def test_include_archived_accounts(db, user, account):
    repo = AccountRepository(db)

    account.is_archived = True
    repo.update(account)

    results = repo.get_by_user(
        user.id,
        include_archived=True
    )

    assert len(results) == 1
    assert results[0].id == account.id


def test_delete_account(db, account):
    repo = AccountRepository(db)

    account_id = account.id

    repo.delete(account)

    assert repo.get_by_id(account_id) is None


def test_account_default_values(db, user):
    repo = AccountRepository(db)

    result = repo.create(
        Account(
            user_id=user.id,
            name="Cash Wallet",
            type=AccountType.CASH
        )
    )

    assert result.opening_balance == Decimal("0.00")
    assert result.is_archived is False


def test_negative_opening_balance(db, user):
    repo = AccountRepository(db)

    result = repo.create(
        Account(
            user_id=user.id,
            name="Credit Card",
            type=AccountType.CREDIT_CARD,
            opening_balance=Decimal("-500.00")
        )
    )

    assert result.opening_balance == Decimal("-500.00")


def test_create_account_invalid_user(db):
    repo = AccountRepository(db)

    with pytest.raises(IntegrityError):
        repo.create(
            Account(
                user_id=uuid.uuid4(),
                name="Invalid Account",
                type=AccountType.CASH
            )
        )

    db.rollback()
