from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from .engine import get_candles, get_overview
from .models import Asset
from .serializers import AssetSerializer, CandleSerializer
from portfolio.alert_services import process_price_alerts
from trading.services import process_pending_orders


@api_view(["GET"])
@permission_classes([AllowAny])
def market_overview(request):
    at = timezone.now()
    process_pending_orders(at=at)
    process_price_alerts(at=at)
    overview = get_overview(at=at)
    return Response(overview)


class AssetListView(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = AssetSerializer
    queryset = Asset.objects.filter(is_active=True).order_by("ticker")

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["as_of"] = getattr(self, "as_of", None) or timezone.now()
        return context

    def list(self, request, *args, **kwargs):
        self.as_of = timezone.now()
        process_pending_orders(at=self.as_of)
        process_price_alerts(at=self.as_of)
        return super().list(request, *args, **kwargs)


class AssetDetailView(generics.RetrieveAPIView):
    permission_classes = [AllowAny]
    serializer_class = AssetSerializer
    queryset = Asset.objects.filter(is_active=True)
    lookup_field = "ticker"

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["as_of"] = getattr(self, "as_of", None) or timezone.now()
        return context

    def retrieve(self, request, *args, **kwargs):
        self.as_of = timezone.now()
        process_pending_orders(at=self.as_of)
        process_price_alerts(asset_ticker=self.kwargs.get("ticker"), at=self.as_of)
        return super().retrieve(request, *args, **kwargs)


@api_view(["GET"])
@permission_classes([AllowAny])
def asset_history(request, ticker):
    asset = get_object_or_404(Asset, ticker=ticker, is_active=True)
    range_name = request.query_params.get("range", "1D").upper()
    at = timezone.now()
    process_pending_orders(asset_ticker=asset.ticker, at=at)
    process_price_alerts(asset_ticker=asset.ticker, at=at)
    try:
        candles = get_candles(asset, range_name=range_name, now=at)
    except ValueError as exc:
        return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
    return Response(
        {
            "ticker": asset.ticker,
            "range": range_name,
            "candles": CandleSerializer(candles, many=True).data,
        }
    )
