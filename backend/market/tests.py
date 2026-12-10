from datetime import datetime, timedelta
from decimal import Decimal
from io import StringIO
from zoneinfo import ZoneInfo

from django.core.management import call_command
from django.test import TestCase
from rest_framework.test import APIClient

from .engine import get_candles, get_market_events, get_price
from .models import Asset, MarketEvent


class SeedMarketTests(TestCase):
    def test_seed_market_is_repeatable(self):
        call_command("seed_market", stdout=StringIO())
        call_command("seed_market", stdout=StringIO())

        self.assertEqual(Asset.objects.count(), 10)
        self.assertEqual(
            Asset.objects.get(ticker="PETR4").initial_price,
            Decimal("38.50"),
        )


class MarketEngineTests(TestCase):
    def setUp(self):
        self.asset = Asset.objects.create(
            ticker="TEST",
            name="Test asset",
            sector="Test sector",
            initial_price=Decimal("100.00"),
            volatility=Decimal("0.20000000"),
            trend=Decimal("0.05000000"),
            seed=2468,
        )

    def test_price_is_repeatable_for_the_same_timestamp(self):
        at = self.asset.created_at + timedelta(days=30)

        self.assertEqual(get_price(self.asset, at), get_price(self.asset, at))

    def test_price_path_is_continuous_across_hour_boundaries(self):
        at = datetime(2026, 12, 7, 11, 0, tzinfo=ZoneInfo("America/Sao_Paulo"))
        before = get_price(self.asset, at - timedelta(seconds=1), events=[])
        after = get_price(self.asset, at, events=[])

        self.assertLessEqual(abs(after - before), Decimal("0.10"))

    def test_price_does_not_depend_on_asset_creation_timestamp(self):
        other_asset = Asset.objects.create(
            ticker="OTHER",
            name="Other asset",
            sector=self.asset.sector,
            initial_price=self.asset.initial_price,
            volatility=self.asset.volatility,
            trend=self.asset.trend,
            seed=self.asset.seed,
        )
        Asset.objects.filter(pk=other_asset.pk).update(
            created_at=self.asset.created_at - timedelta(days=365 * 5)
        )
        other_asset.refresh_from_db()
        at = self.asset.created_at + timedelta(days=30)

        self.assertEqual(
            get_price(self.asset, at, events=[]),
            get_price(other_asset, at, events=[]),
        )

    def test_price_never_falls_below_one_cent(self):
        self.asset.trend = Decimal("-999.00000000")
        self.asset.save(update_fields=("trend",))
        at = self.asset.created_at + timedelta(days=365 * 10)

        self.assertEqual(get_price(self.asset, at), Decimal("0.01"))

    def test_active_market_event_changes_the_asset_trend(self):
        at = self.asset.created_at + timedelta(days=2)
        baseline = get_price(self.asset, at, events=[])
        MarketEvent.objects.create(
            asset=self.asset,
            title="Fictional positive event",
            description="Test event",
            trend_delta=Decimal("1.00000000"),
            starts_at=self.asset.created_at,
            ends_at=at,
        )

        self.assertGreater(get_price(self.asset, at), baseline)

    def test_asset_event_does_not_change_other_assets_in_the_same_sector(self):
        at = self.asset.created_at + timedelta(days=2)
        other_asset = Asset.objects.create(
            ticker="OTHER",
            name="Other asset",
            sector=self.asset.sector,
            initial_price=Decimal("100.00"),
            volatility=self.asset.volatility,
            trend=self.asset.trend,
            seed=self.asset.seed,
        )
        MarketEvent.objects.create(
            asset=self.asset,
            sector=self.asset.sector,
            title="Asset-specific event",
            description="Test event",
            trend_delta=Decimal("1.00000000"),
            starts_at=self.asset.created_at,
            ends_at=at,
        )

        self.assertEqual(
            get_price(other_asset, at, events=[]),
            get_price(other_asset, at, events=get_market_events(other_asset)),
        )

    def test_sector_event_changes_assets_in_that_sector(self):
        other_asset = Asset.objects.create(
            ticker="OTHER",
            name="Other asset",
            sector=self.asset.sector,
            initial_price=Decimal("100.00"),
            volatility=self.asset.volatility,
            trend=self.asset.trend,
            seed=self.asset.seed,
        )
        at = other_asset.created_at + timedelta(days=2)
        baseline = get_price(other_asset, at, events=[])
        MarketEvent.objects.create(
            sector=other_asset.sector,
            title="Sector-wide event",
            description="Test event",
            trend_delta=Decimal("1.00000000"),
            starts_at=other_asset.created_at,
            ends_at=at,
        )

        self.assertGreater(
            get_price(other_asset, at, events=get_market_events(other_asset)),
            baseline,
        )

    def test_daily_candles_have_valid_ohlc_values(self):
        at = datetime(2026, 12, 6, 12, 0, tzinfo=ZoneInfo("America/Sao_Paulo"))
        candles = get_candles(self.asset, "1D", now=at, events=[])

        self.assertEqual(len(candles), 144)
        for candle in candles:
            self.assertLessEqual(candle["low"], candle["open"])
            self.assertLessEqual(candle["low"], candle["close"])
            self.assertGreaterEqual(candle["high"], candle["open"])
            self.assertGreaterEqual(candle["high"], candle["close"])

    def test_all_supported_ranges_produce_ordered_candles(self):
        at = datetime(2026, 12, 6, 12, 0, tzinfo=ZoneInfo("America/Sao_Paulo"))

        for range_name in ("1D", "1S", "1M", "1A"):
            with self.subTest(range_name=range_name):
                candles = get_candles(self.asset, range_name, now=at, events=[])
                self.assertTrue(candles)
                self.assertEqual(
                    [candle["time"] for candle in candles],
                    sorted(candle["time"] for candle in candles),
                )
                self.assertTrue(
                    all(candle["low"] <= candle["high"] for candle in candles)
                )

    def test_range_start_at_midnight_returns_a_valid_price_candle(self):
        at = datetime(2026, 12, 6, 0, 0, tzinfo=ZoneInfo("America/Sao_Paulo"))

        candles = get_candles(self.asset, "1D", now=at, events=[])

        self.assertEqual(len(candles), 1)
        self.assertEqual(candles[0]["open"], candles[0]["close"])


class MarketApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        Asset.objects.create(
            ticker="TEST",
            name="Test asset",
            sector="Test sector",
            initial_price=Decimal("100.00"),
            volatility=Decimal("0.20000000"),
            trend=Decimal("0.05000000"),
            seed=2468,
        )

    def test_market_overview_and_asset_list_are_public(self):
        overview = self.client.get("/api/market/overview/")
        assets = self.client.get("/api/assets/")

        self.assertEqual(overview.status_code, 200)
        self.assertEqual(overview.data["assets"][0]["ticker"], "TEST")
        self.assertEqual(assets.status_code, 200)
        self.assertEqual(assets.data[0]["ticker"], "TEST")

    def test_asset_history_returns_ohlc_and_rejects_unknown_ranges(self):
        history = self.client.get("/api/assets/TEST/history/?range=1D")
        invalid = self.client.get("/api/assets/TEST/history/?range=5D")

        self.assertEqual(history.status_code, 200)
        self.assertTrue(history.data["candles"])
        self.assertEqual(invalid.status_code, 400)
