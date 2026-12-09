import uuid
from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy.exc import IntegrityError

from app.models.transaction import Transaction
from app.models.account import Account
from app.models.enums import AccountType, TransactionType
from app.repositories.transaction import TransactionRepository

# Helper function to create transaction, reducing repetitive code
def create_transaction(
    db,
    account,
    category,
    amount="100.00",
    transaction_date=date(2026, 12, 1),
    description="Test Transaction",
    **kwargs
):
    transaction = Transaction(
        account_id=account.id,
        category_id=category.id,
        amount=Decimal(amount),
        transaction_date=transaction_date,
        description=description,
        **kwargs
    )

    db.add(transaction)
    db.flush()

    return transaction

# CRUD tests
def test_create_transaction(db, account, expense_category):
    repo = TransactionRepository(db)

    result = repo.create(
        Transaction(
            account_id=account.id,
            category_id=expense_category.id,
            amount=Decimal("85.50"),
            description="Weekly groceries",
            transaction_date=date(2026, 12, 1)
        )
    )

    assert result.id is not None
    assert result.account_id == account.id
    assert result.category_id == expense_category.id
    assert result.amount == Decimal("85.50")
    assert result.description == "Weekly groceries"
    assert result.transaction_date == date(2026, 12, 1)
    assert result.created_at is not None
    assert result.updated_at is not None
    assert result.recurring_transaction_id is None
    assert result.scheduled_date is None


def test_get_transaction_by_id(db, transaction):
    repo = TransactionRepository(db)

    result = repo.get_by_id(transaction.id)

    assert result is not None
    assert result.id == transaction.id


def test_get_nonexistent_transaction(db):
    repo = TransactionRepository(db)

    result = repo.get_by_id(uuid.uuid4())

    assert result is None


def test_update_transaction(db, transaction):
    repo = TransactionRepository(db)

    transaction.amount = Decimal("120.00")
    transaction.description = "Updated Transaction"
    transaction.transaction_date = date(2026, 12, 5)

    repo.update(transaction)

    db.expire_all()

    result = repo.get_by_id(transaction.id)

    assert result.amount == Decimal("120.00")
    assert result.description == "Updated Transaction"
    assert result.transaction_date == date(2026, 12, 5)


def test_delete_transaction(db, transaction):
    repo = TransactionRepository(db)

    transaction_id = transaction.id

    repo.delete(transaction)

    assert repo.get_by_id(transaction_id) is None

# Ownership tests
def test_get_transaction_by_id_and_user(
    db, user, transaction
):
    repo = TransactionRepository(db)

    result = repo.get_by_id_and_user(
        transaction.id,
        user.id
    )

    assert result is not None
    assert result.id == transaction.id


def test_get_transaction_with_wrong_user(
    db, another_user, transaction
):
    repo = TransactionRepository(db)

    result = repo.get_by_id_and_user(
        transaction.id,
        another_user.id
    )

    assert result is None


def test_get_transactions_by_user(
    db,
    user,
    transaction,
    another_account,
    another_expense_category
):
    repo = TransactionRepository(db)

    other_transaction = create_transaction(
        db,
        another_account,
        another_expense_category
    )

    results = repo.get_by_user(user.id)

    assert len(results) == 1
    assert results[0].id == transaction.id

    assert other_transaction.id not in [
        result.id for result in results
    ]


def test_get_transactions_empty(db, user):
    repo = TransactionRepository(db)

    results = repo.get_by_user(user.id)

    assert results == []


def test_filter_by_another_users_account(
    db,
    user,
    another_account,
    another_expense_category
):
    repo = TransactionRepository(db)

    create_transaction(
        db,
        another_account,
        another_expense_category
    )

    results = repo.get_by_user(
        user.id,
        account_id=another_account.id
    )

    assert results == []


def test_filter_by_another_users_category(
    db,
    user,
    another_account,
    another_expense_category
):
    repo = TransactionRepository(db)

    create_transaction(
        db,
        another_account,
        another_expense_category
    )

    results = repo.get_by_user(
        user.id,
        category_id=another_expense_category.id
    )

    assert results == []

