"""Testes de integração do fluxo principal do SmartBank."""
import os
import sqlite3
import tempfile
import unittest

from app import app, init_db


class BankingFlowTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database = os.path.join(self.temp_dir.name, "test-smartbank.db")
        app.config.update(
            TESTING=True,
            WTF_CSRF_ENABLED=False,
            SECRET_KEY="test-only-secret",
            DATABASE=self.database,
        )
        self.client = app.test_client()

    def tearDown(self):
        # Drop the test client before removing its temporary SQLite database.
        self.client = None
        import gc
        gc.collect()
        self.temp_dir.cleanup()

    def register(self, name, email):
        return self.client.post(
            "/register",
            data={"name": name, "email": email, "password": "test-password-123"},
        )

    def rows(self, sql, params=()):
        # sqlite3.Connection's context manager commits/rolls back but does not
        # close the connection. Close it explicitly so Windows can remove the
        # temporary database during tearDown.
        connection = sqlite3.connect(self.database)
        try:
            return connection.execute(sql, params).fetchall()
        finally:
            connection.close()


    def test_health_endpoint_initializes_database(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), {"status": "ok"})
        tables = self.rows(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='accounts'"
        )
        self.assertEqual(tables, [("accounts",)])

    def test_registration_creates_user_and_account(self):
        response = self.register("Cliente Um", "one@example.com")
        self.assertEqual(response.status_code, 302)
        users = self.rows("SELECT id, email FROM users")
        accounts = self.rows("SELECT number, balance FROM accounts")
        self.assertEqual(len(users), 1)
        self.assertEqual(accounts, [("SB00000001", 0)])

    def test_deposit_and_withdrawal_update_balance(self):
        self.register("Cliente Um", "one@example.com")
        deposit = self.client.post(
            "/transaction/deposit", data={"amount": "1.234,56"}
        )
        self.assertEqual(deposit.status_code, 302)
        withdrawal = self.client.post(
            "/transaction/withdrawal", data={"amount": "234,56"}
        )
        self.assertEqual(withdrawal.status_code, 302)
        accounts = self.rows("SELECT balance FROM accounts")
        self.assertEqual(accounts, [(100000,)])

    def test_insufficient_withdrawal_does_not_change_balance(self):
        self.register("Cliente Um", "one@example.com")
        self.client.post("/transaction/deposit", data={"amount": "10,00"})
        self.client.post("/transaction/withdrawal", data={"amount": "11,00"})
        accounts = self.rows("SELECT balance FROM accounts")
        transactions = self.rows("SELECT kind, amount FROM transactions ORDER BY id")
        self.assertEqual(accounts, [(1000,)])
        self.assertEqual(transactions, [("deposit", 1000)])

    def test_transfer_updates_both_accounts_and_ledgers(self):
        self.register("Cliente Um", "one@example.com")
        self.client.post("/transaction/deposit", data={"amount": "25,00"})
        self.client.post("/logout")
        self.register("Cliente Dois", "two@example.com")
        self.client.post("/logout")
        self.client.post(
            "/login",
            data={"email": "one@example.com", "password": "test-password-123"},
        )
        response = self.client.post(
            "/transfer",
            data={"account_number": "SB00000002", "amount": "10,00"},
        )
        self.assertEqual(response.status_code, 302)
        balances = self.rows("SELECT number, balance FROM accounts ORDER BY id")
        ledger = self.rows(
            "SELECT account_id, kind, amount FROM transactions ORDER BY id"
        )
        self.assertEqual(
            balances,
            [("SB00000001", 1500), ("SB00000002", 1000)],
        )
        self.assertEqual(
            ledger,
            [
                (1, "deposit", 2500),
                (1, "transfer_out", 1000),
                (2, "transfer_in", 1000),
            ],
        )

    def test_self_transfer_is_rejected(self):
        self.register("Cliente Um", "one@example.com")
        self.client.post("/transaction/deposit", data={"amount": "20,00"})
        self.client.post(
            "/transfer",
            data={"account_number": "SB00000001", "amount": "5,00"},
        )
        balances = self.rows("SELECT balance FROM accounts")
        ledger = self.rows("SELECT kind FROM transactions ORDER BY id")
        self.assertEqual(balances, [(2000,)])
        self.assertEqual(ledger, [("deposit",)])

    def test_csrf_rejects_post_without_token(self):
        app.config["WTF_CSRF_ENABLED"] = True
        response = self.client.post(
            "/register",
            data={
                "name": "Cliente",
                "email": "csrf@example.com",
                "password": "test-password-123",
            },
        )
        self.assertEqual(response.status_code, 400)


if __name__ == "__main__":
    unittest.main()
