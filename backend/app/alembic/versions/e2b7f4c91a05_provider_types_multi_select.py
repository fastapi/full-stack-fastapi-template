"""Add tenant provider_types and provider_type on service categories."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql
from uuid import uuid4

revision = "e2b7f4c91a05"
down_revision = "d9f1c6a3b2e4"
branch_labels = None
depends_on = None


SERVICE_CATEGORIES: tuple[tuple[str, str, str, str], ...] = (
    ("BBQ", "bbq", "bbq", "catering"),
    ("Italiana", "italiana", "italiana", "catering"),
    ("Mariscos", "mariscos", "mariscos", "catering"),
    ("Mexicana", "mexicana", "mexicana", "catering"),
    ("Postres", "postres", "postres", "catering"),
    ("Sushi", "sushi", "sushi", "catering"),
    ("Taquiza", "taquiza", "taquiza", "catering"),
    ("Terraza al aire libre", "terraza-al-aire-libre", "terraza-al-aire-libre", "event_venue"),
    ("Salón cerrado", "salon-cerrado", "salon-cerrado", "event_venue"),
    ("Jardín de eventos", "jardin-de-eventos", "jardin-de-eventos", "event_venue"),
    ("Hacienda / Quinta", "hacienda-quinta", "hacienda-quinta", "event_venue"),
    ("Rooftop", "rooftop", "rooftop", "event_venue"),
    ("Decoración temática", "decoracion-tematica", "decoracion-tematica", "decoration"),
    ("Ambientación de bodas", "ambientacion-de-bodas", "ambientacion-de-bodas", "decoration"),
    ("Backdrops y arcos", "backdrops-y-arcos", "backdrops-y-arcos", "decoration"),
    ("Mesa de dulces / postres", "mesa-de-dulces-postres", "mesa-de-dulces-postres", "decoration"),
    ("Globoflexia", "globoflexia", "globoflexia", "decoration"),
    ("Sillas y mesas", "sillas-y-mesas", "sillas-y-mesas", "furniture_rental"),
    ("Salas lounge", "salas-lounge", "salas-lounge", "furniture_rental"),
    ("Periqueras", "periqueras", "periqueras", "furniture_rental"),
    ("Carpas y toldos", "carpas-y-toldos", "carpas-y-toldos", "furniture_rental"),
    ("Mantelería y loza", "manteleria-y-loza", "manteleria-y-loza", "furniture_rental"),
    ("Audio e iluminación", "audio-e-iluminacion", "audio-e-iluminacion", "audio_lighting"),
    ("DJ en vivo", "dj-en-vivo", "dj-en-vivo", "audio_lighting"),
    (
        "Iluminación arquitectónica",
        "iluminacion-arquitectonica",
        "iluminacion-arquitectonica",
        "audio_lighting",
    ),
    (
        "Pantallas LED / Pista iluminada",
        "pantallas-led-pista-iluminada",
        "pantallas-led-pista-iluminada",
        "audio_lighting",
    ),
    ("Arreglos florales", "arreglos-florales", "arreglos-florales", "floral_design"),
    ("Centros de mesa", "centros-de-mesa", "centros-de-mesa", "floral_design"),
    ("Ramos y boutonnieres", "ramos-y-boutonnieres", "ramos-y-boutonnieres", "floral_design"),
    ("Instalaciones florales", "instalaciones-florales", "instalaciones-florales", "floral_design"),
    (
        "Barra libre nacional/internacional",
        "barra-libre-nacional-internacional",
        "barra-libre-nacional-internacional",
        "bar_mixology",
    ),
    ("Mixología de autor", "mixologia-de-autor", "mixologia-de-autor", "bar_mixology"),
    ("Barra de café / carajillos", "barra-de-cafe-carajillos", "barra-de-cafe-carajillos", "bar_mixology"),
    ("Barras sin alcohol", "barras-sin-alcohol", "barras-sin-alcohol", "bar_mixology"),
    ("Fotografía de evento", "fotografia-de-evento", "fotografia-de-evento", "photo_video"),
    ("Video cinematográfico", "video-cinematografico", "video-cinematografico", "photo_video"),
    ("Cabina fotográfica / 360°", "cabina-fotografica-360", "cabina-fotografica-360", "photo_video"),
    ("Dron", "dron", "dron", "photo_video"),
)


def upgrade() -> None:
    bind = op.get_bind()
    op.add_column(
        "tenant",
        sa.Column(
            "provider_types",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'[\"catering\"]'::jsonb"),
        ),
    )
    op.add_column(
        "service_category",
        sa.Column("provider_type", sa.String(length=80), nullable=True),
    )
    op.create_index(
        "ix_service_category_provider_type",
        "service_category",
        ["provider_type"],
        unique=False,
    )

    op.execute(
        sa.text(
            """
            UPDATE tenant
            SET provider_type = 'catering'
            WHERE provider_type = 'multi_service'
            """
        )
    )
    op.execute(
        sa.text(
            """
            UPDATE tenant
            SET provider_types = jsonb_build_array(provider_type::text)
            """
        )
    )

    op.execute(
        sa.text(
            """
            UPDATE service_category
            SET provider_type = 'catering'
            WHERE provider_type IS NULL
            """
        )
    )

    for name, slug, icon, provider_type in SERVICE_CATEGORIES:
        bind.execute(
            sa.text(
                """
                INSERT INTO service_category (id, name, slug, icon, provider_type, is_active)
                VALUES (:id, :name, :slug, :icon, :provider_type, true)
                ON CONFLICT (slug) DO UPDATE
                  SET name = EXCLUDED.name,
                      icon = EXCLUDED.icon,
                      provider_type = EXCLUDED.provider_type,
                      is_active = true
                """
            ),
            {
                "id": str(uuid4()),
                "name": name,
                "slug": slug,
                "icon": icon,
                "provider_type": provider_type,
            },
        )


def downgrade() -> None:
    op.drop_index("ix_service_category_provider_type", table_name="service_category")
    op.drop_column("service_category", "provider_type")
    op.drop_column("tenant", "provider_types")
