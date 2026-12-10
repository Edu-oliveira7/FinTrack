from rest_framework import serializers

from common.serializers import StrictModelSerializer
from market.models import Asset

from .models import Notification, PriceAlert, Watchlist


class WatchlistSerializer(StrictModelSerializer):
    ticker = serializers.CharField(source="asset.ticker", read_only=True)
    asset = serializers.SlugRelatedField(
        slug_field="ticker",
        queryset=Asset.objects.filter(is_active=True),
    )

    class Meta:
        model = Watchlist
        fields = ("id", "asset", "ticker", "created_at")
        read_only_fields = ("id", "created_at")

    def validate_asset(self, asset):
        account = self.context["request"].user.account
        existing = Watchlist.objects.filter(account=account, asset=asset)
        if self.instance:
            existing = existing.exclude(pk=self.instance.pk)
        if existing.exists():
            raise serializers.ValidationError("Este ativo já está na sua watchlist.")
        return asset


class PriceAlertSerializer(StrictModelSerializer):
    ticker = serializers.CharField(source="asset.ticker", read_only=True)
    asset = serializers.SlugRelatedField(
        slug_field="ticker",
        queryset=Asset.objects.filter(is_active=True),
    )

    class Meta:
        model = PriceAlert
        fields = (
            "id",
            "asset",
            "ticker",
            "condition",
            "target_price",
            "triggered",
            "created_at",
            "triggered_at",
        )
        read_only_fields = ("id", "triggered", "created_at", "triggered_at")

    def validate_target_price(self, value):
        if value <= 0:
            raise serializers.ValidationError("O preço-alvo deve ser maior que zero.")
        return value


class NotificationSerializer(StrictModelSerializer):
    class Meta:
        model = Notification
        fields = ("id", "kind", "title", "message", "is_read", "created_at")
        read_only_fields = ("id", "kind", "title", "message", "created_at")