# Transaction filtering tests
def test_filter_by_account(
    db, user, account, expense_category
):
    repo = TransactionRepository(db)

    second_account = Account(
        user_id=user.id,
        name="Savings",
        type=AccountType.SAVINGS
    )

    db.add(second_account)
    db.flush()

    first = create_transaction(
        db, account, expense_category
    )

    create_transaction(
        db, second_account, expense_category
    )

    results = repo.get_by_user(
        user.id,
        account_id=account.id
    )

    assert len(results) == 1
    assert results[0].id == first.id


def test_filter_by_category(
    db, user, account, expense_category, income_category
):
    repo = TransactionRepository(db)

    expense = create_transaction(
        db, account, expense_category
    )

    create_transaction(
        db, account, income_category
    )

    results = repo.get_by_user(
        user.id,
        category_id=expense_category.id
    )

    assert len(results) == 1
    assert results[0].id == expense.id


def test_filter_expense_transactions(
    db, user, account, expense_category, income_category
):
    repo = TransactionRepository(db)

    expense = create_transaction(
        db, account, expense_category
    )

    create_transaction(
        db, account, income_category
    )

    results = repo.get_by_user(
        user.id,
        transaction_type=TransactionType.EXPENSE
    )

    assert len(results) == 1
    assert results[0].id == expense.id


def test_filter_income_transactions(
    db, user, account, expense_category, income_category
):
    repo = TransactionRepository(db)

    create_transaction(
        db, account, expense_category
    )

    income = create_transaction(
        db, account, income_category
    )

    results = repo.get_by_user(
        user.id,
        transaction_type=TransactionType.INCOME
    )

    assert len(results) == 1
    assert results[0].id == income.id


def test_filter_by_start_date(
    db, user, account, expense_category
):
    repo = TransactionRepository(db)

    create_transaction(
        db, account, expense_category,
        transaction_date=date(2026, 11, 30)
    )

    first = create_transaction(
        db, account, expense_category,
        transaction_date=date(2026, 12, 1)
    )

    second = create_transaction(
        db, account, expense_category,
        transaction_date=date(2026, 12, 2)
    )

    results = repo.get_by_user(
        user.id,
        start_date=date(2026, 12, 1)
    )

    assert {result.id for result in results} == {
        first.id,
        second.id
    }


def test_filter_by_end_date(
    db, user, account, expense_category
):
    repo = TransactionRepository(db)

    first = create_transaction(
        db, account, expense_category,
        transaction_date=date(2026, 12, 30)
    )

    second = create_transaction(
        db, account, expense_category,
        transaction_date=date(2026, 12, 31)
    )

    create_transaction(
        db, account, expense_category,
        transaction_date=date(2027, 1, 1)
    )

    results = repo.get_by_user(
        user.id,
        end_date=date(2026, 12, 31)
    )

    assert {result.id for result in results} == {
        first.id,
        second.id
    }


def test_filter_by_date_range(
    db, user, account, expense_category
):
    repo = TransactionRepository(db)

    create_transaction(
        db, account, expense_category,
        transaction_date=date(2026, 11, 30)
    )

    first = create_transaction(
        db, account, expense_category,
        transaction_date=date(2026, 12, 1)
    )

    second = create_transaction(
        db, account, expense_category,
        transaction_date=date(2026, 12, 31)
    )

    create_transaction(
        db, account, expense_category,
        transaction_date=date(2027, 1, 1)
    )

    results = repo.get_by_user(
        user.id,
        start_date=date(2026, 12, 1),
        end_date=date(2026, 12, 31)
    )

    assert len(results) == 2

    assert {result.id for result in results} == {
        first.id,
        second.id
    }


def test_combined_filters(
    db, user, account, expense_category, income_category
):
    repo = TransactionRepository(db)

    expected = create_transaction(
        db, account, expense_category,
        transaction_date=date(2026, 12, 15)
    )

    create_transaction(
        db, account, expense_category,
        transaction_date=date(2026, 11, 15)
    )

    create_transaction(
        db, account, income_category,
        transaction_date=date(2026, 12, 15)
    )

    results = repo.get_by_user(
        user.id,
        account_id=account.id,
        category_id=expense_category.id,
        transaction_type=TransactionType.EXPENSE,
        start_date=date(2026, 12, 1),
        end_date=date(2026, 12, 31)
    )

    assert len(results) == 1
    assert results[0].id == expected.id

