"""Add restaurant giro, menu carta tables, and restaurant orders."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql
revision = "f3a9c2d81b07"
down_revision = "e2b7f4c91a05"
branch_labels = None
depends_on = None

FOOD_SLUGS = (
    "bbq",
    "italiana",
    "mariscos",
    "mexicana",
    "postres",
    "sushi",
    "taquiza",
)


def upgrade() -> None:
    bind = op.get_bind()
    with op.get_context().autocommit_block():
        bind.execute(sa.text("ALTER TYPE provider_type ADD VALUE IF NOT EXISTS 'restaurant'"))

    op.add_column(
        "service_category",
        sa.Column(
            "provider_types",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'[\"catering\"]'::jsonb"),
        ),
    )
    op.execute(
        sa.text(
            """
            UPDATE service_category
            SET provider_types = CASE
                WHEN provider_type IS NULL OR provider_type = '' THEN '["catering"]'::jsonb
                ELSE jsonb_build_array(provider_type)
            END
            """
        )
    )
    bind.execute(
        sa.text(
            """
            UPDATE service_category
            SET provider_types = '["catering", "restaurant"]'::jsonb,
                provider_type = 'catering'
            WHERE slug = ANY(:slugs)
            """
        ),
        {"slugs": list(FOOD_SLUGS)},
    )

    op.create_table(
        "menu_category",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "tenant_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("tenant.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column("display_order", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default="true"),
    )
    op.create_table(
        "menu_item",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "tenant_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("tenant.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        sa.Column(
            "menu_category_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("menu_category.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        sa.Column(
            "recipe_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("recipe.id", ondelete="SET NULL"),
            nullable=True,
            index=True,
        ),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column("photo_url", sa.String(length=2048), nullable=True),
        sa.Column("base_price", sa.Numeric(12, 2), nullable=False, server_default="0"),
        sa.Column("prep_time_minutes", sa.Integer(), nullable=False, server_default="15"),
        sa.Column("is_available", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("is_featured", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("display_order", sa.Integer(), nullable=False, server_default="0"),
    )
    op.create_table(
        "menu_item_variant_group",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "tenant_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("tenant.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        sa.Column(
            "menu_item_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("menu_item.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("min_selections", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("max_selections", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("display_order", sa.Integer(), nullable=False, server_default="0"),
    )
    op.create_table(
        "menu_item_variant_option",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "tenant_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("tenant.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        sa.Column(
            "variant_group_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("menu_item_variant_group.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("price_delta", sa.Numeric(12, 2), nullable=False, server_default="0"),
        sa.Column(
            "recipe_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("recipe.id", ondelete="SET NULL"),
            nullable=True,
            index=True,
        ),
        sa.Column("is_available", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("display_order", sa.Integer(), nullable=False, server_default="0"),
    )

    fulfillment_type = postgresql.ENUM(
        "delivery",
        "pickup",
        "dine_in",
        name="fulfillment_type",
        create_type=True,
    )
    fulfillment_type.create(bind, checkfirst=True)
    restaurant_order_status = postgresql.ENUM(
        "new",
        "accepted",
        "preparing",
        "ready",
        "out_for_delivery",
        "delivered",
        "cancelled",
        name="restaurant_order_status",
        create_type=True,
    )
    restaurant_order_status.create(bind, checkfirst=True)

    op.create_table(
        "restaurant_order",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "tenant_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("tenant.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        sa.Column("order_number", sa.String(length=32), nullable=False, index=True),
        sa.Column(
            "public_token",
            postgresql.UUID(as_uuid=True),
            nullable=False,
            unique=True,
            index=True,
        ),
        sa.Column(
            "lead_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("lead.id", ondelete="SET NULL"),
            nullable=True,
            index=True,
        ),
        sa.Column("customer_name", sa.String(length=255), nullable=False),
        sa.Column("customer_phone", sa.String(length=20), nullable=False),
        sa.Column(
            "fulfillment_type",
            postgresql.ENUM(
                name="fulfillment_type",
                create_type=False,
            ),
            nullable=False,
        ),
        sa.Column(
            "delivery_zone_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("delivery_zone.id", ondelete="SET NULL"),
            nullable=True,
            index=True,
        ),
        sa.Column("delivery_address", sa.String(length=500), nullable=False, server_default=""),
        sa.Column("delivery_references", sa.Text(), nullable=False, server_default=""),
        sa.Column(
            "items_json",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column("subtotal", sa.Numeric(12, 2), nullable=False, server_default="0"),
        sa.Column("delivery_fee", sa.Numeric(12, 2), nullable=False, server_default="0"),
        sa.Column("tax_amount", sa.Numeric(12, 2), nullable=False, server_default="0"),
        sa.Column("total_amount", sa.Numeric(12, 2), nullable=False, server_default="0"),
        sa.Column(
            "payment_method",
            postgresql.ENUM(name="payment_method", create_type=False),
            nullable=False,
        ),
        sa.Column(
            "payment_status",
            postgresql.ENUM(name="payment_status", create_type=False),
            nullable=False,
            server_default="UNPAID",
        ),
        sa.Column("receipt_file_url", sa.String(length=2048), nullable=True),
        sa.Column(
            "status",
            postgresql.ENUM(name="restaurant_order_status", create_type=False),
            nullable=False,
            server_default="new",
        ),
        sa.Column("customer_notes", sa.Text(), nullable=True),
        sa.Column("inventory_settled", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
    )


def downgrade() -> None:
    op.drop_table("restaurant_order")
    op.drop_table("menu_item_variant_option")
    op.drop_table("menu_item_variant_group")
    op.drop_table("menu_item")
    op.drop_table("menu_category")
    op.drop_column("service_category", "provider_types")
    postgresql.ENUM(name="restaurant_order_status").drop(op.get_bind(), checkfirst=True)
    postgresql.ENUM(name="fulfillment_type").drop(op.get_bind(), checkfirst=True)
