from django.contrib import admin

from .models import Notification, PortfolioSnapshot, Position, PriceAlert, Watchlist


@admin.register(Position)
class PositionAdmin(admin.ModelAdmin):
    list_display = ("account", "asset", "quantity", "average_price", "updated_at")
    search_fields = ("account__user__username", "asset__ticker")


@admin.register(PortfolioSnapshot)
class PortfolioSnapshotAdmin(admin.ModelAdmin):
    list_display = ("account", "cash_balance", "positions_value", "total_value", "captured_at")
    list_filter = ("captured_at",)
    search_fields = ("account__user__username",)
    readonly_fields = ("captured_at",)


@admin.register(Watchlist)
class WatchlistAdmin(admin.ModelAdmin):
    list_display = ("account", "asset", "created_at")
    search_fields = ("account__user__username", "asset__ticker")
    readonly_fields = ("created_at",)


@admin.register(PriceAlert)
class PriceAlertAdmin(admin.ModelAdmin):
    list_display = ("account", "asset", "condition", "target_price", "triggered")
    list_filter = ("condition", "triggered")
    search_fields = ("account__user__username", "asset__ticker")
    readonly_fields = ("created_at", "triggered_at")


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ("account", "kind", "title", "is_read", "created_at")
    list_filter = ("kind", "is_read")
    search_fields = ("account__user__username", "title", "message")
    readonly_fields = ("created_at",)
