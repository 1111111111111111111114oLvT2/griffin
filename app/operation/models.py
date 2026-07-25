from django.db import models
from django.utils.translation import gettext_lazy as _


class Crypto(models.Model):
    class BadgeType(models.TextChoices):
        STABLECOIN = "STABLECOIN", _("Stablecoin")
        PRIVACY = "PRIVACY", _("Privacy / Anon coin")
        MEME = "MEME", _("Meme coin")
        PAYMENT = "PAYMENT", _("Payment coin")
        PLATFORM = "PLATFORM", _("Smart‑contract / Platform token")
        UTILITY = "UTILITY", _("Utility token")
        GOVERNANCE = "GOVERNANCE", _("Governance token")
        DEFI = "DEFI", _("DeFi token")
        SECURITY = "SECURITY", _("Security token")
        RWA = "RWA", _("Real‑World Asset / Asset‑backed")
        NFT = "NFT", _("Non‑fungible token")
        EXCHANGE = "EXCHANGE", _("Exchange / CEX token")
        LP = "LP", _("Liquidity provider (LP) token")
        STAKING = "STAKING", _("Staking / Liquid‑staking token")
        BRIDGE = "BRIDGE", _("Bridge / Cross‑chain token")
        GAMING = "GAMING", _("Gaming / GameFi / Metaverse token")
        UNKNOWN = "UNKNOWN", _("Unknown / Other")

    name = models.CharField(max_length=256)
    network = models.CharField(max_length=256)
    ticker = models.CharField(max_length=25)
    contract_address = models.CharField(max_length=256, blank=True, null=True)
    type = models.CharField(
        max_length=20, choices=BadgeType.choices, default=BadgeType.UNKNOWN
    )
    max_supply = models.DecimalField(
        max_digits=20, decimal_places=8, default=0.0, null=True
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.ticker} (#{self.network})"


class Wallet(models.Model):
    name = models.CharField(max_length=100)
    crypto = models.ForeignKey(Crypto, on_delete=models.CASCADE)
    base_balance = models.DecimalField(
        max_digits=20, decimal_places=8, default=0.0, null=True
    )
    current_balance = models.DecimalField(
        max_digits=20, decimal_places=8, default=0.0, null=True
    )
    wallet_json_variable_name = models.CharField(max_length=256, blank=True, null=True)
    cold_wallet = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.name} Wallet"


class Operation(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField()
    stable_wallet = models.ForeignKey(
        Wallet,
        on_delete=models.CASCADE,
        related_name="stable_operations",
        help_text="Stable wallet to hold profits",
    )
    volatile_wallet = models.ForeignKey(
        Wallet,
        on_delete=models.CASCADE,
        related_name="volatile_operations",
        help_text="Volatile wallet to realize profit",
    )
    cold_wallet = models.ForeignKey(
        Wallet,
        on_delete=models.CASCADE,
        related_name="cold_operations",
        help_text="Cold Wallet to Secure Profits (only the address)",
    )
    latest_exchange_pair = models.CharField(max_length=256, blank=True, null=True)
    signal_result = models.JSONField(blank=True, null=True)
    latest_exchange_public_id = models.CharField(max_length=256, blank=True, null=True)
    latest_exchange_status = models.CharField(max_length=256, blank=True, null=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.name} Operation"


class OperationLog(models.Model):
    operation = models.ForeignKey(Operation, on_delete=models.CASCADE)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.operation} Log"


class WalletTransferLog(models.Model):
    """Audit trail for manual wallet-to-wallet transfers/swaps, independent
    of any Operation (unlike OperationLog, which requires one)."""

    class Status(models.TextChoices):
        SUCCESS = "SUCCESS", _("Success")
        REJECTED = "REJECTED", _("Rejected by automatic guardrail")
        FAILED = "FAILED", _("Failed")

    from_wallet = models.ForeignKey(
        Wallet, on_delete=models.CASCADE, related_name="transfers_sent"
    )
    to_wallet = models.ForeignKey(
        Wallet, on_delete=models.CASCADE, related_name="transfers_received"
    )
    amount = models.DecimalField(max_digits=20, decimal_places=8)
    ticker_from = models.CharField(max_length=25)
    ticker_to = models.CharField(max_length=25)
    exchange_id = models.CharField(max_length=256, blank=True, null=True)
    status = models.CharField(max_length=20, choices=Status.choices)
    message = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.ticker_from}->{self.ticker_to} {self.amount} ({self.status})"
