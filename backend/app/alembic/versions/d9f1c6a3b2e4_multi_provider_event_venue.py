"""Add multi-provider fields, pricing modes, and setup/deposit support."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "d9f1c6a3b2e4"
down_revision = "c7e4a9b25d01"
branch_labels = None
depends_on = None


PROVIDER_VALUES = (
    "catering",
    "event_venue",
    "decoration",
    "furniture_rental",
    "audio_lighting",
    "floral_design",
    "bar_mixology",
    "photo_video",
    "multi_service",
)

EQUIPMENT_VALUES = (
    "Decoracion",
    "Iluminacion",
    "Audio",
    "Carpas",
    "Floristeria",
    "Instalaciones",
    "Otros",
)

PRICING_VALUES = ("PER_EVENT", "PER_HOUR")


def _columns(table_name: str) -> set[str]:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    return {column["name"] for column in inspector.get_columns(table_name)}


def upgrade() -> None:
    provider_type = postgresql.ENUM(
        *PROVIDER_VALUES, name="provider_type", create_type=True
    )
    provider_type.create(op.get_bind(), checkfirst=True)

    with op.get_context().autocommit_block():
        for value in PRICING_VALUES:
            op.execute(
                sa.text(
                    f"ALTER TYPE pricing_type ADD VALUE IF NOT EXISTS '{value}'"  # noqa: S608
                )
            )
        for value in EQUIPMENT_VALUES:
            op.execute(
                sa.text(
                    f"ALTER TYPE equipment_category ADD VALUE IF NOT EXISTS '{value}'"  # noqa: S608
                )
            )

    tenant_columns = _columns("tenant")
    if "provider_type" not in tenant_columns:
        op.add_column(
            "tenant",
            sa.Column(
                "provider_type",
                sa.Enum(name="provider_type", native_enum=True),
                nullable=False,
                server_default=sa.text("'catering'"),
            ),
        )
    if "requires_recipes" not in tenant_columns:
        op.add_column(
            "tenant",
            sa.Column(
                "requires_recipes",
                sa.Boolean(),
                nullable=False,
                server_default=sa.text("true"),
            ),
        )
    if "security_deposit_amount" not in tenant_columns:
        op.add_column(
            "tenant",
            sa.Column(
                "security_deposit_amount",
                sa.Numeric(12, 2),
                nullable=False,
                server_default=sa.text("0"),
            ),
        )

    package_columns = _columns("catering_package")
    if "pricing_type" not in package_columns:
        op.add_column(
            "catering_package",
            sa.Column(
                "pricing_type",
                sa.Enum(name="pricing_type", native_enum=True),
                nullable=False,
                server_default=sa.text("'PER_GUEST'"),
            ),
        )

    op.execute(
        sa.text(
            """
            UPDATE catering_package
            SET min_guests = 1
            WHERE min_guests < 1
            """
        )
    )
    op.alter_column(
        "catering_package",
        "min_guests",
        existing_type=sa.Integer(),
        nullable=False,
        server_default=sa.text("1"),
    )
    op.alter_column(
        "catering_package",
        "base_price_per_guest",
        existing_type=sa.Numeric(12, 2),
        nullable=False,
        server_default=sa.text("0"),
    )

    quote_columns = _columns("quote")
    if "setup_time" not in quote_columns:
        op.add_column("quote", sa.Column("setup_time", sa.Time(), nullable=True))
    op.execute(
        sa.text(
            """
            UPDATE quote
            SET waiters_count = 0
            WHERE waiters_count IS NULL
            """
        )
    )
    op.alter_column(
        "quote",
        "waiters_count",
        existing_type=sa.Integer(),
        nullable=False,
        server_default=sa.text("0"),
    )

    reservation_columns = _columns("reservation")
    if "setup_time" not in reservation_columns:
        op.add_column(
            "reservation", sa.Column("setup_time", sa.Time(), nullable=True)
        )


def downgrade() -> None:
    reservation_columns = _columns("reservation")
    if "setup_time" in reservation_columns:
        op.drop_column("reservation", "setup_time")

    quote_columns = _columns("quote")
    if "setup_time" in quote_columns:
        op.drop_column("quote", "setup_time")

    package_columns = _columns("catering_package")
    if "pricing_type" in package_columns:
        op.drop_column("catering_package", "pricing_type")
    op.alter_column(
        "catering_package",
        "base_price_per_guest",
        existing_type=sa.Numeric(12, 2),
        nullable=False,
        server_default=None,
    )
    op.alter_column(
        "catering_package",
        "min_guests",
        existing_type=sa.Integer(),
        nullable=False,
        server_default=None,
    )

    tenant_columns = _columns("tenant")
    if "security_deposit_amount" in tenant_columns:
        op.drop_column("tenant", "security_deposit_amount")
    if "requires_recipes" in tenant_columns:
        op.drop_column("tenant", "requires_recipes")
    if "provider_type" in tenant_columns:
        op.drop_column("tenant", "provider_type")

    provider_type = postgresql.ENUM(name="provider_type")
    provider_type.drop(op.get_bind(), checkfirst=True)
