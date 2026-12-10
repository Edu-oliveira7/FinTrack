from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.utils import timezone

from accounts.models import Account
from portfolio.models import PortfolioSnapshot

RANKING_PERIODS = {
    "weekly": timedelta(days=7),
    "monthly": timedelta(days=30),
    "overall": None,
}


def get_ranking(period="overall", at=None):
    if period not in RANKING_PERIODS:
        raise ValueError("Período inválido. Use weekly, monthly ou overall.")
    at = at or timezone.now()
    cutoff = at - RANKING_PERIODS[period] if RANKING_PERIODS[period] else None
    results = []
    accounts = Account.objects.select_related("user").all()

    for account in accounts:
        snapshots = PortfolioSnapshot.objects.filter(
            account=account,
            captured_at__lte=at,
        )
        if not snapshots.exists():
            continue
        if period == "overall":
            latest = snapshots.order_by("-captured_at", "-pk").first()
            baseline_value = settings.INITIAL_BALANCE
        else:
            period_snapshots = snapshots.filter(captured_at__gte=cutoff)
            latest = period_snapshots.order_by("-captured_at", "-pk").first()
            if latest is None:
                continue
            baseline = snapshots.filter(captured_at__lt=cutoff).order_by(
                "-captured_at", "-pk"
            ).first()
            if baseline is None:
                baseline = period_snapshots.order_by("captured_at", "pk").first()
            baseline_value = baseline.total_value
        if baseline_value <= 0:
            profitability = Decimal("0")
        else:
            profitability = (
                (latest.total_value - baseline_value)
                / settings.INITIAL_BALANCE
                * Decimal("100")
            )
        results.append(
            {
                "username": account.user.username,
                "profitability_pct": profitability,
                "total_value": latest.total_value,
                "updated_at": latest.captured_at,
            }
        )

    results.sort(
        key=lambda item: (-item["profitability_pct"], item["username"].casefold())
    )
    return results
