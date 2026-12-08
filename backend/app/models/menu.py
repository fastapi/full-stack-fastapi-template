import uuid
from decimal import Decimal

from sqlalchemy import Boolean, Column, Float, Integer, UniqueConstraint
from sqlmodel import Field, SQLModel

from app.models.columns import (
    enum_column,
    fk,
    jsonb_column,
    money_column,
    text_column,
    uuid_pk,
)
from app.models.enums import PricingType


class Recipe(SQLModel, table=True):
    __tablename__ = "recipe"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, sa_column=uuid_pk())
    tenant_id: uuid.UUID = Field(sa_column=fk("tenant.id"))
    name: str = Field(max_length=255)
    is_sub_recipe: bool = Field(default=False)
    portion_size: float = Field(sa_column=Column(Float, nullable=False))
    portion_unit: str = Field(max_length=20)


class RecipeItem(SQLModel, table=True):
    __tablename__ = "recipe_item"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, sa_column=uuid_pk())
    tenant_id: uuid.UUID = Field(sa_column=fk("tenant.id"))
    recipe_id: uuid.UUID = Field(sa_column=fk("recipe.id"))
    ingredient_id: uuid.UUID | None = Field(
        default=None,
        sa_column=fk("ingredient.id", nullable=True, ondelete="SET NULL"),
    )
    sub_recipe_id: uuid.UUID | None = Field(
        default=None,
        sa_column=fk("recipe.id", nullable=True, ondelete="SET NULL"),
    )
    net_qty_per_portion: float = Field(sa_column=Column(Float, nullable=False))


class CateringPackage(SQLModel, table=True):
    __tablename__ = "catering_package"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, sa_column=uuid_pk())
    tenant_id: uuid.UUID = Field(sa_column=fk("tenant.id"))
    category_id: uuid.UUID = Field(
        sa_column=fk("service_category.id", ondelete="RESTRICT")
    )
    name: str = Field(max_length=255)
    description: str = Field(default="", sa_column=text_column())
    photo_url: str | None = Field(default=None, max_length=2048)
    gallery_images: list[str] = Field(
        default_factory=list,
        sa_column=jsonb_column("'[]'::jsonb"),
    )
    pricing_type: PricingType = Field(
        default=PricingType.PER_GUEST,
        sa_column=enum_column(
            PricingType, "pricing_type", server_default=PricingType.PER_GUEST.value
        ),
    )
    base_price_per_guest: Decimal = Field(
        default=Decimal("0.00"), sa_column=money_column(server_default="0")
    )
    min_guests: int = Field(
        default=1, sa_column=Column(Integer, nullable=False, server_default="1")
    )
    is_active: bool = Field(
        default=True, sa_column=Column(Boolean, nullable=False, server_default="true")
    )


class PackageRecipeGroup(SQLModel, table=True):
    __tablename__ = "package_recipe_group"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, sa_column=uuid_pk())
    tenant_id: uuid.UUID = Field(sa_column=fk("tenant.id"))
    package_id: uuid.UUID = Field(sa_column=fk("catering_package.id"))
    group_name: str = Field(max_length=255)
    min_choices: int = Field(
        default=1, sa_column=Column(Integer, nullable=False, server_default="1")
    )
    max_choices: int = Field(
        default=1, sa_column=Column(Integer, nullable=False, server_default="1")
    )
    is_fixed: bool = Field(default=False)


class PackageGroupOption(SQLModel, table=True):
    __tablename__ = "package_group_option"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, sa_column=uuid_pk())
    tenant_id: uuid.UUID = Field(sa_column=fk("tenant.id"))
    group_id: uuid.UUID = Field(sa_column=fk("package_recipe_group.id"))
    recipe_id: uuid.UUID = Field(sa_column=fk("recipe.id"))
    portions_per_guest: float = Field(
        default=1.0,
        sa_column=Column(Float, nullable=False, server_default="1"),
    )
    extra_price_per_guest: Decimal = Field(
        default=Decimal("0.00"),
        sa_column=money_column(),
    )


