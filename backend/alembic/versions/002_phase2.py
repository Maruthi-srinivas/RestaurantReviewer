"""phase 2 whatsapp, quiet hours, campaign runs

Revision ID: 002_phase2
Revises: 001_initial
Create Date: 2026-08-25
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "002_phase2"
down_revision: Union[str, None] = "001_initial"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("restaurants", sa.Column("whatsapp_phone_number_id", sa.String(120)))
    op.add_column("restaurants", sa.Column("whatsapp_access_token", sa.Text()))
    op.add_column("restaurants", sa.Column("whatsapp_connected_at", sa.DateTime(timezone=True)))
    op.add_column("restaurants", sa.Column("quiet_hours_start", sa.Time()))
    op.add_column("restaurants", sa.Column("quiet_hours_end", sa.Time()))

    op.add_column("campaigns", sa.Column("template_name", sa.String(120)))
    op.execute(sa.text("UPDATE campaigns SET template_name = rule_type WHERE template_name IS NULL"))

    op.add_column("messages", sa.Column("provider_message_id", sa.String(128)))
    op.add_column("messages", sa.Column("delivered_at", sa.DateTime(timezone=True)))
    op.add_column("messages", sa.Column("read_at", sa.DateTime(timezone=True)))
    op.add_column("messages", sa.Column("failed_at", sa.DateTime(timezone=True)))
    op.add_column("messages", sa.Column("error_code", sa.String(64)))
    op.add_column("messages", sa.Column("error_message", sa.String(500)))
    op.create_index("ix_messages_provider_message_id", "messages", ["provider_message_id"])

    op.create_table(
        "campaign_runs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "restaurant_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("restaurants.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("trigger", sa.String(24), server_default="beat"),
        sa.Column("sent", sa.Integer(), server_default="0"),
        sa.Column("skipped", sa.Integer(), server_default="0"),
        sa.Column("failed", sa.Integer(), server_default="0"),
        sa.Column("started_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("finished_at", sa.DateTime(timezone=True)),
    )
    op.create_index("ix_campaign_runs_restaurant_id", "campaign_runs", ["restaurant_id"])


def downgrade() -> None:
    op.drop_index("ix_campaign_runs_restaurant_id", table_name="campaign_runs")
    op.drop_table("campaign_runs")
    op.drop_index("ix_messages_provider_message_id", table_name="messages")
    op.drop_column("messages", "error_message")
    op.drop_column("messages", "error_code")
    op.drop_column("messages", "failed_at")
    op.drop_column("messages", "read_at")
    op.drop_column("messages", "delivered_at")
    op.drop_column("messages", "provider_message_id")
    op.drop_column("campaigns", "template_name")
    op.drop_column("restaurants", "quiet_hours_end")
    op.drop_column("restaurants", "quiet_hours_start")
    op.drop_column("restaurants", "whatsapp_connected_at")
    op.drop_column("restaurants", "whatsapp_access_token")
    op.drop_column("restaurants", "whatsapp_phone_number_id")
