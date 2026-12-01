"""datasets, dataset_versions, dataset_columns

Revision ID: 0003
Revises: 0002
Create Date: 2026-11-30
"""

import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def _timestamps() -> list[sa.Column]:
    return [
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    ]


def upgrade() -> None:
    op.create_table(
        "datasets",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("owner_id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        *_timestamps(),
        sa.ForeignKeyConstraint(
            ["owner_id"], ["users.id"], name=op.f("fk_datasets_owner_id_users"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_datasets")),
        sa.UniqueConstraint("owner_id", "name", name="uq_datasets_owner_id_name"),
    )
    op.create_index(op.f("ix_datasets_owner_id"), "datasets", ["owner_id"])

    op.create_table(
        "dataset_versions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("dataset_id", sa.Uuid(), nullable=False),
        sa.Column("version_number", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=24), nullable=False),
        sa.Column("original_filename", sa.String(length=255), nullable=False),
        sa.Column("storage_key_original", sa.String(length=512), nullable=False),
        sa.Column("storage_key_parquet", sa.String(length=512), nullable=True),
        sa.Column("file_hash_sha256", sa.String(length=64), nullable=False),
        sa.Column("size_bytes", sa.BigInteger(), nullable=False),
        sa.Column("row_count", sa.BigInteger(), nullable=True),
        sa.Column("column_count", sa.Integer(), nullable=True),
        sa.Column("error_code", sa.String(length=64), nullable=True),
        sa.Column("error_detail", sa.String(length=500), nullable=True),
        sa.Column("processed_at", sa.DateTime(timezone=True), nullable=True),
        *_timestamps(),
        sa.CheckConstraint(
            "version_number >= 1", name=op.f("ck_dataset_versions_version_number_positive")
        ),
        sa.CheckConstraint(
            "size_bytes >= 0", name=op.f("ck_dataset_versions_size_bytes_non_negative")
        ),
        sa.CheckConstraint(
            "status IN ('PENDING_CONFIRMATION', 'PROCESSING', 'READY', 'FAILED')",
            name=op.f("ck_dataset_versions_status_valid"),
        ),
        sa.CheckConstraint(
            "status <> 'READY' OR (storage_key_parquet IS NOT NULL "
            "AND row_count IS NOT NULL AND column_count IS NOT NULL)",
            name=op.f("ck_dataset_versions_ready_has_results"),
        ),
        sa.ForeignKeyConstraint(
            ["dataset_id"],
            ["datasets.id"],
            name=op.f("fk_dataset_versions_dataset_id_datasets"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_dataset_versions")),
        sa.UniqueConstraint(
            "dataset_id", "version_number", name="uq_dataset_versions_dataset_id_version_number"
        ),
        sa.UniqueConstraint(
            "storage_key_original", name=op.f("uq_dataset_versions_storage_key_original")
        ),
        sa.UniqueConstraint(
            "storage_key_parquet", name=op.f("uq_dataset_versions_storage_key_parquet")
        ),
    )
    op.create_index(
        op.f("ix_dataset_versions_file_hash_sha256"), "dataset_versions", ["file_hash_sha256"]
    )

    op.create_table(
        "dataset_columns",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("version_id", sa.Uuid(), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("original_name", sa.String(length=255), nullable=False),
        sa.Column("inferred_type", sa.String(length=16), nullable=False),
        sa.CheckConstraint("position >= 0", name=op.f("ck_dataset_columns_position_non_negative")),
        sa.CheckConstraint(
            "inferred_type IN ('integer', 'float', 'boolean', 'datetime', 'string')",
            name=op.f("ck_dataset_columns_type_valid"),
        ),
        sa.ForeignKeyConstraint(
            ["version_id"],
            ["dataset_versions.id"],
            name=op.f("fk_dataset_columns_version_id_dataset_versions"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_dataset_columns")),
        sa.UniqueConstraint(
            "version_id", "position", name="uq_dataset_columns_version_id_position"
        ),
        sa.UniqueConstraint("version_id", "name", name="uq_dataset_columns_version_id_name"),
    )


def downgrade() -> None:
    op.drop_table("dataset_columns")
    op.drop_index(op.f("ix_dataset_versions_file_hash_sha256"), table_name="dataset_versions")
    op.drop_table("dataset_versions")
    op.drop_index(op.f("ix_datasets_owner_id"), table_name="datasets")
    op.drop_table("datasets")
