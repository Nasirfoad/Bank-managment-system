# Bank Management System — Project Report

**Student:** ____________________  
**Department:** Information Technology, Haramaya University  
**Course:** ____________________  
**Instructor:** ____________________  
**Submission date:** ____________________

## 1. Abstract

The Bank Management System is a desktop application that demonstrates how a small banking workflow can be organized using Python, object-oriented programming, Tkinter, and SQLite. An administrator can create customer accounts, search and update customer details, deposit or withdraw funds, check balances, and review transaction history. A customer's account number also serves as their Customer ID. Customers sign in with that number and a one-time password, change that password, view their own balance and transaction history, and transfer money to another active customer using the recipient's account number. The application stores money as integer cents to avoid common floating-point rounding errors. SQLite transactions keep each balance change and its history record together. This software is for educational use and is not a real banking system.

## 2. Problem statement

Keeping account details and transaction records only on paper or in memory makes them difficult to search, update, and preserve. This project demonstrates how a small desktop program can provide a simple interface and save validated account information to a local database.

## 3. Objectives

### General objective

To design and implement a beginner-friendly desktop bank-management demonstration using Python, Tkinter, and SQLite.

### Specific objectives

- Create an administrator login screen.
- Provide separate administrator and customer sign-in experiences.
- Let customers change their one-time password and view their own account information.
- Store customer accounts and transactions persistently in SQLite.
- Generate a unique account number when a customer account is created.
- Use the generated account number as the single Customer ID for sign-in and transfers.
- Support deposits, withdrawals, balance checks, and transaction history.
- Allow customers to transfer money to another active account and record both sides.
- Search, update, list, and close customer accounts.
- Validate user input and prevent negative, zero, or unaffordable transactions.
- Practice classes, functions, conditional statements, exception handling, and database operations.

## 4. Scope and limitations

The application supports a local administrator and customer logins in a local SQLite file. Customers can view their own account from the customer dashboard; the administrator handles cash deposits and withdrawals. Closing an account hides it from active account searches but keeps its record and transactions for the history screen. This preserves the demonstration audit trail. The application does not connect to a bank, process payments, or implement production-grade banking security and operations. Customer dashboard restrictions are application behavior, not a substitute for OS-level protection or an encrypted database.

## 5. Technologies

| Technology | Use |
|---|---|
| Python | Application and business logic |
| Tkinter / ttk | Desktop screens, dialogs, tables, and buttons |
| SQLite (`sqlite3`) | Persistent local data |
| `decimal` | Exact validation of decimal currency input |
| `hashlib` and `hmac` | Salted password hashing and safe hash comparison |
| `unittest` | Automated tests using Python's standard library |

No third-party package is required.

## 6. Project structure

```text
bank_app.py
banking/
    __init__.py
    database.py
    gui.py
    money.py
    security.py
tests/
    __init__.py
    test_bank_database.py
docs/
    PROJECT_REPORT.md
data/                       # Created when the program first runs
    bank.db
```

### Responsibilities of the files

- **`bank_app.py`** defines `main()`, chooses the database path, initializes SQLite, and starts the window.
- **`banking/database.py`** defines the `BankDatabase`, `Account`, and `Transaction` classes. It contains database schema creation, account operations, validation, and transaction history queries.
- **`banking/gui.py`** defines `BankManagementApp`, the login screen, dashboard, account forms, and action dialogs.
- **`banking/money.py`** converts input amounts to integer cents and displays them in ETB.
- **`banking/security.py`** creates and checks salted PBKDF2 password hashes.
- **`tests/test_bank_database.py`** tests the important money and banking rules without opening a GUI.

## 7. Database design

### `admins`

| Column | Type | Purpose |
|---|---|---|
| `username` | TEXT, primary key | Administrator login name |
| `salt` | BLOB | Random per-administrator-password salt |
| `password_hash` | BLOB | Administrator PBKDF2-HMAC-SHA256 output, not the plain password |

### `accounts`

| Column | Type | Purpose |
|---|---|---|
| `account_number` | TEXT, primary key | Unique ten-digit account number |
| `customer_id` | TEXT, unique | Same value as the ten-digit account number |
| `full_name` | TEXT | Customer name |
| `phone` | TEXT | Customer phone number |
| `address` | TEXT | Customer address |
| `balance_cents` | INTEGER | Balance in cents; constrained to be nonnegative |
| `created_at` | TEXT | Local time with timezone offset |
| `is_active` | INTEGER | `1` for active, `0` for closed |
| `login_salt` | BLOB | Random salt for the customer's password |
| `login_password_hash` | BLOB | Customer PBKDF2-HMAC-SHA256 password hash |
| `must_change_password` | INTEGER | Requires changing the issued password at next sign-in |

