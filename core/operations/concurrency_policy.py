"""业务执行类型、额度快照和公平派发顺序。"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from contracts.operation_definitions import OPERATION_TYPES
from core.storage.operations import permits


class ConcurrencyPolicyError(ValueError):
    def __init__(self, code: str, message: str = "") -> None:
        self.code = code
        super().__init__(message or code)


class ConcurrencyStoreUnavailable(RuntimeError):
    code = "scheduler_store_unavailable"


@dataclass(frozen=True)
class AdmissionClass:
    key: str
    label: str
    config_key: str
    default_limit: int = 3
    control: bool = False
    unit: str = "独立执行单元"


_DEFINITIONS = (
    ("registration_roxy", "Roxy 注册", "REGISTRATION_ROXY_WORKERS", 3),
    ("registration_proto2", "Proto2 注册", "REGISTRATION_PROTO2_WORKERS", 3),
    ("registration_rust", "Rust 注册", "REGISTRATION_RUST_WORKERS", 3),
    ("live_check", "查活", "ACCOUNT_LIVE_CHECK_WORKERS", 3),
    ("token_refresh", "刷新 AT", "ACCOUNT_TOKEN_REFRESH_WORKERS", 3),
    ("plan_check", "查套餐", "ACCOUNT_PLAN_CHECK_WORKERS", 3),
    ("deactivation_mail", "查封号邮件", "ACCOUNT_DEACTIVATION_MAIL_WORKERS", 3),
    ("password_setup", "补密码", "ACCOUNT_PASSWORD_SETUP_WORKERS", 3),
    ("password_change", "改密码", "ACCOUNT_PASSWORD_CHANGE_WORKERS", 3),
    ("password_reset_required", "登录重置密码", "ACCOUNT_PASSWORD_CHANGE_WORKERS", 3),
    ("twofa_setup", "补 2FA", "ACCOUNT_TWOFA_SETUP_WORKERS", 3),
    ("twofa_change", "改 2FA", "ACCOUNT_TWOFA_CHANGE_WORKERS", 3),
    ("account_setup_retry", "多步骤账号配置", "ACCOUNT_SETUP_WORKERS", 3),
    ("email_change", "换绑邮箱", "ACCOUNT_EMAIL_CHANGE_WORKERS", 3),
    ("codex_retry", "Codex 授权", "CODEX_OAUTH_WORKERS", 3),
    ("codex_token_refresh", "刷新 Codex Token", "CODEX_TOKEN_REFRESH_WORKERS", 3),
    ("sub2api_sync", "Sub2API 上传与同步", "SUB2API_SYNC_WORKERS", 3),
    ("c2a_sync", "C2A 同步", "C2A_SYNC_WORKERS", 3),
    ("email_import", "邮箱导入", "EMAIL_IMPORT_WORKERS", 1),
    ("sub2api_scan", "Sub2API 异常扫描", "SUB2API_SCAN_WORKERS", 1),
    ("maintenance_check", "维护检查", "MAINTENANCE_CHECK_WORKERS", 1),
    ("sales_sync", "店铺销售联动", "SALES_SYNC_WORKERS", 1),
)
POLICIES = {row[0]: AdmissionClass(*row) for row in _DEFINITIONS}
# twofa_retry 由既有注册后处理保有额度归属，其他初始别名取自操作声明。
_ALIASES = {
    "twofa_retry": "account_setup_retry",
    **{
        name: operation.admission_class for name, operation in OPERATION_TYPES.items()
        if operation.admission_class not in {None, name} and not operation.deferred_admission_alias
    },
}


def resolve_admission_class(run: Mapping[str, Any] | str) -> AdmissionClass:
    name = str(run if isinstance(run, str) else run.get("task_type") or "").strip()
    if name in {"registration", "registration_resume"}:
        from contracts.operation_drivers import get_operation_driver

        data = run.get("data") or {} if isinstance(run, Mapping) else {}
        driver = str(data.get("registration_driver") or data.get("driver") or "roxy")
        try:
            name = get_operation_driver("registration", driver).admission_class
        except KeyError:
            name = f"registration_{driver}"
    name = _ALIASES.get(name, name)
    if name not in POLICIES:
        raise ConcurrencyPolicyError("concurrency_policy_missing", f"任务类型没有并发策略：{name}")
    return POLICIES[name]


def register_admission_alias(task_type: str, canonical_type: str) -> None:
    """适配器必须显式声明计量归属，不能由未登记类型自行选择免槽。"""
    name = str(task_type or "").strip()
    spec = resolve_admission_class(str(canonical_type))
    if not name or name in POLICIES:
        raise ConcurrencyPolicyError("concurrency_policy_invalid", "规范类型不能被别名覆盖")
    operation = OPERATION_TYPES.get(name)
    declared_class = operation.admission_class if operation else None
    if _ALIASES.get(name, spec.key) != spec.key or declared_class not in (None, spec.key):
        raise ConcurrencyPolicyError("concurrency_policy_invalid", "同一任务类型不能改变并发归属")
    _ALIASES[name] = spec.key


def order_dispatch_candidates(runs: list[dict]) -> list[dict]:
    """共享游标首先选择下一类型，防止本地只提交一项时从未看见其他类型。"""
    cursor = permits.dispatch_cursor()
    last_type = str(cursor["task_type"] or "")

    def rank(run):
        spec = resolve_admission_class(run)
        batch = str(run.get("batch_key") or (f"operation:{run['batch_id']}" if run.get("batch_id") else ""))
        last_batch = str((cursor.get("batches") or {}).get(spec.key) or "")
        return (spec.key <= last_type, spec.key, batch <= last_batch, batch,
                int(run.get("dispatch_position") or 0))

    return sorted(runs, key=rank)


def _policy(conn=None) -> tuple[dict[str, int], int, bool]:
    from config.concurrency import POLICY_KEYS
    from core.storage.operations.admission_work import policy_snapshot

    raw, revision = policy_snapshot(conn=conn, keys=POLICY_KEYS)
    return normalize_policy_snapshot(raw, revision)


def normalize_policy_snapshot(raw, revision):
    from config.concurrency import policy_values
    try:
        values = policy_values(raw if raw is not None else {})
    except (TypeError, ValueError) as exc:
        raise ConcurrencyPolicyError("concurrency_policy_invalid", str(exc)) from exc
    return values, revision, raw is not None and "CONCURRENCY_POLICY_REVISION" not in raw


def _scope_policy(classification, *, batch_key=None, batch_limit=None, extra_scopes=None):
    def policy(conn):
        from core.storage.operations.admission_work import admission_work
        conn = admission_work(conn)
        values, revision, migration_required = _policy(conn)
        scopes = [{"kind": "global", "key": "deployment", "limit": values["GLOBAL_TASK_WORKERS"]},
                  {"kind": "type", "key": classification.key, "limit": values[classification.config_key]}]
        if batch_key is not None and batch_limit is not None:
            scopes.append({"kind": "batch", "key": str(batch_key), "limit": int(batch_limit)})
        # 动态领域约束在准入事务的同一连接读取，不能使用候选扫描时的陈旧配额。
        additional = extra_scopes(conn) if callable(extra_scopes) else extra_scopes
        scopes.extend(dict(scope) for scope in (additional or []))
        if any(isinstance(scope["limit"], bool) or int(scope["limit"]) < 1 for scope in scopes):
            raise ConcurrencyPolicyError("concurrency_policy_invalid", "并发上限必须是正整数")
        return scopes, revision, ["concurrency_policy_migration_required"] if migration_required else []
    return policy
