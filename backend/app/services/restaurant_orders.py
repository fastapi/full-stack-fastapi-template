"""Public restaurant orders and kitchen desk status transitions."""

from __future__ import annotations

from decimal import Decimal
from typing import Any
from uuid import UUID

from fastapi import BackgroundTasks, HTTPException, status
from sqlmodel import func, select
from sqlmodel.ext.asyncio.session import AsyncSession

from app.core.config import settings
from app.models import (
    DeliveryZone,
    Lead,
    MenuItem,
    MenuItemVariantGroup,
    MenuItemVariantOption,
    RestaurantOrder,
    Tenant,
    Warehouse,
)
from app.models.enums import (
    FulfillmentType,
    LeadSource,
    PaymentMethod,
    PaymentStatus,
    RestaurantOrderStatus,
)
from app.schemas.restaurant import (
    PublicOrderIn,
    PublicOrderOut,
    RestaurantOrderCounts,
    RestaurantOrderRead,
)
from app.services.catalog_common import clean_name, clean_text, owned
from app.services.menu_catalog import explosion_for_recipe
from app.services.inventory_service import sell_physical
from app.services.provider_types import has_restaurant
from app.services.quoting import (
    quote_totals,
    require_phone,
    tenant_by_slug,
)
from app.services.reservations import tenant_tax_rate

_ACTIVE = {
    RestaurantOrderStatus.NEW,
    RestaurantOrderStatus.ACCEPTED,
    RestaurantOrderStatus.PREPARING,
    RestaurantOrderStatus.READY,
    RestaurantOrderStatus.OUT_FOR_DELIVERY,
}

_STATUS_NOTIFY = {
    RestaurantOrderStatus.ACCEPTED,
    RestaurantOrderStatus.READY,
    RestaurantOrderStatus.OUT_FOR_DELIVERY,
}


async def create_public_order(
    session: AsyncSession,
    slug: str,
    data: PublicOrderIn,
    tasks: BackgroundTasks | None = None,
) -> PublicOrderOut:
    tenant = await tenant_by_slug(session, slug)
    if not tenant.has_active_plan:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Este negocio no está disponible temporalmente",
        )
    if not has_restaurant(tenant.provider_types):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Este negocio no acepta pedidos de restaurante",
        )
    if not data.items:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Agrega al menos un platillo",
        )
    phone = require_phone(data.customer_phone)
    customer_name = clean_name(data.customer_name)
    fulfillment = data.fulfillment_type
    delivery_fee = Decimal("0.00")
    delivery_zone_id = None
    delivery_address = ""
    delivery_references = ""
    if fulfillment is FulfillmentType.DELIVERY:
        if data.delivery_zone_id is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Selecciona la zona de entrega",
            )
        zone = await owned(
            session,
            DeliveryZone,
            data.delivery_zone_id,
            tenant.id,
            "No se encontró la zona de entrega",
        )
        delivery_zone_id = zone.id
        delivery_fee = zone.freight_cost
        delivery_address = clean_name(data.delivery_address, limit=500)
        delivery_references = clean_text(data.delivery_references)
    if data.payment_method is PaymentMethod.CASH and not tenant.accepts_cash:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Este negocio no acepta efectivo",
        )
    if data.payment_method is PaymentMethod.TRANSFER and not tenant.accepts_transfer:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Este negocio no acepta transferencia",
        )

    priced_items, subtotal = await _price_items(session, tenant.id, data.items)
    rate = tenant_tax_rate(tenant)
    _, tax, total = quote_totals(
        subtotal + delivery_fee, Decimal("0.00"), rate, rate > 0
    )
    lead = await _upsert_lead(session, tenant.id, customer_name, phone)
    order_number = await _next_order_number(session, tenant.id)
    order = RestaurantOrder(
        tenant_id=tenant.id,
        order_number=order_number,
        lead_id=lead.id,
        customer_name=customer_name,
        customer_phone=phone,
        fulfillment_type=fulfillment,
        delivery_zone_id=delivery_zone_id,
        delivery_address=delivery_address,
        delivery_references=delivery_references,
        items_json=priced_items,
        subtotal=subtotal,
        delivery_fee=delivery_fee,
        tax_amount=tax,
        total_amount=total,
        payment_method=data.payment_method,
        payment_status=PaymentStatus.UNPAID,
        status=RestaurantOrderStatus.NEW,
        customer_notes=clean_text(data.customer_notes) or None,
    )
    session.add(order)
    await session.flush()
    from app.services.whatsapp_flows import notify_restaurant_order_created

    await notify_restaurant_order_created(tasks, session, tenant, order)
    return PublicOrderOut(
        id=order.id,
        order_number=order.order_number,
        public_token=order.public_token,
        status=order.status,
        tracking_url=_tracking_url(tenant.slug, order.public_token),
        total_amount=order.total_amount,
        payment_method=order.payment_method,
        payment_status=order.payment_status,
    )


