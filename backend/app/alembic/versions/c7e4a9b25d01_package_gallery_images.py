"""Add gallery_images to catering packages and backfill from photo_url."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "c7e4a9b25d01"
down_revision = "b6d2f8a14c90"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    columns = {column["name"] for column in inspector.get_columns("catering_package")}
    if "gallery_images" not in columns:
        op.add_column(
            "catering_package",
            sa.Column(
                "gallery_images",
                postgresql.JSONB(astext_type=sa.Text()),
                nullable=False,
                server_default=sa.text("'[]'::jsonb"),
            ),
        )
    op.execute(
        sa.text(
            """
            UPDATE catering_package
            SET gallery_images = jsonb_build_array(photo_url)
            WHERE photo_url IS NOT NULL
              AND photo_url <> ''
              AND (
                gallery_images IS NULL
                OR gallery_images = '[]'::jsonb
              )
            """
        )
    )


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    columns = {column["name"] for column in inspector.get_columns("catering_package")}
    if "gallery_images" in columns:
        op.drop_column("catering_package", "gallery_images")
