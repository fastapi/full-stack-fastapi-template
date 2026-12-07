"""Contracts for the Orion concierge API."""

from datetime import date
from uuid import UUID

from pydantic import BaseModel, Field

from app.models.enums import LeadSource, ProviderType
from app.schemas.catalog import QuoteExtraIn
from app.schemas.quotes import PublicExtra, PublicPackage, PublicQuoteOut, PublicSlot


class ConciergeCategory(BaseModel):
    id: UUID
    name: str
    slug: str
    icon: str


class ConciergeProvider(BaseModel):
    id: UUID
    slug: str
    business_name: str
    concierge_priority_score: int
    provider_type: ProviderType = ProviderType.CATERING
    landing_url: str
    slots: list[PublicSlot]


class ConciergeDay(BaseModel):
    event_date: date
    slots: list[PublicSlot]


class ConciergeAvailability(BaseModel):
    provider_id: UUID
    business_name: str
    days: list[ConciergeDay]


class ConciergeMenu(BaseModel):
    provider_id: UUID
    business_name: str
    show_prices: bool
    packages: list[PublicPackage]
    extras: list[PublicExtra]


class ConciergeQuoteIn(BaseModel):
    provider_id: UUID
    source: LeadSource
    provider_type: ProviderType | None = None
    package_id: UUID
    event_date: date
    slot_id: UUID
    start_time: str | None = None
    setup_time: str | None = None
    guest_count: int = Field(ge=1)
    package_quantity: float = Field(default=1, gt=0)
    full_name: str
    phone: str
    whatsapp_phone: str
    email: str | None = None
    venue_address: str
    special_requests: str | None = None
    selected_options: dict[UUID, list[UUID]] = Field(default_factory=dict)
    extras: list[QuoteExtraIn] = Field(default_factory=list)
    delivery_zone_id: UUID | None = None


ConciergeQuoteOut = PublicQuoteOut
