from django import forms
from django.contrib import admin, messages
from django.http import HttpResponseRedirect
from django.shortcuts import get_object_or_404
from django.template.response import TemplateResponse
from django.urls import path, reverse

from .models import Crypto, Wallet, Operation, OperationLog, WalletTransferLog

# daemon/__init__.py calls django.setup() as a side effect of import (it's
# written as a script entrypoint, not a plain package). Importing it here at
# module level would run during Django's own app-loading pass (admin.py is
# autodiscovered as part of apps.populate()) and crash with "populate() isn't
# reentrant". Importing lazily inside the view avoids that; see transfer_view.


@admin.register(Crypto)
class CryptoAdmin(admin.ModelAdmin):
    list_display = ("name", "network", "ticker", "type", "created_at")
    search_fields = ("name", "network", "ticker", "type", "created_at")


class TransferForm(forms.Form):
    to_wallet = forms.ModelChoiceField(queryset=Wallet.objects.none(), label="Transfer to")
    amount = forms.DecimalField(
        required=False,
        max_digits=20,
        decimal_places=8,
        help_text="Leave blank to transfer the entire available balance.",
    )

    def __init__(self, *args, from_wallet: Wallet | None = None, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        if from_wallet is not None:
            self.fields["to_wallet"].queryset = Wallet.objects.exclude(pk=from_wallet.pk)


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
    actions = ["transfer_funds"]

    @admin.action(description="Transfer funds to another wallet")
    def transfer_funds(self, request, queryset):
        if queryset.count() != 1:
            self.message_user(
                request,
                "Select exactly one wallet to transfer from.",
                level=messages.ERROR,
            )
            return None

        wallet = queryset.first()
        url = reverse("admin:operation_wallet_transfer", args=[wallet.pk])
        return HttpResponseRedirect(url)

    def get_urls(self):
        custom_urls = [
            path(
                "<int:wallet_id>/transfer/",
                self.admin_site.admin_view(self.transfer_view),
                name="operation_wallet_transfer",
            ),
        ]
        return custom_urls + super().get_urls()

    def transfer_view(self, request, wallet_id):
        from daemon.transfer import WalletTransferService

        from_wallet = get_object_or_404(Wallet, pk=wallet_id)

        if request.method == "POST":
            form = TransferForm(request.POST, from_wallet=from_wallet)
            if form.is_valid():
                to_wallet = form.cleaned_data["to_wallet"]
                amount = form.cleaned_data["amount"]
                result = WalletTransferService().transfer(from_wallet, to_wallet, amount)

                if result.ok:
                    self.message_user(
                        request,
                        f"Transfer completed: {result.log}",
                        level=messages.SUCCESS,
                    )
                else:
                    self.message_user(
                        request,
                        f"Transfer {result.log.status.lower()}: {result.log.message}",
                        level=messages.ERROR,
                    )
                return HttpResponseRedirect(reverse("admin:operation_wallet_changelist"))
        else:
            form = TransferForm(from_wallet=from_wallet)

        context = {
            **self.admin_site.each_context(request),
            "form": form,
            "from_wallet": from_wallet,
            "title": f"Transfer funds from {from_wallet}",
            "opts": self.model._meta,
        }
        return TemplateResponse(
            request, "admin/operation/wallet/transfer_form.html", context
        )


@admin.register(WalletTransferLog)
class WalletTransferLogAdmin(admin.ModelAdmin):
    list_display = (
        "from_wallet",
        "to_wallet",
        "amount",
        "ticker_from",
        "ticker_to",
        "status",
        "created_at",
    )
    list_filter = ("status",)
    readonly_fields = [f.name for f in WalletTransferLog._meta.fields]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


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
