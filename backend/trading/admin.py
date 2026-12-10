from django.contrib import admin

from .models import Order, Transaction


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("id", "account", "asset", "side", "order_type", "status", "created_at")
    list_filter = ("side", "order_type", "status")
    search_fields = ("account__user__username", "asset__ticker")
    readonly_fields = ("created_at", "updated_at")


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ("id", "account", "asset", "side", "quantity", "price", "executed_at")
    list_filter = ("side",)
    search_fields = ("account__user__username", "asset__ticker")
    readonly_fields = (
        "account",
        "asset",
        "side",
        "quantity",
        "price",
        "fee",
        "realized_profit",
        "executed_at",
    )

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
