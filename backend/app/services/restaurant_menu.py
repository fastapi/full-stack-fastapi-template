"""Tenant-scoped restaurant carta: categories, items, and variants."""

from decimal import Decimal
from uuid import UUID

from fastapi import HTTPException, status
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from app.models import (
    DeliveryZone,
    MenuCategory,
    MenuItem,
    MenuItemVariantGroup,
    MenuItemVariantOption,
    Recipe,
    Tenant,
)
from app.models.enums import ProviderType
from app.schemas.restaurant import (
    MenuCategoryIn,
    MenuCategoryRead,
    MenuCategoryUpdate,
    MenuItemIn,
    MenuItemRead,
    MenuItemUpdate,
    PublicDeliveryZone,
    PublicMenuCategory,
    PublicRestaurantMenu,
    VariantGroupIn,
    VariantGroupRead,
    VariantGroupUpdate,
    VariantOptionIn,
    VariantOptionRead,
    VariantOptionUpdate,
)
from app.services.catalog_common import clean_money, clean_name, clean_text, owned
from app.services.provider_types import get_provider_config, has_restaurant


def require_restaurant(tenant: Tenant) -> None:
    if not has_restaurant(tenant.provider_types):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Este negocio no tiene el giro de restaurante activo",
        )


async def list_categories(session: AsyncSession, tenant_id: UUID) -> list[MenuCategoryRead]:
    rows = await _categories(session, tenant_id)
    return [_category_read(row) for row in rows]


async def create_category(
    session: AsyncSession, tenant_id: UUID, data: MenuCategoryIn
) -> MenuCategoryRead:
    row = MenuCategory(
        tenant_id=tenant_id,
        name=clean_name(data.name),
        description=clean_text(data.description),
        display_order=max(0, data.display_order),
        is_active=data.is_active,
    )
    session.add(row)
    await session.flush()
    return _category_read(row)


async def update_category(
    session: AsyncSession,
    tenant_id: UUID,
    category_id: UUID,
    data: MenuCategoryUpdate,
) -> MenuCategoryRead:
    row = await owned(
        session, MenuCategory, category_id, tenant_id, "No se encontró la categoría"
    )
    if data.name is not None:
        row.name = clean_name(data.name)
    if data.description is not None:
        row.description = clean_text(data.description)
    if data.display_order is not None:
        row.display_order = max(0, data.display_order)
    if data.is_active is not None:
        row.is_active = data.is_active
    session.add(row)
    await session.flush()
    return _category_read(row)


async def delete_category(
    session: AsyncSession, tenant_id: UUID, category_id: UUID
) -> None:
    row = await owned(
        session, MenuCategory, category_id, tenant_id, "No se encontró la categoría"
    )
    await session.delete(row)
    await session.flush()


async def list_items(
    session: AsyncSession,
    tenant_id: UUID,
    *,
    category_id: UUID | None = None,
) -> list[MenuItemRead]:
    categories = {row.id: row for row in await _categories(session, tenant_id)}
    items = await _items(session, tenant_id, category_id=category_id)
    groups = await _groups_by_item(session, tenant_id)
    options = await _options_by_group(session, tenant_id)
    return [
        _item_read(
            item,
            categories.get(item.menu_category_id),
            groups.get(item.id, []),
            options,
        )
        for item in items
    ]


async def create_item(
    session: AsyncSession, tenant_id: UUID, data: MenuItemIn
) -> MenuItemRead:
    category = await owned(
        session,
        MenuCategory,
        data.menu_category_id,
        tenant_id,
        "No se encontró la categoría",
    )
    await _optional_recipe(session, tenant_id, data.recipe_id)
    item = MenuItem(
        tenant_id=tenant_id,
        menu_category_id=category.id,
        recipe_id=data.recipe_id,
        name=clean_name(data.name),
        description=clean_text(data.description),
        photo_url=data.photo_url,
        base_price=clean_money(data.base_price, "El precio"),
        prep_time_minutes=max(1, data.prep_time_minutes),
        is_available=data.is_available,
        is_featured=data.is_featured,
        display_order=max(0, data.display_order),
    )
    session.add(item)
    await session.flush()
    for group_data in data.variant_groups:
        await _create_group(session, tenant_id, item.id, group_data)
    return await get_item(session, tenant_id, item.id)