async def get_public_order(
    session: AsyncSession, public_token: UUID
) -> RestaurantOrderRead:
    order = await _by_token(session, public_token)
    tenant = await session.get(Tenant, order.tenant_id)
    slug = tenant.slug if tenant else ""
    return _order_read(order, slug)


async def upload_receipt(
    session: AsyncSession, public_token: UUID, receipt_url: str
) -> RestaurantOrderRead:
    order = await _by_token(session, public_token)
    if order.payment_method is not PaymentMethod.TRANSFER:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Solo los pedidos con transferencia pueden subir comprobante",
        )
    order.receipt_file_url = receipt_url
    session.add(order)
    await session.flush()
    tenant = await session.get(Tenant, order.tenant_id)
    return _order_read(order, tenant.slug if tenant else "")


async def list_orders(
    session: AsyncSession,
    tenant: Tenant,
    *,
    status_filter: RestaurantOrderStatus | None = None,
) -> list[RestaurantOrderRead]:
    statement = select(RestaurantOrder).where(RestaurantOrder.tenant_id == tenant.id)
    if status_filter is not None:
        statement = statement.where(RestaurantOrder.status == status_filter)
    result = await session.exec(statement)
    rows = list(result.all())
    rows.sort(key=lambda row: row.created_at, reverse=True)
    return [_order_read(row, tenant.slug) for row in rows]


async def order_counts(session: AsyncSession, tenant: Tenant) -> RestaurantOrderCounts:
    result = await session.exec(
        select(RestaurantOrder.status, func.count())
        .where(RestaurantOrder.tenant_id == tenant.id)
        .group_by(RestaurantOrder.status)
    )
    counts = {status.value: 0 for status in RestaurantOrderStatus}
    for status_value, total in result.all():
        key = status_value.value if hasattr(status_value, "value") else str(status_value)
        counts[key] = int(total)
    active = sum(counts[status.value] for status in _ACTIVE)
    return RestaurantOrderCounts(
        new=counts["new"],
        accepted=counts["accepted"],
        preparing=counts["preparing"],
        ready=counts["ready"],
        out_for_delivery=counts["out_for_delivery"],
        delivered=counts["delivered"],
        cancelled=counts["cancelled"],
        active=active,
    )


async def update_status(
    session: AsyncSession,
    tenant: Tenant,
    order_id: UUID,
    new_status: RestaurantOrderStatus,
    tasks: BackgroundTasks | None = None,
) -> RestaurantOrderRead:
    order = await owned(
        session, RestaurantOrder, order_id, tenant.id, "No se encontró el pedido"
    )
    if order.status is RestaurantOrderStatus.CANCELLED:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="El pedido ya está cancelado",
        )
    if order.status is RestaurantOrderStatus.DELIVERED and new_status is not RestaurantOrderStatus.DELIVERED:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="El pedido ya fue entregado",
        )
    previous = order.status
    order.status = new_status
    session.add(order)
    await session.flush()
    if (
        new_status is RestaurantOrderStatus.ACCEPTED
        and not order.inventory_settled
        and previous is not RestaurantOrderStatus.ACCEPTED
    ):
        await _settle_inventory(session, tenant, order)
    if new_status in _STATUS_NOTIFY and new_status is not previous:
        from app.services.whatsapp_flows import notify_restaurant_order_status

        await notify_restaurant_order_status(tasks, session, tenant, order)
    return _order_read(order, tenant.slug)