# Ordering and pagination tests
def test_transaction_ordering(
    db, user, account, expense_category
):
    repo = TransactionRepository(db)

    first = create_transaction(
        db, account, expense_category,
        transaction_date=date(2026, 12, 1)
    )

    third = create_transaction(
        db, account, expense_category,
        transaction_date=date(2026, 12, 3)
    )

    second = create_transaction(
        db, account, expense_category,
        transaction_date=date(2026, 12, 2)
    )

    results = repo.get_by_user(user.id)

    assert [result.id for result in results] == [
        third.id,
        second.id,
        first.id
    ]


def test_transaction_limit(
    db, user, account, expense_category
):
    repo = TransactionRepository(db)

    for day in range(1, 6):
        create_transaction(
            db, account, expense_category,
            transaction_date=date(2026, 12, day)
        )

    results = repo.get_by_user(
        user.id,
        limit=2
    )

    assert len(results) == 2

    assert results[0].transaction_date == date(2026, 12, 5)
    assert results[1].transaction_date == date(2026, 12, 4)


def test_transaction_offset(
    db, user, account, expense_category
):
    repo = TransactionRepository(db)

    for day in range(1, 6):
        create_transaction(
            db, account, expense_category,
            transaction_date=date(2026, 12, day)
        )

    results = repo.get_by_user(
        user.id,
        limit=2,
        offset=2
    )

    assert len(results) == 2

    assert results[0].transaction_date == date(2026, 12, 3)
    assert results[1].transaction_date == date(2026, 12, 2)


def test_transaction_pagination_no_overlap(
    db, user, account, expense_category
):
    repo = TransactionRepository(db)

    for day in range(1, 6):
        create_transaction(
            db, account, expense_category,
            transaction_date=date(2026, 12, day)
        )

    page_one = repo.get_by_user(
        user.id,
        limit=3,
        offset=0
    )

    page_two = repo.get_by_user(
        user.id,
        limit=3,
        offset=3
    )

    first_ids = {result.id for result in page_one}
    second_ids = {result.id for result in page_two}

    assert len(page_one) == 3
    assert len(page_two) == 2
    assert first_ids.isdisjoint(second_ids)


def test_transaction_offset_out_of_range(
    db, user, transaction
):
    repo = TransactionRepository(db)

    results = repo.get_by_user(
        user.id,
        offset=100
    )

    assert results == []

# Aggregation tests
def test_get_total_income(
    db, user, account, income_category, expense_category
):
    repo = TransactionRepository(db)

    create_transaction(
        db, account, income_category,
        amount="2500.00"
    )

    create_transaction(
        db, account, income_category,
        amount="500.00"
    )

    create_transaction(
        db, account, expense_category,
        amount="100.00"
    )

    result = repo.get_total_by_type(
        account.id,
        user.id,
        TransactionType.INCOME
    )

    assert result == Decimal("3000.00")


def test_get_total_expenses(
    db, user, account, income_category, expense_category
):
    repo = TransactionRepository(db)

    create_transaction(
        db, account, expense_category,
        amount="85.50"
    )

    create_transaction(
        db, account, expense_category,
        amount="14.50"
    )

    create_transaction(
        db, account, income_category,
        amount="2500.00"
    )

    result = repo.get_total_by_type(
        account.id,
        user.id,
        TransactionType.EXPENSE
    )

    assert result == Decimal("100.00")


def test_get_total_no_transactions(db, user, account):
    repo = TransactionRepository(db)

    result = repo.get_total_by_type(
        account.id,
        user.id,
        TransactionType.INCOME
    )

    assert result == Decimal("0.00")


def test_get_total_wrong_user(
    db, another_user, account, transaction
):
    repo = TransactionRepository(db)

    result = repo.get_total_by_type(
        account.id,
        another_user.id,
        TransactionType.EXPENSE
    )

    assert result == Decimal("0.00")