async def get_item(
    session: AsyncSession, tenant_id: UUID, item_id: UUID
) -> MenuItemRead:
    item = await owned(session, MenuItem, item_id, tenant_id, "No se encontró el platillo")
    category = await session.get(MenuCategory, item.menu_category_id)
    groups = (await _groups_by_item(session, tenant_id)).get(item.id, [])
    options = await _options_by_group(session, tenant_id)
    return _item_read(item, category, groups, options)


async def update_item(
    session: AsyncSession,
    tenant_id: UUID,
    item_id: UUID,
    data: MenuItemUpdate,
) -> MenuItemRead:
    item = await owned(session, MenuItem, item_id, tenant_id, "No se encontró el platillo")
    if data.menu_category_id is not None:
        await owned(
            session,
            MenuCategory,
            data.menu_category_id,
            tenant_id,
            "No se encontró la categoría",
        )
        item.menu_category_id = data.menu_category_id
    if data.name is not None:
        item.name = clean_name(data.name)
    if data.description is not None:
        item.description = clean_text(data.description)
    if data.photo_url is not None:
        item.photo_url = data.photo_url or None
    if data.base_price is not None:
        item.base_price = clean_money(data.base_price, "El precio")
    if data.prep_time_minutes is not None:
        item.prep_time_minutes = max(1, data.prep_time_minutes)
    if data.recipe_id is not None:
        await _optional_recipe(session, tenant_id, data.recipe_id)
        item.recipe_id = data.recipe_id
    if data.is_available is not None:
        item.is_available = data.is_available
    if data.is_featured is not None:
        item.is_featured = data.is_featured
    if data.display_order is not None:
        item.display_order = max(0, data.display_order)
    session.add(item)
    await session.flush()
    return await get_item(session, tenant_id, item.id)


async def delete_item(session: AsyncSession, tenant_id: UUID, item_id: UUID) -> None:
    item = await owned(session, MenuItem, item_id, tenant_id, "No se encontró el platillo")
    await session.delete(item)
    await session.flush()


async def set_item_availability(
    session: AsyncSession, tenant_id: UUID, item_id: UUID, is_available: bool
) -> MenuItemRead:
    item = await owned(session, MenuItem, item_id, tenant_id, "No se encontró el platillo")
    item.is_available = is_available
    session.add(item)
    await session.flush()
    return await get_item(session, tenant_id, item.id)


async def create_variant_group(
    session: AsyncSession,
    tenant_id: UUID,
    item_id: UUID,
    data: VariantGroupIn,
) -> VariantGroupRead:
    await owned(session, MenuItem, item_id, tenant_id, "No se encontró el platillo")
    group = await _create_group(session, tenant_id, item_id, data)
    options = await _options_by_group(session, tenant_id)
    return _group_read(group, options.get(group.id, []))


async def update_variant_group(
    session: AsyncSession,
    tenant_id: UUID,
    group_id: UUID,
    data: VariantGroupUpdate,
) -> VariantGroupRead:
    group = await owned(
        session,
        MenuItemVariantGroup,
        group_id,
        tenant_id,
        "No se encontró el grupo de variantes",
    )
    if data.name is not None:
        group.name = clean_name(data.name)
    if data.min_selections is not None:
        group.min_selections = max(0, data.min_selections)
    if data.max_selections is not None:
        group.max_selections = max(1, data.max_selections)
    if data.display_order is not None:
        group.display_order = max(0, data.display_order)
    if group.max_selections < max(group.min_selections, 1):
        group.max_selections = max(group.min_selections, 1)
    session.add(group)
    await session.flush()
    options = await _options_by_group(session, tenant_id)
    return _group_read(group, options.get(group.id, []))


async def delete_variant_group(
    session: AsyncSession, tenant_id: UUID, group_id: UUID
) -> None:
    group = await owned(
        session,
        MenuItemVariantGroup,
        group_id,
        tenant_id,
        "No se encontró el grupo de variantes",
    )
    await session.delete(group)
    await session.flush()


