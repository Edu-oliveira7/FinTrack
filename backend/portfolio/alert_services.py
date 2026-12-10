from django.db import transaction
from django.utils import timezone

from market.engine import get_market_events, get_price

from .models import Notification, PriceAlert


@transaction.atomic
def process_price_alerts(asset_ticker=None, at=None):
    at = at or timezone.now()
    alerts = PriceAlert.objects.filter(triggered=False).select_related(
        "account", "asset"
    )
    if asset_ticker:
        alerts = alerts.filter(asset__ticker=asset_ticker)

    triggered_alerts = []
    for alert_id in alerts.order_by("pk").values_list("pk", flat=True):
        alert = (
            PriceAlert.objects.select_for_update()
            .select_related("account", "asset")
            .filter(pk=alert_id, triggered=False)
            .first()
        )
        if alert is None:
            continue
        price = get_price(
            alert.asset,
            at,
            events=get_market_events(alert.asset),
        )
        should_trigger = (
            price >= alert.target_price
            if alert.condition == PriceAlert.Condition.GREATER_THAN_OR_EQUAL
            else price <= alert.target_price
        )
        if not should_trigger:
            continue

        alert.triggered = True
        alert.triggered_at = at
        alert.save(update_fields=("triggered", "triggered_at"))
        Notification.objects.create(
            account=alert.account,
            kind=Notification.Kind.PRICE_ALERT,
            title=f"Alerta de preço: {alert.asset.ticker}",
            message=(
                f"{alert.asset.ticker} atingiu R$ {price} "
                f"(alvo R$ {alert.target_price})."
            ),
        )
        triggered_alerts.append(alert)
    return triggered_alerts
