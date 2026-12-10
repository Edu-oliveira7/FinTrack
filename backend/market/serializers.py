from rest_framework import serializers

from .models import Asset


class AssetSerializer(serializers.ModelSerializer):
    current_price = serializers.SerializerMethodField()
    opening_price = serializers.SerializerMethodField()
    daily_change_pct = serializers.SerializerMethodField()

    class Meta:
        model = Asset
        fields = (
            "ticker",
            "name",
            "sector",
            "initial_price",
            "current_price",
            "opening_price",
            "daily_change_pct",
        )

    def _summary(self, obj):
        summaries = self.context.setdefault("_market_summaries", {})
        if obj.pk not in summaries:
            from .engine import get_market_events, get_market_summary

            at = self.context.get("as_of")
            events = get_market_events(obj)
            summaries[obj.pk] = get_market_summary(obj, at=at, events=events)
        return summaries[obj.pk]

    def get_current_price(self, obj):
        return self._summary(obj)["current_price"]

    def get_opening_price(self, obj):
        return self._summary(obj)["opening_price"]

    def get_daily_change_pct(self, obj):
        return self._summary(obj)["daily_change_pct"]


class CandleSerializer(serializers.Serializer):
    time = serializers.DateTimeField()
    open = serializers.DecimalField(max_digits=18, decimal_places=2)
    high = serializers.DecimalField(max_digits=18, decimal_places=2)
    low = serializers.DecimalField(max_digits=18, decimal_places=2)
    close = serializers.DecimalField(max_digits=18, decimal_places=2)
