from django.contrib import admin
from .models import Crypto, Wallet, Operation, OperationLog


@admin.register(Crypto)
class CryptoAdmin(admin.ModelAdmin):
    list_display = ("name", "network", "ticker", "type", "created_at")
    search_fields = ("name", "network", "ticker", "type", "created_at")


@admin.register(Wallet)
class WalletAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "crypto",
        "cold_wallet",
        "base_balance",
        "current_balance",
        "created_at",
        "updated_at",
    )
    search_fields = (
        "name",
        "crypto",
        "cold_wallet",
        "base_balance",
        "current_balance",
        "created_at",
        "updated_at",
    )


@admin.register(Operation)
class OperationAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "stable_wallet",
        "volatile_wallet",
        "cold_wallet",
        "latest_exchange_pair",
        "signal_result",
        "latest_exchange_public_id",
        "latest_exchange_status",
        "is_active",
        "created_at",
        "updated_at",
    )
    search_fields = (
        "name",
        "stable_wallet",
        "volatile_wallet",
        "cold_wallet",
        "latest_exchange_pair",
        "signal_result",
        "latest_exchange_public_id",
        "latest_exchange_status",
        "created_at",
        "updated_at",
    )
    list_editable = ("is_active",)


@admin.register(OperationLog)
class OperationLogAdmin(admin.ModelAdmin):
    list_display = ("operation", "message", "created_at")
    search_fields = ("operation", "message", "created_at")
