"""Unit tests for banking rules and persistent SQLite operations."""

import tempfile
import unittest
from pathlib import Path
import sqlite3

from banking.database import BankDatabase
from banking.money import MAX_CENTS, format_etb, to_cents


class MoneyTests(unittest.TestCase):
    def test_converts_and_formats_birr_without_float_rounding(self) -> None:
        self.assertEqual(to_cents("1200.35"), 120_035)
        self.assertEqual(format_etb(120_035), "ETB 1,200.35")

    def test_rejects_invalid_or_over_precision_amounts(self) -> None:
        for value in ("-1", "0", "1.234", "NaN", "not money"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                to_cents(value)

    def test_zero_is_allowed_only_for_opening_balance(self) -> None:
        self.assertEqual(to_cents("0", allow_zero=True), 0)
        with self.assertRaises(ValueError):
            to_cents("0")

    def test_rejects_amounts_that_do_not_fit_sqlite_integer_storage(self) -> None:
        self.assertEqual(to_cents("92233720368547758.07"), MAX_CENTS)
        with self.assertRaises(ValueError):
            to_cents("92233720368547758.08")
        with self.assertRaises(ValueError):
            to_cents("1e-100000")


class BankDatabaseTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.database = BankDatabase(
            Path(self.temporary_directory.name) / "test-bank.db",
            admin_username="testadmin",
            admin_password="correct-horse",
        )
        self.database.initialize()

    def tearDown(self) -> None:
        self.temporary_directory.cleanup()

    def create_account(self, opening_balance: str = "100.00"):
        return self.database.create_account(
            "Abebe Kebede", "+251 911 234 567", "Haramaya", opening_balance
        ).account

    def test_admin_password_is_verified(self) -> None:
        self.assertTrue(self.database.authenticate("testadmin", "correct-horse"))
        self.assertFalse(self.database.authenticate("testadmin", "wrong-password"))
        self.assertFalse(self.database.authenticate("not-admin", "correct-horse"))

    def test_customer_login_password_change_and_reset(self) -> None:
        setup = self.database.create_account(
            "Abebe Kebede", "+251 911 234 567", "Haramaya", "100.00"
        )
        account_number = setup.account.account_number

        customer = self.database.authenticate_customer(
            account_number, setup.temporary_password
        )
        self.assertIsNotNone(customer)
        self.assertTrue(customer.must_change_password)
        self.assertIsNone(self.database.authenticate_customer(account_number, "wrong"))

        self.database.change_customer_password(
            account_number, setup.temporary_password, "new-customer-password"
        )
        customer = self.database.authenticate_customer(
            account_number, "new-customer-password"
        )
        self.assertIsNotNone(customer)
        self.assertFalse(customer.must_change_password)
        self.assertIsNone(
            self.database.authenticate_customer(account_number, setup.temporary_password)
        )

        reset_password = self.database.reset_customer_password(account_number)
        self.assertIsNotNone(
            self.database.authenticate_customer(account_number, reset_password)
        )
        self.assertTrue(
            self.database.authenticate_customer(
                account_number, reset_password
            ).must_change_password
        )
        self.assertIsNone(
            self.database.authenticate_customer(account_number, "new-customer-password")
        )

    def test_admin_supplied_temporary_password_is_used_for_customer_login(self) -> None:
        setup = self.database.create_account(
            "Abebe Kebede", "+251 911 234 567", "Haramaya", "0",
            "temporary-pass-123",
        )
        self.assertEqual(setup.temporary_password, "temporary-pass-123")
        self.assertIsNotNone(
            self.database.authenticate_customer(
                setup.account.account_number, "temporary-pass-123"
            )
        )
        self.assertIsNone(
            self.database.authenticate_customer(
                setup.account.account_number, "different-password"
            )
        )

    def test_customer_password_change_validates_current_and_new_password(self) -> None:
        setup = self.database.create_account(
            "Abebe Kebede", "+251 911 234 567", "Haramaya", "0"
        )
        account_number = setup.account.account_number
        with self.assertRaisesRegex(ValueError, "current password"):
            self.database.change_customer_password(
                account_number, "incorrect-temporary", "valid-new-password"
            )
        with self.assertRaisesRegex(ValueError, "8 to 128"):
            self.database.change_customer_password(
                account_number, setup.temporary_password, "short"
            )
        self.assertIsNotNone(
            self.database.authenticate_customer(account_number, setup.temporary_password)
        )

    def test_admin_can_set_customer_temporary_password_on_reset(self) -> None:
        setup = self.database.create_account(
            "Abebe Kebede", "+251 911 234 567", "Haramaya", "0"
        )
        account_number = setup.account.account_number
        self.assertEqual(
            self.database.reset_customer_password(account_number, "admin-set-pass"),
            "admin-set-pass",
        )
        customer = self.database.authenticate_customer(
            account_number, "admin-set-pass"
        )
        self.assertIsNotNone(customer)
        self.assertTrue(customer.must_change_password)
        with self.assertRaisesRegex(ValueError, "8 to 128"):
            self.database.reset_customer_password(account_number, "short")
        self.assertIsNotNone(
            self.database.authenticate_customer(account_number, "admin-set-pass")
        )

    def test_customer_transaction_history_is_limited_to_requested_account(self) -> None:
        first = self.create_account()
        second = self.database.create_account(
            "Almaz Bekele", "0911222333", "Harar", "0"
        ).account
        self.database.deposit(first.account_number, "1.00")
        self.database.deposit(second.account_number, "2.00")

        history = self.database.list_transactions(first.account_number)
        self.assertEqual(len(history), 2)
        self.assertTrue(
            all(item.account_number == first.account_number for item in history)
        )

    def test_closed_accounts_cannot_authenticate_or_reset_password(self) -> None:
        setup = self.database.create_account(
            "Abebe Kebede", "+251 911 234 567", "Haramaya", "0"
        )
        self.database.close_account(setup.account.account_number)
        self.assertIsNone(
            self.database.authenticate_customer(
                setup.account.account_number, setup.temporary_password
            )
        )
        with self.assertRaisesRegex(ValueError, "not found"):
            self.database.reset_customer_password(setup.account.account_number)

    def test_create_generates_unique_ten_digit_accounts_and_opening_history(self) -> None:
        first = self.create_account()
        second = self.database.create_account(
            "Almaz Bekele", "0911222333", "Harar", "0"
        ).account
        self.assertEqual(len(first.account_number), 10)
        self.assertNotEqual(first.account_number, second.account_number)
        history = self.database.list_transactions(first.account_number)
        self.assertEqual(len(history), 1)
        self.assertEqual(history[0].transaction_type, "opening")
        self.assertEqual(history[0].amount_cents, 10_000)

    def test_deposit_and_withdraw_update_balance_and_history(self) -> None:
        account = self.create_account()
        deposited = self.database.deposit(account.account_number, "25.50")
        self.assertEqual(deposited.balance_cents, 12_550)
        withdrawn = self.database.withdraw(account.account_number, "10.25")
        self.assertEqual(withdrawn.balance_cents, 11_525)
        history = self.database.list_transactions(account.account_number)
        self.assertEqual(
            [item.transaction_type for item in history],
            ["withdrawal", "deposit", "opening"],
        )
        self.assertEqual(history[0].balance_after_cents, 11_525)

    def test_rejects_invalid_deposit_and_insufficient_withdrawal_without_changes(self):
        account = self.create_account("5.00")
        for amount in ("-5", "0", "not money"):
            with self.subTest(amount=amount), self.assertRaises(ValueError):
                self.database.deposit(account.account_number, amount)
        with self.assertRaisesRegex(ValueError, "exceeds"):
            self.database.withdraw(account.account_number, "5.01")
        unchanged = self.database.get_account(account.account_number)
        self.assertIsNotNone(unchanged)
        self.assertEqual(unchanged.balance_cents, 500)
        self.assertEqual(len(self.database.list_transactions(account.account_number)), 1)

    def test_rejects_deposit_that_would_overflow_sqlite_integer_balance(self) -> None:
        account = self.create_account("92233720368547758.07")
        with self.assertRaisesRegex(ValueError, "larger than SQLite"):
            self.database.deposit(account.account_number, "0.01")
        unchanged = self.database.get_account(account.account_number)
        self.assertIsNotNone(unchanged)
        self.assertEqual(unchanged.balance_cents, MAX_CENTS)

    def test_customer_search_update_and_close_preserve_history(self) -> None:
        account = self.create_account()
        self.assertEqual(len(self.database.list_accounts("Abebe")), 1)
        updated = self.database.update_account(
            account.account_number, "Abebe Desta", "+251 922 345 678", "Dire Dawa"
        )
        self.assertEqual(updated.full_name, "Abebe Desta")
        self.database.close_account(account.account_number)
        self.assertIsNone(self.database.get_account(account.account_number))
        self.assertEqual(self.database.list_accounts(), [])
        self.assertEqual(len(self.database.list_transactions(account.account_number)), 1)

    def test_rejects_invalid_customer_details(self) -> None:
        with self.assertRaises(ValueError):
            self.database.create_account("", "0911222333", "Harar", "0")
        with self.assertRaises(ValueError):
            self.database.create_account("Name", "123", "Harar", "0")

    def test_summary_counts_active_accounts_and_balances(self) -> None:
        first = self.create_account("12.34")
        self.create_account("5.00")
        self.assertEqual(self.database.summary(), (2, 1_734))
        self.database.close_account(first.account_number)
        self.assertEqual(self.database.summary(), (1, 500))

    def test_initialize_migrates_existing_accounts_table(self) -> None:
        legacy_path = Path(self.temporary_directory.name) / "legacy.db"
        connection = sqlite3.connect(legacy_path)
        try:
            connection.execute(
                """
                CREATE TABLE accounts (
                    account_number TEXT PRIMARY KEY,
                    full_name TEXT NOT NULL,
                    phone TEXT NOT NULL,
                    address TEXT NOT NULL,
                    balance_cents INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL,
                    is_active INTEGER NOT NULL DEFAULT 1
                )
                """
            )
            connection.execute(
                "INSERT INTO accounts VALUES (?, ?, ?, ?, ?, ?, ?)",
                ("1234567890", "Legacy Customer", "0911222333",
                 "Haramaya", 0, "2024-01-01", 1),
            )
            connection.commit()
        finally:
            connection.close()
        legacy_database = BankDatabase(
            legacy_path, admin_username="admin", admin_password="password"
        )
        legacy_database.initialize()
        self.assertIsNotNone(legacy_database.get_account("1234567890"))
        self.assertIsNone(
            legacy_database.authenticate_customer("1234567890", "any-password")
        )
        reset_password = legacy_database.reset_customer_password("1234567890")
        self.assertIsNotNone(
            legacy_database.authenticate_customer("1234567890", reset_password)
        )


if __name__ == "__main__":
    unittest.main()
