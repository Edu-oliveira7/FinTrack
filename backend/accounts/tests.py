from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import Client, TestCase, override_settings
from rest_framework import status
from rest_framework.test import APIClient

from config.exceptions import api_exception_handler
from .models import Account

TEST_PASSWORD = "FinTrack-test-only-Password-2026"  # pragma: allowlist secret


class AccountTests(TestCase):
    def test_new_user_receives_configured_initial_balance(self):
        user = get_user_model().objects.create_user(
            username="investor",
            password=TEST_PASSWORD,
        )

        self.assertEqual(user.account.balance, Decimal("100000.00"))
        self.assertTrue(Account.objects.filter(user=user).exists())

    def test_registration_creates_account_and_jwt_login_returns_tokens(self):
        client = APIClient()
        registration = client.post(
            "/api/auth/register/",
            {
                "username": "new-investor",
                "email": "investor@example.com",
                "password": TEST_PASSWORD,
            },
            format="json",
        )
        login = client.post(
            "/api/auth/login/",
            {"username": "new-investor", "password": TEST_PASSWORD},
            format="json",
        )

        self.assertEqual(registration.status_code, 201)
        self.assertEqual(registration.data["balance"], "100000.00")
        self.assertEqual(login.status_code, 200)
        self.assertIn("access", login.data)
        self.assertNotIn("refresh", login.data)
        refresh_cookie = login.cookies["fintrack_refresh"]
        self.assertTrue(refresh_cookie["httponly"])
        self.assertEqual(refresh_cookie["samesite"], "Lax")

    def test_refresh_requires_csrf_and_rotates_http_only_cookie(self):
        user = get_user_model().objects.create_user(
            username="refresh-investor",
            password=TEST_PASSWORD,
        )
        client = Client(enforce_csrf_checks=True)
        csrf = client.get("/api/auth/csrf/")
        rejected_login = client.post(
            "/api/auth/login/",
            {"username": user.username, "password": TEST_PASSWORD},
        )
        self.assertEqual(rejected_login.status_code, 403)

        login = client.post(
            "/api/auth/login/",
            {"username": user.username, "password": TEST_PASSWORD},
            HTTP_X_CSRFTOKEN=csrf.json()["csrfToken"],
        )
        self.assertEqual(login.status_code, 200)
        original_refresh = login.cookies["fintrack_refresh"].value

        rejected = client.post("/api/auth/refresh/")
        self.assertEqual(rejected.status_code, 403)

        csrf_token = csrf.json()["csrfToken"]
        refreshed = client.post(
            "/api/auth/refresh/",
            HTTP_X_CSRFTOKEN=csrf_token,
        )
        self.assertEqual(refreshed.status_code, 200)
        self.assertIn("access", refreshed.json())
        self.assertNotIn("refresh", refreshed.json())
        rotated_refresh = refreshed.cookies["fintrack_refresh"].value
        self.assertNotEqual(original_refresh, rotated_refresh)
        self.assertTrue(refreshed.cookies["fintrack_refresh"]["httponly"])

        client.cookies["fintrack_refresh"] = original_refresh
        reused = client.post(
            "/api/auth/refresh/",
            HTTP_X_CSRFTOKEN=csrf_token,
        )
        self.assertEqual(reused.status_code, 401)

    def test_logout_revokes_cookie_refresh_token(self):
        user = get_user_model().objects.create_user(
            username="logout-investor",
            password=TEST_PASSWORD,
        )
        client = Client(enforce_csrf_checks=True)
        csrf = client.get("/api/auth/csrf/")
        login = client.post(
            "/api/auth/login/",
            {"username": user.username, "password": TEST_PASSWORD},
            HTTP_X_CSRFTOKEN=csrf.json()["csrfToken"],
        )
        csrf_token = csrf.json()["csrfToken"]

        response = client.post(
            "/api/auth/logout/",
            HTTP_X_CSRFTOKEN=csrf_token,
        )

        self.assertEqual(response.status_code, 204)
        self.assertEqual(response.cookies["fintrack_refresh"].value, "")
        self.assertEqual(response.cookies["fintrack_refresh"]["max-age"], 0)

    def test_registration_rejects_unknown_fields(self):
        response = APIClient().post(
            "/api/auth/register/",
            {
                "username": "strict-investor",
                "email": "strict@example.com",
                "password": TEST_PASSWORD,
                "is_staff": True,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("não permitidos", str(response.data))

    def test_api_security_headers_and_csrf_endpoint(self):
        client = Client()
        response = client.get("/api/auth/csrf/")

        self.assertEqual(response.status_code, 200)
        self.assertIn("csrfToken", response.json())
        self.assertTrue(client.cookies["csrftoken"]["httponly"])
        self.assertIn("default-src 'self'", response["Content-Security-Policy"])
        self.assertEqual(response["X-Frame-Options"], "DENY")
        self.assertEqual(response["X-Content-Type-Options"], "nosniff")
        self.assertEqual(
            response["Referrer-Policy"],
            "strict-origin-when-cross-origin",
        )
        self.assertEqual(
            response["Permissions-Policy"],
            "camera=(), geolocation=(), microphone=(), payment=()",
        )

    def test_unhandled_api_exception_has_generic_response(self):
        response = api_exception_handler(
            RuntimeError("C:/internal/server/path"),
            {},
        )

        self.assertEqual(response.status_code, status.HTTP_500_INTERNAL_SERVER_ERROR)
        self.assertEqual(
            response.data,
            {"detail": "Ocorreu um erro interno. Tente novamente mais tarde."},
        )

    @override_settings(DEBUG=False, ALLOWED_HOSTS=["testserver"])
    def test_unknown_api_route_returns_generic_not_found(self):
        response = Client().get("/api/internal-path/")

        self.assertEqual(response.status_code, 404)
        self.assertEqual(
            response.json(),
            {"detail": "O recurso solicitado não foi encontrado."},
        )

    def test_account_endpoints_require_authentication(self):
        response = APIClient().get("/api/auth/me/")

        self.assertEqual(response.status_code, 401)
        self.assertEqual(
            response.data,
            {"detail": "Autenticação inválida ou expirada."},
        )

    def test_reset_restores_balance_and_removes_positions_and_orders(self):
        from market.models import Asset
        from portfolio.models import Position
        from trading.models import Order, Transaction

        user = get_user_model().objects.create_user(
            username="reset-investor",
            password=TEST_PASSWORD,
        )
        asset = Asset.objects.create(
            ticker="RESET",
            name="Reset asset",
            sector="Test",
            initial_price=Decimal("10.00"),
            volatility=Decimal("0.01000000"),
            trend=Decimal("0.00010000"),
            seed=15,
        )
        account = user.account
        account.balance = Decimal("12.34")
        account.save(update_fields=("balance",))
        position = Position.objects.create(
            account=account,
            asset=asset,
            quantity=Decimal("1"),
            average_price=Decimal("10.00"),
        )
        Order.objects.create(
            account=account,
            asset=asset,
            side=Order.Side.BUY,
            order_type=Order.OrderType.MARKET,
            quantity=Decimal("1"),
        )
        Transaction.objects.create(
            account=account,
            asset=asset,
            side=Transaction.Side.BUY,
            quantity=Decimal("1"),
            price=Decimal("10.00"),
        )
        client = APIClient()
        client.force_authenticate(user=user)

        response = client.post("/api/account/reset/")

        self.assertEqual(response.status_code, 200)
        account.refresh_from_db()
        self.assertEqual(account.balance, Decimal("100000.00"))
        self.assertFalse(Position.objects.filter(pk=position.pk).exists())
        self.assertFalse(Order.objects.filter(account=account).exists())
        self.assertEqual(Transaction.objects.filter(account=account).count(), 1)
