"""Helpers for safely storing and displaying Ethiopian Birr amounts."""

from decimal import Decimal, InvalidOperation

MAX_CENTS = 2**63 - 1


def to_cents(value: str | int | Decimal, *, allow_zero: bool = False) -> int:
    """Convert a Birr amount to integer cents without silently rounding."""
    try:
        amount = Decimal(str(value).strip())
    except (InvalidOperation, ValueError):
        raise ValueError("Enter a valid amount, for example 125.50.") from None

    if not amount.is_finite():
        raise ValueError("The amount must be a finite number.")
    if amount < 0 or (amount == 0 and not allow_zero):
        raise ValueError("Enter an amount greater than zero.")
    if amount > Decimal(MAX_CENTS) / 100:
        raise ValueError("The amount is larger than SQLite can safely store.")
    try:
        rounded_amount = amount.quantize(Decimal("0.01"))
    except InvalidOperation:
        raise ValueError("Enter a valid amount with no more than two decimals.") from None
    if amount != rounded_amount:
        raise ValueError("Amounts can have no more than two decimal places.")

    return int(rounded_amount * 100)


def format_etb(cents: int) -> str:
    """Format integer cents as Ethiopian Birr."""
    birr = Decimal(cents) / 100
    return f"ETB {birr:,.2f}"
