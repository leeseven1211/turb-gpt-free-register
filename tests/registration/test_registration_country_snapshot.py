# -*- coding: utf-8 -*-
"""注册任务代理国家快照与历史任务兼容测试。"""

from __future__ import annotations

from unittest.mock import Mock, patch

import pytest

from core import db
from core.registration import service as service
from core.storage.registration import bulk_submission
from tests.support_pg import PostgresTestCase


def test_submit_registration_freezes_one_country_for_the_whole_queued_batch():
    with patch.object(service, "start_dispatcher") as start, \
            patch.object(service, "notify_dispatch") as notify, \
            patch.object(service, "get_executor_workers", return_value=2), \
            patch.object(bulk_submission, "create_jobs", return_value=[{"id": 1}, {"id": 2}]) as create, \
            patch.object(service, "registration_config_snapshot", return_value={"proxy_country": "JP"}) as snapshot:
        queued = service.submit_registration(count=2, email_source="outlook", workers=2)

    assert snapshot.call_count == 1
    create.assert_called_once()
    assert create.call_args.kwargs["config_snapshot"]["proxy_country"] == "JP"
    assert create.call_args.kwargs["count"] == 2
    assert [item["id"] for item in queued] == [1, 2]
    start.assert_called_once()
    notify.assert_called_once()


@pytest.mark.parametrize("driver,password_enabled,password_mode", [
    ("protocol_oss_2", True, "password"),
    ("roxy", True, "password"),
])
def test_submit_registration_freezes_the_selected_driver_for_the_whole_batch(driver, password_enabled, password_mode):
    with patch.object(service, "start_dispatcher"), \
            patch.object(service, "notify_dispatch"), \
            patch.object(service, "get_executor_workers", return_value=2), \
            patch.object(bulk_submission, "create_jobs", return_value=[{"id": 1}, {"id": 2}]) as create, \
            patch.object(service, "registration_config_snapshot", return_value={
                "registration_driver": "roxy",
                "password_enabled": False,
                "password_mode": "otp",
                "proxy_country": "JP",
            }):
        queued = service.submit_registration(
            count=2,
            email_source="outlook",
            workers=2,
            registration_driver=driver,
        )

    snapshot = create.call_args.kwargs["config_snapshot"]
    assert snapshot["registration_driver"] == driver
    assert snapshot["password_enabled"] == password_enabled
    assert snapshot["password_mode"] == password_mode
    assert snapshot["proxy_country"] == "JP"
    assert [item["id"] for item in queued] == [1, 2]


def test_registration_snapshot_keeps_the_selected_country_list():
    with (
        patch("config.register.REGISTRATION_COUNTRY", "JP,US"),
        patch("config.roxybrowser.REGISTRATION_DRIVER", "protocol_oss_2"),
        patch("config.register.REGISTRATION_AUTH_MODE", "password"),
    ):
        snapshot = service.registration_config_snapshot()

    assert snapshot["proxy_country"] == "JP"
    assert snapshot["proxy_countries"] == ["JP", "US"]


def test_submit_registration_rejects_unknown_driver_before_creating_jobs():
    with patch.object(bulk_submission, "create_jobs") as create_jobs:
        with pytest.raises(ValueError, match="registration_driver"):
            service.submit_registration(
                count=1,
                email_source="outlook",
                registration_driver="unknown",
            )

    create_jobs.assert_not_called()


def test_registration_codex_driver_follows_the_selected_driver_snapshot():
    assert service.codex_driver_for_registration({
        "registration_driver": "protocol_oss",
        "codex_driver": "same_as_registration",
    }) == "protocol"
    assert service.codex_driver_for_registration({
        "registration_driver": "roxy",
        "codex_driver": "same_as_registration",
    }) == "roxy"
    assert service.codex_driver_for_registration({
        "registration_driver": "roxy_oss",
        "codex_driver": "same_as_registration",
    }) == "roxy"
    assert service.codex_driver_for_registration({
        "registration_driver": "roxy_oss",
        "codex_driver": "protocol",
    }) == "protocol"
    assert service.codex_driver_for_registration({
        "registration_driver": "protocol_oss",
        "codex_driver": "roxy",
    }) == "roxy"


