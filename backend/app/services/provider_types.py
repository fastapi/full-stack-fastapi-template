"""Shared provider-type rules used across onboarding, settings, and quoting."""

from app.models.enums import ProviderType

CAPACITY_PROVIDER_TYPES = {
    ProviderType.CATERING.value,
    ProviderType.EVENT_VENUE.value,
    ProviderType.FURNITURE_RENTAL.value,
    ProviderType.BAR_MIXOLOGY.value,
}

ALL_PROVIDER_TYPES = {
    ProviderType.CATERING.value,
    ProviderType.EVENT_VENUE.value,
    ProviderType.DECORATION.value,
    ProviderType.FURNITURE_RENTAL.value,
    ProviderType.AUDIO_LIGHTING.value,
    ProviderType.FLORAL_DESIGN.value,
    ProviderType.BAR_MIXOLOGY.value,
    ProviderType.PHOTO_VIDEO.value,
}


def normalize_provider_types(values: list[str] | None) -> list[str]:
    cleaned: list[str] = []
    for value in values or []:
        key = value.strip()
        if key in ALL_PROVIDER_TYPES and key not in cleaned:
            cleaned.append(key)
    return cleaned or [ProviderType.CATERING.value]


def has_catering(provider_types: list[str] | None) -> bool:
    return ProviderType.CATERING.value in (provider_types or [])


def has_capacity_provider_type(provider_types: list[str] | None) -> bool:
    return any(value in CAPACITY_PROVIDER_TYPES for value in (provider_types or []))
