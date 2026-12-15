import json
from pathlib import Path
import subprocess
import sys

import pytest

from core.accounts.query import AccountQueryError, from_legacy, normalize_query, query_schema


ROOT = Path(__file__).resolve().parents[2]


def test_generated_browser_metadata_matches_query_schema():
    generated = ROOT / "frontend/src/generated/account-filter-metadata.json"
    assert generated.is_file(), "浏览器须使用由账号筛选契约生成的元数据"
    subprocess.run(
        [sys.executable, "tools/maintenance/generate_account_filter_metadata.py", "--check"],
        cwd=ROOT, check=True,
    )
    metadata = json.loads(generated.read_text(encoding="utf-8"))
    keys = ["id", "email", "source", "registration_driver", "token", "password", "promotion",
            "totp", "risk", "codex", "account_status", "email_status", "quota"]
    schema_fields = query_schema()["fields"]
    assert [field["key"] for field in schema_fields] == keys == list(metadata["fields"])
    for field in schema_fields:
        browser = metadata["fields"][field["key"]]
        assert {key: browser[key] for key in ("label", "type", "values", "enum_source")} == {
            key: field[key] for key in ("label", "type", "values", "enum_source")
        }
    password = metadata["fields"]["password"]
    assert password["values"] == ["has", "none", "change_required"]
    assert password["order"] == ["change_required", "has", "none"]
    assert password["labels"] == {"has": "本地已保存", "none": "本地未保存", "change_required": "需要修改密码"}


def test_strict_query_keeps_dynamic_facets_and_promotion_aliases():
    offer = "offer_v1_0000000000000000000000000000000a"
    filters = normalize_query({"filters": {
        "password": ["none", "change_required", "has"],
        "quota": ["five_hour+daily", "future_window"],
        "promotion": ["discount", "eligible", "ineligible", "team_eligible", offer],
        "source": ["future_source"],
    }})["filters"]
    assert filters["password"] == ["change_required", "has", "none"]
    assert filters["quota"] == ["five_hour+daily", "future_window"]
    assert filters["promotion"] == ["free_trial", "half_price", "none", offer, "other_discount", "team_eligible"]
    assert filters["source"] == ["future_source"]
    with pytest.raises(AccountQueryError) as error:
        normalize_query({"filters": {"registration_driver": ["future_driver"]}})
    assert error.value.field == "registration_driver"
    legacy = from_legacy(filters={"registration_driver": "future_driver", "promotion": "discount"})
    assert legacy["filters"]["registration_driver"] == ["future_driver"]
    assert legacy["filters"]["promotion"] == ["half_price", "other_discount"]


def test_both_http_readers_forward_registered_fields_without_another_allowlist(monkeypatch):
    from contracts.account_filters import ACCOUNT_FILTER_FIELDS, AccountFilter
    from core.storage import admin_repository
    from webui.app import create_app

    captured = []

    def read(request, **_kwargs):
        captured.append(dict(request.filters))
        return {"ok": True, "items": [], "total": 0, "revision": "fixture", "facets": {}}

    monkeypatch.setitem(ACCOUNT_FILTER_FIELDS, "future_field", AccountFilter("future_field", "未来筛选"))
    monkeypatch.setattr(admin_repository, "list_accounts", read)
    monkeypatch.setattr(admin_repository, "list_account_statuses", read)
    client = create_app(auth_code="metadata-route-test").test_client()
    for endpoint in ("/api/accounts", "/api/accounts/plan-check-status"):
        response = client.get(endpoint, query_string={"future_field": "MiXeD", "promotion": "free_trial"},
                              headers={"X-Auth-Code": "metadata-route-test"})
        assert response.status_code == 200
        assert captured[-1].get("future_field") == "mixed"
        assert captured[-1]["promotion"] == "free_trial"
