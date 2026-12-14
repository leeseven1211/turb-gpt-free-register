"""实体映射值与原始ORM对象的边界回归。"""
from pathlib import Path

import pytest

from tests.architecture.test_storage_access import write
from tools.ci.storage_access.api_catalog import CatalogError, generate


def test_orm_helper_may_return_a_loaded_mapping_without_exporting_session(tmp_path):
    write(tmp_path, "def read(connection):\n return {'id': 1}\n", "core/storage/orm/commands.py")
    write(tmp_path, "from core.storage.orm.commands import read\ndef get_account():\n with pg.connect() as conn:\n  return read(conn)\n", "core/storage/sample.py")
    result, errors = generate(tmp_path, {"core.storage.sample": ["get_account"]})
    assert result == {"core.storage.sample": ["get_account"]}
    assert errors == []


@pytest.mark.parametrize("source", [
    "from sqlalchemy.orm import Session\ndef get_account():\n return Session()\n",
    "from core.storage.orm.models import Account\ndef get_account():\n return Account()\n",
    "from core.storage.orm.commands import connect\ndef get_account():\n return connect()\n",
])
def test_orm_model_or_raw_session_factory_still_cannot_escape(tmp_path, source):
    write(tmp_path, "class Account:\n pass\n", "core/storage/orm/models.py")
    write(tmp_path, "def connect():\n return pg.connect()\n", "core/storage/orm/commands.py")
    write(tmp_path, source, "core/storage/sample.py")
    with pytest.raises(CatalogError):
        generate(tmp_path, {"core.storage.sample": ["get_account"]})


def test_current_loaded_entity_readers_are_public_values():
    root = Path(__file__).resolve().parents[2]
    interfaces = {
        "core.storage.operations.sales_queries": ["list_sales_job_rows"],
        "core.storage.operations.sentinel_checks": ["active_check"],
        "core.storage.teams.member_actions": ["apply_member_role_receipt"],
        "core.storage.teams.join_snapshots": ["apply_sync_snapshot"],
        "core.storage.teams.workspace_writes": ["patch_team"],
        "core.storage.teams.auth_contexts": ["put_auth_context"],
        "core.storage.teams.join_invitations": ["start_invitation_execution"],
        "core.storage.teams.binding_probes": ["update_probe"],
    }
    generated, errors = generate(root, interfaces)
    assert generated == interfaces
    assert errors == []
