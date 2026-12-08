"""JSON API for the public micro-landing. HTMX receives the slot partial."""

from datetime import date
from uuid import UUID

from fastapi import (
    APIRouter,
    BackgroundTasks,
    File,
    HTTPException,
    Query,
    Request,
    UploadFile,
    status,
)
from fastapi.encoders import jsonable_encoder
from starlette.responses import JSONResponse, Response

from app.api.deps import SessionDep
from app.schemas.quotes import PublicProfile, PublicQuoteIn, PublicQuoteOut
from app.schemas.restaurant import (
    PublicOrderIn,
    PublicOrderOut,
    PublicRestaurantMenu,
    RestaurantOrderRead,
)
from app.services import quoting, restaurant_menu, restaurant_orders
from app.services.menu_photos import save_gallery_photo
from app.templating import templates

router = APIRouter(prefix="/public", tags=["public"])


def _event_date(value: str) -> date:
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="La fecha no es válida",
        )


@router.get("/orders/{public_token}", response_model=RestaurantOrderRead)
async def public_order_status(
    session: SessionDep, public_token: UUID
) -> RestaurantOrderRead:
    return await restaurant_orders.get_public_order(session, public_token)


@router.post("/orders/{public_token}/receipt", response_model=RestaurantOrderRead)
async def public_order_receipt(
    session: SessionDep,
    public_token: UUID,
    receipt: UploadFile = File(),
) -> RestaurantOrderRead:
    order = await restaurant_orders.get_public_order(session, public_token)
    # RestaurantOrderRead does not expose tenant_id; reload model for storage path.
    from app.models import RestaurantOrder
    from sqlmodel import select

    result = await session.exec(
        select(RestaurantOrder).where(RestaurantOrder.public_token == public_token)
    )
    row = result.first()
    tenant_id = row.tenant_id if row is not None else order.id
    url = await save_gallery_photo(tenant_id, receipt, folder_name="receipts")
    updated = await restaurant_orders.upload_receipt(session, public_token, url)
    await session.commit()
    return updated


@router.get("/{slug}", response_model=PublicProfile, response_model_exclude_none=True)
async def public_profile(session: SessionDep, slug: str) -> PublicProfile:
    page = await quoting.landing_page(session, slug)
    return quoting.public_profile(page)


@router.get("/{slug}/menu", response_model=PublicRestaurantMenu)
async def public_menu(session: SessionDep, slug: str) -> PublicRestaurantMenu:
    tenant = await quoting.tenant_by_slug(session, slug)
    return await restaurant_menu.public_menu(session, tenant)


@router.post(
    "/{slug}/orders",
    response_model=PublicOrderOut,
    status_code=status.HTTP_201_CREATED,
)
async def public_order(
    session: SessionDep, slug: str, data: PublicOrderIn, tasks: BackgroundTasks
) -> PublicOrderOut:
    created = await restaurant_orders.create_public_order(session, slug, data, tasks)
    await session.commit()
    return created


@router.get("/{slug}/slots")
async def public_slots(
    request: Request,
    session: SessionDep,
    slug: str,
    event_date: str = Query(alias="date"),
) -> Response:
    day = _event_date(event_date)
    tenant, slots = await quoting.public_slots(session, slug, day)
    if request.headers.get("hx-request"):
        message = quoting.UNAVAILABLE if not tenant.has_active_plan else None
        return templates.TemplateResponse(
            request,
            "public/slots.html",
            {"slots": slots, "event_date": day.isoformat(), "message": message},
        )
    return JSONResponse(jsonable_encoder(slots))


@router.post(
    "/{slug}/quotes",
    response_model=PublicQuoteOut,
    response_model_exclude_none=True,
    status_code=status.HTTP_201_CREATED,
)
async def public_quote(
    session: SessionDep, slug: str, data: PublicQuoteIn, tasks: BackgroundTasks
) -> PublicQuoteOut:
    created = await quoting.submit_public_quote(session, slug, data, tasks)
    await session.commit()
    return created