async def create_variant_option(
    session: AsyncSession,
    tenant_id: UUID,
    group_id: UUID,
    data: VariantOptionIn,
) -> VariantOptionRead:
    await owned(
        session,
        MenuItemVariantGroup,
        group_id,
        tenant_id,
        "No se encontró el grupo de variantes",
    )
    await _optional_recipe(session, tenant_id, data.recipe_id)
    option = MenuItemVariantOption(
        tenant_id=tenant_id,
        variant_group_id=group_id,
        name=clean_name(data.name),
        price_delta=clean_money(data.price_delta, "El ajuste de precio"),
        recipe_id=data.recipe_id,
        is_available=data.is_available,
        display_order=max(0, data.display_order),
    )
    session.add(option)
    await session.flush()
    return _option_read(option)


async def update_variant_option(
    session: AsyncSession,
    tenant_id: UUID,
    option_id: UUID,
    data: VariantOptionUpdate,
) -> VariantOptionRead:
    option = await owned(
        session,
        MenuItemVariantOption,
        option_id,
        tenant_id,
        "No se encontró la opción",
    )
    if data.name is not None:
        option.name = clean_name(data.name)
    if data.price_delta is not None:
        option.price_delta = clean_money(data.price_delta, "El ajuste de precio")
    if data.recipe_id is not None:
        await _optional_recipe(session, tenant_id, data.recipe_id)
        option.recipe_id = data.recipe_id
    if data.is_available is not None:
        option.is_available = data.is_available
    if data.display_order is not None:
        option.display_order = max(0, data.display_order)
    session.add(option)
    await session.flush()
    return _option_read(option)


async def delete_variant_option(
    session: AsyncSession, tenant_id: UUID, option_id: UUID
) -> None:
    option = await owned(
        session,
        MenuItemVariantOption,
        option_id,
        tenant_id,
        "No se encontró la opción",
    )
    await session.delete(option)
    await session.flush()


async def public_menu(session: AsyncSession, tenant: Tenant) -> PublicRestaurantMenu:
    require_restaurant(tenant)
    categories = [row for row in await _categories(session, tenant.id) if row.is_active]
    items = [row for row in await _items(session, tenant.id) if row.is_available]
    groups = await _groups_by_item(session, tenant.id)
    options = await _options_by_group(session, tenant.id)
    by_category: dict[UUID, list[MenuItem]] = {}
    for item in items:
        by_category.setdefault(item.menu_category_id, []).append(item)
    public_categories: list[PublicMenuCategory] = []
    for category in categories:
        category_items = by_category.get(category.id, [])
        if not category_items:
            continue
        public_categories.append(
            PublicMenuCategory(
                id=category.id,
                name=category.name,
                description=category.description,
                display_order=category.display_order,
                items=[
                    _item_read(
                        item,
                        category,
                        [
                            group
                            for group in groups.get(item.id, [])
                        ],
                        {
                            group_id: [
                                option
                                for option in option_rows
                                if option.is_available
                            ]
                            for group_id, option_rows in options.items()
                        },
                    )
                    for item in category_items
                ],
            )
        )
    zones = await session.exec(
        select(DeliveryZone).where(DeliveryZone.tenant_id == tenant.id)
    )
    zone_rows = list(zones.all())
    zone_rows.sort(key=lambda row: row.zone_name.lower())
    config = get_provider_config(ProviderType.RESTAURANT.value)
    return PublicRestaurantMenu(
        categories=public_categories,
        delivery_zones=[
            PublicDeliveryZone(
                id=row.id,
                zone_name=row.zone_name,
                freight_cost=row.freight_cost,
            )
            for row in zone_rows
        ],
        accepts_cash=tenant.accepts_cash,
        accepts_transfer=tenant.accepts_transfer,
        transfer_instructions=tenant.transfer_instructions or "",
        show_prices=tenant.show_prices_public,
        landing_headline=(
            config.landing_headline if config else "Ordena directo de nuestro menú"
        ),
    )


async def _create_group(
    session: AsyncSession,
    tenant_id: UUID,
    item_id: UUID,
    data: VariantGroupIn,
) -> MenuItemVariantGroup:
    min_selections = max(0, data.min_selections)
    max_selections = max(1, data.max_selections)
    if max_selections < max(min_selections, 1):
        max_selections = max(min_selections, 1)
    group = MenuItemVariantGroup(
        tenant_id=tenant_id,
        menu_item_id=item_id,
        name=clean_name(data.name),
        min_selections=min_selections,
        max_selections=max_selections,
        display_order=max(0, data.display_order),
    )
    session.add(group)
    await session.flush()
    for option_data in data.options:
        await _optional_recipe(session, tenant_id, option_data.recipe_id)
        session.add(
            MenuItemVariantOption(
                tenant_id=tenant_id,
                variant_group_id=group.id,
                name=clean_name(option_data.name),
                price_delta=clean_money(option_data.price_delta, "El ajuste de precio"),
                recipe_id=option_data.recipe_id,
                is_available=option_data.is_available,
                display_order=max(0, option_data.display_order),
            )
        )
    await session.flush()
    return group


