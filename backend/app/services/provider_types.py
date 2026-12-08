"""Shared provider-type rules used across onboarding, settings, and quoting."""

from dataclasses import dataclass

from app.models.enums import PricingType, ProviderType


@dataclass(frozen=True)
class ProviderTypeConfig:
    code: str
    label: str
    supports_recipes: bool
    requires_capacity: bool
    supports_security_deposit: bool
    default_pricing_type: PricingType
    nav_section_label: str
    landing_headline: str
    guest_count_label: str
    concierge_keywords: tuple[str, ...]


PROVIDER_TYPE_CONFIGS: dict[str, ProviderTypeConfig] = {
    ProviderType.CATERING.value: ProviderTypeConfig(
        code=ProviderType.CATERING.value,
        label="Catering y Banquetes",
        supports_recipes=True,
        requires_capacity=True,
        supports_security_deposit=False,
        default_pricing_type=PricingType.PER_GUEST,
        nav_section_label="Menú y Costos",
        landing_headline="Cotiza tu evento",
        guest_count_label="Invitados",
        concierge_keywords=(
            "catering",
            "banquete",
            "taquiza",
            "taquizas",
            "banquetes",
        ),
    ),
    ProviderType.EVENT_VENUE.value: ProviderTypeConfig(
        code=ProviderType.EVENT_VENUE.value,
        label="Terrazas y Salones de Eventos",
        supports_recipes=False,
        requires_capacity=True,
        supports_security_deposit=True,
        default_pricing_type=PricingType.PER_EVENT,
        nav_section_label="Renta y Paquetes",
        landing_headline="Renta el espacio ideal",
        guest_count_label="Invitados",
        concierge_keywords=(
            "terraza",
            "salón",
            "salon",
            "jardín",
            "jardin",
            "hacienda",
            "venue",
            "espacio",
        ),
    ),
    ProviderType.DECORATION.value: ProviderTypeConfig(
        code=ProviderType.DECORATION.value,
        label="Decoración y Ambientación",
        supports_recipes=False,
        requires_capacity=False,
        supports_security_deposit=False,
        default_pricing_type=PricingType.PER_EVENT,
        nav_section_label="Catálogo y Paquetes",
        landing_headline="Ambienta tu evento",
        guest_count_label="Invitados",
        concierge_keywords=("decoración", "decoracion", "ambientación", "ambientacion"),
    ),
    ProviderType.FURNITURE_RENTAL.value: ProviderTypeConfig(
        code=ProviderType.FURNITURE_RENTAL.value,
        label="Mobiliario y Carpas",
        supports_recipes=False,
        requires_capacity=True,
        supports_security_deposit=False,
        default_pricing_type=PricingType.PER_UNIT,
        nav_section_label="Catálogo y Paquetes",
        landing_headline="Renta mobiliario para tu evento",
        guest_count_label="Invitados",
        concierge_keywords=("mobiliario", "sillas", "mesas", "carpas", "periqueras"),
    ),
    ProviderType.AUDIO_LIGHTING.value: ProviderTypeConfig(
        code=ProviderType.AUDIO_LIGHTING.value,
        label="Audio e Iluminación",
        supports_recipes=False,
        requires_capacity=False,
        supports_security_deposit=False,
        default_pricing_type=PricingType.PER_EVENT,
        nav_section_label="Catálogo y Paquetes",
        landing_headline="Audio e iluminación profesional",
        guest_count_label="Invitados",
        concierge_keywords=("audio", "iluminación", "iluminacion", "dj", "sonido"),
    ),
    ProviderType.FLORAL_DESIGN.value: ProviderTypeConfig(
        code=ProviderType.FLORAL_DESIGN.value,
        label="Floristería",
        supports_recipes=False,
        requires_capacity=False,
        supports_security_deposit=False,
        default_pricing_type=PricingType.PER_EVENT,
        nav_section_label="Catálogo y Paquetes",
        landing_headline="Arreglos florales para tu evento",
        guest_count_label="Invitados",
        concierge_keywords=("flores", "floristería", "floristeria", "arreglos florales"),
    ),
    ProviderType.BAR_MIXOLOGY.value: ProviderTypeConfig(
        code=ProviderType.BAR_MIXOLOGY.value,
        label="Barras y Coctelería",
        supports_recipes=False,
        requires_capacity=True,
        supports_security_deposit=False,
        default_pricing_type=PricingType.PER_GUEST,
        nav_section_label="Catálogo y Paquetes",
        landing_headline="Barras y coctelería para tu evento",
        guest_count_label="Invitados",
        concierge_keywords=(
            "coctelería",
            "cocteleria",
            "barra libre",
            "mixología",
            "mixologia",
            "bartenders",
        ),
    ),
    ProviderType.PHOTO_VIDEO.value: ProviderTypeConfig(
        code=ProviderType.PHOTO_VIDEO.value,
        label="Fotografía y Video",
        supports_recipes=False,
        requires_capacity=False,
        supports_security_deposit=False,
        default_pricing_type=PricingType.PER_EVENT,
        nav_section_label="Catálogo y Paquetes",
        landing_headline="Captura tu evento",
        guest_count_label="Invitados",
        concierge_keywords=("fotografía", "fotografia", "foto", "video", "cabina"),
    ),
    ProviderType.RESTAURANT.value: ProviderTypeConfig(
        code=ProviderType.RESTAURANT.value,
        label="Restaurantes y Dark Kitchens",
        supports_recipes=True,
        requires_capacity=False,
        supports_security_deposit=False,
        default_pricing_type=PricingType.PER_UNIT,
        nav_section_label="Menú y Carta",
        landing_headline="Ordena directo de nuestro menú",
        guest_count_label="Comensales",
        concierge_keywords=(
            "restaurante",
            "comida",
            "pedir comida",
            "a domicilio",
            "menú",
            "menu",
            "carta",
            "hamburguesas",
            "tacos",
            "pizza",
            "sushi",
            "bbq",
            "mariscos",
            "dark kitchen",
        ),
    ),
}

