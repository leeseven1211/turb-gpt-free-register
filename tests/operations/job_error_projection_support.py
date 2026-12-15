"""注册卡片和任务日志的错误展示夹具。"""
from copy import deepcopy
from unittest.mock import patch

import pytest

from webui.app import create_app
from webui.presentation.job_rows import _compact_job_for_list


RAW_ERROR = "_EmailSubmissionUnknown: request_unknown: 邮箱提交后阶段预算耗尽，远端结果未确认"


def challenged_job():
    return {
        "id": 992, "status": "failed", "job_type": "registration_resume", "debug_enabled": True,
        "config_snapshot": {"registration_driver": "roxy"}, "progress_stage": "auth_redirect",
        "error_message": RAW_ERROR, "error_code": "request_unknown", "request_unknown": True,
        "retryable": True, "retry_action": "registration_resume",
        "debug_capture_summary": {
            "job_id": 992, "capture_mode": "full", "failure_stage": "auth_redirect",
            "error_info": {"code": "auth_cloudflare_challenge", "cause_code": "auth_cloudflare_challenge",
                           "summary": "不直接信任此文案", "private_extra": "不应进入投影"},
        },
    }


@pytest.fixture
def client():
    return create_app(auth_code="test-auth").test_client()


def projection(row, surface, client):
    if surface == "card":
        return _compact_job_for_list(row, include_progress=False)
    with patch("webui.routes.job_routes.queries.db.get_job", return_value=deepcopy(row)), patch(
        "webui.routes.job_routes.queries.svc.read_job_log", return_value="测试日志",
    ), patch("webui.routes.job_routes.queries.admin_repository.registration_log_bindings", return_value={}):
        response = client.get("/api/jobs/992/log", headers={"X-Auth-Code": "test-auth"})
    assert response.status_code == 200
    return response.get_json()["job"]
