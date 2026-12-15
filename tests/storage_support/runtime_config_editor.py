"""运行配置编辑器的隔离替身，覆盖读取、候选写入和提交回执。"""
from contextlib import contextmanager
from copy import deepcopy
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

import config
from config import env_loader, runtime, schema
from core.storage import runtime_config as store


class EditorRepository:
    def __init__(self, values):
        self.values = deepcopy(values)
        self.revision = 1 if values is not None else 0
        self.commit_error = False
        self.before_submission = None
        self.before_commit = None

    def read_values(self):
        return deepcopy(self.values)

    def write_values(self, updates, *, source="webui"):
        if self.values is None:
            raise AssertionError("不得隐式激活部分配置")
        changed = sorted(key for key, value in updates.items() if self.values.get(key) != value)
        if changed:
            self.values.update(updates)
            self.revision += 1
        return changed

    @contextmanager
    def submission_scope(self):
        if self.before_submission:
            self.before_submission()
        before = self.read_values()
        revision = self.revision
        active = True

        def current_revision():
            if not active:
                raise RuntimeError("配置提交回执已关闭")
            return self.revision

        try:
            try:
                yield SimpleNamespace(current_revision=current_revision)
            finally:
                active = False
            if self.before_commit:
                self.before_commit()
            if self.commit_error:
                raise RuntimeError("测试提交失败")
        except BaseException:
            self.values = before
            self.revision = revision
            raise


@contextmanager
def offline_editor(text, values=None):
    """使用临时启动文件；未传运行配置时，从这个文件建立迁移前的配置快照。"""
    previous = config.capture_reload_state()
    try:
        with TemporaryDirectory() as directory:
            path = Path(directory) / ".env"
            path.write_text(text, encoding="utf-8")
            with patch.object(env_loader, "_ENV_PATH", path):
                repository = EditorRepository(values if values is not None else env_loader.read_env_file())
                with (
                    patch.dict(os.environ, {"PYTHON_DOTENV_DISABLED": "1", "DATABASE_URL": ""}),
                    patch.object(schema, "_PUBLISHED_SNAPSHOT", None),
                    patch.object(runtime, "_repository", return_value=repository),
                    patch.object(runtime, "_automatic_database_allowed", return_value=True),
                    patch.object(store, "submission_scope", repository.submission_scope),
                ):
                    runtime.reset_cache()
                    yield path, repository
    finally:
        config.restore_reload_state(previous)


@contextmanager
def active_startup_file():
    """给真实启动子进程准备已激活的隔离配置与内容不同的临时启动文件。"""
    from cryptography.fernet import Fernet
    from tests.storage_support.isolation import require_isolated
    from tests.support_pg import drop_schema, temporary_schema_name

    selected_schema = temporary_schema_name("runtime_startup")
    key = Fernet.generate_key().decode("ascii")
    with TemporaryDirectory() as directory, patch.dict(os.environ, {
        "TURB_DB_SCHEMA": selected_schema, "TURB_CONFIG_ENCRYPTION_KEY": key,
    }):
        require_isolated(selected_schema)
        try:
            store.write_values({
                "ACCOUNT_PLAN_CHECK_WORKERS": "6", "PROXY_POOL": "[]",
                "CONCURRENCY_POLICY_REVISION": "1",
                "UNKNOWN_LEGACY_RUNTIME_KEY": "original-value",
            }, activate=True, source="test")
            path = Path(directory) / ".env"
            path.write_text(
                'WEBUI_AUTH_CODE="temporary-login"\n'
                f'TURB_DB_SCHEMA="{selected_schema}"\nTURB_CONFIG_ENCRYPTION_KEY="{key}"\n'
                'ACCOUNT_PLAN_CHECK_WORKERS="2"\nSMS_API_KEY="stale-file-value"\n', encoding="utf-8",
            )
            yield path
        finally:
            drop_schema(selected_schema)