def test_get_total_excludes_other_accounts(
    db, user, account, expense_category
):
    repo = TransactionRepository(db)

    second_account = Account(
        user_id=user.id,
        name="Savings",
        type=AccountType.SAVINGS
    )

    db.add(second_account)
    db.flush()

    create_transaction(
        db, account, expense_category,
        amount="100.00"
    )

    create_transaction(
        db, second_account, expense_category,
        amount="500.00"
    )

    result = repo.get_total_by_type(
        account.id,
        user.id,
        TransactionType.EXPENSE
    )

    assert result == Decimal("100.00")


def test_get_total_decimal_precision(
    db, user, account, expense_category
):
    repo = TransactionRepository(db)

    create_transaction(
        db, account, expense_category,
        amount="0.10"
    )

    create_transaction(
        db, account, expense_category,
        amount="0.20"
    )

    result = repo.get_total_by_type(
        account.id,
        user.id,
        TransactionType.EXPENSE
    )

    assert isinstance(result, Decimal)
    assert result == Decimal("0.30")

# DB constraint tests
@pytest.mark.parametrize("amount", [
    "0.00",
    "-0.01",
    "-100.00"
])
def test_invalid_transaction_amount(
    db, account, expense_category, amount
):
    repo = TransactionRepository(db)

    with pytest.raises(IntegrityError):
        repo.create(
            Transaction(
                account_id=account.id,
                category_id=expense_category.id,
                amount=Decimal(amount),
                transaction_date=date(2026, 12, 1)
            )
        )

    db.rollback()


def test_transaction_invalid_account(
    db, expense_category
):
    repo = TransactionRepository(db)

    with pytest.raises(IntegrityError):
        repo.create(
            Transaction(
                account_id=uuid.uuid4(),
                category_id=expense_category.id,
                amount=Decimal("100.00"),
                transaction_date=date(2026, 12, 1)
            )
        )

    db.rollback()


def test_transaction_invalid_category(db, account):
    repo = TransactionRepository(db)

    with pytest.raises(IntegrityError):
        repo.create(
            Transaction(
                account_id=account.id,
                category_id=uuid.uuid4(),
                amount=Decimal("100.00"),
                transaction_date=date(2026, 12, 1)
            )
        )

    db.rollback()


def test_transaction_missing_category(db, account):
    repo = TransactionRepository(db)

    with pytest.raises(IntegrityError):
        repo.create(
            Transaction(
                account_id=account.id,
                category_id=None,
                amount=Decimal("100.00"),
                transaction_date=date(2026, 12, 1)
            )
        )

    db.rollback()


def test_transaction_missing_account(
    db, expense_category
):
    repo = TransactionRepository(db)

    with pytest.raises(IntegrityError):
        repo.create(
            Transaction(
                account_id=None,
                category_id=expense_category.id,
                amount=Decimal("100.00"),
                transaction_date=date(2026, 12, 1)
            )
        )

    db.rollback()

# Recurring transaction constraint tests
def test_create_recurring_transaction_occurrence(
    db, recurring_transaction
):
    repo = TransactionRepository(db)

    result = repo.create(
        Transaction(
            account_id=recurring_transaction.account_id,
            category_id=recurring_transaction.category_id,
            recurring_transaction_id=recurring_transaction.id,
            scheduled_date=date(2026, 12, 7),
            transaction_date=date(2026, 12, 7),
            amount=Decimal("450.00")
        )
    )

    assert result.recurring_transaction_id == (
        recurring_transaction.id
    )

    assert result.scheduled_date == date(2026, 12, 7)


def test_duplicate_recurring_occurrence(
    db, recurring_transaction
):
    repo = TransactionRepository(db)

    repo.create(
        Transaction(
            account_id=recurring_transaction.account_id,
            category_id=recurring_transaction.category_id,
            recurring_transaction_id=recurring_transaction.id,
            scheduled_date=date(2026, 12, 7),
            transaction_date=date(2026, 12, 7),
            amount=Decimal("450.00")
        )
    )

    with pytest.raises(IntegrityError):
        repo.create(
            Transaction(
                account_id=recurring_transaction.account_id,
                category_id=recurring_transaction.category_id,
                recurring_transaction_id=recurring_transaction.id,
                scheduled_date=date(2026, 12, 7),
                transaction_date=date(2026, 12, 8),
                amount=Decimal("450.00")
            )
        )

    db.rollback()


