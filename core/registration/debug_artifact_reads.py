"""调试产物的路径定位与读取。"""
from __future__ import annotations

from pathlib import Path
from collections import OrderedDict, defaultdict, deque

from core.registration.debug_bindings import api


def _safe_artifact_dir(job: dict) -> Path:
    job_uuid = api.re.sub(r"[^A-Za-z0-9_.-]", "_", str(job.get("job_uuid") or f"job-{job.get('id') or 'unknown'}"))
    return api._ARTIFACT_ROOT / job_uuid


def _dir_size(path: Path) -> int:
    total = 0
    if not path.exists():
        return 0
    for item in path.rglob("*"):
        try:
            if item.is_file():
                total += item.stat().st_size
        except OSError:
            continue
    return total


def _cached_artifact_size() -> int:
    """短时缓存全局目录大小，避免多并发启动时重复遍历数 GB 的历史抓包。"""

    root = str(api._ARTIFACT_ROOT.resolve())
    now = api.time.monotonic()
    with api._BUDGET_LOCK:
        if root == api._BUDGET_CACHE_ROOT and now - api._BUDGET_CACHE_AT < 5.0:
            return api._BUDGET_CACHE_BYTES
        size = api._dir_size(api._ARTIFACT_ROOT)
        api._BUDGET_CACHE_ROOT = root
        api._BUDGET_CACHE_AT = now
        api._BUDGET_CACHE_BYTES = size
        return size


def _artifact_dir_for_job(job: dict) -> Path:
    configured = str(
        job.get("debug_artifact_dir")
        or job.get("failure_diagnostics_artifact_dir")
        or ""
    ).strip()
    path = api.Path(configured) if configured else api._safe_artifact_dir(job)
    resolved_root = api._ARTIFACT_ROOT.resolve()
    resolved = path.resolve()
    if resolved == resolved_root or resolved_root in resolved.parents:
        return resolved

    for legacy in (api._LEGACY_ARTIFACT_ROOT, *api._ADDITIONAL_LEGACY_ARTIFACT_ROOTS):
        legacy_root = legacy.resolve()
        if resolved == legacy_root or legacy_root in resolved.parents:
            mapped = (resolved_root / resolved.relative_to(legacy_root)).resolve()
            if mapped != resolved_root and resolved_root not in mapped.parents:
                raise ValueError("调试产物路径不在允许目录")
            if mapped.exists():
                return mapped
            return resolved

    raise ValueError("调试产物路径不在允许目录")


def read_events(job: dict, *, limit: int = 300, errors_only: bool = False) -> list[dict]:
    path = api._artifact_dir_for_job(job) / "network.jsonl.gz"
    if not path.exists():
        return []
    selected: deque[dict] = api.deque(maxlen=max(1, min(5000, int(limit or 300))))
    try:
        with api.gzip.open(path, "rt", encoding="utf-8") as stream:
            for line in stream:
                try:
                    item = api.json.loads(line)
                except (TypeError, ValueError):
                    continue
                if item.get("kind") != "network_request":
                    continue
                if errors_only and not (item.get("failure") or int(item.get("status") or 0) >= 400):
                    continue
                selected.append(item)
    except EOFError:
        # writer 仍在追加 gzip 数据时，读端可能暂时看不到完整 trailer；返回已读事件即可。
        api.logger.debug("[Job %s][Debug] 抓包文件仍在写入，暂时读取到文件尾", job.get("id"))
    except OSError:
        api.logger.warning("[Job %s][Debug] 读取抓包文件失败", job.get("id"), exc_info=True)
    return list(selected)


def read_timeline(job: dict, *, limit: int = 500) -> list[dict]:
    """Read all structured diagnostic events, including stage and evidence events."""
    path = api._artifact_dir_for_job(job) / "network.jsonl.gz"
    if not path.exists():
        return []
    selected: deque[dict] = api.deque(maxlen=max(1, min(5000, int(limit or 500))))
    try:
        with api.gzip.open(path, "rt", encoding="utf-8") as stream:
            for line in stream:
                try:
                    item = api.json.loads(line)
                except (TypeError, ValueError):
                    continue
                if isinstance(item, dict):
                    selected.append(item)
    except (EOFError, OSError):
        api.logger.debug("[Job %s][Debug] 诊断时间线读取到当前文件尾", job.get("id"), exc_info=True)
    return list(selected)


def read_page_state(job: dict) -> dict:
    """读取本地原始页面现场；不存在时返回空对象。"""
    path = api._artifact_dir_for_job(job) / "last-page.json"
    if not path.exists():
        return {}
    try:
        value = api.json.loads(path.read_text(encoding="utf-8"))
    except (OSError, TypeError, ValueError):
        return {}
    return value if isinstance(value, dict) else {}


def screenshot_path(job: dict) -> Path | None:
    """返回经过产物目录校验的失败截图路径。"""
    path = api._artifact_dir_for_job(job) / "last-page.png"
    return path if path.is_file() else None
