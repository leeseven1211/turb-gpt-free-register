"""新业务入口必须通过专用凭据仓储，不能重建当前 Token 状态。"""
import ast
from pathlib import Path

import pytest

from tests.architecture.credential_write_guard import violations

ROOT = Path(__file__).resolve().parents[2]
ALLOWED = {'core/storage/accounts/credentials.py', 'core/storage/accounts/credential_schema.py'}


@pytest.mark.parametrize('method,payload', [
    ('patch_row(rs.ACCOUNTS, 1, changes)', "changes={'access_token': token}"),
    ('upsert_row_by(rs.ACCOUNTS, "email", changes)', "changes={'data': {'access_token': token}}"),
    ('insert_row(rs.ACCOUNTS, changes)', "changes={'data':json.dumps({'access_token':token})}"),
    ('insert_row(rs.ACCOUNTS, changes)', "changes={'data':'{\"access_token\":\"fixture\"}'}"),
    ('insert_row(rs.ACCOUNTS, changes)', "changes=dict(chatgpt_session=session)"),
    ('claim_row(rs.ACCOUNTS, 1, changes=changes, guard="TRUE")', "changes={}; changes['token_expired']=True"),
    ('patch_rows_where(rs.ACCOUNTS, changes=changes)', "changes={}; changes.update({'token_verification_state':'verified'})"),
    ('patch_row(rs.ACCOUNTS, 1, {}, remove_data_keys=["token_revision"])', ''),
])
def test_guard_rejects_credential_writes_through_all_mutation_shapes(method, payload):
    assert violations(f'{payload}\nrs.{method}')


def test_guard_rejects_direct_account_credential_sql():
    assert violations('cur.execute("UPDATE registered_accounts SET token_revision=5")')


def test_guard_allows_other_domains_and_account_business_fields():
    assert not violations("rs.patch_row(rs.CODEX_CREDENTIALS,1,{'access_token':token})")
    assert not violations("rs.patch_row(rs.ACCOUNTS,1,{'note':'fixture','live_check_status':'failed'})")
    assert not violations('cur.execute("SELECT data->>\'access_token\' FROM registered_accounts FOR UPDATE")')


def test_business_code_does_not_write_current_account_credentials_directly():
    found = []
    for area in ('core', 'webui'):
        for path in (ROOT / area).rglob('*.py'):
            relative = path.relative_to(ROOT).as_posix()
            if relative in ALLOWED:
                continue
            found.extend((relative, line, key) for line, key in violations(path.read_text()))
    assert found == [], '请通过 core.storage.accounts.credentials 写入凭据和当前验证状态：' + str(found)


def test_previous_email_exception_is_only_used_by_confirmed_email_change():
    allowed = {
        'core/storage/accounts/email_change.py', 'core/storage/accounts/credentials.py',
        'core/storage/accounts/credential_identity.py',
    }
    for area in ('core', 'webui'):
        for path in (ROOT / area).rglob('*.py'):
            relative = path.relative_to(ROOT).as_posix()
            if relative in allowed:
                continue
            for node in ast.walk(ast.parse(path.read_text())):
                if isinstance(node, ast.Call):
                    assert not any(item.arg == 'previous_email' for item in node.keywords), relative
