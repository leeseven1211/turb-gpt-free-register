"""调试产物的导出比较与清理。"""
from __future__ import annotations

from collections import OrderedDict, defaultdict, deque

from core.registration.debug_bindings import api


def build_har(job: dict) -> dict:
    entries = []
    for item in api.read_events(job, limit=5000):
        request_headers = [{"name": str(k), "value": str(v)} for k, v in (item.get("request_headers") or {}).items()]
        response_headers = [{"name": str(k), "value": str(v)} for k, v in (item.get("response_headers") or {}).items()]
        post_data = item.get("request_body")
        response_body = item.get("response_body")
        entries.append({
            "startedDateTime": item.get("started_at") or item.get("captured_at") or api._now_iso(),
            "time": float(item.get("duration_ms") or 0),
            "request": {
                "method": item.get("method") or "GET",
                "url": item.get("url") or "",
                "httpVersion": "HTTP/1.1",
                "headers": request_headers,
                "queryString": [],
                "cookies": [],
                "headersSize": -1,
                "bodySize": -1,
                **({"postData": {"mimeType": "application/json", "text": api.json.dumps(post_data, ensure_ascii=False, default=str)}} if post_data is not None else {}),
            },
            "response": {
                "status": int(item.get("status") or 0),
                "statusText": item.get("status_text") or "",
                "httpVersion": item.get("protocol") or "",
                "headers": response_headers,
                "cookies": [],
                "content": {
                    "size": int(item.get("encoded_data_length") or 0),
                    "mimeType": item.get("mime_type") or "",
                    **({"text": api.json.dumps(response_body, ensure_ascii=False, default=str)} if response_body is not None else {}),
                },
                "redirectURL": "",
                "headersSize": -1,
                "bodySize": int(item.get("encoded_data_length") or -1),
            },
            "cache": {},
            "timings": {"send": 0, "wait": float(item.get("duration_ms") or 0), "receive": 0},
            "comment": api.json.dumps({
                "job_id": job.get("id"),
                "stage": item.get("stage"),
                "failure": item.get("failure"),
                "from_service_worker": item.get("from_service_worker"),
            }, ensure_ascii=False),
        })
    return {"log": {"version": "1.2", "creator": {"name": "turb-registration-debug", "version": "1"}, "entries": entries}}


def compare_jobs(target_job: dict, baseline_job: dict) -> dict:
    def keyed(rows: list[dict]) -> dict[tuple, dict]:
        counts: defaultdict[tuple, int] = api.defaultdict(int)
        out: dict[tuple, dict] = {}
        for item in rows:
            try:
                parsed = api.urlsplit(str(item.get("url") or ""))
                base = (str(item.get("stage") or ""), str(item.get("method") or ""), parsed.netloc, parsed.path)
            except Exception:
                base = (str(item.get("stage") or ""), str(item.get("method") or ""), "", str(item.get("url") or ""))
            counts[base] += 1
            out[base + (counts[base],)] = item
        return out

    target = keyed(api.read_events(target_job, limit=5000))
    baseline = keyed(api.read_events(baseline_job, limit=5000))
    differences = []
    for key in list(dict.fromkeys([*baseline.keys(), *target.keys()])):
        left = baseline.get(key)
        right = target.get(key)
        if left is None:
            kind = "target_only"
        elif right is None:
            kind = "baseline_only"
        elif (
            int(left.get("status") or 0), bool(left.get("failure")), left.get("response_body")
        ) == (
            int(right.get("status") or 0), bool(right.get("failure")), right.get("response_body")
        ):
            continue
        else:
            kind = "changed"
        differences.append({
            "kind": kind,
            "stage": key[0],
            "method": key[1],
            "host": key[2],
            "path": key[3],
            "ordinal": key[4],
            "baseline": api._comparison_item(left),
            "target": api._comparison_item(right),
        })
        if len(differences) >= 500:
            break
    return {
        "baseline_job_id": baseline_job.get("id"),
        "target_job_id": target_job.get("id"),
        "difference_count": len(differences),
        "differences": differences,
    }


def _comparison_item(item: dict | None) -> dict | None:
    if item is None:
        return None
    return {
        "status": item.get("status"),
        "duration_ms": item.get("duration_ms"),
        "failure": item.get("failure"),
        "response_body": item.get("response_body"),
        "from_service_worker": item.get("from_service_worker"),
        "remote_ip": item.get("remote_ip"),
    }


def delete_job_artifacts(job: dict) -> None:
    try:
        path = api._artifact_dir_for_job(job)
    except ValueError:
        return
    # 白名单只让旧材料继续可读；新实例不删除旧 release 的恢复证据。
    resolved_root = api._ARTIFACT_ROOT.resolve()
    if path != resolved_root and resolved_root not in path.parents:
        return
    if not path.exists():
        return
    # 安全约束：逐文件删除，不做递归目录删除命令。
    for item in sorted(path.rglob("*"), key=lambda p: len(p.parts), reverse=True):
        try:
            if item.is_file() or item.is_symlink():
                item.unlink(missing_ok=True)
            elif item.is_dir():
                item.rmdir()
        except OSError:
            api.logger.warning("[Job %s][Debug] 删除调试产物失败：%s", job.get("id"), item)
    try:
        path.rmdir()
    except OSError:
        pass


def cleanup_expired_artifacts() -> dict:
    days = max(1, int(getattr(api._cfg, "REGISTRATION_DEBUG_RETENTION_DAYS", 7) or 7))
    cutoff = api.time.time() - days * 86400
    removed_files = 0
    removed_dirs = 0
    if not api._ARTIFACT_ROOT.exists():
        return {"removed_files": 0, "removed_dirs": 0}
    with api._ACTIVE_LOCK:
        active_dirs = {session.artifact_dir.resolve() for session in api._ACTIVE.values()}
    for directory in list(api._ARTIFACT_ROOT.iterdir()):
        try:
            if not directory.is_dir() or directory.resolve() in active_dirs or directory.stat().st_mtime >= cutoff:
                continue
        except OSError:
            continue
        for item in sorted(directory.rglob("*"), key=lambda p: len(p.parts), reverse=True):
            try:
                if item.is_file() or item.is_symlink():
                    item.unlink(missing_ok=True)
                    removed_files += 1
                elif item.is_dir():
                    item.rmdir()
                    removed_dirs += 1
            except OSError:
                continue
        try:
            directory.rmdir()
            removed_dirs += 1
        except OSError:
            pass
    return {"removed_files": removed_files, "removed_dirs": removed_dirs}
