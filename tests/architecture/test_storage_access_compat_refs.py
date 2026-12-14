"""兼容入口的导入与能力引用必须同样校验，不能等到直接调用。"""
import json

from tests.architecture.test_storage_access import write
from tools.ci.storage_access import scan


def fixture(root):
    write(root, 'def get_account(account_id):\n return {"id": account_id}\n', 'core/storage/sample.py')
    write(root, 'from core.storage.sample import get_account\nfrom core.storage import postgres as postgres_store\ndef _load_accounts():\n return []\n', 'core/storage/db_legacy.py')
    write(root, 'import sys\nfrom core.storage import db_legacy as _implementation\nsys.modules[__name__] = _implementation\n', 'core/db.py')
    folder = root / 'tools/ci/storage_access'
    folder.mkdir(parents=True)
    (folder / 'public_api.json').write_text(json.dumps({'modules': {'core.storage.sample': ['get_account']}}))


def test_compat_private_driver_default_parameter_is_not_an_uncalled_escape(tmp_path):
    fixture(tmp_path)
    write(tmp_path, 'from core.db import postgres_store\ndef run(statement, connect=postgres_store.connect):\n return connect().execute(statement)\n')
    assert any(item.rule in {'database-internal', 'compatibility-api'} for item in scan(tmp_path))


def test_compat_private_loader_cannot_be_passed_to_an_executor(tmp_path):
    fixture(tmp_path)
    write(tmp_path, 'from core.db import _load_accounts\npool.submit(_load_accounts)\n')
    assert any(item.rule == 'compatibility-api' for item in scan(tmp_path))


def test_compat_attribute_reference_without_call_is_checked(tmp_path):
    fixture(tmp_path)
    write(tmp_path, 'from core import db\ncallback = db.postgres_store.connect\npool.submit(callback)\n')
    assert any(item.rule == 'compatibility-api' for item in scan(tmp_path))


def test_same_public_function_may_be_deferred_or_used_as_default(tmp_path):
    fixture(tmp_path)
    write(tmp_path, 'from core import db\nfrom core.db import get_account\ndef read(identity, query=get_account):\n return query(identity)\npool.submit(db.get_account, 1)\n')
    assert scan(tmp_path) == []