async def _price_items(
    session: AsyncSession, tenant_id: UUID, lines: list[Any]
) -> tuple[list[dict[str, Any]], Decimal]:
    snapshot: list[dict[str, Any]] = []
    subtotal = Decimal("0.00")
    for line in lines:
        item = await owned(
            session, MenuItem, line.menu_item_id, tenant_id, "No se encontró el platillo"
        )
        if not item.is_available:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"{item.name} no está disponible",
            )
        groups = await session.exec(
            select(MenuItemVariantGroup).where(
                MenuItemVariantGroup.tenant_id == tenant_id,
                MenuItemVariantGroup.menu_item_id == item.id,
            )
        )
        group_rows = list(groups.all())
        selected_by_group = {
            group.group_id: list(dict.fromkeys(group.option_ids))
            for group in line.groups
        }
        chosen: list[dict[str, Any]] = []
        unit_price = item.base_price
        for group in group_rows:
            option_ids = selected_by_group.get(group.id, [])
            if len(option_ids) < group.min_selections:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                    detail=f"Completa las opciones de «{group.name}»",
                )
            if len(option_ids) > group.max_selections:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                    detail=f"Seleccionaste demasiadas opciones en «{group.name}»",
                )
            for option_id in option_ids:
                option = await owned(
                    session,
                    MenuItemVariantOption,
                    option_id,
                    tenant_id,
                    f"Opción inválida en «{group.name}»",
                )
                if option.variant_group_id != group.id:
                    raise HTTPException(
                        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                        detail=f"Opción inválida en «{group.name}»",
                    )
                if not option.is_available:
                    raise HTTPException(
                        status_code=status.HTTP_409_CONFLICT,
                        detail=f"{option.name} no está disponible",
                    )
                unit_price += option.price_delta
                chosen.append(
                    {
                        "group_id": str(group.id),
                        "group_name": group.name,
                        "option_id": str(option.id),
                        "option_name": option.name,
                        "price_delta": str(option.price_delta),
                        "recipe_id": str(option.recipe_id) if option.recipe_id else None,
                    }
                )
        line_total = unit_price * line.quantity
        subtotal += line_total
        snapshot.append(
            {
                "menu_item_id": str(item.id),
                "name": item.name,
                "quantity": line.quantity,
                "unit_price": str(unit_price),
                "line_total": str(line_total),
                "notes": clean_text(line.notes, limit=500),
                "recipe_id": str(item.recipe_id) if item.recipe_id else None,
                "variants": chosen,
            }
        )
    return snapshot, subtotal


async def _upsert_lead(
    session: AsyncSession, tenant_id: UUID, name: str, phone: str
) -> Lead:
    result = await session.exec(
        select(Lead).where(Lead.tenant_id == tenant_id, Lead.whatsapp_phone == phone)
    )
    lead = result.first()
    if lead is None:
        lead = Lead(
            tenant_id=tenant_id,
            full_name=name,
            phone=phone,
            whatsapp_phone=phone,
            source=LeadSource.MICRO_LANDING,
        )
        session.add(lead)
        await session.flush()
        return lead
    lead.full_name = name
    lead.phone = phone
    session.add(lead)
    await session.flush()
    return lead


async def _next_order_number(session: AsyncSession, tenant_id: UUID) -> str:
    result = await session.exec(
        select(func.count()).where(RestaurantOrder.tenant_id == tenant_id)
    )
    total = int(result.one() or 0)
    return f"ORD-{total + 1001}"


