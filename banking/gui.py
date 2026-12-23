"""Tkinter interface for the Bank Management System."""

import tkinter as tk
from tkinter import messagebox, simpledialog, ttk

from banking.database import Account, BankDatabase, Transaction
from banking.money import format_etb, to_cents


class BankManagementApp:
    """Build the login screen and the administrator banking dashboard."""

    BLUE = "#145DA0"
    DARK_BLUE = "#0B2545"
    LIGHT_BLUE = "#EAF3FB"
    WHITE = "#FFFFFF"
    TEXT = "#183153"

    def __init__(self, root: tk.Tk, database: BankDatabase) -> None:
        self.root = root
        self.database = database
        self.root.title("Haramaya Community Bank | Management System")
        self.root.geometry("1120x740")
        self.root.minsize(900, 620)
        self.root.configure(bg=self.LIGHT_BLUE)
        self._configure_style()
        self._show_login()

    def _configure_style(self) -> None:
        style = ttk.Style(self.root)
        style.theme_use("clam")
        style.configure(
            "Treeview",
            background=self.WHITE,
            fieldbackground=self.WHITE,
            foreground=self.TEXT,
            rowheight=30,
            font=("Segoe UI", 10),
        )
        style.configure(
            "Treeview.Heading",
            background=self.LIGHT_BLUE,
            foreground=self.DARK_BLUE,
            font=("Segoe UI", 10, "bold"),
        )
        style.configure("TNotebook.Tab", padding=(16, 9), font=("Segoe UI", 10))
        style.configure("Primary.TButton", padding=(12, 8), font=("Segoe UI", 10, "bold"))

    def _show_login(self) -> None:
        self._clear_window()
        page = tk.Frame(self.root, bg=self.LIGHT_BLUE)
        page.pack(fill="both", expand=True)
        card = tk.Frame(page, bg=self.WHITE, padx=44, pady=38, highlightthickness=1,
                        highlightbackground="#D5E3F0")
        card.place(relx=0.5, rely=0.48, anchor="center")

        tk.Label(
            card, text="HARAMAYA COMMUNITY BANK", bg=self.WHITE, fg=self.BLUE,
            font=("Segoe UI", 11, "bold"),
        ).pack(pady=(0, 8))
        tk.Label(
            card, text="Administrator sign in", bg=self.WHITE, fg=self.DARK_BLUE,
            font=("Segoe UI", 22, "bold"),
        ).pack(pady=(0, 8))
        tk.Label(
            card, text="Sign in to manage customer accounts and transactions.",
            bg=self.WHITE, fg="#61758A", font=("Segoe UI", 10),
        ).pack(pady=(0, 24))

        tk.Label(card, text="Username", bg=self.WHITE, fg=self.TEXT,
                 font=("Segoe UI", 10, "bold")).pack(anchor="w")
        self.username_entry = ttk.Entry(card, width=38)
        self.username_entry.pack(pady=(5, 15), ipady=5)

        tk.Label(card, text="Password", bg=self.WHITE, fg=self.TEXT,
                 font=("Segoe UI", 10, "bold")).pack(anchor="w")
        self.password_entry = ttk.Entry(card, width=38, show="*")
        self.password_entry.pack(pady=(5, 20), ipady=5)
        self.password_entry.bind("<Return>", lambda _event: self._login())

        ttk.Button(card, text="Sign in", style="Primary.TButton",
                   command=self._login).pack(fill="x")
        tk.Label(
            card, text="For the first run, see README.md for demo credentials.",
            bg=self.WHITE, fg="#718096", font=("Segoe UI", 9),
        ).pack(pady=(18, 0))
        ttk.Button(
            card, text="Customer sign in",
            command=self._show_customer_login,
        ).pack(fill="x", pady=(14, 0))
        self.username_entry.focus_set()

    def _login(self) -> None:
        if self.database.authenticate(
            self.username_entry.get(), self.password_entry.get()
        ):
            self._show_dashboard(self.username_entry.get().strip())
        else:
            messagebox.showerror(
                "Sign-in failed", "The username or password is incorrect.",
                parent=self.root,
            )
            self.password_entry.delete(0, "end")
            self.password_entry.focus_set()

    def _show_customer_login(self) -> None:
        self._clear_window()
        page = tk.Frame(self.root, bg=self.LIGHT_BLUE)
        page.pack(fill="both", expand=True)
        card = tk.Frame(
            page, bg=self.WHITE, padx=44, pady=38, highlightthickness=1,
            highlightbackground="#D5E3F0",
        )
        card.place(relx=0.5, rely=0.48, anchor="center")
        tk.Label(
            card, text="HARAMAYA COMMUNITY BANK", bg=self.WHITE, fg=self.BLUE,
            font=("Segoe UI", 11, "bold"),
        ).pack(pady=(0, 8))
        tk.Label(
            card, text="Customer sign in", bg=self.WHITE, fg=self.DARK_BLUE,
            font=("Segoe UI", 22, "bold"),
        ).pack(pady=(0, 8))
        tk.Label(
            card,
            text="Enter the account number shown by the administrator and your "
                 "temporary password.",
            bg=self.WHITE, fg="#61758A", font=("Segoe UI", 10),
            wraplength=330,
        ).pack(pady=(0, 24))

        tk.Label(card, text="Account number / Customer ID", bg=self.WHITE, fg=self.TEXT,
                 font=("Segoe UI", 10, "bold")).pack(anchor="w")
        self.customer_id_entry = ttk.Entry(card, width=38)
        self.customer_id_entry.pack(pady=(5, 15), ipady=5)
        tk.Label(card, text="Password", bg=self.WHITE, fg=self.TEXT,
                 font=("Segoe UI", 10, "bold")).pack(anchor="w")
        self.customer_password_entry = ttk.Entry(card, width=38, show="*")
        self.customer_password_entry.pack(pady=(5, 20), ipady=5)
        self.customer_password_entry.bind(
            "<Return>", lambda _event: self._customer_login()
        )
        ttk.Button(
            card, text="Sign in", style="Primary.TButton",
            command=self._customer_login,
        ).pack(fill="x")
        ttk.Button(
            card, text="Administrator sign in", command=self._show_login,
        ).pack(fill="x", pady=(12, 0))
        self.customer_id_entry.focus_set()

    def _customer_login(self) -> None:
        customer_id = self.customer_id_entry.get().strip()
        password = self.customer_password_entry.get()
        account = self.database.authenticate_customer(customer_id, password)
        if account is None:
            messagebox.showerror(
                "Sign-in failed",
                "The Customer ID or password is incorrect, or the account is closed.",
                parent=self.root,
            )
            self.customer_password_entry.delete(0, "end")
            self.customer_password_entry.focus_set()
            return

        if account.must_change_password:
            if not self._change_customer_password(account.account_number):
                return
            account = self.database.get_account(account.account_number)
            if account is None:
                messagebox.showerror(
                    "Account unavailable", "This account is no longer active.",
                    parent=self.root,
                )
                self._show_customer_login()
                return
        self._show_customer_dashboard(account)

    def _show_customer_dashboard(self, account: Account) -> None:
        self._clear_window()
        self.customer_account = account
        header = tk.Frame(self.root, bg=self.DARK_BLUE, padx=24, pady=16)
        header.pack(fill="x")
        title_block = tk.Frame(header, bg=self.DARK_BLUE)
        title_block.pack(side="left")
        tk.Label(
            title_block, text="HARAMAYA COMMUNITY BANK", bg=self.DARK_BLUE,
            fg="#B8D8F4", font=("Segoe UI", 9, "bold"),
        ).pack(anchor="w")
        tk.Label(
            title_block, text="Customer dashboard", bg=self.DARK_BLUE,
            fg=self.WHITE, font=("Segoe UI", 20, "bold"),
        ).pack(anchor="w")
        ttk.Button(
            header, text="Log out", command=self._show_customer_login,
        ).pack(side="right", pady=6)

        body = tk.Frame(self.root, bg=self.LIGHT_BLUE, padx=22, pady=18)
        body.pack(fill="both", expand=True)
        tk.Label(
            body, text=f"Welcome, {account.full_name}", bg=self.LIGHT_BLUE,
            fg=self.DARK_BLUE, font=("Segoe UI", 17, "bold"),
        ).pack(anchor="w", pady=(0, 4))
        tk.Label(
            body,
            text=f"Account number / Customer ID: {account.account_number}",
            bg=self.LIGHT_BLUE, fg="#61758A", font=("Segoe UI", 10),
        ).pack(anchor="w", pady=(0, 14))

        card = tk.Frame(
            body, bg=self.WHITE, padx=18, pady=12, highlightthickness=1,
            highlightbackground="#D5E3F0",
        )
        card.pack(fill="x", pady=(0, 14))
        tk.Label(
            card, text="AVAILABLE BALANCE", bg=self.WHITE, fg="#64788C",
            font=("Segoe UI", 9, "bold"),
        ).pack(anchor="w")
        self.customer_balance_label = tk.Label(
            card, text=format_etb(account.balance_cents), bg=self.WHITE,
            fg=self.DARK_BLUE, font=("Segoe UI", 23, "bold"),
        )
        self.customer_balance_label.pack(anchor="w", pady=(4, 0))

        actions = tk.Frame(body, bg=self.LIGHT_BLUE)
        actions.pack(fill="x", pady=(0, 12))
        ttk.Button(
            actions, text="Refresh account", command=self._refresh_customer_dashboard,
        ).pack(side="left")
        ttk.Button(
            actions, text="Change password",
            command=lambda: self._change_customer_password(account.account_number),
        ).pack(side="left", padx=(8, 0))
        ttk.Button(
            actions, text="Transfer money", style="Primary.TButton",
            command=self._transfer_money,
        ).pack(side="left", padx=(8, 0))
        tk.Label(
            actions, text="For cash deposits or withdrawals, contact the bank administrator.",
            bg=self.LIGHT_BLUE, fg="#61758A", font=("Segoe UI", 9),
        ).pack(side="right")

        tk.Label(
            body, text="Your transaction history", bg=self.WHITE, fg=self.DARK_BLUE,
            font=("Segoe UI", 12, "bold"), padx=12, pady=10,
        ).pack(fill="x")
        columns = ("id", "type", "amount", "balance", "date")
        self.customer_transactions_tree = ttk.Treeview(
            body, columns=columns, show="headings", selectmode="none",
        )
        headings = {
            "id": ("ID", 70),
            "type": ("Type", 260),
            "amount": ("Amount (ETB)", 170),
            "balance": ("Balance after (ETB)", 200),
            "date": ("Date and time", 230),
        }
        for column, (heading, width) in headings.items():
            self.customer_transactions_tree.heading(column, text=heading)
            self.customer_transactions_tree.column(
                column, width=width, minwidth=65, anchor="w"
            )
        self.customer_transactions_tree.pack(fill="both", expand=True)
        self._refresh_customer_dashboard()

    def _refresh_customer_dashboard(self) -> None:
        account = self.database.get_account(self.customer_account.account_number)
        if account is None:
            messagebox.showerror(
                "Account unavailable", "This account is no longer active.",
                parent=self.root,
            )
            self._show_customer_login()
            return
        self.customer_account = account
        self.customer_balance_label.config(text=format_etb(account.balance_cents))
        for item in self.customer_transactions_tree.get_children():
            self.customer_transactions_tree.delete(item)
        for transaction in self.database.list_transactions(account.account_number):
            self.customer_transactions_tree.insert(
                "", "end", values=(
                    transaction.transaction_id,
                    self._transaction_type_label(transaction),
                    format_etb(transaction.amount_cents),
                    format_etb(transaction.balance_after_cents),
                    transaction.created_at.replace("T", " "),
                )
            )

    @staticmethod
    def _transaction_type_label(transaction: Transaction) -> str:
        if transaction.related_account_number:
            if transaction.transaction_type == "withdrawal":
                return f"Transfer sent to {transaction.related_account_number}"
            if transaction.transaction_type == "deposit":
                return f"Transfer received from {transaction.related_account_number}"
        return transaction.transaction_type.title()

    def _transfer_money(self) -> None:
        sender = self.database.get_account(self.customer_account.account_number)
        if sender is None:
            messagebox.showerror(
                "Account unavailable", "Your account is no longer active.",
                parent=self.root,
            )
            self._show_customer_login()
            return

        recipient_id = simpledialog.askstring(
            "Transfer money",
            "Enter the recipient's Customer ID:",
            parent=self.root,
        )
        if recipient_id is None:
            return
        recipient = self.database.get_account_by_customer_id(recipient_id)
        if recipient is None:
            messagebox.showerror(
                "Recipient not found",
                "No active account was found for that Customer ID.",
                parent=self.root,
            )
            return
        if recipient.account_number == sender.account_number:
            messagebox.showerror(
                "Invalid recipient", "You cannot transfer money to yourself.",
                parent=self.root,
            )
            return

        amount = simpledialog.askstring(
            "Transfer money",
            f"Recipient: {recipient.full_name} ({recipient.customer_id})\n"
            "Enter the amount in Ethiopian Birr:",
            parent=self.root,
        )
        if amount is None:
            return
        try:
            amount_cents = to_cents(amount)
        except ValueError as error:
            messagebox.showerror("Invalid transfer amount", str(error), parent=self.root)
            return
        if not messagebox.askyesno(
            "Confirm transfer",
            f"Send {format_etb(amount_cents)} to {recipient.full_name} "
            f"({recipient.customer_id})?",
            parent=self.root,
        ):
            return

        try:
            updated_sender, updated_recipient = self.database.transfer(
                sender.account_number, recipient.customer_id, amount
            )
        except ValueError as error:
            messagebox.showerror("Transfer failed", str(error), parent=self.root)
            self._refresh_customer_dashboard()
            return

        self.customer_account = updated_sender
        self._refresh_customer_dashboard()
        messagebox.showinfo(
            "Transfer complete",
            f"Sent: {format_etb(amount_cents)}\n"
            f"To: {updated_recipient.full_name} ({updated_recipient.customer_id})\n"
            f"Your new balance: {format_etb(updated_sender.balance_cents)}",
            parent=self.root,
        )

    def _change_customer_password(self, account_number: str) -> bool:
        dialog = tk.Toplevel(self.root)
        dialog.title("Change customer password")
        dialog.transient(self.root)
        dialog.grab_set()
        dialog.resizable(False, False)
        panel = tk.Frame(dialog, bg=self.WHITE, padx=22, pady=18)
        panel.pack(fill="both", expand=True)

        entries: dict[str, ttk.Entry] = {}
        for key, label in (
            ("current", "Current or temporary password"),
            ("new", "New password (at least 8 characters)"),
            ("confirm", "Confirm new password"),
        ):
            tk.Label(
                panel, text=label, bg=self.WHITE, fg=self.TEXT,
                font=("Segoe UI", 10, "bold"),
            ).pack(anchor="w", pady=(8, 3))
            entry = ttk.Entry(panel, width=42, show="*")
            entry.pack(fill="x", ipady=4)
            entries[key] = entry

        result = [False]

        def save() -> None:
            if entries["new"].get() != entries["confirm"].get():
                messagebox.showerror(
                    "Passwords do not match",
                    "Enter the same new password in both fields.",
                    parent=dialog,
                )
                return
            try:
                self.database.change_customer_password(
                    account_number,
                    entries["current"].get(),
                    entries["new"].get(),
                )
            except ValueError as error:
                messagebox.showerror(
                    "Could not change password", str(error), parent=dialog,
                )
                return
            result[0] = True
            dialog.destroy()
            messagebox.showinfo(
                "Password changed", "Your customer password has been updated.",
                parent=self.root,
            )

        buttons = tk.Frame(panel, bg=self.WHITE)
        buttons.pack(fill="x", pady=(18, 0))
        ttk.Button(buttons, text="Cancel", command=dialog.destroy).pack(side="right")
        ttk.Button(
            buttons, text="Save password", style="Primary.TButton", command=save,
        ).pack(side="right", padx=(0, 8))
        entries["current"].focus_set()
        dialog.bind("<Return>", lambda _event: save())
        self.root.wait_window(dialog)
        return result[0]

    def _show_dashboard(self, username: str) -> None:
        self._clear_window()
        self.username = username
        header = tk.Frame(self.root, bg=self.DARK_BLUE, padx=24, pady=16)
        header.pack(fill="x")
        title_block = tk.Frame(header, bg=self.DARK_BLUE)
        title_block.pack(side="left")
        tk.Label(title_block, text="HARAMAYA COMMUNITY BANK", bg=self.DARK_BLUE,
                 fg="#B8D8F4", font=("Segoe UI", 9, "bold")).pack(anchor="w")
        tk.Label(title_block, text="Bank Management System", bg=self.DARK_BLUE,
                 fg=self.WHITE, font=("Segoe UI", 20, "bold")).pack(anchor="w")
        ttk.Button(header, text=f"Log out  ({username})",
                   command=self._show_login).pack(side="right", pady=6)

        body = tk.Frame(self.root, bg=self.LIGHT_BLUE, padx=22, pady=18)
        body.pack(fill="both", expand=True)

        summary = tk.Frame(body, bg=self.LIGHT_BLUE)
        summary.pack(fill="x", pady=(0, 16))
        self.account_count_label = self._summary_card(
            summary, "ACTIVE ACCOUNTS", "0"
        )
        self.total_balance_label = self._summary_card(
            summary, "TOTAL CUSTOMER BALANCE", format_etb(0)
        )

        self.tabs = ttk.Notebook(body)
        self.tabs.pack(fill="both", expand=True)
        self.accounts_tab = tk.Frame(self.tabs, bg=self.WHITE, padx=16, pady=14)
        self.transactions_tab = tk.Frame(self.tabs, bg=self.WHITE, padx=16, pady=14)
        self.tabs.add(self.accounts_tab, text="  Customers & Accounts  ")
        self.tabs.add(self.transactions_tab, text="  Transaction History  ")
        self._build_accounts_tab()
        self._build_transactions_tab()
        self._refresh_all()

    def _summary_card(self, parent: tk.Frame, title: str, value: str) -> tk.Label:
        card = tk.Frame(parent, bg=self.WHITE, padx=18, pady=12,
                        highlightthickness=1, highlightbackground="#D5E3F0")
        card.pack(side="left", fill="x", expand=True, padx=(0, 12))
        tk.Label(card, text=title, bg=self.WHITE, fg="#64788C",
                 font=("Segoe UI", 9, "bold")).pack(anchor="w")
        label = tk.Label(card, text=value, bg=self.WHITE, fg=self.DARK_BLUE,
                         font=("Segoe UI", 19, "bold"))
        label.pack(anchor="w", pady=(4, 0))
        return label

    def _build_accounts_tab(self) -> None:
        toolbar = tk.Frame(self.accounts_tab, bg=self.WHITE)
        toolbar.pack(fill="x", pady=(0, 12))
        ttk.Button(toolbar, text="＋ New account", style="Primary.TButton",
                   command=self._new_account).pack(side="left", padx=(0, 7))
        ttk.Button(toolbar, text="Deposit", command=lambda: self._money_action("deposit")
                   ).pack(side="left", padx=4)
        ttk.Button(toolbar, text="Withdraw",
                   command=lambda: self._money_action("withdraw")).pack(side="left", padx=4)
        ttk.Button(toolbar, text="Check balance",
                   command=self._check_balance).pack(side="left", padx=4)
        ttk.Button(toolbar, text="Update customer",
                   command=self._update_account).pack(side="left", padx=4)
        ttk.Button(toolbar, text="Close account",
                   command=self._close_account).pack(side="left", padx=4)
        ttk.Button(
            toolbar, text="Reset customer password",
            command=self._reset_customer_password,
        ).pack(side="left", padx=4)

        search_row = tk.Frame(self.accounts_tab, bg=self.WHITE)
        search_row.pack(fill="x", pady=(0, 9))
        tk.Label(search_row, text="Search by name, phone, account number, or Customer ID:",
                 bg=self.WHITE, fg=self.TEXT).pack(side="left", padx=(0, 8))
        self.search_entry = ttk.Entry(search_row)
        self.search_entry.pack(side="left", fill="x", expand=True)
        self.search_entry.bind("<KeyRelease>", lambda _event: self._refresh_accounts())
        ttk.Button(search_row, text="Clear",
                   command=self._clear_search).pack(side="left", padx=(8, 0))

        columns = (
            "account", "name", "phone", "address", "balance", "created"
        )
        self.accounts_tree = ttk.Treeview(
            self.accounts_tab, columns=columns, show="headings", selectmode="browse"
        )
        headings = {
            "account": ("Account number / Customer ID", 210),
            "name": ("Customer name", 180),
            "phone": ("Phone", 125),
            "address": ("Address", 170),
            "balance": ("Balance (ETB)", 145),
            "created": ("Opened", 155),
        }
        for column, (heading, width) in headings.items():
            self.accounts_tree.heading(column, text=heading)
            self.accounts_tree.column(column, width=width, minwidth=80, anchor="w")
        self.accounts_tree.pack(fill="both", expand=True)
        self.accounts_tree.bind("<Double-1>", lambda _event: self._check_balance())

    def _build_transactions_tab(self) -> None:
        top = tk.Frame(self.transactions_tab, bg=self.WHITE)
        top.pack(fill="x", pady=(0, 12))
        tk.Label(top, text="Recent transactions (latest 500)",
                 bg=self.WHITE, fg=self.DARK_BLUE,
                 font=("Segoe UI", 12, "bold")).pack(side="left")
        ttk.Button(top, text="Refresh", command=self._refresh_transactions
                   ).pack(side="right")
        columns = ("id", "account", "customer", "type", "amount", "balance", "date")
        self.transactions_tree = ttk.Treeview(
            self.transactions_tab, columns=columns, show="headings"
        )
        headings = {
            "id": ("ID", 60),
            "account": ("Account number", 145),
            "customer": ("Customer", 175),
            "type": ("Type", 260),
            "amount": ("Amount (ETB)", 130),
            "balance": ("Balance after (ETB)", 150),
            "date": ("Date and time", 175),
        }
        for column, (heading, width) in headings.items():
            self.transactions_tree.heading(column, text=heading)
            self.transactions_tree.column(column, width=width, minwidth=65, anchor="w")
        self.transactions_tree.pack(fill="both", expand=True)

    def _refresh_all(self) -> None:
        self._refresh_accounts()
        self._refresh_transactions()
        count, total_cents = self.database.summary()
        self.account_count_label.config(text=str(count))
        self.total_balance_label.config(text=format_etb(total_cents))

    def _refresh_accounts(self) -> None:
        if not hasattr(self, "accounts_tree"):
            return
        for item in self.accounts_tree.get_children():
            self.accounts_tree.delete(item)
        search = self.search_entry.get() if hasattr(self, "search_entry") else ""
        for account in self.database.list_accounts(search):
            self.accounts_tree.insert(
                "", "end", values=(
                    account.account_number,
                    account.full_name, account.phone, account.address,
                    format_etb(account.balance_cents),
                    account.created_at.replace("T", " "),
                )
            )

    def _refresh_transactions(self) -> None:
        if not hasattr(self, "transactions_tree"):
            return
        for item in self.transactions_tree.get_children():
            self.transactions_tree.delete(item)
        for transaction in self.database.list_transactions():
            self.transactions_tree.insert(
                "", "end", values=(
                    transaction.transaction_id, transaction.account_number,
                    transaction.customer_name,
                    self._transaction_type_label(transaction),
                    format_etb(transaction.amount_cents),
                    format_etb(transaction.balance_after_cents),
                    transaction.created_at.replace("T", " "),
                )
            )

    def _clear_search(self) -> None:
        self.search_entry.delete(0, "end")
        self._refresh_accounts()

    def _selected_account(self) -> Account | None:
        selection = self.accounts_tree.selection()
        if not selection:
            messagebox.showwarning(
                "Select an account", "Select a customer row first.", parent=self.root
            )
            return None
        account_number = self.accounts_tree.item(selection[0], "values")[0]
        account = self.database.get_account(account_number)
        if account is None:
            messagebox.showerror(
                "Account unavailable", "This account is no longer active.",
                parent=self.root,
            )
        return account

    def _account_form(
        self,
        title: str,
        initial: tuple[str, str, str, str, str] = ("", "", "", "0", ""),
        *,
        include_balance: bool,
    ) -> tuple[str, str, str, str, str] | None:
        dialog = tk.Toplevel(self.root)
        dialog.title(title)
        dialog.transient(self.root)
        dialog.grab_set()
        dialog.resizable(False, False)
        panel = tk.Frame(dialog, bg=self.WHITE, padx=22, pady=18)
        panel.pack(fill="both", expand=True)
        labels = [("Customer name", initial[0]), ("Phone number", initial[1]),
                  ("Address", initial[2])]
        if include_balance:
            labels.append(("Opening balance (ETB)", initial[3]))
        entries: list[ttk.Entry] = []
        for label, value in labels:
            tk.Label(panel, text=label, bg=self.WHITE, fg=self.TEXT,
                     font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(8, 3))
            entry = ttk.Entry(panel, width=42)
            entry.insert(0, value)
            entry.pack(fill="x", ipady=4)
            entries.append(entry)
        if include_balance:
            for label, value in (
                ("Temporary customer password (at least 8 characters)", initial[4]),
                ("Confirm temporary password", initial[4]),
            ):
                tk.Label(
                    panel, text=label, bg=self.WHITE, fg=self.TEXT,
                    font=("Segoe UI", 10, "bold"),
                ).pack(anchor="w", pady=(8, 3))
                entry = ttk.Entry(panel, width=42, show="*")
                entry.insert(0, value)
                entry.pack(fill="x", ipady=4)
                entries.append(entry)

        result: list[tuple[str, str, str, str, str] | None] = [None]

        def save() -> None:
            values = [entry.get() for entry in entries]
            if include_balance:
                if values[4] != values[5]:
                    messagebox.showerror(
                        "Passwords do not match",
                        "Enter the same temporary password in both fields.",
                        parent=dialog,
                    )
                    return
                if not 8 <= len(values[4]) <= 128:
                    messagebox.showerror(
                        "Invalid password",
                        "The temporary password must be 8 to 128 characters.",
                        parent=dialog,
                    )
                    return
            result[0] = (
                values[0],
                values[1],
                values[2],
                values[3] if include_balance else "0",
                values[4] if include_balance else "",
            )
            dialog.destroy()

        buttons = tk.Frame(panel, bg=self.WHITE)
        buttons.pack(fill="x", pady=(18, 0))
        ttk.Button(buttons, text="Cancel", command=dialog.destroy).pack(side="right")
        ttk.Button(buttons, text="Save", style="Primary.TButton",
                   command=save).pack(side="right", padx=(0, 8))
        entries[0].focus_set()
        dialog.bind("<Return>", lambda _event: save())
        self.root.wait_window(dialog)
        return result[0]

    def _new_account(self) -> None:
        values = self._account_form("Create a bank account", include_balance=True)
        if values is None:
            return
        try:
            setup = self.database.create_account(*values)
        except (ValueError, RuntimeError) as error:
            messagebox.showerror("Could not create account", str(error), parent=self.root)
            return
        self._refresh_all()
        account = setup.account
        messagebox.showinfo(
            "Account created",
            f"Account number / Customer ID: {account.account_number}\n"
            f"Customer: {account.full_name}\n"
            f"Balance: {format_etb(account.balance_cents)}\n\n"
            f"Temporary customer password: {setup.temporary_password}\n\n"
            "Give the account number and password to the customer privately "
            "outside the app. They must change it at first sign-in.",
            parent=self.root,
        )

    def _update_account(self) -> None:
        account = self._selected_account()
        if account is None:
            return
        values = self._account_form(
            "Update customer information",
            (account.full_name, account.phone, account.address, "0"),
            include_balance=False,
        )
        if values is None:
            return
        try:
            self.database.update_account(account.account_number, *values[:3])
        except ValueError as error:
            messagebox.showerror("Could not update customer", str(error), parent=self.root)
            return
        self._refresh_all()

    def _reset_customer_password(self) -> None:
        account = self._selected_account()
        if account is None:
            return
        if not messagebox.askyesno(
            "Reset customer password",
            f"Set a new temporary password for {account.full_name}?\n"
            "Their current password will stop working.",
            parent=self.root,
        ):
            return
        temporary_password = simpledialog.askstring(
            "Set temporary password",
            "Enter a temporary password (8 to 128 characters):",
            parent=self.root,
            show="*",
        )
        if temporary_password is None:
            return
        confirmation = simpledialog.askstring(
            "Confirm temporary password",
            "Enter the same temporary password again:",
            parent=self.root,
            show="*",
        )
        if confirmation is None:
            return
        if temporary_password != confirmation:
            messagebox.showerror(
                "Passwords do not match",
                "The temporary passwords were different. No password was changed.",
                parent=self.root,
            )
            return
        try:
            temporary_password = self.database.reset_customer_password(
                account.account_number, temporary_password
            )
        except ValueError as error:
            messagebox.showerror(
                "Could not reset password", str(error), parent=self.root,
            )
            return
        messagebox.showinfo(
            "One-time password",
            f"Account number / Customer ID: {account.account_number}\n"
            f"Temporary password: {temporary_password}\n\n"
            "Give this password to the customer privately outside the app. "
            "They must change it at their next sign-in.",
            parent=self.root,
        )

    def _money_action(self, action: str) -> None:
        account = self._selected_account()
        if account is None:
            return
        amount = simpledialog.askstring(
            action.title(),
            f"Enter the {action} amount in Ethiopian Birr:",
            parent=self.root,
        )
        if amount is None:
            return
        try:
            updated = (
                self.database.deposit(account.account_number, amount)
                if action == "deposit"
                else self.database.withdraw(account.account_number, amount)
            )
        except ValueError as error:
            messagebox.showerror(f"Could not {action}", str(error), parent=self.root)
            return
        self._refresh_all()
        messagebox.showinfo(
            f"{action.title()} complete",
            f"New balance: {format_etb(updated.balance_cents)}",
            parent=self.root,
        )

    def _check_balance(self) -> None:
        account = self._selected_account()
        if account is not None:
            messagebox.showinfo(
                "Account balance",
                f"{account.full_name}\nAccount: {account.account_number}\n"
                f"Available balance: {format_etb(account.balance_cents)}",
                parent=self.root,
            )

    def _close_account(self) -> None:
        account = self._selected_account()
        if account is None:
            return
        if not messagebox.askyesno(
            "Close account",
            f"Close the account for {account.full_name}?\n"
            "It will be removed from active customers; its transaction history "
            "will be retained.",
            parent=self.root,
        ):
            return
        try:
            self.database.close_account(account.account_number)
        except ValueError as error:
            messagebox.showerror("Could not close account", str(error), parent=self.root)
            return
        self._refresh_all()

    def _clear_window(self) -> None:
        for child in self.root.winfo_children():
            child.destroy()


def run_app(database: BankDatabase) -> None:
    """Start the desktop application."""
    root = tk.Tk()
    BankManagementApp(root, database)
    root.mainloop()