### `transactions`

| Column | Type | Purpose |
|---|---|---|
| `transaction_id` | INTEGER, primary key | Automatically increasing record ID |
| `account_number` | TEXT, foreign key | Account associated with the transaction |
| `transaction_type` | TEXT | `opening`, `deposit`, or `withdrawal` |
| `amount_cents` | INTEGER | Transaction amount in cents; must be positive |
| `balance_after_cents` | INTEGER | Balance immediately after the transaction |
| `created_at` | TEXT | Transaction date and time |
| `related_account_number` | TEXT, optional | Other account involved in a transfer |

Amounts are stored as whole cents, not binary floating-point numbers. For example, ETB 250.75 is stored as `25075`. The foreign key links each transaction to its account. Closing an account changes its active status rather than deleting it, so its transaction history stays available.

## 8. Program workflow

1. `bank_app.py` creates the database object and calls `initialize()`.
2. Initialization creates the tables, adds customer-login columns to older databases if needed, and creates the first administrator if no admin exists.
3. The sign-in screen lets the user choose administrator or customer login.
4. When the administrator creates an account, its unique account number is also stored as the Customer ID. The administrator chooses and confirms a temporary password; the database saves only its salted hash.
5. A customer's account number/Customer ID and password are checked against active account records. The customer must change a one-time password before opening the dashboard.
6. The customer dashboard loads the balance and transactions for the account matching the signed-in Customer ID; it does not show the administrator's all-account view.
7. For a transfer, the customer enters the recipient's account number, checks the recipient's name, enters an amount, and confirms.
8. The database validates both active accounts, available balance, and recipient balance limit. One SQLite transaction updates both balances and inserts both matching history records.
9. Administrator account actions call a `BankDatabase` method; they do not edit the displayed balance directly.
10. Deposits and withdrawals validate the amount and use one SQLite transaction to update the balance and insert its history record together.
11. The GUI refreshes its tables from the database, so displayed data reflects what was saved.

## 9. Simple algorithms

### Create account

```text
Validate customer details and opening amount.
Repeat up to ten times:
    Generate a random ten-digit account number.
    Attempt to insert it (the primary key prevents duplicates).
    If the number is already taken, try another.
If the opening balance is positive, write an opening transaction.
Use the generated account number as the Customer ID and return the saved account.
```

### Deposit

```text
Convert the amount into cents and reject invalid or non-positive values.
Begin a write transaction in SQLite.
Find the active account.
Add the amount to its balance.
Save the new balance and a deposit history row.
Commit both changes together.
```

### Withdraw

```text
Convert the amount into cents and reject invalid or non-positive values.
Begin a write transaction in SQLite.
Find the active account.
If the amount is greater than the balance, reject the withdrawal.
Otherwise subtract the amount.
Save the new balance and a withdrawal history row together.
```

## 10. Code walkthrough in simple English

The notes below explain the important statements and why they are used. Open the named file alongside this section in VS Code.

### `bank_app.py`

- `from pathlib import Path` provides a portable way to build filesystem paths.
- `project_directory = Path(__file__).resolve().parent` finds the folder containing the program, so the database is placed inside the project even if it is launched from another working directory.
- `BankDatabase(project_directory / "data" / "bank.db")` creates the data-access object using the local database path.
- `database.initialize()` creates the tables and first administrator before the screen is opened.
- `if __name__ == "__main__":` calls `main()` only when this file is run directly; importing it does not unexpectedly open a window.

### `banking/money.py`

- `Decimal(str(value).strip())` parses a decimal amount without relying on imprecise binary floating-point arithmetic.
- The `try`/`except` converts malformed text into a clear `ValueError` message.
- `is_finite()` rejects values such as `NaN` and infinity.
- The comparison with `Decimal("0.01")` rejects more than two fractional digits rather than silently rounding.
- `int(amount * 100)` stores ETB as integer cents; for example, `12.50` becomes `1250`.
- `format_etb()` converts cents back into a readable `ETB 12.50` string.

### `banking/security.py`

- `secrets.token_bytes(16)` generates a random salt for the password.
- `hashlib.pbkdf2_hmac(...)` repeatedly hashes the password and salt; the database stores the salt and result, not the original password.
- During login, the same operation creates a candidate hash from the entered password.
- `hmac.compare_digest(...)` compares hashes in a way that avoids ordinary early-exit string comparison.

### `banking/database.py`

