from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Query

from app.api.deps import CurrentActiveTenant, SessionDep
from app.models.enums import RestaurantOrderStatus
from app.schemas.restaurant import (
    RestaurantOrderCounts,
    RestaurantOrderRead,
    RestaurantOrderStatusIn,
)
from app.services import restaurant_menu, restaurant_orders

router = APIRouter(prefix="/restaurant-orders", tags=["restaurant-orders"])


@router.get("", response_model=list[RestaurantOrderRead])
async def list_orders(
    session: SessionDep,
    tenant: CurrentActiveTenant,
    status_filter: RestaurantOrderStatus | None = Query(default=None, alias="status"),
) -> list[RestaurantOrderRead]:
    restaurant_menu.require_restaurant(tenant)
    return await restaurant_orders.list_orders(
        session, tenant, status_filter=status_filter
    )


@router.get("/counts", response_model=RestaurantOrderCounts)
async def counts(
    session: SessionDep, tenant: CurrentActiveTenant
) -> RestaurantOrderCounts:
    restaurant_menu.require_restaurant(tenant)
    return await restaurant_orders.order_counts(session, tenant)


@router.patch("/{order_id}/status", response_model=RestaurantOrderRead)
async def patch_status(
    session: SessionDep,
    tenant: CurrentActiveTenant,
    order_id: UUID,
    data: RestaurantOrderStatusIn,
    tasks: BackgroundTasks,
) -> RestaurantOrderRead:
    restaurant_menu.require_restaurant(tenant)
    row = await restaurant_orders.update_status(
        session, tenant, order_id, data.status, tasks
    )
    await session.commit()
    return row
