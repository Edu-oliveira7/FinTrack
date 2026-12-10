from rest_framework import serializers


class RankingEntrySerializer(serializers.Serializer):
    username = serializers.CharField()
    profitability_pct = serializers.DecimalField(
        max_digits=18, decimal_places=6
    )
    total_value = serializers.DecimalField(max_digits=18, decimal_places=2)
    updated_at = serializers.DateTimeField()
