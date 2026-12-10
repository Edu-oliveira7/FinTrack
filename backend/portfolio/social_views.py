from rest_framework import mixins, viewsets

from .models import Notification, PriceAlert, Watchlist
from .social_serializers import (
    NotificationSerializer,
    PriceAlertSerializer,
    WatchlistSerializer,
)


class WatchlistViewSet(viewsets.ModelViewSet):
    serializer_class = WatchlistSerializer

    def get_queryset(self):
        return Watchlist.objects.filter(
            account=self.request.user.account
        ).select_related("asset")

    def perform_create(self, serializer):
        serializer.save(account=self.request.user.account)


class PriceAlertViewSet(viewsets.ModelViewSet):
    serializer_class = PriceAlertSerializer

    def get_queryset(self):
        return PriceAlert.objects.filter(
            account=self.request.user.account
        ).select_related("asset")

    def perform_create(self, serializer):
        serializer.save(account=self.request.user.account)


class NotificationViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    viewsets.GenericViewSet,
):
    serializer_class = NotificationSerializer
    http_method_names = ("get", "patch", "head", "options")

    def get_queryset(self):
        return Notification.objects.filter(
            account=self.request.user.account
        )
