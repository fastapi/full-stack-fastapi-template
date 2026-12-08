from datetime import datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field

from app.models.enums import (
    FulfillmentType,
    PaymentMethod,
    PaymentStatus,
    RestaurantOrderStatus,
)


class MenuCategoryIn(BaseModel):
    name: str
    description: str = ""
    display_order: int = 0
    is_active: bool = True


class MenuCategoryUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    display_order: int | None = None
    is_active: bool | None = None


class MenuCategoryRead(BaseModel):
    id: UUID
    name: str
    description: str
    display_order: int
    is_active: bool


class VariantOptionIn(BaseModel):
    name: str
    price_delta: Decimal = Decimal("0.00")
    recipe_id: UUID | None = None
    is_available: bool = True
    display_order: int = 0


class VariantOptionUpdate(BaseModel):
    name: str | None = None
    price_delta: Decimal | None = None
    recipe_id: UUID | None = None
    is_available: bool | None = None
    display_order: int | None = None


class VariantOptionRead(BaseModel):
    id: UUID
    name: str
    price_delta: Decimal
    recipe_id: UUID | None = None
    is_available: bool
    display_order: int


class VariantGroupIn(BaseModel):
    name: str
    min_selections: int = 1
    max_selections: int = 1
    display_order: int = 0
    options: list[VariantOptionIn] = Field(default_factory=list)


class VariantGroupUpdate(BaseModel):
    name: str | None = None
    min_selections: int | None = None
    max_selections: int | None = None
    display_order: int | None = None


class VariantGroupRead(BaseModel):
    id: UUID
    name: str
    min_selections: int
    max_selections: int
    display_order: int
    options: list[VariantOptionRead] = Field(default_factory=list)


class MenuItemIn(BaseModel):
    menu_category_id: UUID
    name: str
    description: str = ""
    photo_url: str | None = None
    base_price: Decimal
    prep_time_minutes: int = 15
    recipe_id: UUID | None = None
    is_available: bool = True
    is_featured: bool = False
    display_order: int = 0
    variant_groups: list[VariantGroupIn] = Field(default_factory=list)


class MenuItemUpdate(BaseModel):
    menu_category_id: UUID | None = None
    name: str | None = None
    description: str | None = None
    photo_url: str | None = None
    base_price: Decimal | None = None
    prep_time_minutes: int | None = None
    recipe_id: UUID | None = None
    is_available: bool | None = None
    is_featured: bool | None = None
    display_order: int | None = None


class MenuItemRead(BaseModel):
    id: UUID
    menu_category_id: UUID
    category_name: str = ""
    name: str
    description: str
    photo_url: str | None = None
    base_price: Decimal
    prep_time_minutes: int
    recipe_id: UUID | None = None
    is_available: bool
    is_featured: bool
    display_order: int
    variant_groups: list[VariantGroupRead] = Field(default_factory=list)


class PublicDeliveryZone(BaseModel):
    id: UUID
    zone_name: str
    freight_cost: Decimal


class PublicMenuCategory(BaseModel):
    id: UUID
    name: str
    description: str
    display_order: int
    items: list[MenuItemRead] = Field(default_factory=list)


class PublicRestaurantMenu(BaseModel):
    categories: list[PublicMenuCategory] = Field(default_factory=list)
    delivery_zones: list[PublicDeliveryZone] = Field(default_factory=list)
    accepts_cash: bool = True
    accepts_transfer: bool = True
    transfer_instructions: str = ""
    show_prices: bool = True
    landing_headline: str = "Ordena directo de nuestro menú"


class OrderLineOptionIn(BaseModel):
    option_id: UUID


class OrderLineGroupIn(BaseModel):
    group_id: UUID
    option_ids: list[UUID] = Field(default_factory=list)


class OrderLineIn(BaseModel):
    menu_item_id: UUID
    quantity: int = Field(ge=1, le=99)
    notes: str = ""
    groups: list[OrderLineGroupIn] = Field(default_factory=list)


class PublicOrderIn(BaseModel):
    customer_name: str
    customer_phone: str
    fulfillment_type: FulfillmentType
    delivery_zone_id: UUID | None = None
    delivery_address: str = ""
    delivery_references: str = ""
    payment_method: PaymentMethod
    customer_notes: str | None = None
    items: list[OrderLineIn]


class PublicOrderOut(BaseModel):
    id: UUID
    order_number: str
    public_token: UUID
    status: RestaurantOrderStatus
    tracking_url: str
    total_amount: Decimal
    payment_method: PaymentMethod
    payment_status: PaymentStatus


class RestaurantOrderRead(BaseModel):
    id: UUID
    order_number: str
    public_token: UUID
    customer_name: str
    customer_phone: str
    fulfillment_type: FulfillmentType
    delivery_zone_id: UUID | None = None
    delivery_address: str = ""
    delivery_references: str = ""
    items_json: list[dict[str, Any]] = Field(default_factory=list)
    subtotal: Decimal
    delivery_fee: Decimal
    tax_amount: Decimal
    total_amount: Decimal
    payment_method: PaymentMethod
    payment_status: PaymentStatus
    receipt_file_url: str | None = None
    status: RestaurantOrderStatus
    customer_notes: str | None = None
    created_at: datetime
    tracking_url: str = ""


class RestaurantOrderStatusIn(BaseModel):
    status: RestaurantOrderStatus


class AvailabilityIn(BaseModel):
    is_available: bool


class RestaurantOrderCounts(BaseModel):
    new: int = 0
    accepted: int = 0
    preparing: int = 0
    ready: int = 0
    out_for_delivery: int = 0
    delivered: int = 0
    cancelled: int = 0
    active: int = 0
