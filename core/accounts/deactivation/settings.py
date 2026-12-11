"""封号邮件扫描的配置快照与扫描边界。"""
from __future__ import annotations

import os

from config.schema import get_config_snapshot


def _env_int(name: str, default: int, low: int, high: int) -> int:
    try:
        value = int(os.environ.get(name, str(default)) or default)
    except (TypeError, ValueError):
        value = default
    return max(low, min(value, high))


_INITIAL_DELAY_SECONDS = _env_int("EMAIL_BUTLER_RISK_SCAN_INITIAL_DELAY_SECONDS", 90, 5, 3600)
_LOOKBACK_DAYS = _env_int("EMAIL_BUTLER_RISK_SCAN_LOOKBACK_DAYS", 120, 1, 365)

_SUPPORTED_SOURCES = {"email_butler", "cloudflare", "icloud_hide"}
_HME_SCAN_MODE = "shared_mailbox_recipient_search"
_HME_VALIDATION_METHOD = "mailbox_recipient_search"
# operation 存储会把单层列表限制为 120 项。这里用更小的分块嵌套保存目标，
# 既保留通用存储的限流边界，也避免大批 HME 账号只持久化前 120 个。
# 调度器单轮最多读取 5000 个账号，因此 100 x 50 的两层结构足够覆盖当前上限。
_HME_PAYLOAD_CHUNK_SIZE = 100
_HME_PAYLOAD_MAX_ACCOUNTS = 5000
_ACCEPTANCE_CHUNK_SIZE = 500


_BUTLER_SCAN_ERROR = "signal_scan_unsupported: Email Butler v2 仅提供验证码接口，暂不支持封号邮件扫描"

# The lookback setting predates C's canonical schema and is still a local
# compatibility setting.  Keep it in the same durable snapshot envelope as
# the canonical revision so a queued scan does not change its time window when
# process configuration is reloaded.  Mailbox endpoints, API keys, IMAP
# passwords, and sidecar credentials stay on-demand in their clients.
DEACTIVATION_CONFIG_ALLOWLIST = {
    "lookback_days": "EMAIL_BUTLER_RISK_SCAN_LOOKBACK_DAYS",
}


def _config_snapshot_provider():
    snapshot = get_config_snapshot()
    values = snapshot.as_dict()
    values["EMAIL_BUTLER_RISK_SCAN_LOOKBACK_DAYS"] = _LOOKBACK_DAYS
    return {"revision": snapshot.revision, "values": values}


def _snapshot_lookback_days(config_snapshot: dict | None = None) -> int:
    value = _LOOKBACK_DAYS
    if isinstance(config_snapshot, dict) and config_snapshot.get("lookback_days") is not None:
        value = config_snapshot.get("lookback_days")
    try:
        value = int(value or 120)
    except (TypeError, ValueError):
        value = 120
    return max(1, min(value, 365))
