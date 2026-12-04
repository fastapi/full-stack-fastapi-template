"""Calls the internal iBistro routes on Nuna. Mock mode never leaves the process."""

import base64
import logging
from pathlib import Path
from urllib.parse import urlsplit

import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)
_TIMEOUT = 20.0


def _api_base() -> str:
    parts = urlsplit(settings.NUNA_TOKEN_URL)
    return f"{parts.scheme}://{parts.netloc}/api/v1"


def _authorization() -> dict[str, str]:
    raw = f"{settings.NUNA_CLIENT_ID}:{settings.NUNA_CLIENT_SECRET}".encode()
    token = base64.b64encode(raw).decode("ascii")
    return {"Authorization": f"Basic {token}"}


async def check_trial_eligibility(
    nuna_org_id: str, rfc: str, whatsapp_phone: str
) -> bool:
    if settings.MOCK_MODE:
        return True
    try:
        async with httpx.AsyncClient(timeout=_TIMEOUT) as client:
            response = await client.post(
                f"{_api_base()}/internal/ibistro/trial-eligibility",
                json={
                    "nuna_org_id": nuna_org_id,
                    "rfc": rfc,
                    "whatsapp_phone": whatsapp_phone,
                },
                headers=_authorization(),
            )
    except httpx.HTTPError:
        return False
    if response.status_code != 200:
        return False
    body = response.json()
    return bool(body.get("eligible"))


async def revoke_trial_eligibility(
    nuna_org_id: str, rfc: str, whatsapp_phone: str
) -> None:
    if settings.MOCK_MODE:
        return
    try:
        async with httpx.AsyncClient(timeout=_TIMEOUT) as client:
            await client.post(
                f"{_api_base()}/internal/ibistro/revoke-trial",
                json={
                    "nuna_org_id": nuna_org_id,
                    "rfc": rfc,
                    "whatsapp_phone": whatsapp_phone,
                },
                headers=_authorization(),
            )
    except httpx.HTTPError:
        return


async def sync_organization_profile(
    *,
    nuna_org_id: str,
    business_name: str,
    rfc: str,
    address: str,
    whatsapp_phone: str,
    logo_path: Path | None,
) -> None:
    if settings.MOCK_MODE:
        return
    data = {
        "nuna_org_id": nuna_org_id,
        "business_name": business_name,
        "rfc": rfc,
        "address": address,
        "whatsapp_phone": whatsapp_phone,
    }
    files = None
    if logo_path is not None and logo_path.is_file():
        suffix = logo_path.suffix.lower()
        content_type = {".png": "image/png", ".webp": "image/webp"}.get(
            suffix, "image/jpeg"
        )
        files = {
            "logo": (logo_path.name, logo_path.read_bytes(), content_type),
        }
    try:
        async with httpx.AsyncClient(timeout=_TIMEOUT) as client:
            await client.post(
                f"{_api_base()}/internal/ibistro/organization-profile",
                data=data,
                files=files,
                headers=_authorization(),
            )
    except httpx.HTTPError:
        return


async def fetch_entitlement(nuna_org_id: str) -> bool | None:
    """True or false from Nuna. None keeps the last stored plan flag."""
    if settings.MOCK_MODE:
        return None
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.post(
                f"{_api_base()}/internal/ibistro/entitlement",
                json={"nuna_org_id": nuna_org_id},
                headers=_authorization(),
            )
    except httpx.HTTPError:
        logger.exception("nuna entitlement unreachable")
        return None
    if response.status_code >= 500:
        return None
    if response.status_code != 200:
        logger.warning("nuna entitlement status %s", response.status_code)
        return None
    body = response.json()
    if not isinstance(body, dict) or "active" not in body:
        return None
    return bool(body["active"])


async def request_welcome_email(
    nuna_org_id: str, recipient_name: str | None = None
) -> bool:
    """Ask Nuna to send Brevo welcome (system_templates flow=7). Never raises."""
    if settings.MOCK_MODE:
        logger.info(
            "MOCK_MODE: skip iBistro welcome email for nuna_org_id=%s", nuna_org_id
        )
        return True
    payload: dict[str, str] = {"nuna_org_id": nuna_org_id}
    if recipient_name and recipient_name.strip():
        payload["recipient_name"] = recipient_name.strip()
    try:
        async with httpx.AsyncClient(timeout=_TIMEOUT) as client:
            response = await client.post(
                f"{_api_base()}/internal/ibistro/welcome-email",
                json=payload,
                headers=_authorization(),
            )
    except httpx.HTTPError:
        logger.exception("nuna welcome-email unreachable")
        return False
    if response.status_code != 200:
        logger.warning("nuna welcome-email status %s", response.status_code)
        return False
    body = response.json()
    return bool(isinstance(body, dict) and body.get("ok"))
