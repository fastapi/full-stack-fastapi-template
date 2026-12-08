from uuid import UUID

from fastapi import APIRouter, File, UploadFile, status

from app.api.deps import CurrentActiveTenant, SessionDep
from app.schemas.catalog import MenuPhotoRead
from app.schemas.restaurant import (
    AvailabilityIn,
    MenuCategoryIn,
    MenuCategoryRead,
    MenuCategoryUpdate,
    MenuItemIn,
    MenuItemRead,
    MenuItemUpdate,
    VariantGroupIn,
    VariantGroupRead,
    VariantGroupUpdate,
    VariantOptionIn,
    VariantOptionRead,
    VariantOptionUpdate,
)
from app.services import restaurant_menu
from app.services.menu_photos import save_menu_photo

router = APIRouter(prefix="/restaurant-menu", tags=["restaurant-menu"])


@router.get("/categories", response_model=list[MenuCategoryRead])
async def list_categories(
    session: SessionDep, tenant: CurrentActiveTenant
) -> list[MenuCategoryRead]:
    restaurant_menu.require_restaurant(tenant)
    return await restaurant_menu.list_categories(session, tenant.id)


@router.post(
    "/categories",
    response_model=MenuCategoryRead,
    status_code=status.HTTP_201_CREATED,
)
async def create_category(
    session: SessionDep, tenant: CurrentActiveTenant, data: MenuCategoryIn
) -> MenuCategoryRead:
    restaurant_menu.require_restaurant(tenant)
    row = await restaurant_menu.create_category(session, tenant.id, data)
    await session.commit()
    return row


@router.patch("/categories/{category_id}", response_model=MenuCategoryRead)
async def update_category(
    session: SessionDep,
    tenant: CurrentActiveTenant,
    category_id: UUID,
    data: MenuCategoryUpdate,
) -> MenuCategoryRead:
    restaurant_menu.require_restaurant(tenant)
    row = await restaurant_menu.update_category(session, tenant.id, category_id, data)
    await session.commit()
    return row


@router.delete("/categories/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_category(
    session: SessionDep, tenant: CurrentActiveTenant, category_id: UUID
) -> None:
    restaurant_menu.require_restaurant(tenant)
    await restaurant_menu.delete_category(session, tenant.id, category_id)
    await session.commit()


@router.get("/items", response_model=list[MenuItemRead])
async def list_items(
    session: SessionDep,
    tenant: CurrentActiveTenant,
    category_id: UUID | None = None,
) -> list[MenuItemRead]:
    restaurant_menu.require_restaurant(tenant)
    return await restaurant_menu.list_items(
        session, tenant.id, category_id=category_id
    )


@router.post("/items", response_model=MenuItemRead, status_code=status.HTTP_201_CREATED)
async def create_item(
    session: SessionDep, tenant: CurrentActiveTenant, data: MenuItemIn
) -> MenuItemRead:
    restaurant_menu.require_restaurant(tenant)
    row = await restaurant_menu.create_item(session, tenant.id, data)
    await session.commit()
    return row


@router.get("/items/{item_id}", response_model=MenuItemRead)
async def get_item(
    session: SessionDep, tenant: CurrentActiveTenant, item_id: UUID
) -> MenuItemRead:
    restaurant_menu.require_restaurant(tenant)
    return await restaurant_menu.get_item(session, tenant.id, item_id)


@router.patch("/items/{item_id}", response_model=MenuItemRead)
async def update_item(
    session: SessionDep,
    tenant: CurrentActiveTenant,
    item_id: UUID,
    data: MenuItemUpdate,
) -> MenuItemRead:
    restaurant_menu.require_restaurant(tenant)
    row = await restaurant_menu.update_item(session, tenant.id, item_id, data)
    await session.commit()
    return row


@router.delete("/items/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_item(
    session: SessionDep, tenant: CurrentActiveTenant, item_id: UUID
) -> None:
    restaurant_menu.require_restaurant(tenant)
    await restaurant_menu.delete_item(session, tenant.id, item_id)
    await session.commit()


@router.patch("/items/{item_id}/availability", response_model=MenuItemRead)
async def set_availability(
    session: SessionDep,
    tenant: CurrentActiveTenant,
    item_id: UUID,
    data: AvailabilityIn,
) -> MenuItemRead:
    restaurant_menu.require_restaurant(tenant)
    row = await restaurant_menu.set_item_availability(
        session, tenant.id, item_id, data.is_available
    )
    await session.commit()
    return row


@router.post(
    "/items/{item_id}/variant-groups",
    response_model=VariantGroupRead,
    status_code=status.HTTP_201_CREATED,
)
async def create_group(
    session: SessionDep,
    tenant: CurrentActiveTenant,
    item_id: UUID,
    data: VariantGroupIn,
) -> VariantGroupRead:
    restaurant_menu.require_restaurant(tenant)
    row = await restaurant_menu.create_variant_group(
        session, tenant.id, item_id, data
    )
    await session.commit()
    return row


@router.patch("/variant-groups/{group_id}", response_model=VariantGroupRead)
async def update_group(
    session: SessionDep,
    tenant: CurrentActiveTenant,
    group_id: UUID,
    data: VariantGroupUpdate,
) -> VariantGroupRead:
    restaurant_menu.require_restaurant(tenant)
    row = await restaurant_menu.update_variant_group(
        session, tenant.id, group_id, data
    )
    await session.commit()
    return row


@router.delete("/variant-groups/{group_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_group(
    session: SessionDep, tenant: CurrentActiveTenant, group_id: UUID
) -> None:
    restaurant_menu.require_restaurant(tenant)
    await restaurant_menu.delete_variant_group(session, tenant.id, group_id)
    await session.commit()


@router.post(
    "/variant-groups/{group_id}/options",
    response_model=VariantOptionRead,
    status_code=status.HTTP_201_CREATED,
)
async def create_option(
    session: SessionDep,
    tenant: CurrentActiveTenant,
    group_id: UUID,
    data: VariantOptionIn,
) -> VariantOptionRead:
    restaurant_menu.require_restaurant(tenant)
    row = await restaurant_menu.create_variant_option(
        session, tenant.id, group_id, data
    )
    await session.commit()
    return row


@router.patch("/variant-options/{option_id}", response_model=VariantOptionRead)
async def update_option(
    session: SessionDep,
    tenant: CurrentActiveTenant,
    option_id: UUID,
    data: VariantOptionUpdate,
) -> VariantOptionRead:
    restaurant_menu.require_restaurant(tenant)
    row = await restaurant_menu.update_variant_option(
        session, tenant.id, option_id, data
    )
    await session.commit()
    return row


@router.delete("/variant-options/{option_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_option(
    session: SessionDep, tenant: CurrentActiveTenant, option_id: UUID
) -> None:
    restaurant_menu.require_restaurant(tenant)
    await restaurant_menu.delete_variant_option(session, tenant.id, option_id)
    await session.commit()


@router.post(
    "/photos", response_model=MenuPhotoRead, status_code=status.HTTP_201_CREATED
)
async def upload_photo(
    tenant: CurrentActiveTenant, photo: UploadFile = File()
) -> MenuPhotoRead:
    restaurant_menu.require_restaurant(tenant)
    url = await save_menu_photo(tenant.id, photo)
    return MenuPhotoRead(url=url)
