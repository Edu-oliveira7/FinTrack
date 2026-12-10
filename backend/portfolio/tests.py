from datetime import datetime, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from market.models import Asset
from ranking.services import get_ranking

from .models import Notification, PortfolioSnapshot, PriceAlert, Watchlist


class PortfolioSocialApiTests(TestCase):
    def setUp(self):
        user_model = get_user_model()
        self.user = user_model.objects.create_user(
            username="social-user",
            password="test-password" # pragma: allowlist secret
        )
        self.other_user = user_model.objects.create_user(
            username="other-social-user",
            password="test-password",  # pragma: allowlist secret
        )
        self.asset = Asset.objects.create(
            ticker="SOCIAL",
            name="Social asset",
            sector="Test",
            initial_price=Decimal("100.00"),
            volatility=Decimal("0"),
            trend=Decimal("0"),
            seed=997,
        )
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)
        self.at = datetime(
            2026, 12, 7, 11, 0, tzinfo=ZoneInfo("America/Sao_Paulo")
        )

    def test_watchlist_is_private_and_duplicate_asset_is_rejected(self):
        created = self.client.post(
            "/api/watchlist/",
            {"asset": self.asset.ticker},
            format="json",
        )
        duplicate = self.client.post(
            "/api/watchlist/",
            {"asset": self.asset.ticker},
            format="json",
        )

        self.assertEqual(created.status_code, 201)
        self.assertEqual(duplicate.status_code, 400)
        self.assertEqual(self.client.get("/api/watchlist/").data[0]["ticker"], "SOCIAL")
        self.client.force_authenticate(user=self.other_user)
        self.assertEqual(self.client.get("/api/watchlist/").data, [])

    def test_watchlist_entry_can_be_deleted(self):
        entry = Watchlist.objects.create(
            account=self.user.account,
            asset=self.asset,
        )

        response = self.client.delete(f"/api/watchlist/{entry.pk}/")

        self.assertEqual(response.status_code, 204)
        self.assertFalse(Watchlist.objects.filter(pk=entry.pk).exists())

    def test_alert_triggers_once_and_generates_notification_on_price_read(self):
        alert = PriceAlert.objects.create(
            account=self.user.account,
            asset=self.asset,
            condition=PriceAlert.Condition.GREATER_THAN_OR_EQUAL,
            target_price=Decimal("100.00"),
        )
        from unittest.mock import patch

        with patch("market.views.timezone.now", return_value=self.at):
            first = self.client.get("/api/assets/SOCIAL/")
            second = self.client.get("/api/assets/SOCIAL/")

        alert.refresh_from_db()
        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 200)
        self.assertTrue(alert.triggered)
        self.assertEqual(
            Notification.objects.filter(
                account=self.user.account,
                kind=Notification.Kind.PRICE_ALERT,
            ).count(),
            1,
        )

    def test_unmatched_alert_remains_pending_without_notification(self):
        alert = PriceAlert.objects.create(
            account=self.user.account,
            asset=self.asset,
            condition=PriceAlert.Condition.GREATER_THAN_OR_EQUAL,
            target_price=Decimal("101.00"),
        )
        from unittest.mock import patch

        with patch("market.views.timezone.now", return_value=self.at):
            self.client.get("/api/assets/SOCIAL/")

        alert.refresh_from_db()
        self.assertFalse(alert.triggered)
        self.assertFalse(Notification.objects.filter(account=self.user.account).exists())

    def test_alerts_are_account_scoped_and_can_be_removed(self):
        own_alert = PriceAlert.objects.create(
            account=self.user.account,
            asset=self.asset,
            condition=PriceAlert.Condition.LESS_THAN_OR_EQUAL,
            target_price=Decimal("90.00"),
        )
        PriceAlert.objects.create(
            account=self.other_user.account,
            asset=self.asset,
            condition=PriceAlert.Condition.LESS_THAN_OR_EQUAL,
            target_price=Decimal("80.00"),
        )

        response = self.client.get("/api/alerts/")
        removed = self.client.delete(f"/api/alerts/{own_alert.pk}/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(removed.status_code, 204)

    def test_notifications_can_be_marked_read_and_are_private(self):
        notification = Notification.objects.create(
            account=self.user.account,
            title="Test notification",
            message="A test message",
        )

        response = self.client.patch(
            f"/api/notifications/{notification.pk}/",
            {"is_read": True},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        notification.refresh_from_db()
        self.assertTrue(notification.is_read)

        self.client.force_authenticate(user=self.other_user)
        self.assertEqual(self.client.get("/api/notifications/").data, [])


class RankingTests(TestCase):
    def setUp(self):
        user_model = get_user_model()
        self.first = user_model.objects.create_user(
            username="first",
            password="test-password",  # pragma: allowlist secret
        )
        self.second = user_model.objects.create_user(
            username="second",
            password="test-password", password="test-password",  # pragma: allowlist secret
        )
        self.at = datetime(
            2026, 12, 7, 12, 0, tzinfo=ZoneInfo("America/Sao_Paulo")
        )
        self.client = APIClient()
        self.client.force_authenticate(user=self.first)

    def add_snapshot(self, user, value, captured_at):
        snapshot = PortfolioSnapshot.objects.create(
            account=user.account,
            cash_balance=value,
            positions_value=Decimal("0"),
            total_value=value,
        )
        PortfolioSnapshot.objects.filter(pk=snapshot.pk).update(
            captured_at=captured_at
        )
        return snapshot

    def test_overall_ranking_uses_snapshots_and_orders_by_return(self):
        self.add_snapshot(self.first, Decimal("110000.00"), self.at)
        self.add_snapshot(self.second, Decimal("105000.00"), self.at)

        response = self.client.get("/api/ranking/?period=overall")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            [entry["username"] for entry in response.data],
            ["first", "second"],
        )
        self.assertEqual(
            response.data[0]["profitability_pct"],
            "10.000000",
        )

    def test_weekly_ranking_compares_snapshots_within_period(self):
        start = self.at - timedelta(days=8)
        recent_start = self.at - timedelta(days=6)
        self.add_snapshot(self.first, Decimal("100000.00"), start)
        self.add_snapshot(self.first, Decimal("101000.00"), recent_start)
        self.add_snapshot(self.first, Decimal("103000.00"), self.at)
        self.add_snapshot(self.second, Decimal("100000.00"), recent_start)
        self.add_snapshot(self.second, Decimal("102000.00"), self.at)

        ranking = get_ranking("weekly", at=self.at)

        self.assertEqual(ranking[0]["username"], "first")
        self.assertEqual(ranking[0]["profitability_pct"], Decimal("3.000000"))
        self.assertEqual(ranking[1]["profitability_pct"], Decimal("2.000000"))

    def test_ranking_rejects_unknown_period(self):
        with self.assertRaises(ValueError):
            get_ranking("daily", at=self.at)
