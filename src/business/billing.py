import time
import uuid
import random
import logging
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

logger = logging.getLogger(__name__)


class SubscriptionTier(Enum):
    FREE = "free"
    STARTER = "starter"
    PROFESSIONAL = "professional"
    ENTERPRISE = "enterprise"
    ULTIMATE = "ultimate"


@dataclass
class SubscriptionPlan:
    tier: SubscriptionTier = SubscriptionTier.FREE
    price_monthly_usd: float = 0.0
    price_yearly_usd: float = 0.0
    max_users: int = 1
    max_translations_per_day: int = 100
    max_languages: int = 5
    max_storage_gb: float = 1.0
    api_rate_limit: int = 60
    features: list = field(default_factory=list)
    support_level: str = "community"

    @staticmethod
    def default_plans() -> dict:
        return {
            SubscriptionTier.FREE: SubscriptionPlan(
                tier=SubscriptionTier.FREE, price_monthly_usd=0, max_users=1, max_translations_per_day=100, features=["basic_translation", "speech_to_text"]),
            SubscriptionTier.STARTER: SubscriptionPlan(
                tier=SubscriptionTier.STARTER, price_monthly_usd=29, price_yearly_usd=290, max_users=5, max_translations_per_day=1000, max_languages=15,
                features=["basic_translation", "speech_to_text", "voice_clone", "emotion_preserve", "api_access"], support_level="email"),
            SubscriptionTier.PROFESSIONAL: SubscriptionPlan(
                tier=SubscriptionTier.PROFESSIONAL, price_monthly_usd=99, price_yearly_usd=990, max_users=25, max_translations_per_day=10000,
                max_languages=40, max_storage_gb=10, api_rate_limit=300,
                features=["basic_translation", "speech_to_text", "voice_clone", "emotion_preserve", "api_access", "agi_orchestration",
                          "quantum_optimization", "hpc_acceleration", "bci_integration", "lip_sync", "streaming", "analytics"],
                support_level="priority_email"),
            SubscriptionTier.ENTERPRISE: SubscriptionPlan(
                tier=SubscriptionTier.ENTERPRISE, price_monthly_usd=499, price_yearly_usd=4990, max_users=100, max_translations_per_day=100000,
                max_languages=40, max_storage_gb=100, api_rate_limit=1000,
                features=["all_professional", "holographic_projection", "metaverse_integration", "white_label", "custom_domain",
                          "sla_99_9", "dedicated_support", "on_premise_deployment", "audit_logs", "custom_integrations"],
                support_level="dedicated"),
            SubscriptionTier.ULTIMATE: SubscriptionPlan(
                tier=SubscriptionTier.ULTIMATE, price_monthly_usd=1999, price_yearly_usd=19990, max_users=1000, max_translations_per_day=1000000,
                max_languages=40, max_storage_gb=1000, api_rate_limit=5000,
                features=["all_enterprise", "nanotech_fabrication", "semiconductor_design", "full_agi", "quantum_supremacy",
                          "edge_mesh_deployment", "global_cdn", "custom_model_training", "sla_99_99", "24_7_concierge",
                          "dedicated_infrastructure", "soc2_compliance", "hipaa_compliance"],
                support_level="concierge"),
        }


@dataclass
class UsageRecord:
    user_id: str
    tier: SubscriptionTier
    translations_count: int = 0
    audio_minutes: float = 0.0
    storage_gb: float = 0.0
    api_calls: int = 0
    period_start: float = field(default_factory=time.time)
    period_end: float = 0.0

    def is_over_limit(self, plan: SubscriptionPlan) -> list[str]:
        violations = []
        if self.translations_count > plan.max_translations_per_day:
            violations.append(f"translation_limit: {self.translations_count}/{plan.max_translations_per_day}")
        if self.storage_gb > plan.max_storage_gb:
            violations.append(f"storage_limit: {self.storage_gb:.1f}/{plan.max_storage_gb}GB")
        return violations


@dataclass
class Invoice:
    invoice_id: str = field(default_factory=lambda: f"INV-{uuid.uuid4().hex[:8].upper()}")
    user_id: str = ""
    tier: SubscriptionTier = SubscriptionTier.FREE
    amount_usd: float = 0.0
    currency: str = "USD"
    status: str = "pending"
    period_start: float = field(default_factory=time.time)
    period_end: float = 0.0
    due_date: float = 0.0
    items: list = field(default_factory=list)
    paid_at: Optional[float] = None
    payment_method: str = ""

    def mark_paid(self, method: str = "card"):
        self.status = "paid"
        self.paid_at = time.time()
        self.payment_method = method

    def mark_overdue(self):
        if self.status == "pending" and time.time() > self.due_date:
            self.status = "overdue"

    def summary(self) -> dict:
        return {
            "invoice_id": self.invoice_id,
            "amount": f"${self.amount_usd:.2f}",
            "currency": self.currency,
            "status": self.status,
            "period": f"{time.ctime(self.period_start)} - {time.ctime(self.period_end)}",
            "due": time.ctime(self.due_date),
            "paid": time.ctime(self.paid_at) if self.paid_at else None,
        }


