"""SQLite data access and banking operations."""

import os
import secrets
import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Iterator

from banking.money import MAX_CENTS, to_cents
from banking.security import hash_password, verify_password


@dataclass(frozen=True)
class Account:
    account_number: str
    customer_id: str
    full_name: str
    phone: str
    address: str
    balance_cents: int
    created_at: str
    is_active: bool
    must_change_password: bool = False


@dataclass(frozen=True)
class AccountSetup:
    account: Account
    temporary_password: str


@dataclass(frozen=True)
class Transaction:
    transaction_id: int
    account_number: str
    customer_name: str
    transaction_type: str
    amount_cents: int
    balance_after_cents: int
    created_at: str
    related_account_number: str | None = None


class BankDatabase:
    """Encapsulate database connections, customer records, and transactions."""

    def __init__(
        self,
        database_path: str | Path,
        admin_username: str | None = None,
        admin_password: str | None = None,
    ) -> None:
        self.database_path = Path(database_path)
        self.admin_username = (
            admin_username or os.environ.get("BANK_ADMIN_USERNAME") or "bankadmin"
        )
        self.admin_password = (
            admin_password or os.environ.get("BANK_ADMIN_PASSWORD") or "admin123"
        )

    @contextmanager
    def _connection(self) -> Iterator[sqlite3.Connection]:
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(self.database_path, timeout=10)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    def initialize(self) -> None:
        """Create tables and add the initial administrator if needed."""
        with self._connection() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS admins (
                    username TEXT PRIMARY KEY,
                    salt BLOB NOT NULL,
                    password_hash BLOB NOT NULL
                );

                CREATE TABLE IF NOT EXISTS accounts (
                    account_number TEXT PRIMARY KEY,
                    customer_id TEXT UNIQUE,
                    full_name TEXT NOT NULL,
                    phone TEXT NOT NULL,
                    address TEXT NOT NULL,
                    balance_cents INTEGER NOT NULL DEFAULT 0
                        CHECK (balance_cents >= 0),
                    created_at TEXT NOT NULL,
                    is_active INTEGER NOT NULL DEFAULT 1
                        CHECK (is_active IN (0, 1)),
                    login_salt BLOB,
                    login_password_hash BLOB,
                    must_change_password INTEGER NOT NULL DEFAULT 1
                        CHECK (must_change_password IN (0, 1))
                );

                CREATE TABLE IF NOT EXISTS transactions (
                    transaction_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    account_number TEXT NOT NULL
                        REFERENCES accounts(account_number),
                    transaction_type TEXT NOT NULL
                        CHECK (transaction_type IN
                            ('opening', 'deposit', 'withdrawal')),
                    amount_cents INTEGER NOT NULL CHECK (amount_cents > 0),
                    balance_after_cents INTEGER NOT NULL
                        CHECK (balance_after_cents >= 0),
                    created_at TEXT NOT NULL,
                    related_account_number TEXT
                );
                """
            )
            account_columns = {
                row["name"]
                for row in connection.execute("PRAGMA table_info(accounts)")
            }
            if "login_salt" not in account_columns:
                connection.execute("ALTER TABLE accounts ADD COLUMN login_salt BLOB")
            if "login_password_hash" not in account_columns:
                connection.execute(
                    "ALTER TABLE accounts ADD COLUMN login_password_hash BLOB"
                )
            if "must_change_password" not in account_columns:
                connection.execute(
                    "ALTER TABLE accounts ADD COLUMN must_change_password "
                    "INTEGER NOT NULL DEFAULT 1"
                )
            if "customer_id" not in account_columns:
                connection.execute(
                    "ALTER TABLE accounts ADD COLUMN customer_id TEXT"
                )
            connection.execute(
                """
                UPDATE accounts
                SET customer_id = account_number
                WHERE customer_id IS NULL OR customer_id != account_number
                """
            )
            connection.execute(
                "CREATE UNIQUE INDEX IF NOT EXISTS "
                "idx_accounts_customer_id ON accounts(customer_id)"
            )
            transaction_columns = {
                row["name"]
                for row in connection.execute("PRAGMA table_info(transactions)")
            }
            if "related_account_number" not in transaction_columns:
                connection.execute(
                    "ALTER TABLE transactions ADD COLUMN related_account_number TEXT"
                )
            admin_count = connection.execute(
                "SELECT COUNT(*) FROM admins"
            ).fetchone()[0]
            if admin_count == 0:
                salt, password_hash = hash_password(self.admin_password)
                connection.execute(
                    "INSERT INTO admins (username, salt, password_hash) "
                    "VALUES (?, ?, ?)",
                    (self.admin_username, salt, password_hash),
                )

    def authenticate(self, username: str, password: str) -> bool:
        """Check administrator credentials against the stored password hash."""
        with self._connection() as connection:
            row = connection.execute(
                "SELECT salt, password_hash FROM admins WHERE username = ?",
                (username.strip(),),
            ).fetchone()
        if row is None:
            return False
        return verify_password(password, row["salt"], row["password_hash"])

    @staticmethod
    def _validate_customer(
        full_name: str, phone: str, address: str
    ) -> tuple[str, str, str]:
        full_name = full_name.strip()
        phone = phone.strip()
        address = address.strip()
        if not full_name or len(full_name) > 100:
            raise ValueError("Enter a customer name of 1 to 100 characters.")
        if not phone or len(phone) > 20:
            raise ValueError("Enter a phone number of 1 to 20 characters.")
        allowed_phone_characters = set("0123456789+()- ")
        if (
            any(character not in allowed_phone_characters for character in phone)
            or sum(character.isdigit() for character in phone) < 7
        ):
            raise ValueError(
                "Enter a valid phone number containing at least seven digits."
            )
        if not address or len(address) > 200:
            raise ValueError("Enter an address of 1 to 200 characters.")
        return full_name, phone, address

    @staticmethod
    def _account_from_row(row: sqlite3.Row) -> Account:
        return Account(
            account_number=row["account_number"],
            customer_id=row["customer_id"],
            full_name=row["full_name"],
            phone=row["phone"],
            address=row["address"],
            balance_cents=row["balance_cents"],
            created_at=row["created_at"],
            is_active=bool(row["is_active"]),
            must_change_password=bool(row["must_change_password"]),
        )

    @staticmethod
    def _validate_customer_password(password: str) -> str:
        if not 8 <= len(password) <= 128:
            raise ValueError("A customer password must be 8 to 128 characters.")
        return password

    def create_account(
        self,
        full_name: str,
        phone: str,
        address: str,
        opening_balance: str | int = "0",
        initial_password: str | None = None,
    ) -> AccountSetup:
        """Create an account and return its one-time customer password."""
        full_name, phone, address = self._validate_customer(
            full_name, phone, address
        )
        balance_cents = to_cents(opening_balance, allow_zero=True)
        created_at = datetime.now().astimezone().isoformat(timespec="seconds")
        temporary_password = (
            self._validate_customer_password(initial_password)
            if initial_password is not None
            else secrets.token_urlsafe(9)
        )
        login_salt, login_password_hash = hash_password(temporary_password)

        with self._connection() as connection:
            for _ in range(10):
                account_number = str(secrets.randbelow(9_000_000_000) + 1_000_000_000)
                customer_id = account_number
                cursor = connection.execute(
                    """
                    INSERT INTO accounts (
                        account_number, customer_id, full_name, phone, address,
                        balance_cents, created_at, login_salt,
                        login_password_hash, must_change_password
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
                    ON CONFLICT DO NOTHING
                    """,
                    (
                        account_number,
                        customer_id,
                        full_name,
                        phone,
                        address,
                        balance_cents,
                        created_at,
                        login_salt,
                        login_password_hash,
                    ),
                )
                if cursor.rowcount == 0:
                    continue
                if balance_cents:
                    connection.execute(
                        """
                        INSERT INTO transactions (
                            account_number, transaction_type, amount_cents,
                            balance_after_cents, created_at
                        ) VALUES (?, 'opening', ?, ?, ?)
                        """,
                        (account_number, balance_cents, balance_cents, created_at),
                    )
                break
            else:
                raise RuntimeError("Could not generate a unique account number.")

            row = connection.execute(
                "SELECT * FROM accounts WHERE account_number = ?",
                (account_number,),
            ).fetchone()
        return AccountSetup(self._account_from_row(row), temporary_password)

    def authenticate_customer(
        self, customer_id: str, password: str
    ) -> Account | None:
        """Authenticate an active customer ID and return only their account."""
        with self._connection() as connection:
            row = connection.execute(
                """
                SELECT * FROM accounts
                WHERE customer_id = ? AND is_active = 1
                  AND login_salt IS NOT NULL AND login_password_hash IS NOT NULL
                """,
                (customer_id.strip().upper(),),
            ).fetchone()
        if row is None or not verify_password(
            password, row["login_salt"], row["login_password_hash"]
        ):
            return None
        return self._account_from_row(row)

    def change_customer_password(
        self, account_number: str, current_password: str, new_password: str
    ) -> None:
        """Change a customer's password after verifying their current password."""
        account_number = account_number.strip()
        new_password = self._validate_customer_password(new_password)
        with self._connection() as connection:
            row = connection.execute(
                """
                SELECT login_salt, login_password_hash FROM accounts
                WHERE account_number = ? AND is_active = 1
                """,
                (account_number,),
            ).fetchone()
            if (
                row is None
                or row["login_salt"] is None
                or row["login_password_hash"] is None
                or not verify_password(
                    current_password, row["login_salt"], row["login_password_hash"]
                )
            ):
                raise ValueError("The current password is incorrect.")
            salt, password_hash = hash_password(new_password)
            cursor = connection.execute(
                """
                UPDATE accounts
                SET login_salt = ?, login_password_hash = ?,
                    must_change_password = 0
                WHERE account_number = ? AND is_active = 1
                """,
                (salt, password_hash, account_number),
            )
            if cursor.rowcount == 0:
                raise ValueError("The account was not found or is already closed.")

    def reset_customer_password(
        self, account_number: str, temporary_password: str | None = None
    ) -> str:
        """Set a one-time password for an active account; administrator-only."""
        temporary_password = (
            self._validate_customer_password(temporary_password)
            if temporary_password is not None
            else secrets.token_urlsafe(9)
        )
        salt, password_hash = hash_password(temporary_password)
        with self._connection() as connection:
            cursor = connection.execute(
                """
                UPDATE accounts
                SET login_salt = ?, login_password_hash = ?,
                    must_change_password = 1
                WHERE account_number = ? AND is_active = 1
                """,
                (salt, password_hash, account_number.strip()),
            )
            if cursor.rowcount == 0:
                raise ValueError("The account was not found or is already closed.")
        return temporary_password

    def get_account(self, account_number: str) -> Account | None:
        with self._connection() as connection:
            row = connection.execute(
                "SELECT * FROM accounts WHERE account_number = ? AND is_active = 1",
                (account_number.strip(),),
            ).fetchone()
        return self._account_from_row(row) if row else None

    def get_account_by_customer_id(self, customer_id: str) -> Account | None:
        with self._connection() as connection:
            row = connection.execute(
                """
                SELECT * FROM accounts
                WHERE customer_id = ? AND is_active = 1
                """,
                (customer_id.strip().upper(),),
            ).fetchone()
        return self._account_from_row(row) if row else None

    def list_accounts(self, search: str = "") -> list[Account]:
        """List active accounts, optionally matching customer/account ID or name."""
        with self._connection() as connection:
            if search.strip():
                term = f"%{search.strip()}%"
                rows = connection.execute(
                    """
                    SELECT * FROM accounts
                    WHERE is_active = 1
                      AND (account_number LIKE ? OR customer_id LIKE ?
                           OR full_name LIKE ? OR phone LIKE ?)
                    ORDER BY full_name COLLATE NOCASE
                    """,
                    (term, term, term, term),
                ).fetchall()
            else:
                rows = connection.execute(
                    """
                    SELECT * FROM accounts
                    WHERE is_active = 1
                    ORDER BY full_name COLLATE NOCASE
                    """
                ).fetchall()
        return [self._account_from_row(row) for row in rows]

    def update_account(
        self, account_number: str, full_name: str, phone: str, address: str
    ) -> Account:
        full_name, phone, address = self._validate_customer(
            full_name, phone, address
        )
        with self._connection() as connection:
            cursor = connection.execute(
                """
                UPDATE accounts SET full_name = ?, phone = ?, address = ?
                WHERE account_number = ? AND is_active = 1
                """,
                (full_name, phone, address, account_number.strip()),
            )
            if cursor.rowcount == 0:
                raise ValueError("The account was not found or is already closed.")
            row = connection.execute(
                "SELECT * FROM accounts WHERE account_number = ?",
                (account_number.strip(),),
            ).fetchone()
        return self._account_from_row(row)

    def close_account(self, account_number: str) -> None:
        """Close an account without erasing its transaction history."""
        with self._connection() as connection:
            cursor = connection.execute(
                "UPDATE accounts SET is_active = 0 "
                "WHERE account_number = ? AND is_active = 1",
                (account_number.strip(),),
            )
            if cursor.rowcount == 0:
                raise ValueError("The account was not found or is already closed.")

    def _post_transaction(
        self, account_number: str, amount: str | int, transaction_type: str
    ) -> Account:
        amount_cents = to_cents(amount)
        account_number = account_number.strip()
        with self._connection() as connection:
            connection.execute("BEGIN IMMEDIATE")
            row = connection.execute(
                "SELECT * FROM accounts "
                "WHERE account_number = ? AND is_active = 1",
                (account_number,),
            ).fetchone()
            if row is None:
                raise ValueError("The account was not found or is already closed.")

            if transaction_type == "withdrawal":
                if amount_cents > row["balance_cents"]:
                    raise ValueError("The withdrawal exceeds the available balance.")
                balance_cents = row["balance_cents"] - amount_cents
            else:
                if amount_cents > MAX_CENTS - row["balance_cents"]:
                    raise ValueError("The resulting balance is larger than SQLite can store.")
                balance_cents = row["balance_cents"] + amount_cents

            created_at = datetime.now().astimezone().isoformat(timespec="seconds")
            connection.execute(
                "UPDATE accounts SET balance_cents = ? WHERE account_number = ?",
                (balance_cents, account_number),
            )
            connection.execute(
                """
                INSERT INTO transactions (
                    account_number, transaction_type, amount_cents,
                    balance_after_cents, created_at
                ) VALUES (?, ?, ?, ?, ?)
                """,
                (
                    account_number,
                    transaction_type,
                    amount_cents,
                    balance_cents,
                    created_at,
                ),
            )
            updated_row = connection.execute(
                "SELECT * FROM accounts WHERE account_number = ?",
                (account_number,),
            ).fetchone()
        return self._account_from_row(updated_row)

    def deposit(self, account_number: str, amount: str | int) -> Account:
        return self._post_transaction(account_number, amount, "deposit")

    def withdraw(self, account_number: str, amount: str | int) -> Account:
        return self._post_transaction(account_number, amount, "withdrawal")

    def transfer(
        self,
        sender_account_number: str,
        recipient_customer_id: str,
        amount: str | int,
    ) -> tuple[Account, Account]:
        """Transfer funds atomically between two active customer accounts."""
        amount_cents = to_cents(amount)
        sender_account_number = sender_account_number.strip()
        recipient_customer_id = recipient_customer_id.strip().upper()
        with self._connection() as connection:
            connection.execute("BEGIN IMMEDIATE")
            sender = connection.execute(
                """
                SELECT * FROM accounts
                WHERE account_number = ? AND is_active = 1
                """,
                (sender_account_number,),
            ).fetchone()
            recipient = connection.execute(
                """
                SELECT * FROM accounts
                WHERE customer_id = ? AND is_active = 1
                """,
                (recipient_customer_id,),
            ).fetchone()
            if sender is None:
                raise ValueError("Your account was not found or is already closed.")
            if recipient is None:
                raise ValueError("The recipient Customer ID was not found or is inactive.")
            if sender["account_number"] == recipient["account_number"]:
                raise ValueError("You cannot transfer money to your own account.")
            if amount_cents > sender["balance_cents"]:
                raise ValueError("The transfer exceeds your available balance.")
            if amount_cents > MAX_CENTS - recipient["balance_cents"]:
                raise ValueError("The recipient balance would exceed SQLite's limit.")

            sender_balance = sender["balance_cents"] - amount_cents
            recipient_balance = recipient["balance_cents"] + amount_cents
            created_at = datetime.now().astimezone().isoformat(timespec="seconds")
            connection.execute(
                "UPDATE accounts SET balance_cents = ? WHERE account_number = ?",
                (sender_balance, sender["account_number"]),
            )
            connection.execute(
                "UPDATE accounts SET balance_cents = ? WHERE account_number = ?",
                (recipient_balance, recipient["account_number"]),
            )
            connection.executemany(
                """
                INSERT INTO transactions (
                    account_number, transaction_type, amount_cents,
                    balance_after_cents, created_at, related_account_number
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    (
                        sender["account_number"], "withdrawal", amount_cents,
                        sender_balance, created_at, recipient["account_number"],
                    ),
                    (
                        recipient["account_number"], "deposit", amount_cents,
                        recipient_balance, created_at, sender["account_number"],
                    ),
                ),
            )
            updated_sender = connection.execute(
                "SELECT * FROM accounts WHERE account_number = ?",
                (sender["account_number"],),
            ).fetchone()
            updated_recipient = connection.execute(
                "SELECT * FROM accounts WHERE account_number = ?",
                (recipient["account_number"],),
            ).fetchone()
        return (
            self._account_from_row(updated_sender),
            self._account_from_row(updated_recipient),
        )

    def list_transactions(
        self, account_number: str = "", limit: int = 500
    ) -> list[Transaction]:
        """Return recent transactions, optionally for one account."""
        limit = max(1, min(int(limit), 5_000))
        with self._connection() as connection:
            if account_number.strip():
                rows = connection.execute(
                    """
                    SELECT t.*, a.full_name AS customer_name
                    FROM transactions AS t
                    JOIN accounts AS a USING (account_number)
                    WHERE t.account_number = ?
                    ORDER BY t.transaction_id DESC LIMIT ?
                    """,
                    (account_number.strip(), limit),
                ).fetchall()
            else:
                rows = connection.execute(
                    """
                    SELECT t.*, a.full_name AS customer_name
                    FROM transactions AS t
                    JOIN accounts AS a USING (account_number)
                    ORDER BY t.transaction_id DESC LIMIT ?
                    """,
                    (limit,),
                ).fetchall()
        return [
            Transaction(
                transaction_id=row["transaction_id"],
                account_number=row["account_number"],
                customer_name=row["customer_name"],
                transaction_type=row["transaction_type"],
                amount_cents=row["amount_cents"],
                balance_after_cents=row["balance_after_cents"],
                created_at=row["created_at"],
                related_account_number=row["related_account_number"],
            )
            for row in rows
        ]

    def summary(self) -> tuple[int, int]:
        """Return the number of active accounts and their total balance in cents."""
        with self._connection() as connection:
            row = connection.execute(
                """
                SELECT COUNT(*) AS account_count,
                       COALESCE(SUM(balance_cents), 0) AS total_cents
                FROM accounts WHERE is_active = 1
                """
            ).fetchone()
        return row["account_count"], row["total_cents"]
