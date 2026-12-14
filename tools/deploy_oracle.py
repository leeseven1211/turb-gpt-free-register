"""Oracle 现有 combined 服务的受控代码切换引擎。"""
from __future__ import annotations

import glob
import hashlib
import json
import os
import re
import runpy
import socket
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import requests

_PROC = Path("/proc")
SERVICE_NAME = "turb-gpt-free-register.service"
WEB_SERVICE_NAME = "turb-oracle-web.service"
WORKER_SERVICE_NAME = "turb-oracle-worker.service"
SPLIT_SERVICES = {"web": WEB_SERVICE_NAME, "worker": WORKER_SERVICE_NAME}
SERVICE_PORT = 8000
_NON_RUNTIME_PREFIXES = ("docs/", "tests/", ".github/", ".codex/", "frontend/")
from tools.deploy_files import DEPLOY_TOOL_PATHS

_DEPLOY_TOOLS = DEPLOY_TOOL_PATHS | {
    ".gitignore",
    "requirements.in",
    "requirements-dev.txt",
    "requirements-dev.in",
}


class DeployOracleError(RuntimeError):
    """Oracle 部署失败，``code`` 是稳定的机器可读分类。"""

    def __init__(self, message: str, code: str = "deploy_failed") -> None:
        super().__init__(code)
        self.message = message
        self.code = code


DeployError = DeployOracleError


# 预合并时 checkout 可能还没有本版部署工具。子进程从现役版本加载存储护栏，
# 用角色自己的解释器和环境连接；管道只返回域指纹或计数。


_DRAIN_STORAGE_KEYS = frozenset({
    "DATABASE_URL", "TURB_DB_SCHEMA", "OPERATION_TASK_DB_SCHEMA",
    "TURB_INSTANCE_ID", "TURB_ALLOW_PRODUCTION_DB",
})


from tools.deploy_oracle_manager import (
    _git,
    _systemctl,
    _detect_topology,
    _service_state,
    _pid_exists,
    _port_is_open,
    _stop_unit,
    _stop_and_verify,
    _start_and_verify,
)
from tools.deploy_oracle_drain import (
    _storage_probe_source,
    _idle_probe,
    _process_start_ns,
    _connection_target_fixed,
    _freeze_drain_environment,
    _running_execution,
    _running_roles,
    _active_counts,
    _require_idle,
    _wait_for_idle,
)
from tools.deploy_oracle_runtime import (
    _service_health,
    _http_evidence,
    _no_restart_path,
    _runtime_probe,
    _web_process_probe,
)
from tools.deploy_oracle_environment import (
    _bus_call,
    _properties,
    _unit_properties,
    _environment_file,
    _unit_execution,
    _role_executions,
    _migrate_target,
)
from tools.deploy_oracle_receipts import (
    _file_hash,
    _backup_receipt,
    _restore_old_tree,
    _write_receipt,
    _event,
)
from tools.deploy_oracle_execute import (
    deploy_oracle
)