ALL_PROVIDER_TYPES = set(PROVIDER_TYPE_CONFIGS.keys())

CAPACITY_PROVIDER_TYPES = {
    code
    for code, config in PROVIDER_TYPE_CONFIGS.items()
    if config.requires_capacity
}

RECIPE_PROVIDER_TYPES = {
    code
    for code, config in PROVIDER_TYPE_CONFIGS.items()
    if config.supports_recipes
}


def get_provider_config(code: str) -> ProviderTypeConfig | None:
    return PROVIDER_TYPE_CONFIGS.get(code)


def normalize_provider_types(values: list[str] | None) -> list[str]:
    cleaned: list[str] = []
    for value in values or []:
        key = value.strip()
        if key in ALL_PROVIDER_TYPES and key not in cleaned:
            cleaned.append(key)
    return cleaned or [ProviderType.CATERING.value]


def has_catering(provider_types: list[str] | None) -> bool:
    return ProviderType.CATERING.value in (provider_types or [])


def has_restaurant(provider_types: list[str] | None) -> bool:
    return ProviderType.RESTAURANT.value in (provider_types or [])


def has_capacity_provider_type(provider_types: list[str] | None) -> bool:
    return any(value in CAPACITY_PROVIDER_TYPES for value in (provider_types or []))


def supports_recipes(provider_types: list[str] | None) -> bool:
    return any(value in RECIPE_PROVIDER_TYPES for value in (provider_types or []))


def category_matches_providers(
    category_provider_type: str | None,
    category_provider_types: list[str] | None,
    allowed: set[str],
) -> bool:
    types = [str(item) for item in (category_provider_types or []) if item]
    if types:
        return bool(set(types) & allowed)
    return category_provider_type is None or category_provider_type in allowed
