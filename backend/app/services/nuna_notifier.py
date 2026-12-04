"""Ask Nuna to send a WhatsApp template. Failures never reach the user response."""

from __future__ import annotations

import logging
from typing import Any
from urllib.parse import urlsplit
from uuid import UUID

import httpx
from fastapi import BackgroundTasks
from sqlmodel import select

from app.core.config import settings
from app.core.db import async_session_maker
from app.models import NotificationDispatch

logger = logging.getLogger(__name__)


def normalize_phone(value: str | None) -> str:
    raw = (value or "").strip().replace(" ", "")
    if not raw:
        return ""
    if raw.startswith("+"):
        return raw
    digits = "".join(character for character in raw if character.isdigit())
    return f"+{digits}" if digits else ""


def dispatch_whatsapp_flow(
    background_tasks: BackgroundTasks | None,
    flow: int,
    recipient_phone: str | None,
    params: dict[str, Any],
    language_code: str = "es_MX",
    dispatch_id: UUID | None = None,
) -> str:
    phone = normalize_phone(recipient_phone)
    if background_tasks is None or not phone:
        return "skipped"
    background_tasks.add_task(
        _send, flow, phone, params, language_code, dispatch_id
    )
    return "queued"


def _api_url() -> str:
    configured = settings.NUNA_API_URL.strip().rstrip("/")
    if configured:
        return configured
    parts = urlsplit(settings.NUNA_TOKEN_URL)
    return f"{parts.scheme}://{parts.netloc}/api/v1"


async def _send(
    flow: int,
    phone: str,
    params: dict[str, Any],
    language_code: str,
    dispatch_id: UUID | None,
) -> None:
    payload = {
        "flow": flow,
        "recipient_phone": phone,
        "language_code": language_code,
        "params": params,
        "source_app": "ibistro",
    }
    if settings.MOCK_MODE:
        logger.info("whatsapp flow %s to %s", flow, phone)
        await _mark(dispatch_id, "queued")
        return
    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            response = await client.post(
                f"{_api_url()}/notifications/dispatch-template",
                json=payload,
                headers={"X-Internal-Service-Key": settings.NUNA_INTERNAL_API_KEY},
            )
        if response.status_code >= 400:
            logger.error(
                "whatsapp flow %s returned %s", flow, response.status_code
            )
            await _mark(dispatch_id, "failed")
            return
        await _mark(dispatch_id, "sent")
    except Exception:
        logger.exception("whatsapp flow %s failed", flow)
        await _mark(dispatch_id, "failed")


async def _mark(dispatch_id: UUID | None, status: str) -> None:
    if dispatch_id is None:
        return
    try:
        async with async_session_maker() as session:
            result = await session.exec(
                select(NotificationDispatch).where(
                    NotificationDispatch.id == dispatch_id
                )
            )
            row = result.first()
            if row is None:
                return
            row.status = status
            session.add(row)
            await session.commit()
    except Exception:
        logger.exception("could not update notification dispatch %s", dispatch_id)
