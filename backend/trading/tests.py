from decimal import Decimal
from datetime import datetime
from zoneinfo import ZoneInfo

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from market.models import Asset
from portfolio.models import PortfolioSnapshot, Position
from .models import Order, Transaction


class TransactionImmutabilityTests(TestCase):
    def setUp(self):
        user = get_user_model().objects.create_user(
            username="investor",
            password="test-password", # pragma: allowlist secret
        )
        self.asset = Asset.objects.create(
            ticker="TEST",
            name="Test asset",
            sector="Test",
            initial_price=Decimal("10.00"),
            volatility=Decimal("0.01000000"),
            trend=Decimal("0.00010000"),
            seed=1,
        )
        self.transaction = Transaction.objects.create(
            account=user.account,
            asset=self.asset,
            side=Transaction.Side.BUY,
            quantity=Decimal("1"),
            price=Decimal("10.00"),
        )

    def test_transaction_cannot_be_updated_or_deleted(self):
        self.transaction.price = Decimal("12.00")

        with self.assertRaises(ValidationError):
            self.transaction.save()

        with self.assertRaises(ValidationError):
            self.transaction.delete()


@override_settings(BROKERAGE_FEE_RATE=Decimal("0.0003"))
class MarketOrderApiTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="trader",
            password="test-password",  # pragma: allowlist secret,
        )
        self.asset = Asset.objects.create(
            ticker="TRADE",
            name="Trade asset",
            sector="Test",
            initial_price=Decimal("100.00"),
            volatility=Decimal("0"),
            trend=Decimal("0"),
            seed=98,
        )
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)
        self.market_open = datetime(
            2026, 12, 7, 11, 0, tzinfo=ZoneInfo("America/Sao_Paulo")
        )

    def post_order(self, side, quantity="1", at=None):
        from unittest.mock import patch

        with patch("trading.services.timezone.now", return_value=at or self.market_open):
            return self.client.post(
                "/api/orders/",
                {"asset": self.asset.ticker, "side": side, "quantity": quantity},
                format="json",
            )

    def test_buy_market_order_debits_cash_creates_position_and_transaction(self):
        response = self.post_order(Order.Side.BUY, "2")

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["status"], Order.Status.EXECUTED)
        self.assertEqual(response.data["execution_price"], "100.00")
        self.user.account.refresh_from_db()
        self.assertEqual(self.user.account.balance, Decimal("99799.94"))
        position = Position.objects.get(account=self.user.account, asset=self.asset)
        self.assertEqual(position.quantity, Decimal("2.00000000"))
        self.assertEqual(position.average_price, Decimal("100.00"))
        self.assertEqual(
            Transaction.objects.filter(account=self.user.account).count(), 1
        )

    def test_repeated_buys_update_weighted_average_price(self):
        self.post_order(Order.Side.BUY, "1")
        self.asset.initial_price = Decimal("120.00")
        self.asset.save(update_fields=("initial_price",))
        response = self.post_order(Order.Side.BUY, "1")

        self.assertEqual(response.status_code, 201)
        position = Position.objects.get(account=self.user.account, asset=self.asset)
        self.assertEqual(position.quantity, Decimal("2.00000000"))
        self.assertEqual(position.average_price, Decimal("110.00"))

    def test_insufficient_cash_is_rejected_without_changing_balance(self):
        self.user.account.balance = Decimal("1.00")
        self.user.account.save(update_fields=("balance",))

        response = self.post_order(Order.Side.BUY)

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.data["order"]["status"], Order.Status.REJECTED)
        self.user.account.refresh_from_db()
        self.assertEqual(self.user.account.balance, Decimal("1.00"))
        self.assertFalse(Position.objects.filter(account=self.user.account).exists())
        self.assertFalse(Transaction.objects.filter(account=self.user.account).exists())

    def test_market_order_is_rejected_outside_weekday_market_hours(self):
        closed_times = (
            datetime(2026, 12, 7, 9, 59, tzinfo=ZoneInfo("America/Sao_Paulo")),
            datetime(2026, 12, 7, 17, 0, tzinfo=ZoneInfo("America/Sao_Paulo")),
            datetime(2026, 12, 5, 11, 0, tzinfo=ZoneInfo("America/Sao_Paulo")),
        )
        for at in closed_times:
            with self.subTest(at=at):
                response = self.post_order(Order.Side.BUY, at=at)
                self.assertEqual(response.status_code, 400)
                self.assertEqual(
                    response.data["order"]["status"], Order.Status.REJECTED
                )
        self.assertEqual(self.user.account.orders.count(), 3)
        self.assertFalse(Transaction.objects.filter(account=self.user.account).exists())

    def test_sell_without_position_or_more_than_owned_is_rejected(self):
        without_position = self.post_order(Order.Side.SELL)
        Position.objects.create(
            account=self.user.account,
            asset=self.asset,
            quantity=Decimal("1"),
            average_price=Decimal("90.00"),
        )
        too_many = self.post_order(Order.Side.SELL, "2")

        self.assertEqual(without_position.status_code, 400)
        self.assertEqual(too_many.status_code, 400)
        self.assertEqual(self.user.account.balance, Decimal("100000.00"))
        self.assertEqual(Position.objects.get(account=self.user.account).quantity, 1)
        self.assertFalse(Transaction.objects.filter(account=self.user.account).exists())

    def test_sale_credits_net_proceeds_and_records_realized_profit(self):
        Position.objects.create(
            account=self.user.account,
            asset=self.asset,
            quantity=Decimal("2"),
            average_price=Decimal("90.00"),
        )

        response = self.post_order(Order.Side.SELL, "1")

        self.assertEqual(response.status_code, 201)
        self.user.account.refresh_from_db()
        self.assertEqual(self.user.account.balance, Decimal("100099.97"))
        transaction = Transaction.objects.get(account=self.user.account)
        self.assertEqual(transaction.realized_profit, Decimal("10.00"))
        self.assertEqual(Position.objects.get(account=self.user.account).quantity, 1)

    def test_zero_quantity_and_limit_order_are_rejected_by_api(self):
        zero_quantity = self.post_order(Order.Side.BUY, "0")
        missing_limit_price = self.client.post(
            "/api/orders/",
            {
                "asset": self.asset.ticker,
                "side": Order.Side.BUY,
                "quantity": "1",
                "order_type": Order.OrderType.LIMIT,
            },
            format="json",
        )

        self.assertEqual(zero_quantity.status_code, 400)
        self.assertEqual(missing_limit_price.status_code, 400)

    def test_limit_buy_reserves_cash_and_executes_on_market_price_read(self):
        response = self.client.post(
            "/api/orders/",
            {
                "asset": self.asset.ticker,
                "side": Order.Side.BUY,
                "quantity": "1",
                "order_type": Order.OrderType.LIMIT,
                "limit_price": "1000.00",
            },
            format="json",
        )
        order_id = response.data["id"]
        self.user.account.refresh_from_db()
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["status"], Order.Status.PENDING)
        self.assertEqual(self.user.account.balance, Decimal("98999.70"))
        self.assertEqual(
            Order.objects.get(pk=order_id).reserved_cash, Decimal("1000.30")
        )

        from unittest.mock import patch

        with patch("market.views.timezone.now", return_value=self.market_open):
            overview = self.client.get("/api/market/overview/")

        order = Order.objects.get(pk=order_id)
        self.user.account.refresh_from_db()
        self.assertEqual(overview.status_code, 200)
        self.assertEqual(order.status, Order.Status.EXECUTED)
        self.assertEqual(order.reserved_cash, Decimal("0.00"))
        self.assertEqual(self.user.account.balance, Decimal("99899.97"))
        self.assertTrue(Position.objects.filter(account=self.user.account).exists())
        self.assertEqual(PortfolioSnapshot.objects.filter(account=self.user.account).count(), 1)

    def test_limit_buy_stays_pending_until_market_is_open_and_price_reaches_limit(self):
        from trading.services import process_pending_orders

        response = self.client.post(
            "/api/orders/",
            {
                "asset": self.asset.ticker,
                "side": Order.Side.BUY,
                "quantity": "1",
                "order_type": Order.OrderType.LIMIT,
                "limit_price": "1000.00",
            },
            format="json",
        )
        closed = datetime(2026, 12, 7, 9, 0, tzinfo=ZoneInfo("America/Sao_Paulo"))
        process_pending_orders(at=closed)

        order = Order.objects.get(pk=response.data["id"])
        self.assertEqual(order.status, Order.Status.PENDING)
        self.assertEqual(PortfolioSnapshot.objects.count(), 0)

    def test_cancel_limit_buy_releases_reserved_cash_and_only_pending_can_cancel(self):
        response = self.client.post(
            "/api/orders/",
            {
                "asset": self.asset.ticker,
                "side": Order.Side.BUY,
                "quantity": "1",
                "order_type": Order.OrderType.LIMIT,
                "limit_price": "1000.00",
            },
            format="json",
        )
        cancelled = self.client.post(f"/api/orders/{response.data['id']}/cancel/")

        self.user.account.refresh_from_db()
        self.assertEqual(cancelled.status_code, 200)
        self.assertEqual(cancelled.data["status"], Order.Status.CANCELLED)
        self.assertEqual(self.user.account.balance, Decimal("100000.00"))
        self.assertEqual(self.client.post(f"/api/orders/{response.data['id']}/cancel/").status_code, 400)

    def test_limit_sell_reserves_quantity_and_cancel_releases_it(self):
        Position.objects.create(
            account=self.user.account,
            asset=self.asset,
            quantity=Decimal("2"),
            average_price=Decimal("90.00"),
        )
        limit_response = self.client.post(
            "/api/orders/",
            {
                "asset": self.asset.ticker,
                "side": Order.Side.SELL,
                "quantity": "1",
                "order_type": Order.OrderType.LIMIT,
                "limit_price": "1000.00",
            },
            format="json",
        )
        fully_reserved = self.post_order(Order.Side.SELL, "2")
        cancelled = self.client.post(
            f"/api/orders/{limit_response.data['id']}/cancel/"
        )
        sale_after_cancel = self.post_order(Order.Side.SELL, "2")

        self.assertEqual(limit_response.status_code, 201)
        self.assertEqual(fully_reserved.status_code, 400)
        self.assertEqual(cancelled.status_code, 200)
        self.assertEqual(sale_after_cancel.status_code, 201)
        self.assertFalse(Position.objects.filter(account=self.user.account).exists())

    def test_limit_sell_executes_on_asset_price_read_and_records_profit(self):
        Position.objects.create(
            account=self.user.account,
            asset=self.asset,
            quantity=Decimal("2"),
            average_price=Decimal("90.00"),
        )
        response = self.client.post(
            "/api/orders/",
            {
                "asset": self.asset.ticker,
                "side": Order.Side.SELL,
                "quantity": "1",
                "order_type": Order.OrderType.LIMIT,
                "limit_price": "1.00",
            },
            format="json",
        )

        from unittest.mock import patch

        with patch("market.views.timezone.now", return_value=self.market_open):
            quote = self.client.get(f"/api/assets/{self.asset.ticker}/")

        order = Order.objects.get(pk=response.data["id"])
        transaction = Transaction.objects.get(account=self.user.account)
        position = Position.objects.get(account=self.user.account, asset=self.asset)
        self.user.account.refresh_from_db()
        self.assertEqual(response.status_code, 201)
        self.assertEqual(quote.status_code, 200)
        self.assertEqual(order.status, Order.Status.EXECUTED)
        self.assertEqual(position.quantity, Decimal("1.00000000"))
        self.assertEqual(transaction.realized_profit, Decimal("10.00"))
        self.assertEqual(self.user.account.balance, Decimal("100099.97"))
        self.assertEqual(PortfolioSnapshot.objects.count(), 1)

    def test_market_order_creates_snapshot_and_portfolio_reports_pnl(self):
        response = self.post_order(Order.Side.BUY, "2")
        snapshot = PortfolioSnapshot.objects.get(account=self.user.account)
        portfolio = self.client.get("/api/portfolio/")

        self.assertEqual(response.status_code, 201)
        self.assertEqual(snapshot.positions_value, Decimal("200.00"))
        self.assertEqual(snapshot.total_value, Decimal("99999.94"))
        self.assertEqual(portfolio.status_code, 200)
        self.assertEqual(
            portfolio.data["unrealized_profit"], Decimal("0.00")
        )
        self.assertEqual(
            portfolio.data["positions"][0]["market_value"], Decimal("200.00")
        )
        self.assertEqual(self.client.get("/api/transactions/").status_code, 200)
