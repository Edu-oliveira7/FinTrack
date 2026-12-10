from rest_framework import serializers

from common.serializers import StrictSerializer
from market.models import Asset

from .models import Order


class OrderCreateSerializer(StrictSerializer):
    asset = serializers.SlugRelatedField(
        slug_field="ticker",
        queryset=Asset.objects.filter(is_active=True),
    )
    side = serializers.ChoiceField(choices=Order.Side.choices)
    quantity = serializers.DecimalField(
        max_digits=20,
        decimal_places=8,
        min_value=0,
    )
    order_type = serializers.ChoiceField(
        choices=Order.OrderType.choices,
        default=Order.OrderType.MARKET,
    )
    limit_price = serializers.DecimalField(
        max_digits=18,
        decimal_places=2,
        min_value=0,
        required=False,
    )

    def validate_quantity(self, value):
        if value <= 0:
            raise serializers.ValidationError("A quantidade deve ser maior que zero.")
        return value

    def validate_order_type(self, value):
        return value

    def validate(self, attrs):
        order_type = attrs["order_type"]
        limit_price = attrs.get("limit_price")
        if order_type == Order.OrderType.LIMIT:
            if limit_price is None or limit_price <= 0:
                raise serializers.ValidationError(
                    {"limit_price": "Informe um preço limite maior que zero."}
                )
        elif limit_price is not None:
            raise serializers.ValidationError(
                {"limit_price": "Preço limite só é válido para ordens limitadas."}
            )
        return attrs


class OrderSerializer(serializers.ModelSerializer):
    ticker = serializers.CharField(source="asset.ticker", read_only=True)

    class Meta:
        model = Order
        fields = (
            "id",
            "ticker",
            "side",
            "order_type",
            "status",
            "quantity",
            "limit_price",
            "execution_price",
            "fee",
            "created_at",
        )
        read_only_fields = fields
