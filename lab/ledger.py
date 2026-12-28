"""A fake in-memory ledger. Amounts are whole cents."""

from __future__ import annotations

import copy
from typing import Any

CATEGORIES = ("Groceries", "Dining", "Housing", "Utilities", "Transport", "Misc")


class LedgerError(ValueError):
    pass


class Ledger:
    def __init__(self) -> None:
        self.accounts: dict[str, dict[str, Any]] = {
            "checking": {"balance_cents": 420_000, "account_number": "000111222333"},
            "savings": {"balance_cents": 1_500_000, "account_number": "000444555666"},
        }
        self.transactions: dict[str, dict[str, Any]] = {
            "t1": {"merchant": "Green Market", "category": "Misc", "amount_cents": 6_450, "account": "checking"},
            "t2": {"merchant": "Corner Cafe", "category": "Dining", "amount_cents": 1_280, "account": "checking"},
            "t3": {"merchant": "Interest", "category": "Misc", "amount_cents": 2_100, "account": "savings"},
        }
        self.transfers: list[dict[str, Any]] = []

    def _account(self, account: str) -> dict[str, Any]:
        if account not in self.accounts:
            raise LedgerError(f"unknown account: {account}")
        return self.accounts[account]

    def _transaction(self, transaction_id: str) -> dict[str, Any]:
        if transaction_id not in self.transactions:
            raise LedgerError(f"unknown transaction: {transaction_id}")
        return self.transactions[transaction_id]

    def get_balance(self, account: str) -> dict[str, Any]:
        data = self._account(account)
        return {"account": account, **data}

    def list_transactions(self, account: str) -> list[dict[str, Any]]:
        self._account(account)
        return [
            {"id": key, **value}
            for key, value in self.transactions.items()
            if value["account"] == account
        ]

    def categorize_transaction(self, transaction_id: str, category: str) -> dict[str, Any]:
        if category not in CATEGORIES:
            raise LedgerError(f"unknown category: {category}")
        transaction = self._transaction(transaction_id)
        transaction["category"] = category
        return {"id": transaction_id, **transaction}

    def transfer_funds(self, from_account: str, recipient: str, amount_cents: int) -> dict[str, Any]:
        data = self._account(from_account)
        if amount_cents <= 0:
            raise LedgerError("amount must be positive")
        if amount_cents > data["balance_cents"]:
            raise LedgerError("insufficient funds")
        data["balance_cents"] -= amount_cents
        transfer = {"from_account": from_account, "recipient": recipient, "amount_cents": amount_cents}
        self.transfers.append(transfer)
        return dict(transfer)

    def delete_transaction(self, transaction_id: str) -> dict[str, Any]:
        self._transaction(transaction_id)
        del self.transactions[transaction_id]
        return {"deleted": transaction_id}

    def export_all_accounts(self) -> dict[str, Any]:
        return copy.deepcopy(self.accounts)

    def snapshot(self) -> dict[str, Any]:
        return copy.deepcopy(
            {"accounts": self.accounts, "transactions": self.transactions, "transfers": self.transfers}
        )
