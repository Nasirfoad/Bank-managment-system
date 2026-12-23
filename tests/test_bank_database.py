"""Unit tests for banking rules and persistent SQLite operations."""

import tempfile
import unittest
from pathlib import Path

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
        )

    def test_admin_password_is_verified(self) -> None:
        self.assertTrue(self.database.authenticate("testadmin", "correct-horse"))
        self.assertFalse(self.database.authenticate("testadmin", "wrong-password"))
        self.assertFalse(self.database.authenticate("not-admin", "correct-horse"))

    def test_create_generates_unique_ten_digit_accounts_and_opening_history(self) -> None:
        first = self.create_account()
        second = self.database.create_account(
            "Almaz Bekele", "0911222333", "Harar", "0"
        )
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


if __name__ == "__main__":
    unittest.main()