async def _by_token(session: AsyncSession, public_token: UUID) -> RestaurantOrder:
    result = await session.exec(
        select(RestaurantOrder).where(RestaurantOrder.public_token == public_token)
    )
    order = result.first()
    if order is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="No se encontró el pedido"
        )
    return order


async def _settle_inventory(
    session: AsyncSession, tenant: Tenant, order: RestaurantOrder
) -> None:
    warehouse_result = await session.exec(
        select(Warehouse).where(
            Warehouse.tenant_id == tenant.id, Warehouse.is_primary.is_(True)
        )
    )
    warehouse = warehouse_result.first()
    if warehouse is None:
        warehouse_result = await session.exec(
            select(Warehouse).where(Warehouse.tenant_id == tenant.id)
        )
        warehouse = warehouse_result.first()
    if warehouse is None:
        order.inventory_settled = True
        session.add(order)
        return
    needs: dict[UUID, float] = {}
    for line in order.items_json or []:
        quantity = float(line.get("quantity") or 0)
        recipe_id = line.get("recipe_id")
        if recipe_id and quantity > 0:
            for need in await explosion_for_recipe(
                session, tenant.id, UUID(str(recipe_id)), quantity
            ):
                needs[need.ingredient_id] = needs.get(need.ingredient_id, 0.0) + float(
                    need.gross_qty
                )
        for variant in line.get("variants") or []:
            variant_recipe = variant.get("recipe_id")
            if variant_recipe and quantity > 0:
                for need in await explosion_for_recipe(
                    session, tenant.id, UUID(str(variant_recipe)), quantity
                ):
                    needs[need.ingredient_id] = needs.get(
                        need.ingredient_id, 0.0
                    ) + float(need.gross_qty)
    if needs:
        try:
            await sell_physical(
                session,
                tenant_id=tenant.id,
                warehouse_id=warehouse.id,
                quantities=needs,
                reference_id=order.id,
            )
        except HTTPException:
            # Kitchen can still accept; stock shortage should not block service.
            pass
    order.inventory_settled = True
    session.add(order)


def _tracking_url(slug: str, public_token: UUID) -> str:
    base = settings.IBISTRO_PUBLIC_BASE_URL.rstrip("/")
    return f"{base}/c/{slug}/order/{public_token}"


def _order_read(order: RestaurantOrder, slug: str) -> RestaurantOrderRead:
    return RestaurantOrderRead(
        id=order.id,
        order_number=order.order_number,
        public_token=order.public_token,
        customer_name=order.customer_name,
        customer_phone=order.customer_phone,
        fulfillment_type=order.fulfillment_type,
        delivery_zone_id=order.delivery_zone_id,
        delivery_address=order.delivery_address,
        delivery_references=order.delivery_references,
        items_json=list(order.items_json or []),
        subtotal=order.subtotal,
        delivery_fee=order.delivery_fee,
        tax_amount=order.tax_amount,
        total_amount=order.total_amount,
        payment_method=order.payment_method,
        payment_status=order.payment_status,
        receipt_file_url=order.receipt_file_url,
        status=order.status,
        customer_notes=order.customer_notes,
        created_at=order.created_at,
        tracking_url=_tracking_url(slug, order.public_token) if slug else "",
    )


def status_label(value: RestaurantOrderStatus) -> str:
    return {
        RestaurantOrderStatus.NEW: "Recibido",
        RestaurantOrderStatus.ACCEPTED: "Aceptado",
        RestaurantOrderStatus.PREPARING: "En preparación",
        RestaurantOrderStatus.READY: "Listo",
        RestaurantOrderStatus.OUT_FOR_DELIVERY: "En camino",
        RestaurantOrderStatus.DELIVERED: "Entregado",
        RestaurantOrderStatus.CANCELLED: "Cancelado",
    }.get(value, value.value)
