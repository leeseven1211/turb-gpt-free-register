"""在线核验证据只在内存传递，失败分类不冒充凭据拒绝。"""
import json
from types import SimpleNamespace

from core.storage.accounts.credential_results import bind_result, outcome_for_result


def test_credential_reference_never_enters_json_or_dict_copy():
    reference = SimpleNamespace(expected_token="fixture-sensitive-token", revision=3)
    result = bind_result({"ok": True, "http_status": 200}, reference)
    assert result.credential_reference is reference
    assert json.loads(json.dumps(result)) == {"ok": True, "http_status": 200}
    assert "fixture-sensitive-token" not in str(result)
    assert dict(result) == {"ok": True, "http_status": 200}


def test_only_at_authentication_rejection_changes_current_verdict():
    assert outcome_for_result({"ok": True, "http_status": 200}) == "verified"
    assert outcome_for_result({"ok": False, "http_status": 401}) == "rejected"
    assert outcome_for_result({"ok": False, "http_status": 403}) == "inconclusive"
    assert outcome_for_result({"ok": False, "http_status": 401, "error_category": "proxy"}) == "inconclusive"
    assert outcome_for_result({"ok": False, "error_category": "network"}) == "inconclusive"
    assert outcome_for_result({"ok": False, "http_status": 401}, refresh=True) == "inconclusive"
