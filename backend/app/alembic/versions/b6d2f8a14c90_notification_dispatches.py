"""Record WhatsApp template dispatches for quote and reservation detail."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "b6d2f8a14c90"
down_revision = "f8c3d7a26b51"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        sa.text(
            """
            CREATE TABLE IF NOT EXISTS notification_dispatch (
                id UUID NOT NULL,
                tenant_id UUID NOT NULL,
                entity_type VARCHAR(20) NOT NULL,
                entity_id UUID NOT NULL,
                flow INTEGER NOT NULL,
                template_name VARCHAR(50) NOT NULL,
                recipient_phone VARCHAR(20) DEFAULT '' NOT NULL,
                status VARCHAR(20) NOT NULL,
                created_at TIMESTAMP WITH TIME ZONE NOT NULL,
                PRIMARY KEY (id),
                FOREIGN KEY(tenant_id) REFERENCES tenant (id) ON DELETE CASCADE
            )
            """
        )
    )
    op.execute(
        sa.text(
            """
            CREATE INDEX IF NOT EXISTS ix_notification_dispatch_tenant_id
            ON notification_dispatch (tenant_id)
            """
        )
    )
    op.execute(
        sa.text(
            """
            CREATE INDEX IF NOT EXISTS ix_notification_dispatch_entity_id
            ON notification_dispatch (entity_id)
            """
        )
    )


def downgrade() -> None:
    op.drop_index(
        "ix_notification_dispatch_entity_id",
        table_name="notification_dispatch",
        if_exists=True,
    )
    op.drop_index(
        "ix_notification_dispatch_tenant_id",
        table_name="notification_dispatch",
        if_exists=True,
    )
    op.drop_table("notification_dispatch", if_exists=True)
