# Bank Management System

A beginner-friendly desktop banking project built with Python, Tkinter, SQLite, and object-oriented programming. It is designed as a **university learning demonstration**, not as software for handling real customers or real money.

## Features

- Administrator sign-in with a salted PBKDF2 password hash.
- Create customer accounts with a unique ten-digit account number that also serves as the Customer ID.
- Customer sign-in using the account number and temporary password.
- Transfer funds to another active account using the recipient's account number.
- Customer password change at first sign-in and password reset by the administrator.
- Deposit and withdraw Ethiopian Birr (ETB), with validation and balance checks.
- View account balances and search active accounts by name, phone, or account number.
- Update customer details and close accounts while preserving their transaction history.
- View recent transactions and a dashboard summary.
- Persist data in a local SQLite database.

## Project structure

```text
BMNGMSYSTM/
├── bank_app.py                  # Application entry point
├── banking/
│   ├── __init__.py
│   ├── database.py               # SQLite, account rules, and transaction logic
│   ├── gui.py                    # Login screen and Tkinter dashboard
│   ├── money.py                  # Exact Birr-to-cents conversion and formatting
│   └── security.py               # Password hashing and verification
├── data/                         # Created automatically; contains bank.db
├── docs/
│   └── PROJECT_REPORT.md         # Project report, code guide, objectives, and viva
└── tests/
    ├── __init__.py
    └── test_bank_database.py     # Standard-library unit tests
```

## Requirements

- Python 3.10 or later (the project uses only the Python standard library).
- Tkinter, which is included with most standard Python installations.
- VS Code and its Python extension are recommended.

No `pip install` step is required.

## Create and run in VS Code

1. Create or open a folder named `BMNGMSYSTM` in VS Code.
2. Create the files and folders shown above, then paste in the supplied source code.
3. Open **Terminal → New Terminal** in VS Code.
4. Confirm Python is available:

   ```powershell
   py -3 --version
   ```

5. (Recommended) Choose **Python: Select Interpreter** from the Command Palette.
6. Run the program from the project folder:

   ```powershell
   py -3 bank_app.py
   ```

   On systems where `py -3` is unavailable, use `python bank_app.py`.
7. Sign in as administrator with the first-run demo credentials:

   ```text
   Username: bankadmin
   Password: admin123
   ```

The database is created automatically at `data/bank.db` the first time the program starts. It is excluded from Git because it contains local account data.

## Customer sign-in

1. Sign in as administrator and choose **New account**.
2. Enter a temporary customer password (at least eight characters) and confirm it. The account-created message shows the account number/Customer ID and password you chose. Give both to the customer privately outside the app.
3. Log out and choose **Customer sign in**.
4. The customer enters their account number (the same number as their Customer ID) and temporary password. They must choose a new password of at least eight characters before opening the dashboard.
5. The customer dashboard displays only that customer's balance and transaction history. Customers can change their password, refresh their account details, and transfer money to another active account using its account number. Before confirming, check that the displayed recipient name and number are correct.
6. Cash deposits and withdrawals are handled by the administrator.
7. If a customer forgets their password, the administrator selects their account, chooses **Reset customer password**, and enters and confirms a new temporary password. Share it privately outside the app; the customer must change it at the next sign-in.

The account number and Customer ID are the same number, so customers only need to remember one ID. Existing accounts are kept when the application starts; older `CUS...` IDs are automatically changed to match their account number. To enable customer sign-in for an existing account, the administrator selects it and uses **Reset customer password** to set its first login password.

### Set a different first-run administrator password

Before the database is created for the first time, set environment variables in the same PowerShell terminal:

```powershell
$env:BANK_ADMIN_USERNAME = "myadmin"
$env:BANK_ADMIN_PASSWORD = "choose-a-strong-password"
py -3 bank_app.py
```

The administrator record is created only when the database has no admin records. Changing environment variables later does **not** change an existing administrator password. For a classroom demo, delete the local database file yourself if you want to initialize a fresh demo database; doing so erases its sample accounts and transactions.

## Run the tests

From the project folder:

```powershell
py -3 -m unittest discover -v
```

Tests create temporary databases and do not change the app's `data/bank.db`.

## How to test the application manually

1. Sign in using the first-run credentials.
2. Choose **New account** and enter a name, phone number, address, and opening balance such as `250.00`.
3. Note the account number shown in the confirmation.
4. Select that customer's row, choose **Deposit**, and enter `50.25`. Check that the balance increases by ETB 50.25.
5. Choose **Withdraw** and enter `10.00`. Check that the balance decreases by ETB 10.00.
6. Try a negative amount, zero amount, or withdrawal above the balance. Each should be rejected without changing the balance.
7. Search by part of the customer's name or account number. Clear the search to display all active customers.
8. Select the account and update its contact details. Check the transaction tab for the opening, deposit, and withdrawal records.
9. Close the account and confirm that it disappears from the active customers list but remains in transaction history.
10. Log out and sign in again. Account data should still be there because it is stored in SQLite.
11. As administrator, create two accounts, choose and confirm temporary passwords, then give each customer their account number and password privately. Log out, choose **Customer sign in**, and enter one customer's account number and password.
12. Choose a new password when prompted. Confirm that the customer dashboard shows only that account's balance and transaction history.
13. Use **Transfer money**, enter the other customer's account number, check the recipient name and number, enter an amount within the balance, and confirm. Check that the sender's balance decreases and recipient's balance increases, and that both customers' transaction histories show the transfer.
14. Try an invalid recipient number, your own account number, an invalid amount, and an amount larger than your balance. Confirm each transfer is rejected without changing either balance.
15. Log out and repeat customer sign-in with the new password. As administrator, use **Reset customer password** to set a different temporary password. Confirm the old customer password no longer works and the new temporary one requires a password change.

The app does not send SMS or email. The administrator must share the temporary password with the customer outside the application (for example, in person or through a private channel they already use). The database stores only a password hash, so lost passwords must be reset rather than recovered.

## Sample output

The desktop application opens with an administrator sign-in screen and a **Customer sign in** option. When the administrator creates an account, the confirmation includes a one-time customer password. After customer login and the required password change, the customer sees their own balance and transaction history. Example administrator confirmation:

```text
Account created
Account number / Customer ID: 4839201746
Customer: Abebe Kebede
Balance: ETB 250.00
Temporary customer password: (the password chosen by the administrator)

Customer dashboard
Account number / Customer ID: 4839201746
Available balance: ETB 250.00
Transaction history: Opening | ETB 250.00 | ETB 250.00

Transfer complete
Sent: ETB 25.00
To: Almaz Bekele (4839201747)
Your new balance: ETB 225.00
```

Account numbers and transaction IDs are generated at runtime, and passwords are chosen by the administrator, so your output will differ.

## Important safety note

This application is for a student project. Customer screens limit the displayed account data, but the local SQLite database is not an encrypted or production-secure banking service. It does not implement production banking controls such as network security, encrypted database files, backups, audit administration, regulatory checks, or hardened password recovery. Do not enter real customer information or use it to store or transfer real money. Change the demo administrator password before presenting if practical.

For the project explanation, schema details, code walkthrough, objectives, and sample viva questions, see [docs/PROJECT_REPORT.md](docs/PROJECT_REPORT.md).
