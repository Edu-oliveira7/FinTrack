from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q


class Order(models.Model):
    class Side(models.TextChoices):
        BUY = "BUY", "Compra"
        SELL = "SELL", "Venda"

    class OrderType(models.TextChoices):
        MARKET = "MARKET", "Mercado"
        LIMIT = "LIMIT", "Limitada"

    class Status(models.TextChoices):
        PENDING = "PENDING", "Pendente"
        EXECUTED = "EXECUTED", "Executada"
        CANCELLED = "CANCELLED", "Cancelada"
        REJECTED = "REJECTED", "Rejeitada"

    account = models.ForeignKey(
        "accounts.Account", on_delete=models.CASCADE, related_name="orders"
    )
    asset = models.ForeignKey(
        "market.Asset", on_delete=models.PROTECT, related_name="orders"
    )
    side = models.CharField(max_length=4, choices=Side.choices)
    order_type = models.CharField(max_length=6, choices=OrderType.choices)
    status = models.CharField(
        max_length=10, choices=Status.choices, default=Status.PENDING
    )
    quantity = models.DecimalField(max_digits=20, decimal_places=8)
    limit_price = models.DecimalField(
        max_digits=18, decimal_places=2, null=True, blank=True
    )
    execution_price = models.DecimalField(
        max_digits=18, decimal_places=2, null=True, blank=True
    )
    fee = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    reserved_cash = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    reserved_quantity = models.DecimalField(
        max_digits=20, decimal_places=8, default=0
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-created_at",)
        constraints = [
            models.CheckConstraint(
                condition=Q(quantity__gt=0), name="order_quantity_positive"
            ),
            models.CheckConstraint(
                condition=(
                    Q(order_type="LIMIT", limit_price__gt=0)
                    | Q(order_type="MARKET", limit_price__isnull=True)
                ),
                name="order_limit_price_matches_type",
            ),
        ]

    def __str__(self):
        return f"{self.get_side_display()} {self.quantity} {self.asset.ticker}"


class Transaction(models.Model):
    class Side(models.TextChoices):
        BUY = "BUY", "Compra"
        SELL = "SELL", "Venda"

    account = models.ForeignKey(
        "accounts.Account", on_delete=models.PROTECT, related_name="transactions"
    )
    asset = models.ForeignKey(
        "market.Asset", on_delete=models.PROTECT, related_name="transactions"
    )
    side = models.CharField(max_length=4, choices=Side.choices)
    quantity = models.DecimalField(max_digits=20, decimal_places=8)
    price = models.DecimalField(max_digits=18, decimal_places=2)
    fee = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    realized_profit = models.DecimalField(
        max_digits=18, decimal_places=2, default=0
    )
    executed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-executed_at",)
        constraints = [
            models.CheckConstraint(
                condition=Q(quantity__gt=0), name="transaction_quantity_positive"
            ),
            models.CheckConstraint(
                condition=Q(price__gt=0), name="transaction_price_positive"
            ),
            models.CheckConstraint(
                condition=Q(fee__gte=0), name="transaction_fee_non_negative"
            ),
        ]

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise ValidationError("Transactions are immutable.")
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("Transactions are immutable.")

    def __str__(self):
        return f"{self.get_side_display()} {self.quantity} {self.asset.ticker}"
