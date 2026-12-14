from alembic import command
from alembic.config import Config
from sqlalchemy import inspect

TABLES = {
    "users",
    "user_sessions",
    "predictions",
    "batch_predictions",
    "batch_prediction_items",
    "model_versions",
    "training_records",
    "model_activations",
}


def test_upgrade_downgrade_and_models_match(migrated_engine):
    config = Config("alembic.ini")
    assert TABLES <= set(inspect(migrated_engine).get_table_names())
    command.check(config)  # gagal bila model ORM dan migrasi tidak sinkron

    command.downgrade(config, "0001")  # keadaan database hasil Tahap 1
    assert set(inspect(migrated_engine).get_table_names()) == {"alembic_version"}
    command.upgrade(config, "head")

    command.downgrade(config, "base")
    command.upgrade(config, "head")
    assert TABLES <= set(inspect(migrated_engine).get_table_names())