def test_different_recurring_occurrences(
    db, recurring_transaction
):
    repo = TransactionRepository(db)

    first = repo.create(
        Transaction(
            account_id=recurring_transaction.account_id,
            category_id=recurring_transaction.category_id,
            recurring_transaction_id=recurring_transaction.id,
            scheduled_date=date(2026, 12, 7),
            transaction_date=date(2026, 12, 7),
            amount=Decimal("450.00")
        )
    )

    second = repo.create(
        Transaction(
            account_id=recurring_transaction.account_id,
            category_id=recurring_transaction.category_id,
            recurring_transaction_id=recurring_transaction.id,
            scheduled_date=date(2026, 12, 14),
            transaction_date=date(2026, 12, 14),
            amount=Decimal("450.00")
        )
    )

    assert first.id != second.id

    assert first.recurring_transaction_id == (
        second.recurring_transaction_id
    )

    assert first.scheduled_date != second.scheduled_date


def test_recurring_transaction_missing_scheduled_date(
    db, recurring_transaction
):
    repo = TransactionRepository(db)

    with pytest.raises(IntegrityError):
        repo.create(
            Transaction(
                account_id=recurring_transaction.account_id,
                category_id=recurring_transaction.category_id,
                recurring_transaction_id=recurring_transaction.id,
                scheduled_date=None,
                transaction_date=date(2026, 12, 7),
                amount=Decimal("450.00")
            )
        )

    db.rollback()


def test_scheduled_date_without_recurring_transaction(
    db, account, expense_category
):
    repo = TransactionRepository(db)

    with pytest.raises(IntegrityError):
        repo.create(
            Transaction(
                account_id=account.id,
                category_id=expense_category.id,
                recurring_transaction_id=None,
                scheduled_date=date(2026, 12, 7),
                transaction_date=date(2026, 12, 7),
                amount=Decimal("450.00")
            )
        )

    db.rollback()


def test_invalid_recurring_transaction_id(
    db, account, expense_category
):
    repo = TransactionRepository(db)

    with pytest.raises(IntegrityError):
        repo.create(
            Transaction(
                account_id=account.id,
                category_id=expense_category.id,
                recurring_transaction_id=uuid.uuid4(),
                scheduled_date=date(2026, 12, 7),
                transaction_date=date(2026, 12, 7),
                amount=Decimal("450.00")
            )
        )

    db.rollback()


def test_update_generated_transaction_date(
    db, recurring_transaction
):
    repo = TransactionRepository(db)

    transaction = repo.create(
        Transaction(
            account_id=recurring_transaction.account_id,
            category_id=recurring_transaction.category_id,
            recurring_transaction_id=recurring_transaction.id,
            scheduled_date=date(2026, 12, 7),
            transaction_date=date(2026, 12, 7),
            amount=Decimal("450.00")
        )
    )

    transaction.transaction_date = date(2026, 12, 8)

    repo.update(transaction)

    db.expire_all()

    result = repo.get_by_id(transaction.id)

    assert result.transaction_date == date(2026, 12, 8)
    assert result.scheduled_date == date(2026, 12, 7)


def test_multiple_non_recurring_transactions(
    db, account, expense_category
):
    repo = TransactionRepository(db)

    first = repo.create(
        Transaction(
            account_id=account.id,
            category_id=expense_category.id,
            amount=Decimal("100.00"),
            transaction_date=date(2026, 12, 7)
        )
    )

    second = repo.create(
        Transaction(
            account_id=account.id,
            category_id=expense_category.id,
            amount=Decimal("100.00"),
            transaction_date=date(2026, 12, 7)
        )
    )

    assert first.id != second.id

    assert first.recurring_transaction_id is None
    assert second.recurring_transaction_id is None

    assert first.scheduled_date is None
    assert second.scheduled_date is None
