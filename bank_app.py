"""Launch the Bank Management System desktop application."""

from pathlib import Path

from banking.database import BankDatabase
from banking.gui import run_app


def main() -> None:
    project_directory = Path(__file__).resolve().parent
    database = BankDatabase(project_directory / "data" / "bank.db")
    database.initialize()
    run_app(database)


if __name__ == "__main__":
    main()
