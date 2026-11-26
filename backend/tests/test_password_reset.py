from datetime import timedelta
import unittest
import jwt
from sqlalchemy import update
from sqlalchemy.orm import Session
from test_auth import AuthenticationTests, PASSWORD
from app.models import User
from app.services.auth import issue_password_reset, now, signing_secret

NEW_PASSWORD = "New fixture password 2026!"


class PasswordResetTests(unittest.TestCase):
    setUp = AuthenticationTests.setUp
    tearDown = AuthenticationTests.tearDown
    account = AuthenticationTests.account
    login = AuthenticationTests.login
    headers = AuthenticationTests.headers

    def issue(self, account=None):
        with Session(bind=self.connection, join_transaction_mode="create_savepoint") as db:
            return issue_password_reset(db, (account or self.owner)["employee_id"])["token"]

    def complete(self, token, password=NEW_PASSWORD):
        return self.client.post("/auth/setup-password", json={"token": token, "password": password})

    def test_issue_does_not_change_password_reset_revokes_sessions_and_preserves_role(self):
        old = self.login(self.admin_user)
        token = self.issue(self.admin_user)
        self.login(self.admin_user)  # Issuance alone leaves the old password valid.
        response = self.complete(token)
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["role"], "admin")
        self.assertEqual(self.client.get("/auth/me", headers=self.headers(old)).status_code, 401)
        self.assertEqual(self.client.post("/auth/login", json={"email": self.admin_user["email"], "password": PASSWORD}).status_code, 401)
        self.login(self.admin_user, NEW_PASSWORD)
        self.login(self.other)  # Other account credentials unchanged.

    def test_single_use_and_sibling_links_invalidated(self):
        first, second = self.issue(), self.issue()
        self.assertEqual(self.complete(first).status_code, 200)
        self.assertEqual(self.complete(first).status_code, 400)
        self.assertEqual(self.complete(second).status_code, 400)

    def test_tamper_expiry_wrong_purpose_and_access_token_are_rejected(self):
        token = self.issue()
        claims = jwt.decode(token[6:], options={"verify_signature": False})
        for changes in ({"exp": now() - timedelta(seconds=1)}, {"token_use": "access"}, {"aud": "meridian-copilot"}):
            invalid = "reset." + jwt.encode({**claims, **changes}, signing_secret(), algorithm="HS256")
            self.assertEqual(self.complete(invalid).status_code, 400)
        self.assertEqual(self.complete(token + "tamper").status_code, 400)
        access = self.login()["access_token"]
        self.assertEqual(self.complete("reset." + access).status_code, 400)
        self.login()  # Rejections did not change the password.

    def test_inactive_account_cannot_redeem(self):
        token = self.issue()
        self.connection.execute(update(User).where(User.id == self.owner["user_id"]).values(is_active=False))
        self.assertEqual(self.complete(token).status_code, 400)

    def test_invalid_password_does_not_consume_link_or_allow_role_injection(self):
        token = self.issue()
        self.assertEqual(self.complete(token, "short").status_code, 422)
        response = self.client.post("/auth/setup-password", json={"token": token, "password": NEW_PASSWORD, "role": "admin"})
        self.assertEqual(response.status_code, 422)
        response = self.complete(token)
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["role"], "employee")