class MenuExtra(SQLModel, table=True):
    __tablename__ = "menu_extra"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, sa_column=uuid_pk())
    tenant_id: uuid.UUID = Field(sa_column=fk("tenant.id"))
    name: str = Field(max_length=255)
    ingredient_id: uuid.UUID | None = Field(
        default=None,
        sa_column=fk("ingredient.id", nullable=True, ondelete="SET NULL"),
    )
    recipe_id: uuid.UUID | None = Field(
        default=None,
        sa_column=fk("recipe.id", nullable=True, ondelete="SET NULL"),
    )
    unit_price: Decimal = Field(sa_column=money_column())
    pricing_type: PricingType = Field(
        sa_column=enum_column(PricingType, "pricing_type")
    )
    is_active: bool = Field(default=True)


class ExtraCategory(SQLModel, table=True):
    __tablename__ = "extra_category"
    __table_args__ = (
        UniqueConstraint("extra_id", "category_id", name="uq_extra_category"),
    )

    id: uuid.UUID = Field(default_factory=uuid.uuid4, sa_column=uuid_pk())
    tenant_id: uuid.UUID = Field(sa_column=fk("tenant.id"))
    extra_id: uuid.UUID = Field(sa_column=fk("menu_extra.id"))
    category_id: uuid.UUID = Field(
        sa_column=fk("service_category.id", ondelete="CASCADE")
    )


class MenuCategory(SQLModel, table=True):
    __tablename__ = "menu_category"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, sa_column=uuid_pk())
    tenant_id: uuid.UUID = Field(sa_column=fk("tenant.id"))
    name: str = Field(max_length=255)
    description: str = Field(default="", sa_column=text_column())
    display_order: int = Field(
        default=0, sa_column=Column(Integer, nullable=False, server_default="0")
    )
    is_active: bool = Field(
        default=True, sa_column=Column(Boolean, nullable=False, server_default="true")
    )


class MenuItem(SQLModel, table=True):
    __tablename__ = "menu_item"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, sa_column=uuid_pk())
    tenant_id: uuid.UUID = Field(sa_column=fk("tenant.id"))
    menu_category_id: uuid.UUID = Field(
        sa_column=fk("menu_category.id", ondelete="CASCADE")
    )
    recipe_id: uuid.UUID | None = Field(
        default=None,
        sa_column=fk("recipe.id", nullable=True, ondelete="SET NULL"),
    )
    name: str = Field(max_length=255)
    description: str = Field(default="", sa_column=text_column())
    photo_url: str | None = Field(default=None, max_length=2048)
    base_price: Decimal = Field(sa_column=money_column())
    prep_time_minutes: int = Field(
        default=15, sa_column=Column(Integer, nullable=False, server_default="15")
    )
    is_available: bool = Field(
        default=True, sa_column=Column(Boolean, nullable=False, server_default="true")
    )
    is_featured: bool = Field(
        default=False, sa_column=Column(Boolean, nullable=False, server_default="false")
    )
    display_order: int = Field(
        default=0, sa_column=Column(Integer, nullable=False, server_default="0")
    )


class MenuItemVariantGroup(SQLModel, table=True):
    __tablename__ = "menu_item_variant_group"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, sa_column=uuid_pk())
    tenant_id: uuid.UUID = Field(sa_column=fk("tenant.id"))
    menu_item_id: uuid.UUID = Field(sa_column=fk("menu_item.id", ondelete="CASCADE"))
    name: str = Field(max_length=255)
    min_selections: int = Field(
        default=1, sa_column=Column(Integer, nullable=False, server_default="1")
    )
    max_selections: int = Field(
        default=1, sa_column=Column(Integer, nullable=False, server_default="1")
    )
    display_order: int = Field(
        default=0, sa_column=Column(Integer, nullable=False, server_default="0")
    )


class MenuItemVariantOption(SQLModel, table=True):
    __tablename__ = "menu_item_variant_option"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, sa_column=uuid_pk())
    tenant_id: uuid.UUID = Field(sa_column=fk("tenant.id"))
    variant_group_id: uuid.UUID = Field(
        sa_column=fk("menu_item_variant_group.id", ondelete="CASCADE")
    )
    name: str = Field(max_length=255)
    price_delta: Decimal = Field(
        default=Decimal("0.00"), sa_column=money_column(server_default="0")
    )
    recipe_id: uuid.UUID | None = Field(
        default=None,
        sa_column=fk("recipe.id", nullable=True, ondelete="SET NULL"),
    )
    is_available: bool = Field(
        default=True, sa_column=Column(Boolean, nullable=False, server_default="true")
    )
    display_order: int = Field(
        default=0, sa_column=Column(Integer, nullable=False, server_default="0")
    )
