"""从协调器已读取的结算事实组装计数和运行状态。"""


def count_owned_responsibilities(owned, *, has_authority, precleanup_pending, resources_pending):
    terminal = [item for item in owned if item.intent is not None and not has_authority(item)
                and not precleanup_pending(item)]
    resources = [item for item in owned if precleanup_pending(item)
                 or (has_authority(item) and resources_pending(item))]
    permits = [item for item in owned if has_authority(item) and not resources_pending(item)
               and item.callback_exited]
    return {
        "settlement_pending": len(terminal),
        "resource_pending": len(resources),
        "permit_pending": len(permits),
        "compensation_inflight": sum(int(item.inflight or item._release_inflight) for item in owned),
        "unpersisted": sum(int(item.intent is not None and not has_authority(item)) for item in owned),
        "callback_active": sum(int(item.callback_active) for item in owned),
    }


def runtime_error_codes(items, *, carrier_error, registry_error, scan_blocked, scan_error, overdue,
                        scan_diagnostics=None):
    errors = sorted({code for item in items if not item.released
                     for code in (item.error_code, item._scope_error) if code})
    if carrier_error:
        errors.insert(0, carrier_error)
    if registry_error:
        errors.insert(0, registry_error)
    if scan_blocked:
        # 明确非阻塞的持久义务保留诊断；未知扫描仍默认阻塞健康与准入。
        diagnostics = scan_diagnostics or {}
        errors.extend(sorted({code for key, code in scan_blocked.items()
                              if diagnostics.get(key, {}).get("blocks_permit", True)}))
    elif scan_error:
        errors.append(scan_error)
    if overdue:
        errors.append("settlement_io_timeout")
    return errors


def project_runtime_status(
    items, *, counts, started, alive, stopping, errors, oldest_age_seconds,
    scan_error, scan_blocked, permanent_codes,
):
    if any(code in permanent_codes for code in scan_blocked.values()):
        recovery_stage = "blocked"
    elif scan_blocked:
        recovery_stage = "waiting"
    else:
        recovery_stage = ""
    return {
        "started": started,
        "alive": alive,
        "thread_alive": alive,
        "healthy": bool(started and alive and not errors),
        "stopping": stopping,
        "error_code": errors[0] if errors else "",
        "counts": counts,
        "oldest_age_seconds": oldest_age_seconds,
        "cleanup_scan_error_code": scan_error,
        "durable_cleanup_errors": len(scan_blocked),
        "cleanup_recovery_stage": recovery_stage,
        "stages": {name: sum(int(item.stage == name and not item.released) for item in items)
                   for name in ("callback", "resources", "settlement", "permit")},
    }
