import logging
from decimal import Decimal

from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from app.core.config import settings
from app.core.db import async_session_maker
from app.models import (
    Ingredient,
    IngredientUnit,
    Recipe,
    RecipeItem,
    ServiceCategory,
    Tenant,
)
from app.services.concierge import MASTER_CATALOG_ORG_ID
from app.services.tenants import allocate_unique_slug

logger = logging.getLogger(__name__)

SERVICE_CATEGORIES: tuple[tuple[str, str, list[str]], ...] = (
    ("BBQ", "bbq", ["catering", "restaurant"]),
    ("Italiana", "italiana", ["catering", "restaurant"]),
    ("Mariscos", "mariscos", ["catering", "restaurant"]),
    ("Mexicana", "mexicana", ["catering", "restaurant"]),
    ("Postres", "postres", ["catering", "restaurant"]),
    ("Sushi", "sushi", ["catering", "restaurant"]),
    ("Taquiza", "taquiza", ["catering", "restaurant"]),
    ("Terraza al aire libre", "terraza-al-aire-libre", ["event_venue"]),
    ("Salón cerrado", "salon-cerrado", ["event_venue"]),
    ("Jardín de eventos", "jardin-de-eventos", ["event_venue"]),
    ("Hacienda / Quinta", "hacienda-quinta", ["event_venue"]),
    ("Rooftop", "rooftop", ["event_venue"]),
    ("Decoración temática", "decoracion-tematica", ["decoration"]),
    ("Ambientación de bodas", "ambientacion-de-bodas", ["decoration"]),
    ("Backdrops y arcos", "backdrops-y-arcos", ["decoration"]),
    ("Mesa de dulces / postres", "mesa-de-dulces-postres", ["decoration"]),
    ("Globoflexia", "globoflexia", ["decoration"]),
    ("Sillas y mesas", "sillas-y-mesas", ["furniture_rental"]),
    ("Salas lounge", "salas-lounge", ["furniture_rental"]),
    ("Periqueras", "periqueras", ["furniture_rental"]),
    ("Carpas y toldos", "carpas-y-toldos", ["furniture_rental"]),
    ("Mantelería y loza", "manteleria-y-loza", ["furniture_rental"]),
    ("Audio e iluminación", "audio-e-iluminacion", ["audio_lighting"]),
    ("DJ en vivo", "dj-en-vivo", ["audio_lighting"]),
    ("Iluminación arquitectónica", "iluminacion-arquitectonica", ["audio_lighting"]),
    (
        "Pantallas LED / Pista iluminada",
        "pantallas-led-pista-iluminada",
        ["audio_lighting"],
    ),
    ("Arreglos florales", "arreglos-florales", ["floral_design"]),
    ("Centros de mesa", "centros-de-mesa", ["floral_design"]),
    ("Ramos y boutonnieres", "ramos-y-boutonnieres", ["floral_design"]),
    ("Instalaciones florales", "instalaciones-florales", ["floral_design"]),
    (
        "Barra libre nacional/internacional",
        "barra-libre-nacional-internacional",
        ["bar_mixology"],
    ),
    ("Mixología de autor", "mixologia-de-autor", ["bar_mixology"]),
    ("Barra de café / carajillos", "barra-de-cafe-carajillos", ["bar_mixology"]),
    ("Barras sin alcohol", "barras-sin-alcohol", ["bar_mixology"]),
    ("Fotografía de evento", "fotografia-de-evento", ["photo_video"]),
    ("Video cinematográfico", "video-cinematografico", ["photo_video"]),
    ("Cabina fotográfica / 360°", "cabina-fotografica-360", ["photo_video"]),
    ("Dron", "dron", ["photo_video"]),
)

DEMO_ORG_ID = "mock-org"
DEMO_BUSINESS_NAME = "Catering Demo"
MASTER_BUSINESS_NAME = "Catálogo maestro"


