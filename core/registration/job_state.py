"""注册任务运行期间由各阶段共用的事实。"""
from __future__ import annotations

from dataclasses import dataclass, field
from logging import Logger
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Callable

    from core.proxy.provider import ProxyLease


@dataclass(repr=False)
class RegistrationJob:
    """捕获已领取租约、邮箱与最近一次驱动调用，供异常收口直接使用。"""

    job_id: int
    current: dict
    logger: Logger
    batch_id: str
    is_retry_job: bool
    proxy_batch_id: str | None
    proxy_batch_size: int
    proxy_batch_workers: int
    proxy_correlation: dict
    registration_country: str
    initial_network_instance: str
    acquire_registration_proxy: Callable | None = None
    mask_endpoint: Callable | None = None
    mask_ip: Callable | None = None
    release_proxy: Callable | None = None
    run_registration: Callable | None = None
    proxy_lease: ProxyLease | None = None
    proxy_transport_failure: bool = False
    proxy_cf_failure: bool = False
    email: str | None = None
    selected_source: str = ""
    name: str = ""
    birthday: str = ""
    existing_password: str = field(default="", repr=False)
    existing_totp_secret: str = field(default="", repr=False)
    unknown_facts: dict = field(default_factory=dict)
    diagnostic_result: dict | None = None
    diagnostic_error: BaseException | None = None
    call_options: dict | None = None
