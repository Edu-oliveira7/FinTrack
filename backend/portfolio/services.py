from datetime import timedelta
from decimal import Decimal

from django.db.models import Sum
from django.utils import timezone

from market.engine import get_price

from .models import PortfolioSnapshot, Position

PERFORMANCE_RANGES = {
    "1D": timedelta(days=1),
    "1S": timedelta(days=7),
    "1M": timedelta(days=30),
    "1A": timedelta(days=365),
}


def create_snapshot(account, at=None):
    at = at or timezone.now()
    positions_value = sum(
        (
            position.quantity * get_price(position.asset, at)
            for position in Position.objects.filter(account=account).select_related(
                "asset"
            )
        ),
        Decimal("0"),
    ).quantize(Decimal("0.01"))
    cash_balance = account.balance
    return PortfolioSnapshot.objects.create(
        account=account,
        cash_balance=cash_balance,
        positions_value=positions_value,
        total_value=cash_balance + positions_value,
    )


def get_portfolio_summary(account, at=None):
    at = at or timezone.now()
    positions = []
    positions_value = Decimal("0")
    total_unrealized = Decimal("0")
    for position in Position.objects.filter(account=account).select_related("asset"):
        price = get_price(position.asset, at)
        market_value = (position.quantity * price).quantize(Decimal("0.01"))
        invested_value = (position.quantity * position.average_price).quantize(
            Decimal("0.01")
        )
        unrealized = market_value - invested_value
        positions_value += market_value
        total_unrealized += unrealized
        positions.append(
            {
                "ticker": position.asset.ticker,
                "name": position.asset.name,
                "quantity": position.quantity,
                "average_price": position.average_price,
                "current_price": price,
                "market_value": market_value,
                "unrealized_profit": unrealized,
                "unrealized_profit_pct": (
                    unrealized / invested_value * Decimal("100")
                    if invested_value
                    else Decimal("0")
                ),
            }
        )

    total_value = account.balance + positions_value
    for position in positions:
        position["allocation_pct"] = (
            position["market_value"] / total_value * Decimal("100")
            if total_value
            else Decimal("0")
        )

    realized = account.transactions.aggregate(total=Sum("realized_profit"))["total"]
    return {
        "cash_balance": account.balance,
        "positions_value": positions_value,
        "total_value": total_value,
        "unrealized_profit": total_unrealized,
        "realized_profit": realized or Decimal("0"),
        "positions": positions,
    }


def get_performance(account, range_name="1D", at=None):
    if range_name not in PERFORMANCE_RANGES:
        raise ValueError("Período inválido. Use 1D, 1S, 1M ou 1A.")
    at = at or timezone.now()
    start = at - PERFORMANCE_RANGES[range_name]
    snapshots = PortfolioSnapshot.objects.filter(
        account=account,
        captured_at__gte=start,
        captured_at__lte=at,
    ).order_by("captured_at", "pk")
    return [
        {"time": snapshot.captured_at, "value": snapshot.total_value}
        for snapshot in snapshots
    ]
