import random
from threading import Lock
from datetime import datetime, time, timedelta, timezone as datetime_timezone
from decimal import Decimal

from django.db.models import Q
from django.utils import timezone

from .models import Asset, MarketEvent

CENT = Decimal("0.01")
SECONDS_PER_YEAR = Decimal("31557600")
SIMULATION_START = datetime(2020, 1, 1, tzinfo=datetime_timezone.utc)
SIMULATION_STEP_SECONDS = Decimal("3600")

RANGE_CONFIG = {
    "1D": (timedelta(days=1), timedelta(minutes=5), timedelta(minutes=1)),
    "1S": (timedelta(days=7), timedelta(hours=1), timedelta(minutes=5)),
    "1M": (timedelta(days=30), timedelta(days=1), timedelta(minutes=30)),
    "1A": (timedelta(days=365), timedelta(days=7), timedelta(hours=6)),
}
_BROWNIAN_PATHS = {}
_BROWNIAN_PATHS_LOCK = Lock()


def _aware(value):
    if timezone.is_naive(value):
        return timezone.make_aware(value)
    return value


def get_market_events(asset):
    return list(
        MarketEvent.objects.filter(
            Q(asset=asset) | Q(asset__isnull=True, sector=asset.sector)
        ).order_by("starts_at", "pk")
    )


def _seconds(duration):
    return (
        Decimal(duration.days * 86400 + duration.seconds)
        + Decimal(duration.microseconds) / Decimal("1000000")
    )


def _integrated_event_drift(asset, start, end, events):
    total = Decimal("0")
    for event in events:
        if event.asset_id is not None and event.asset_id != asset.pk:
            continue
        if event.asset_id is None and event.sector != asset.sector:
            continue
        overlap_start = max(start, event.starts_at)
        overlap_end = min(end, event.ends_at)
        if overlap_start < overlap_end:
            total += (
                event.trend_delta
                * _seconds(overlap_end - overlap_start)
                / SECONDS_PER_YEAR
            )
    return total


class _BrownianPath:
    def __init__(self, seed):
        self.random = random.Random(seed)
        self.increments = []
        self.cumulative = [0.0]

    def value_at(self, step_index, step_fraction):
        while len(self.increments) <= step_index:
            increment = self.random.gauss(0, 1) * (
                float(SIMULATION_STEP_SECONDS / SECONDS_PER_YEAR) ** 0.5
            )
            self.increments.append(increment)
            self.cumulative.append(self.cumulative[-1] + increment)
        return (
            self.cumulative[step_index]
            + self.increments[step_index] * float(step_fraction.sqrt())
        )


def _brownian_value(seed, elapsed):
    elapsed_seconds = _seconds(elapsed)
    step_index = int(elapsed_seconds // SIMULATION_STEP_SECONDS)
    step_fraction = (
        elapsed_seconds - Decimal(step_index) * SIMULATION_STEP_SECONDS
    ) / SIMULATION_STEP_SECONDS
    with _BROWNIAN_PATHS_LOCK:
        path = _BROWNIAN_PATHS.get(seed)
        if path is None:
            path = _BrownianPath(seed)
            _BROWNIAN_PATHS[seed] = path
        return Decimal(str(path.value_at(step_index, step_fraction)))


def get_price(asset, at=None, events=None):
    """Return a reproducible GBM price for an asset at an aware timestamp."""
    at = _aware(at or timezone.now())
    initial_price = Decimal(asset.initial_price)
    if at <= SIMULATION_START:
        return max(initial_price, CENT).quantize(CENT)

    elapsed = _seconds(at - SIMULATION_START)
    years = elapsed / SECONDS_PER_YEAR
    volatility = Decimal(asset.volatility)
    trend = Decimal(asset.trend)
    if events is None:
        events = get_market_events(asset)

    event_drift = _integrated_event_drift(asset, SIMULATION_START, at, events)
    drift = (trend - volatility * volatility / Decimal("2")) * years
    drift += event_drift

    brownian_motion = _brownian_value(asset.seed, at - SIMULATION_START)
    exponent = drift + volatility * brownian_motion
    price = initial_price * exponent.exp()
    return max(price, CENT).quantize(CENT)


def _range_start(now, duration):
    local_now = timezone.localtime(_aware(now))
    today_start = timezone.make_aware(
        datetime.combine(local_now.date(), time.min),
        timezone.get_current_timezone(),
    )
    return today_start - (duration - timedelta(days=1))


def get_candles(asset, range_name="1D", now=None, events=None):
    """Build deterministic OHLC candles for one of the supported chart ranges."""
    if range_name not in RANGE_CONFIG:
        raise ValueError(f"Unsupported range '{range_name}'. Use 1D, 1S, 1M, or 1A.")

    now = _aware(now or timezone.now())
    duration, candle_interval, sample_interval = RANGE_CONFIG[range_name]
    start = _range_start(now, duration)
    if events is None:
        events = get_market_events(asset)

    candles = []
    if start == now:
        price = get_price(asset, now, events=events)
        return [
            {
                "time": now,
                "open": price,
                "high": price,
                "low": price,
                "close": price,
            }
        ]

    candle_start = start
    while candle_start < now:
        candle_end = min(candle_start + candle_interval, now)
        sample_times = [candle_start]
        sample_at = candle_start + sample_interval
        while sample_at < candle_end:
            sample_times.append(sample_at)
            sample_at += sample_interval
        if candle_end > candle_start:
            sample_times.append(candle_end)

        prices = [get_price(asset, sample_at, events=events) for sample_at in sample_times]
        candles.append(
            {
                "time": candle_start,
                "open": prices[0],
                "high": max(prices),
                "low": min(prices),
                "close": prices[-1],
            }
        )
        candle_start += candle_interval

    return candles


def get_daily_open(asset, at=None, events=None):
    at = _aware(at or timezone.now())
    local_at = timezone.localtime(at)
    day_start = timezone.make_aware(
        datetime.combine(local_at.date(), time.min),
        timezone.get_current_timezone(),
    )
    return get_price(asset, day_start, events=events)


def get_market_summary(asset, at=None, events=None):
    at = _aware(at or timezone.now())
    current_price = get_price(asset, at, events=events)
    opening_price = get_daily_open(asset, at=at, events=events)
    daily_change_pct = (
        (current_price - opening_price) / opening_price * Decimal("100")
        if opening_price
        else Decimal("0")
    )
    return {
        "ticker": asset.ticker,
        "name": asset.name,
        "sector": asset.sector,
        "initial_price": asset.initial_price,
        "current_price": current_price,
        "opening_price": opening_price,
        "daily_change_pct": daily_change_pct,
    }


def get_overview(at=None):
    at = _aware(at or timezone.now())
    summaries = []
    prices = []
    for asset in Asset.objects.filter(is_active=True).order_by("ticker"):
        events = get_market_events(asset)
        summary = get_market_summary(asset, at=at, events=events)
        summaries.append(summary)
        prices.append(summary["current_price"])

    fti10 = (
        sum(prices, Decimal("0")) / Decimal(len(prices))
        if prices
        else Decimal("0")
    )
    ranked = sorted(
        summaries,
        key=lambda summary: summary["daily_change_pct"],
    )
    return {
        "as_of": at,
        "fti10": fti10,
        "assets": summaries,
        "top_gainers": list(reversed(ranked[-5:])),
        "top_losers": ranked[:5],
    }
