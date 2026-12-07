from enum import Enum

class AccountType(str, Enum):
    CASH = "cash"
    CHECKIONG = "checking"
    SAVINGS = "savings"
    CREDIT_CARD = "credit_card"
    INVESTMENT = "investment"
    OTHER = "other"

class TransactionType(str, Enum):
    INCOME = "income"
    EXPENSE = "expense"