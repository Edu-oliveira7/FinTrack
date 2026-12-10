from decimal import Decimal

from django.db import models


class Asset(models.Model):
    ticker = models.CharField(max_length=16, unique=True)
    name = models.CharField(max_length=120)
    sector = models.CharField(max_length=80)
    initial_price = models.DecimalField(max_digits=18, decimal_places=2)
    volatility = models.DecimalField(max_digits=12, decimal_places=8)
    trend = models.DecimalField(max_digits=12, decimal_places=8)
    seed = models.BigIntegerField()
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("ticker",)
        constraints = [
            models.CheckConstraint(
                condition=models.Q(initial_price__gte=Decimal("0.01")),
                name="asset_initial_price_minimum",
            ),
            models.CheckConstraint(
                condition=models.Q(volatility__gte=0),
                name="asset_volatility_non_negative",
            ),
        ]

    def __str__(self):
        return f"{self.ticker} - {self.name}"


class MarketEvent(models.Model):
    asset = models.ForeignKey(
        Asset,
        on_delete=models.CASCADE,
        related_name="market_events",
        null=True,
        blank=True,
    )
    sector = models.CharField(max_length=80, blank=True)
    title = models.CharField(max_length=160)
    description = models.TextField()
    trend_delta = models.DecimalField(max_digits=12, decimal_places=8)
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-starts_at",)
        constraints = [
            models.CheckConstraint(
                condition=models.Q(ends_at__gt=models.F("starts_at")),
                name="market_event_end_after_start",
            )
        ]

    def __str__(self):
        return self.title