class PaymentProcessor:
    def __init__(self):
        self.transactions: list = []

    def charge(self, user_id: str, amount_usd: float, method: str = "card") -> dict:
        success = random.random() > 0.05
        tx = {
            "transaction_id": f"tx-{uuid.uuid4().hex[:12]}",
            "user_id": user_id,
            "amount_usd": amount_usd,
            "method": method,
            "success": success,
            "timestamp": time.time(),
        }
        self.transactions.append(tx)
        return tx

    def refund(self, transaction_id: str) -> dict:
        return {"transaction_id": transaction_id, "refunded": True, "timestamp": time.time()}


class BillingEngine:
    def __init__(self):
        self.plans = SubscriptionPlan.default_plans()
        self.subscriptions: dict[str, tuple[SubscriptionTier, float]] = {}
        self.usage: dict[str, UsageRecord] = {}
        self.invoices: list[Invoice] = []
        self.payment = PaymentProcessor()

    def get_plan(self, tier: SubscriptionTier) -> SubscriptionPlan:
        return self.plans.get(tier, self.plans[SubscriptionTier.FREE])

    def subscribe(self, user_id: str, tier: SubscriptionTier, annual: bool = False) -> dict:
        plan = self.get_plan(tier)
        price = plan.price_yearly_usd if annual else plan.price_monthly_usd
        self.subscriptions[user_id] = (tier, time.time())
        invoice = Invoice(
            user_id=user_id, tier=tier, amount_usd=price,
            period_end=time.time() + (365 if annual else 30) * 86400,
            due_date=time.time() + 7 * 86400,
            items=[f"{tier.value} - {'Yearly' if annual else 'Monthly'} subscription"],
        )
        self.invoices.append(invoice)
        logger.info(f"User {user_id} subscribed to {tier.value} (${price:.2f})")
        return {"user_id": user_id, "tier": tier.value, "price": price, "invoice_id": invoice.invoice_id}

    def track_usage(self, user_id: str, translations: int = 0, audio_minutes: float = 0, api_calls: int = 0):
        if user_id not in self.usage:
            self.usage[user_id] = UsageRecord(user_id=user_id, tier=self.get_user_tier(user_id))
        rec = self.usage[user_id]
        rec.translations_count += translations
        rec.audio_minutes += audio_minutes
        rec.api_calls += api_calls
        plan = self.get_plan(rec.tier)
        violations = rec.is_over_limit(plan)
        if violations:
            logger.warning(f"Usage limit exceeded for {user_id}: {violations}")
        return {"over_limit": len(violations) > 0, "violations": violations}

    def get_user_tier(self, user_id: str) -> SubscriptionTier:
        return self.subscriptions.get(user_id, (SubscriptionTier.FREE, 0))[0]

    def generate_invoice(self, user_id: str) -> Optional[Invoice]:
        tier = self.get_user_tier(user_id)
        plan = self.get_plan(tier)
        if plan.price_monthly_usd == 0:
            return None
        invoice = Invoice(user_id=user_id, tier=tier, amount_usd=plan.price_monthly_usd)
        self.invoices.append(invoice)
        return invoice

    def process_payment(self, invoice_id: str, method: str = "card") -> dict:
        for inv in self.invoices:
            if inv.invoice_id == invoice_id:
                tx = self.payment.charge(inv.user_id, inv.amount_usd, method)
                if tx["success"]:
                    inv.mark_paid(method)
                return tx
        return {"error": "invoice_not_found"}

    def get_status(self) -> dict:
        {k: v[0].value for k, v in self.subscriptions.items()}
        return {
            "plans": {t.value: {"price_monthly": p.price_monthly_usd, "max_users": p.max_users} for t, p in self.plans.items()},
            "active_subscriptions": len(self.subscriptions),
            "invoices_issued": len(self.invoices),
            "total_revenue": sum(i.amount_usd for i in self.invoices if i.status == "paid"),
        }


class AuditTrail:
    def __init__(self):
        self.entries: list = []

    def log(self, user_id: str, action: str, resource: str, details: dict = None, ip: str = ""):
        self.entries.append({
            "entry_id": f"audit-{uuid.uuid4().hex[:8]}",
            "user_id": user_id,
            "action": action,
            "resource": resource,
            "details": details or {},
            "ip_address": ip,
            "timestamp": time.time(),
        })

    def query(self, user_id: str = None, action: str = None, limit: int = 50) -> list:
        results = self.entries
        if user_id:
            results = [e for e in results if e["user_id"] == user_id]
        if action:
            results = [e for e in results if e["action"] == action]
        return sorted(results, key=lambda e: e["timestamp"], reverse=True)[:limit]

    def export(self, format: str = "json") -> list:
        return self.entries