async def _optional_recipe(
    session: AsyncSession, tenant_id: UUID, recipe_id: UUID | None
) -> None:
    if recipe_id is None:
        return
    await owned(session, Recipe, recipe_id, tenant_id, "No se encontró la receta")


async def _categories(session: AsyncSession, tenant_id: UUID) -> list[MenuCategory]:
    result = await session.exec(
        select(MenuCategory).where(MenuCategory.tenant_id == tenant_id)
    )
    rows = list(result.all())
    rows.sort(key=lambda row: (row.display_order, row.name.lower()))
    return rows


async def _items(
    session: AsyncSession,
    tenant_id: UUID,
    *,
    category_id: UUID | None = None,
) -> list[MenuItem]:
    statement = select(MenuItem).where(MenuItem.tenant_id == tenant_id)
    if category_id is not None:
        statement = statement.where(MenuItem.menu_category_id == category_id)
    result = await session.exec(statement)
    rows = list(result.all())
    rows.sort(key=lambda row: (row.display_order, row.name.lower()))
    return rows


async def _groups_by_item(
    session: AsyncSession, tenant_id: UUID
) -> dict[UUID, list[MenuItemVariantGroup]]:
    result = await session.exec(
        select(MenuItemVariantGroup).where(MenuItemVariantGroup.tenant_id == tenant_id)
    )
    grouped: dict[UUID, list[MenuItemVariantGroup]] = {}
    for row in result.all():
        grouped.setdefault(row.menu_item_id, []).append(row)
    for rows in grouped.values():
        rows.sort(key=lambda row: (row.display_order, row.name.lower()))
    return grouped


async def _options_by_group(
    session: AsyncSession, tenant_id: UUID
) -> dict[UUID, list[MenuItemVariantOption]]:
    result = await session.exec(
        select(MenuItemVariantOption).where(
            MenuItemVariantOption.tenant_id == tenant_id
        )
    )
    grouped: dict[UUID, list[MenuItemVariantOption]] = {}
    for row in result.all():
        grouped.setdefault(row.variant_group_id, []).append(row)
    for rows in grouped.values():
        rows.sort(key=lambda row: (row.display_order, row.name.lower()))
    return grouped


def _category_read(row: MenuCategory) -> MenuCategoryRead:
    return MenuCategoryRead(
        id=row.id,
        name=row.name,
        description=row.description,
        display_order=row.display_order,
        is_active=row.is_active,
    )


def _option_read(row: MenuItemVariantOption) -> VariantOptionRead:
    return VariantOptionRead(
        id=row.id,
        name=row.name,
        price_delta=row.price_delta,
        recipe_id=row.recipe_id,
        is_available=row.is_available,
        display_order=row.display_order,
    )


def _group_read(
    row: MenuItemVariantGroup, options: list[MenuItemVariantOption]
) -> VariantGroupRead:
    return VariantGroupRead(
        id=row.id,
        name=row.name,
        min_selections=row.min_selections,
        max_selections=row.max_selections,
        display_order=row.display_order,
        options=[_option_read(option) for option in options],
    )


def _item_read(
    item: MenuItem,
    category: MenuCategory | None,
    groups: list[MenuItemVariantGroup],
    options: dict[UUID, list[MenuItemVariantOption]],
) -> MenuItemRead:
    return MenuItemRead(
        id=item.id,
        menu_category_id=item.menu_category_id,
        category_name=category.name if category else "",
        name=item.name,
        description=item.description,
        photo_url=item.photo_url,
        base_price=item.base_price,
        prep_time_minutes=item.prep_time_minutes,
        recipe_id=item.recipe_id,
        is_available=item.is_available,
        is_featured=item.is_featured,
        display_order=item.display_order,
        variant_groups=[
            _group_read(group, options.get(group.id, [])) for group in groups
        ],
    )
