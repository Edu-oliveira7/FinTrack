from rest_framework import serializers

from trading.models import Transaction

from .models import PortfolioSnapshot, Position


class PositionSerializer(serializers.ModelSerializer):
    ticker = serializers.CharField(source="asset.ticker", read_only=True)
    name = serializers.CharField(source="asset.name", read_only=True)
    current_price = serializers.DecimalField(
        max_digits=18, decimal_places=2, read_only=True
    )
    market_value = serializers.DecimalField(
        max_digits=18, decimal_places=2, read_only=True
    )
    unrealized_profit = serializers.DecimalField(
        max_digits=18, decimal_places=2, read_only=True
    )
    unrealized_profit_pct = serializers.DecimalField(
        max_digits=18, decimal_places=6, read_only=True
    )
    allocation_pct = serializers.DecimalField(
        max_digits=18, decimal_places=6, read_only=True
    )

    class Meta:
        model = Position
        fields = (
            "ticker",
            "name",
            "quantity",
            "average_price",
            "current_price",
            "market_value",
            "unrealized_profit",
            "unrealized_profit_pct",
            "allocation_pct",
        )


class PortfolioSnapshotSerializer(serializers.ModelSerializer):
    class Meta:
        model = PortfolioSnapshot
        fields = ("cash_balance", "positions_value", "total_value", "captured_at")


class PerformancePointSerializer(serializers.Serializer):
    time = serializers.DateTimeField()
    value = serializers.DecimalField(max_digits=18, decimal_places=2)


class TransactionSerializer(serializers.ModelSerializer):
    ticker = serializers.CharField(source="asset.ticker", read_only=True)

    class Meta:
        model = Transaction
        fields = (
            "id",
            "ticker",
            "side",
            "quantity",
            "price",
            "fee",
            "realized_profit",
            "executed_at",
        )