async def seed() -> None:
    async with async_session_maker() as session:
        for name, slug, provider_types in SERVICE_CATEGORIES:
            result = await session.exec(
                select(ServiceCategory).where(ServiceCategory.slug == slug)
            )
            category = result.first()
            primary = provider_types[0] if provider_types else "catering"
            if category:
                category.name = name
                category.icon = slug
                category.provider_type = primary
                category.provider_types = list(provider_types)
                category.is_active = True
                session.add(category)
            else:
                session.add(
                    ServiceCategory(
                        name=name,
                        slug=slug,
                        icon=slug,
                        provider_type=primary,
                        provider_types=list(provider_types),
                        is_active=True,
                    )
                )
        if settings.MOCK_MODE:
            await _ensure_demo_tenant(session)
        await _ensure_master_catalog(session)
        await session.commit()
    logger.info("Seed data is ready")


async def _ensure_demo_tenant(session: AsyncSession) -> None:
    result = await session.exec(select(Tenant).where(Tenant.nuna_org_id == DEMO_ORG_ID))
    if result.first():
        return
    slug = await allocate_unique_slug(session, DEMO_BUSINESS_NAME)
    session.add(
        Tenant(
            nuna_org_id=DEMO_ORG_ID,
            slug=slug,
            business_name=DEMO_BUSINESS_NAME,
            rfc="XAXX010101000",
            address="Guadalajara, Jalisco",
            has_active_plan=True,
            onboarding_completed=True,
        )
    )


async def _ensure_master_catalog(session: AsyncSession) -> None:
    result = await session.exec(
        select(Tenant).where(Tenant.nuna_org_id == MASTER_CATALOG_ORG_ID)
    )
    tenant = result.first()
    if tenant is None:
        slug = await allocate_unique_slug(session, MASTER_BUSINESS_NAME)
        tenant = Tenant(
            nuna_org_id=MASTER_CATALOG_ORG_ID,
            slug=slug,
            business_name=MASTER_BUSINESS_NAME,
            has_active_plan=False,
            is_verified_concierge=False,
            onboarding_completed=True,
        )
        session.add(tenant)
        await session.flush()
    await _ensure_master_recipes(session, tenant)


async def _ensure_master_recipes(session: AsyncSession, tenant: Tenant) -> None:
    ingredients = await session.exec(
        select(Ingredient).where(Ingredient.tenant_id == tenant.id)
    )
    by_name = {row.name.lower(): row for row in ingredients.all()}
    arroz = by_name.get("arroz") or _ingredient(session, tenant, "Arroz")
    pollo = by_name.get("pollo") or _ingredient(session, tenant, "Pollo")
    await session.flush()
    recipes = await session.exec(select(Recipe).where(Recipe.tenant_id == tenant.id))
    if any(row.name.lower() == "arroz con pollo" for row in recipes.all()):
        return
    recipe = Recipe(
        tenant_id=tenant.id,
        name="Arroz con pollo",
        portion_size=1,
        portion_unit="porción",
    )
    session.add(recipe)
    await session.flush()
    session.add(
        RecipeItem(
            tenant_id=tenant.id,
            recipe_id=recipe.id,
            ingredient_id=arroz.id,
            net_qty_per_portion=0.08,
        )
    )
    session.add(
        RecipeItem(
            tenant_id=tenant.id,
            recipe_id=recipe.id,
            ingredient_id=pollo.id,
            net_qty_per_portion=0.12,
        )
    )


def _ingredient(session: AsyncSession, tenant: Tenant, name: str) -> Ingredient:
    row = Ingredient(
        tenant_id=tenant.id,
        name=name,
        unit=IngredientUnit.KG,
        purchase_price=Decimal("40.00"),
        min_stock=0,
        max_stock=20,
        waste_factor=0,
        cooking_yield_factor=1,
    )
    session.add(row)
    return row


def main() -> None:
    import asyncio

    logging.basicConfig(level=logging.INFO)
    asyncio.run(seed())


if __name__ == "__main__":
    main()