def test_global_open_source_driver_freezes_its_password_auth_mode():
    with (
        patch("config.roxybrowser.REGISTRATION_DRIVER", "protocol_oss"),
        patch("config.register.REGISTRATION_AUTH_MODE", "otp"),
        patch("config.register.REGISTRATION_COUNTRY", "US"),
    ):
        snapshot = service.registration_config_snapshot()

    assert snapshot["registration_driver"] == "protocol_oss_2"
    assert snapshot["password_enabled"] is True
    assert snapshot["password_mode"] == "password"


@pytest.mark.parametrize("mode", ["otp", "password"])
def test_open_source_roxy_snapshot_keeps_selected_auth_mode(mode):
    with (
        patch("config.roxybrowser.REGISTRATION_DRIVER", "roxy_oss"),
        patch("config.register.REGISTRATION_AUTH_MODE", mode),
        patch("config.register.REGISTRATION_COUNTRY", "JP"),
    ):
        snapshot = service.registration_config_snapshot()

    assert snapshot["registration_driver"] == "roxy"
    assert snapshot["password_enabled"] is True
    assert snapshot["password_mode"] == "password"
    assert snapshot["proxy_country"] == "JP"


def test_registration_retry_keeps_frozen_country_after_registration_country_changes():
    source = {
        "config_snapshot": {
            "registration_driver": "protocol",
            "proxy_country": "VN",
        },
    }

    with patch("config.register.REGISTRATION_COUNTRY", "US"), \
            patch("core.proxy.pool.default_country", side_effect=AssertionError("注册不读取池默认国家")):
        options = service.registration_options_for_job(source)
        country = service._registration_proxy_country_for_job(source)

    assert options["proxy_country"] == "VN"
    assert country == "VN"


def test_old_registration_job_prefers_recorded_country_then_registration_country():
    with patch("config.register.REGISTRATION_COUNTRY", "US"), \
            patch("core.proxy.pool.default_country", side_effect=AssertionError("注册不读取池默认国家")):
        assert service._registration_proxy_country_for_job({"proxy_region": "JP"}) == "JP"
        assert service._registration_proxy_country_for_job({"data": {"exitcountry": "GB"}}) == "GB"
        assert service._registration_proxy_country_for_job({"data": {}}) == "US"
        assert service.registration_options_for_job({"proxy_region": "JP"})["proxy_country"] == "JP"
        assert service.registration_options_for_job({"config_snapshot": {}})["proxy_country"] == "US"


def test_registration_snapshot_uses_business_country_independently_of_pool_defaults():
    with patch("config.register.REGISTRATION_COUNTRY", "GB"), \
            patch("core.proxy.pool.default_country", side_effect=AssertionError("注册不读取池默认国家")):
        assert service.registration_config_snapshot()["proxy_country"] == "GB"


def test_registration_country_rejects_invalid_configuration_before_pool_acquisition():
    with patch("config.register.REGISTRATION_COUNTRY", "Rand"):
        with pytest.raises(ValueError, match="注册国家"):
            service.registration_config_snapshot()


def test_registration_proxy_acquisition_passes_country_to_pool():
    acquire_proxy = Mock(return_value="lease")

    result = service._acquire_registration_proxy_with_retries(
        acquire_proxy=acquire_proxy,
        job_id=7,
        batch_id=None,
        batch_size=1,
        batch_workers=1,
        progress_callback=None,
        log_logger=service.logger,
        country="JP",
    )

    assert result == "lease"
    assert acquire_proxy.call_args.kwargs["country"] == "JP"


class RegistrationCountryBatchAssignmentTests(PostgresTestCase):
    def test_each_job_freezes_a_random_country_from_the_batch_choices(self):
        with patch.object(bulk_submission.random, "choice", side_effect=["US", "JP", "US"]):
            jobs = bulk_submission.create_jobs(
                count=3,
                email_source="outlook",
                batch_id="multi-country-assignment",
                workers=2,
                config_snapshot={
                    "registration_driver": "protocol_oss_2",
                    "proxy_country": "JP",
                    "proxy_countries": ["JP", "US"],
                },
                debug_enabled=False,
            )

        countries = [db.get_job(job["id"])["config_snapshot"]["proxy_country"] for job in jobs]
        self.assertEqual(["US", "JP", "US"], countries)
