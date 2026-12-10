from django.contrib import admin

from .models import Asset, MarketEvent


@admin.register(Asset)
class AssetAdmin(admin.ModelAdmin):
    list_display = ("ticker", "name", "sector", "initial_price", "is_active")
    list_filter = ("sector", "is_active")
    search_fields = ("ticker", "name")


@admin.register(MarketEvent)
class MarketEventAdmin(admin.ModelAdmin):
    list_display = ("title", "asset", "sector", "starts_at", "ends_at")
    list_filter = ("sector",)
    search_fields = ("title", "description", "asset__ticker")
