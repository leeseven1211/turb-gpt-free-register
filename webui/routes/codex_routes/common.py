"""原接口的解析、公开投影与共享辅助函数。"""
from __future__ import annotations

import logging
import uuid
from flask import jsonify, request
from core.storage.codex import bulk_mutations as codex_bulk_mutations
from core.operations import bulk_mutation_worker
from core.operations.bulk_mutation_service import public_submission
from webui.routes.bulk_mutations import submission_error

logger = logging.getLogger("webui.routes.codex")


def _codex_mutation_item(result):
    item = result.items[0]
    if item.reason_code == "invalid_filename" or item.status == "failed":
        raise ValueError(item.reason or "凭证状态写入失败")
    return item


def _mark_exported(filenames, *, errors=None):
    result = codex_bulk_mutations.mark_exported_many(filenames)
    for item in result.items:
        if item.status == "updated":
            continue
        reason = f"凭证不存在: {item.key}" if item.reason_code == "not_found" else (item.reason or "凭证状态写入失败")
        if errors is None:
            raise ValueError(reason)
        errors.append({"filename": item.key, "error": f"ValueError: {reason}"})


def _submit_codex_mutation(operation, filenames, parameters):
    try:
        command = bulk_mutation_worker.submit_bulk_mutation(
            operation, filenames, parameters,
            idempotency_key=str(request.headers.get("Idempotency-Key") or uuid.uuid4()),
            trigger="manual_bulk",
        )
    except (TypeError, ValueError) as exc:
        return submission_error(exc)
    return jsonify({"ok": True, "accepted": True, **public_submission(command)}), 202


def _bulk_request_data():
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else {}