- `@dataclass(frozen=True)` defines simple read-only `Account` and `Transaction` objects, which clearly name the fields returned to the user interface.
- `class BankDatabase` groups database and banking behavior into one object. Its private `_connection()` helper opens and closes connections consistently, enables foreign keys, and commits successful operations or rolls back failures.
- SQL `CREATE TABLE IF NOT EXISTS` statements create each table once and add database-level checks such as a nonnegative account balance.
- SQL `?` placeholders bind user values as data. They should be used instead of building SQL by joining user-entered strings into a query.
- `authenticate()` selects the stored salt and password hash for the supplied username, then verifies the entered password.
- `authenticate_customer()` checks the Customer ID, password hash, and active status, then returns that account's information.
- `transfer()` validates the sender, recipient Customer ID, and amount, then updates both balances and writes both transaction records atomically.
- `create_account()` accepts an administrator-chosen temporary password, saves only its salted hash, and returns it for the administrator to share privately.
- `change_customer_password()` verifies the current password and saves a new salted hash.
- `reset_customer_password()` lets the administrator invalidate a forgotten password and set a new temporary password.
- `_validate_customer()` removes extra spaces and checks that a name, plausible phone number, and address are present and within their length limits.
- `create_account()` validates inputs, generates random numbers, and relies on the account-number primary key to reject duplicates. A nonzero opening amount is also recorded as an `opening` transaction.
- `list_accounts()` returns active accounts and optionally filters them by account number, customer name, or phone number.
- `update_account()` changes customer contact information for an active account without changing the balance or transaction history.
- `close_account()` sets `is_active` to `0`; it does not erase the customer or their transaction records.
- `_post_transaction()` calls `BEGIN IMMEDIATE` so a balance update and its transaction-history insert are handled as one unit. If anything fails, SQLite rolls both changes back.
- The withdrawal branch compares the requested integer cents with the stored balance before subtraction, so the balance cannot become negative.
- `list_transactions()` sorts by newest transaction ID first and limits the result, preventing the dashboard from trying to display an unlimited history.
- `summary()` uses SQL `COUNT` and `SUM` to calculate the active account count and total active balance.

### `banking/gui.py`

- `class BankManagementApp` organizes the screen and event handlers into one interface object.
- `BankManagementApp.__init__()` keeps references to the root window and database, configures the theme, and displays the login form.
- `_show_login()` builds labeled username and password fields. The password entry uses `show="*"` to mask typed characters.
- `_login()` calls the database authentication method. A failed login shows a message and clears the password; a successful login builds the dashboard.
- `_show_customer_login()` and `_customer_login()` provide separate customer sign-in using a Customer ID. A first-time customer must complete the password-change dialog before continuing.
- `_show_customer_dashboard()` displays the signed-in customer's balance and transaction history, with refresh, transfer, and password-change controls.
- `_transfer_money()` looks up the recipient by Customer ID, displays their name for confirmation, and asks the database to perform the transfer.
- `_reset_customer_password()` lets the administrator set a new temporary password when a customer cannot sign in.
- `_show_dashboard()` creates the blue header, account summary cards, customer tab, and transaction tab.
- `ttk.Treeview` displays rows of customer and transaction data in a table.
- `_selected_account()` checks that the user selected a row before an account-specific action can proceed.
- `_account_form()` creates one reusable dialog for new-account and update-customer forms.
- `_new_account()`, `_update_account()`, `_money_action()`, and `_close_account()` call database methods and show clear success or error messages.
- `_refresh_all()` reloads visible data from SQLite after a change, rather than treating the screen as the permanent source of truth.
- `run_app()` creates the Tk root window and starts Tkinter's event loop with `mainloop()`.

### `tests/test_bank_database.py`

- `unittest.TestCase` groups repeatable checks into test classes.
- `setUp()` creates a temporary database for each test, keeping real project data out of test runs.
- `assertRaises(ValueError)` checks that invalid input is rejected.
- `subTest()` reports which invalid sample failed without hiding the other cases.
- The tests check administrator and customer login, password changes and resets, database migration, unique accounts, deposit and withdrawal behavior, transaction history, customer search/update/close, input validation, and balance summaries.

## 11. Object-oriented programming used

- **Classes and objects:** `BankDatabase` manages persisted data and banking operations; `BankManagementApp` manages the interface; `Account` and `Transaction` represent records.
- **Encapsulation:** the database connection helper and row conversion helpers are marked with a leading underscore to indicate internal use. The GUI requests account operations through methods instead of changing database state directly.
- **Inheritance:** `BankManagementApp` uses composition rather than custom inheritance: it contains references to the Tk root and a `BankDatabase`. The project intentionally avoids creating an artificial inheritance tree because there is only one type of screen and one database service. Tkinter's widgets already use inheritance internally.
- **Abstraction:** GUI event handlers such as `deposit()` call a concise database method without repeating connection or SQL details in the screen code.

