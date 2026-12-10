from django.db import models


class Position(models.Model):
    account = models.ForeignKey(
        "accounts.Account", on_delete=models.CASCADE, related_name="positions"
    )
    asset = models.ForeignKey(
        "market.Asset", on_delete=models.PROTECT, related_name="positions"
    )
    quantity = models.DecimalField(max_digits=20, decimal_places=8)
    average_price = models.DecimalField(max_digits=18, decimal_places=2)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=("account", "asset"), name="unique_position_per_account_asset"
            ),
            models.CheckConstraint(
                condition=models.Q(quantity__gt=0), name="position_quantity_positive"
            ),
        ]

    def __str__(self):
        return f"{self.account} - {self.asset.ticker}"


class PortfolioSnapshot(models.Model):
    account = models.ForeignKey(
        "accounts.Account", on_delete=models.CASCADE, related_name="snapshots"
    )
    cash_balance = models.DecimalField(max_digits=18, decimal_places=2)
    positions_value = models.DecimalField(max_digits=18, decimal_places=2)
    total_value = models.DecimalField(max_digits=18, decimal_places=2)
    captured_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-captured_at",)
        constraints = [
            models.CheckConstraint(
                condition=models.Q(cash_balance__gte=0),
                name="snapshot_cash_balance_non_negative",
            ),
            models.CheckConstraint(
                condition=models.Q(positions_value__gte=0),
                name="snapshot_positions_value_non_negative",
            ),
        ]

    def __str__(self):
        return f"{self.account} - {self.total_value} at {self.captured_at}"


class Watchlist(models.Model):
    account = models.ForeignKey(
        "accounts.Account", on_delete=models.CASCADE, related_name="watchlist"
    )
    asset = models.ForeignKey(
        "market.Asset", on_delete=models.CASCADE, related_name="watchlist_entries"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at",)
        constraints = [
            models.UniqueConstraint(
                fields=("account", "asset"), name="unique_watchlist_asset_per_account"
            )
        ]

    def __str__(self):
        return f"{self.account} - {self.asset.ticker}"


class PriceAlert(models.Model):
    class Condition(models.TextChoices):
        GREATER_THAN_OR_EQUAL = "GTE", "Maior ou igual"
        LESS_THAN_OR_EQUAL = "LTE", "Menor ou igual"

    account = models.ForeignKey(
        "accounts.Account", on_delete=models.CASCADE, related_name="price_alerts"
    )
    asset = models.ForeignKey(
        "market.Asset", on_delete=models.CASCADE, related_name="price_alerts"
    )
    condition = models.CharField(max_length=3, choices=Condition.choices)
    target_price = models.DecimalField(max_digits=18, decimal_places=2)
    triggered = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    triggered_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ("-created_at",)
        constraints = [
            models.CheckConstraint(
                condition=models.Q(target_price__gt=0),
                name="price_alert_target_positive",
            )
        ]

    def __str__(self):
        return f"{self.asset.ticker} alert {self.get_condition_display()} {self.target_price}"


class Notification(models.Model):
    class Kind(models.TextChoices):
        PRICE_ALERT = "PRICE_ALERT", "Alerta de preço"
        GENERAL = "GENERAL", "Geral"

    account = models.ForeignKey(
        "accounts.Account", on_delete=models.CASCADE, related_name="notifications"
    )
    kind = models.CharField(
        max_length=20, choices=Kind.choices, default=Kind.GENERAL
    )
    title = models.CharField(max_length=160)
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at",)

    def __str__(self):
        return self.title
