"""Build the parameter maps for iBistro WhatsApp flows 101-107."""

from __future__ import annotations

from decimal import Decimal
from uuid import UUID

from fastapi import BackgroundTasks
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from app.core.config import settings
from app.models import (
    Lead,
    NotificationDispatch,
    Quote,
    Reservation,
    RestaurantOrder,
    Tenant,
)
from app.schemas.quotes import NotificationRead
from app.services.nuna_notifier import dispatch_whatsapp_flow, normalize_phone

_TEMPLATES = {
    101: "ibistro_store_welcome",
    102: "ibistro_quote_received_client",
    103: "ibistro_quote_alert_store",
    104: "ibistro_quote_updated_client",
    105: "ibistro_reservation_confirmed_client",
    106: "ibistro_reservation_confirmed_store",
    107: "ibistro_reservation_updated_client",
}
# Keys must match Nuna system_parameter_translations.translated_value order.
_STORE_QUOTE = (
    "store_name",
    "client_name",
    "quote_folio",
    "event_date",
    "start_time",
    "package_summary",
    "guests",
    "formatted_total",
)
_STORE_RESERVATION = (
    "store_name",
    "client_name",
    "reservation_folio",
    "event_date",
    "time_range",
    "package_summary",
    "guests",
    "formatted_total",
)


async def notify_store_welcome(
    tasks: BackgroundTasks | None,
    session: AsyncSession,
    tenant: Tenant,
    owner_name: str,
) -> None:
    await _send(
        session,
        tasks,
        101,
        tenant.whatsapp_phone,
        {
            "owner_name": owner_name,
            "store_name": tenant.business_name,
            "settings_url": (
                f"{settings.IBISTRO_PUBLIC_BASE_URL.rstrip('/')}/dashboard/settings"
            ),
        },
        tenant.id,
        "store",
        tenant.id,
    )


async def notify_quote_created(
    tasks: BackgroundTasks | None,
    session: AsyncSession,
    tenant: Tenant,
    quote: Quote,
    lead: Lead,
    package_name: str,
) -> None:
    params = _quote_params(tenant, quote, lead, package_name)
    await _send(
        session,
        tasks,
        102,
        lead.whatsapp_phone or lead.phone,
        params,
        tenant.id,
        "quote",
        quote.id,
    )
    await _send(
        session,
        tasks,
        103,
        tenant.whatsapp_phone,
        _picked(params, _STORE_QUOTE),
        tenant.id,
        "quote",
        quote.id,
    )


async def notify_restaurant_order_created(
    tasks: BackgroundTasks | None,
    session: AsyncSession,
    tenant: Tenant,
    order: RestaurantOrder,
) -> None:
    params = _order_params(tenant, order)
    await _send(
        session,
        tasks,
        102,
        order.customer_phone,
        params,
        tenant.id,
        "order",
        order.id,
    )
    await _send(
        session,
        tasks,
        103,
        tenant.whatsapp_phone,
        _picked(params, _STORE_QUOTE),
        tenant.id,
        "order",
        order.id,
    )


async def notify_restaurant_order_status(
    tasks: BackgroundTasks | None,
    session: AsyncSession,
    tenant: Tenant,
    order: RestaurantOrder,
) -> None:
    params = _order_params(tenant, order)
    await _send(
        session,
        tasks,
        104,
        order.customer_phone,
        params,
        tenant.id,
        "order",
        order.id,
    )


async def notify_quote_updated(
    tasks: BackgroundTasks | None,
    session: AsyncSession,
    tenant: Tenant,
    quote: Quote,
    lead: Lead,
) -> None:
    params = _quote_params(tenant, quote, lead, "")
    await _send(
        session,
        tasks,
        104,
        lead.whatsapp_phone or lead.phone,
        params,
        tenant.id,
        "quote",
        quote.id,
    )


async def notify_reservation_confirmed(
    tasks: BackgroundTasks | None,
    session: AsyncSession,
    tenant: Tenant,
    quote: Quote,
    lead: Lead,
    reservation: Reservation,
) -> None:
    params = _reservation_params(tenant, quote, lead, reservation)
    await _send(
        session,
        tasks,
        105,
        lead.whatsapp_phone or lead.phone,
        params,
        tenant.id,
        "reservation",
        reservation.id,
    )
    await _send(
        session,
        tasks,
        106,
        tenant.whatsapp_phone,
        _picked(params, _STORE_RESERVATION),
        tenant.id,
        "reservation",
        reservation.id,
    )


async def notify_reservation_updated(
    tasks: BackgroundTasks | None,
    session: AsyncSession,
    tenant: Tenant,
    quote: Quote,
    lead: Lead,
    reservation: Reservation,
) -> None:
    params = _reservation_params(tenant, quote, lead, reservation)
    await _send(
        session,
        tasks,
        107,
        lead.whatsapp_phone or lead.phone,
        params,
        tenant.id,
        "reservation",
        reservation.id,
    )


async def dispatches_for(
    session: AsyncSession, tenant_id: UUID, entity_type: str, entity_id: UUID
) -> list[NotificationDispatch]:
    result = await session.exec(
        select(NotificationDispatch).where(
            NotificationDispatch.tenant_id == tenant_id,
            NotificationDispatch.entity_type == entity_type,
            NotificationDispatch.entity_id == entity_id,
        )
    )
    rows = list(result.all())
    rows.sort(key=lambda row: (row.created_at, str(row.id)))
    return rows


def notice_reads(rows: list[NotificationDispatch]) -> list[NotificationRead]:
    return [
        NotificationRead(
            id=row.id,
            flow=row.flow,
            template_name=row.template_name,
            recipient_phone=row.recipient_phone,
            status=row.status,
            created_at=row.created_at,
        )
        for row in rows
    ]