## 12. Input validation and error handling

- Names, phone numbers, and addresses must be nonempty and within the defined length limits.
- Deposits, withdrawals, and opening balances must be valid decimal amounts with at most two fractional digits.
- Deposits and withdrawals must be greater than zero; an opening balance may be zero.
- Withdrawals exceeding the available balance are rejected before the balance changes.
- SQLite stores a nonnegative-balance check as an additional safeguard.
- `try`/`except` blocks convert expected input errors into readable interface messages. Unexpected database or programming errors are not disguised as successful operations.

## 13. Testing

Run the automated tests from the project folder:

```powershell
py -3 -m unittest discover -v
```

The suite uses temporary database files and checks expected outcomes and rejected inputs. The manual procedure in `README.md` additionally exercises the visual login and dashboard.

## 14. Sample output

```text
Account created
Account number / Customer ID: 4839201746
Customer: Abebe Kebede
Balance: ETB 250.00
Temporary customer password: (chosen by the administrator)

Transaction history
Opening | ETB 250.00 | Balance after ETB 250.00

Customer dashboard
Account number / Customer ID: 4839201746
Available balance: ETB 250.00

Transfer complete
Sent: ETB 25.00
To: Almaz Bekele (4839201747)
Your new balance: ETB 225.00
```

The account number above is an illustration; each account gets a randomly generated number.

## 15. Possible presentation and viva questions

**1. What problem does this project solve?**  
It demonstrates how customer accounts and basic transactions can be entered, searched, updated, and saved in a local database through a simple desktop interface.

**2. Why did you choose SQLite?**  
SQLite is included with Python, stores data in a file, and does not require setting up a separate database server.

**3. What is the role of Tkinter?**  
Tkinter builds the desktop windows, forms, buttons, dialogs, and tables.

**4. How is account-number uniqueness enforced?**  
The program generates a random ten-digit number, and the database primary-key constraint rejects duplicates.

**5. Why store money as integer cents?**  
Binary floating-point numbers can represent some decimal fractions imprecisely. Storing cents as whole integers keeps addition and subtraction exact for this currency format.

**6. How do you prevent a customer from withdrawing too much?**  
The database operation compares the requested amount in cents with the current account balance before subtracting it.

**7. What does a database transaction do here?**  
It ensures that updating the account balance and inserting the corresponding history row both succeed together or neither is saved.

**8. How is a password stored?**  
The program stores a salted PBKDF2-HMAC-SHA256 hash rather than plain-text password characters.

**9. What is the Customer ID?**
The Customer ID is the same ten-digit number as the account number. Customers use this one number to sign in and to receive transfers.

**10. How does one customer transfer money to another?**
The sender enters the recipient's Customer ID, checks the recipient's name, enters an amount, and confirms. The program checks the balance and updates both accounts and both histories in one database transaction.

**11. How does a customer sign in?**
The administrator chooses a temporary password when creating the account, then gives the Customer ID and password to the customer privately outside the app. The customer signs in and changes that password before using their dashboard.

**12. What can a customer see and do?**
The customer dashboard shows that customer's balance and transaction history, allows password changes, and supports transfers to another active account. Cash deposits and withdrawals remain administrator-managed.

**13. What happens when an account is closed?**
It becomes inactive and disappears from the active account list, while the database retains the account and transaction records. The customer can no longer sign in or receive transfers.

**14. What is encapsulation in your project?**
Banking and SQL operations are grouped behind methods on `BankDatabase`, while `BankManagementApp` handles the interface and calls those methods.

**15. Why did you use `try` and `except`?**
They let the program show understandable validation errors, for example when an amount is invalid or a withdrawal exceeds the balance.

**16. How would you improve this project for real-world use?**
It would need a security review, authorization and roles, encrypted storage and transport, backups, audit controls, monitoring, recovery procedures, and professional compliance review. The current program is a classroom demonstration only.

## 16. Conclusion

The project demonstrates the main parts of a small database-backed desktop application: a graphical interface, reusable classes, validated inputs, persistent SQLite records, and automated tests. It supports the requested account and transaction workflows while using integer cents, password hashing, and atomic database updates to make the demonstration more reliable. It provides a solid foundation for learning Python application development, but it is not suitable for real banking use.
