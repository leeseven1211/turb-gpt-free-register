"""历史子邮箱入口下线与旧配置解析的兼容边界。"""
import logging
import os
from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest
from flask import Flask

from core import email as core_email
from config import email as email_config, schema
from webui.routes.email_pool import create_email_pool_blueprint

def test_retired_policies_keep_fixed_defaults_and_cannot_be_reenabled_by_env():
    defaults = {
        "EMAIL_DERIVATION_ENABLED": False,
        "EMAIL_DERIVATION_SOURCES": "icloud_hide",
        "EMAIL_DERIVATION_MAX_CHILDREN": 3,
        "EMAIL_DERIVATION_TAG_LENGTH": 6,
    }
    configured = {field.key for field in schema.CONFIG_SCHEMA.fields}
    editable = {field["key"] for field in schema.CONFIG_SCHEMA.editor_metadata()}
    for key, value in defaults.items():
        assert getattr(email_config, key) == value
        assert key not in configured and key not in editable
        with pytest.raises(schema.ConfigValidationError):
            schema.validate_config_updates({key: value})
    historical = {"EMAIL_DERIVATION_ENABLED": "true", "EMAIL_DERIVATION_SOURCES": "outlook",
                  "EMAIL_DERIVATION_MAX_CHILDREN": "6", "EMAIL_DERIVATION_TAG_LENGTH": "8"}
    namespace = {"__name__": "config.email", **defaults}
    with patch.dict(os.environ, {"PYTHON_DOTENV_DISABLED": "1", **historical}, clear=True):
        schema.apply_env_namespace(namespace)
    assert namespace == {"__name__": "config.email", **defaults}
    assert defaults.keys().isdisjoint(schema.resolve_config(historical))
    assert defaults.keys().isdisjoint(schema.build_non_sensitive_snapshot(historical, strict=False))


@pytest.fixture
def derivation_client():
    """替换库存服务边界，不连接数据库或启动 worker。"""
    service = SimpleNamespace(public_summary=Mock(), list_allocations=Mock(),
                              generate_inventory=Mock(), update_inventory_status=Mock())
    app = Flask(__name__)
    app.register_blueprint(create_email_pool_blueprint(SimpleNamespace(logger=logging.getLogger('tests.test_email_derivation_ui_api'))))
    with patch.object(core_email, "derivation", service, create=True):
        yield app.test_client(), service


@pytest.mark.parametrize("method,path,payload", [
    ("get", "summary?source=icloud_hide", None),
    ("get", "summary?source=unknown", None),
    ("get", "allocations?source=all&page=2", None),
    ("get", "allocations?parent_id=oops", None),
    ("post", "generate", {"source": "icloud_hide", "count": 5}),
    ("post", "generate", []),
    ("post", "status-bulk", {"ids": [1], "state": "available"}),
    ("post", "status-bulk", []),
])
def test_retired_endpoints_do_not_read_or_mutate_mailbox_state(derivation_client, method, path, payload):
    client, service = derivation_client
    response = getattr(client, method)('/api/email-derivation/' + path, **({"json": payload} if method == "post" else {}))
    assert response.status_code == 410
    result = response.get_json()
    assert result["ok"] is False
    assert result["reason_code"] == "email_derivation_managed_by_butler"
    assert "已下线" in result["error"] and "邮箱池" in result["error"]
    service.public_summary.assert_not_called()
    service.list_allocations.assert_not_called()
    service.generate_inventory.assert_not_called()
    service.update_inventory_status.assert_not_called()