async def _send(
    session: AsyncSession,
    tasks: BackgroundTasks | None,
    flow: int,
    phone: str | None,
    params: dict[str, str],
    tenant_id: UUID,
    entity_type: str,
    entity_id: UUID,
) -> None:
    phone_text = normalize_phone(phone)
    if not phone_text:
        session.add(
            NotificationDispatch(
                tenant_id=tenant_id,
                entity_type=entity_type,
                entity_id=entity_id,
                flow=flow,
                template_name=_TEMPLATES[flow],
                recipient_phone="",
                status="skipped",
            )
        )
        return
    if tasks is None:
        return
    row = NotificationDispatch(
        tenant_id=tenant_id,
        entity_type=entity_type,
        entity_id=entity_id,
        flow=flow,
        template_name=_TEMPLATES[flow],
        recipient_phone=phone_text,
        status="queued",
    )
    session.add(row)
    await session.flush()
    dispatch_whatsapp_flow(
        tasks, flow, phone_text, params, dispatch_id=row.id
    )


def _quote_params(
    tenant: Tenant, quote: Quote, lead: Lead, package_name: str
) -> dict[str, str]:
    from app.services.quoting import money_text

    start_time = ""
    time_range = ""
    if quote.event_start is not None and quote.end_time is not None:
        time_range = f"{quote.event_start:%H:%M}–{quote.end_time:%H:%M}"
        start_time = f"{quote.event_start:%H:%M}"
    elif quote.event_start is not None:
        start_time = f"{quote.event_start:%H:%M}"
        time_range = start_time
    if not start_time.strip():
        start_time = "Por confirmar"
    if not time_range.strip():
        time_range = "Por confirmar"

    package_summary = _package_label(quote, package_name).strip() or "Paquete"
    client_name = (lead.full_name or "").strip() or "Cliente"
    store_name = (tenant.business_name or "").strip() or "Tienda"
    folio = str(quote.public_token)[:8].upper() or "SIN-FOLIO"
    client_phone = normalize_phone(lead.whatsapp_phone or lead.phone) or "N/D"
    formatted_total = money_text(quote.total_amount)

    return {
        "client_name": client_name,
        "store_name": store_name,
        "client_phone": client_phone,
        "quote_folio": folio,
        "reservation_folio": folio,
        "event_date": quote.event_date.isoformat(),
        "start_time": start_time,
        "time_range": time_range,
        "schedule": time_range,
        "guests": str(quote.guest_count),
        "package_summary": package_summary,
        "package_name": package_summary,
        "formatted_total": formatted_total,
        "total": formatted_total,
    }


def _reservation_params(
    tenant: Tenant, quote: Quote, lead: Lead, reservation: Reservation
) -> dict[str, str]:
    from app.services.quoting import money_text

    params = _quote_params(tenant, quote, lead, "")
    balance = reservation.total_amount - reservation.paid_amount
    if balance < 0:
        balance = Decimal("0")
    formatted_total = money_text(reservation.total_amount)
    formatted_deposit = money_text(reservation.paid_amount)
    formatted_balance = money_text(balance)
    params["guests"] = str(reservation.guest_count)
    params["formatted_total"] = formatted_total
    params["formatted_deposit"] = formatted_deposit
    params["formatted_balance"] = formatted_balance
    params["total"] = formatted_total
    params["deposit"] = formatted_deposit
    params["balance"] = formatted_balance
    return params


def _order_params(tenant: Tenant, order: RestaurantOrder) -> dict[str, str]:
    from app.services.quoting import money_text
    from app.services.restaurant_orders import status_label

    items = order.items_json or []
    names = [str(item.get("name") or "Platillo") for item in items[:3]]
    summary = ", ".join(names) if names else "Pedido"
    if len(items) > 3:
        summary = f"{summary} +{len(items) - 3}"
    client_name = (order.customer_name or "").strip() or "Cliente"
    store_name = (tenant.business_name or "").strip() or "Tienda"
    formatted_total = money_text(order.total_amount)
    folio = order.order_number or str(order.public_token)[:8].upper()
    tracking = (
        f"{settings.IBISTRO_PUBLIC_BASE_URL.rstrip('/')}/c/{tenant.slug}/order/{order.public_token}"
    )
    return {
        "client_name": client_name,
        "store_name": store_name,
        "client_phone": normalize_phone(order.customer_phone) or "N/D",
        "quote_folio": folio,
        "reservation_folio": folio,
        "event_date": order.created_at.date().isoformat() if order.created_at else "",
        "start_time": status_label(order.status),
        "time_range": status_label(order.status),
        "schedule": status_label(order.status),
        "guests": str(sum(int(item.get("quantity") or 0) for item in items) or 1),
        "package_summary": summary,
        "package_name": summary,
        "formatted_total": formatted_total,
        "total": formatted_total,
        "tracking_url": tracking,
    }


def _package_label(quote: Quote, fallback: str) -> str:
    from app.services.quoting import _variant_text

    payload = quote.selected_extras_json or {}
    name = str(payload.get("package_name") or fallback or "")
    raw = payload.get("options")
    lines: list[dict[str, str]] = []
    if isinstance(raw, list):
        for item in raw:
            if isinstance(item, dict):
                lines.append({str(key): str(value) for key, value in item.items()})
    variants = _variant_text(lines)
    if name and variants:
        return f"{name}. {variants}"
    return name or variants


def _picked(params: dict[str, str], keys: tuple[str, ...]) -> dict[str, str]:
    return {key: params[key] for key in keys if key in params}
