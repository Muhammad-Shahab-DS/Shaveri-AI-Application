from pydantic import BaseModel, Field
from typing import Optional


class RechargeRequest(BaseModel):
    package: str = Field(..., pattern="^(starter|popular|power|enterprise)$")
    mobile_number: str = Field(..., pattern=r"^\+92[0-9]{10}$")


class SubscribeRequest(BaseModel):
    plan_id: str


class CreditPackage(BaseModel):
    slug: str
    name: str
    credits: int
    price_pkr: int


class PlanResponse(BaseModel):
    id: str
    name: str
    slug: str
    price_pkr: int
    billing_cycle: str
    features: dict
    is_active: bool


class TransactionResponse(BaseModel):
    id: str
    tenant_id: str
    type: str
    amount: int
    balance_before: Optional[int] = None
    balance_after: Optional[int] = None
    description: str
    payment_method: Optional[str] = None
    payment_reference: Optional[str] = None
    created_at: Optional[str] = None


class PaymentOrderResponse(BaseModel):
    id: str
    tenant_id: str
    type: str
    amount_pkr: int
    status: str
    payment_method: str
    gateway_reference: Optional[str] = None
    created_at: Optional[str] = None


CREDIT_PACKAGES = {
    "starter": CreditPackage(slug="starter", name="Starter Pack", credits=1000, price_pkr=999),
    "popular": CreditPackage(slug="popular", name="Popular Pack", credits=5000, price_pkr=4499),
    "power": CreditPackage(slug="power", name="Power Pack", credits=15000, price_pkr=11999),
    "enterprise": CreditPackage(slug="enterprise", name="Enterprise Pack", credits=50000, price_pkr=34999),
}
