"""账号资料及生命周期的本地修改入口。"""
from __future__ import annotations

import uuid
from flask import jsonify, request
from core.storage.accounts import bulk_mutations as account_bulk_mutations
from core import db
from core.operations import task_gateway
from core.operations.account_receipts import normalize_request_key
from webui.runtime import WebUIContext
from webui.routes.account_routes.common import _ACCOUNT_REQUEST_KEY_HEADER, _strict_positive_account_id


def register_mutations_routes(bp, context: WebUIContext):
    logger = context.logger

    def _submit_local_account_bulk(operation, targets, parameters, *, skipped=(), deleted=False):
        field = "deleted" if deleted else "updated"
        compatibility = {
            "ok": True, field: [], f"{field}_count": 0,
            "skipped": list(skipped), "skipped_count": len(skipped),
        }
        if not targets:
            return jsonify(compatibility)
        raw_key = request.headers.get(_ACCOUNT_REQUEST_KEY_HEADER)
        data = request.get_json(silent=True) or {}
        try:
            if raw_key is not None:
                key = normalize_request_key(raw_key)
            else:
                key = data.get("idempotency_key") or uuid.uuid4().hex
                if not isinstance(key, str) or not 1 <= len(key.strip()) <= 200:
                    raise ValueError("idempotency_key 必须为 1–200 个字符")
            queued = task_gateway.submit_bulk_mutation(
                operation, targets, parameters, idempotency_key=key, trigger=f"manual_{operation}_bulk",
            )
        except (ValueError, TypeError) as exc:
            return jsonify({"ok": False, "error": str(exc)}), 409 if str(exc) == "idempotency_key_conflict" else 400
        queued = {name: str(value) if name in {"command_id", "task_id", "run_id"} and value is not None else value
                  for name, value in queued.items()}
        return jsonify({
            **compatibility, **queued, "ok": bool(queued.get("accepted") or queued.get("reused")),
            "queued": True, "requested_count": len(targets), "operation": operation,
        }), 202 if queued.get("accepted") or queued.get("reused") else 409

    def _local_bulk_ids(data, *, limit, label):
        raw = data.get("account_ids") or data.get("ids") or []
        if not isinstance(raw, list) or not raw:
            raise ValueError("account_ids 必须是非空数组")
        if len(raw) > limit:
            raise ValueError(f"单次最多{label} {limit} 个账号")
        ids = []
        for value in raw:
            try:
                account_id = _strict_positive_account_id(value)
                if account_id >= 2**63:
                    raise ValueError()
            except ValueError:
                account_id = value
            ids.append(account_id)
        return ids, []

    @bp.post("/api/accounts/delete-deactivated")
    def api_accounts_delete_deactivated():
        from core.storage.accounts import cleanup as account_cleanup
        data = request.get_json(silent=True)
        if not isinstance(data, dict) or "archived" not in data:
            return jsonify({"ok": False, "error": "必须明确指定归档范围"}), 400
        try:
            count = account_cleanup.delete_deactivated(data["archived"], plus_scope=data.get("plus_scope", "all"),
                team_scope=data.get("team_scope", "all"))
        except (ValueError, TypeError) as exc:
            return jsonify({"ok": False, "error": str(exc)}), 400
        return jsonify({"ok": True, "deleted_count": count})

    @bp.post("/api/accounts/email-invalid-bulk")
    def api_accounts_email_invalid_bulk():
        """独立标记邮箱失效，不修改 OpenAI 账号状态或任务重跑资格。"""
        data = request.get_json(silent=True)
        if not isinstance(data, dict) or type(data.get("invalid")) is not bool:
            return jsonify({"ok": False, "error": "invalid 必须为布尔值"}), 400
        invalid = data["invalid"]
        reason = data.get("reason", "")
        if not isinstance(reason, str) or len(reason.strip()) > 300:
            return jsonify({"ok": False, "error": "原因必须为不超过 300 字的文字"}), 400
        has_ids = "account_ids" in data or "ids" in data
        has_group = "icloud_account_id" in data
        if has_ids == has_group or ("account_ids" in data and "ids" in data):
            return jsonify({"ok": False, "error": "请仅指定账号 ID 数组或 iCloud 副号"}), 400
        account_ids = None
        group = None
        if has_group:
            raw_group = data["icloud_account_id"]
            if not isinstance(raw_group, str) or not 1 <= len(raw_group.strip()) <= 200:
                return jsonify({"ok": False, "error": "icloud_account_id 必须为有效副号标识"}), 400
            group = raw_group.strip()
        else:
            raw_ids = data.get("account_ids", data.get("ids"))
            if not isinstance(raw_ids, list) or not 1 <= len(raw_ids) <= 500:
                return jsonify({"ok": False, "error": "账号 ID 必须为非空数组，单次最多 500 个"}), 400
            account_ids, _ = _local_bulk_ids(data, limit=500, label="标记")
        expected_emails = None
        if "expected_emails" in data:
            raw_expected = data["expected_emails"]
            if has_group or not isinstance(raw_expected, dict):
                return jsonify({"ok": False, "error": "expected_emails 仅接受账号 ID 到邮箱的映射"}), 400
            expected_emails = {}
            for key, email in raw_expected.items():
                if not key.isascii() or not key.isdecimal() or len(key) > 19 or not isinstance(email, str):
                    return jsonify({"ok": False, "error": "expected_emails 包含无效映射"}), 400
                if not 1 <= int(key) <= 9223372036854775807:
                    return jsonify({"ok": False, "error": "expected_emails 包含无效映射"}), 400
                email = email.strip()
                if not email or len(email) > 320 or email.count("@") != 1 or any(char.isspace() for char in email):
                    return jsonify({"ok": False, "error": "expected_emails 必须包含完整邮箱"}), 400
                local, domain = email.rsplit("@", 1)
                if not local or not domain:
                    return jsonify({"ok": False, "error": "expected_emails 必须包含完整邮箱"}), 400
                expected_emails[int(key)] = email
            valid_ids = {value for value in account_ids if type(value) is int and 0 < value < 2**63}
            if set(expected_emails) != valid_ids:
                return jsonify({"ok": False, "error": "expected_emails 必须完整对应本次账号 ID"}), 400
        response = _submit_local_account_bulk(
            "account_email_invalid", [group] if has_group else account_ids,
            {
                "invalid": invalid, "reason": reason.strip(),
                "expected_emails": {str(key): value for key, value in expected_emails.items()} if expected_emails is not None else None,
                "icloud_account_id": group, "source": "manual_icloud_account_group" if has_group else "manual",
            },
        )
        body, status = response if isinstance(response, tuple) else (response, 200)
        payload = body.get_json()
        payload.update({
            "account_ids": [],
            **{key: 0 for key in ("pool_updated_count", "allocation_updated_count",
                                  "matched_account_count", "matched_pool_count", "matched_allocation_count")},
            "message": "邮箱失效标记任务已提交" if invalid else "清除本地邮箱失效标记任务已提交，邮箱可用性仍需确认",
        })
        return jsonify(payload), status

    @bp.post("/api/accounts/<int:acc_id>/restore")
    def api_account_restore(acc_id: int):
        """收到恢复访问通知后，显式解除本地停用；凭证仍需重新验证。"""
        data = request.get_json(silent=True)
        reason = data.get("reason") if isinstance(data, dict) else None
        if not isinstance(reason, str) or not 1 <= len(reason.strip()) <= 300:
            return jsonify({"ok": False, "error": "请填写 1–300 字的解封依据"}), 400
        try:
            restored = db.restore_account_after_deactivation(acc_id, reason=reason.strip())
        except ValueError as exc:
            return jsonify({"ok": False, "error": str(exc)}), 409
        if not restored:
            return jsonify({"ok": False, "error": "账号不存在"}), 404
        logger.info("已显式解除账号本地停用：account_id=%s", acc_id)
        return jsonify({
            "ok": True,
            "id": acc_id,
            "message": "已解除本地停用标记，请刷新 AT 重新验证；Codex 凭证需重新授权",
        })

    @bp.post("/api/accounts/<int:acc_id>/archive")
    def api_account_archive(acc_id: int):
        """归档/取消归档一个账号。Body {archived: true|false}。"""
        data = request.get_json(silent=True) or {}
        archived = bool(data.get("archived", True))
        items = account_bulk_mutations.archive_many([acc_id], archived=archived)
        if not any(item.status == "updated" for item in items):
            return jsonify({"ok": False, "error": "账号不存在"}), 404
        return jsonify({"ok": True, "updated": True, "id": acc_id, "archived": archived})

    @bp.post("/api/accounts/archive-bulk")
    def api_accounts_archive_bulk():
        """批量归档/取消归档账号。Body {account_ids:[...], archived:true|false}。"""
        data = request.get_json(silent=True) or {}
        archived = bool(data.get("archived", True))
        try:
            account_ids, skipped = _local_bulk_ids(data, limit=5000, label="归档")
        except ValueError as exc:
            return jsonify({"ok": False, "error": str(exc)}), 400
        response = _submit_local_account_bulk("account_archive", account_ids, {"archived": archived}, skipped=skipped)
        body, status = response if isinstance(response, tuple) else (response, 200)
        return jsonify({**body.get_json(), "archived": archived}), status

    @bp.post("/api/accounts/<int:acc_id>/delete")
    def api_account_delete(acc_id: int):
        """删除一个已注册账号记录。只删除本地保存的账号/token记录，不改邮箱池状态。"""
        items = account_bulk_mutations.delete_many([acc_id])
        if not any(item.status == "updated" for item in items):
            return jsonify({"ok": False, "error": "账号不存在"}), 404
        return jsonify({"ok": True, "deleted": True})

    @bp.post("/api/accounts/delete-bulk")
    def api_accounts_delete_bulk():
        """批量删除已注册账号记录。Body {account_ids: [...]} 或 {ids: [...]}。"""
        data = request.get_json(silent=True) or {}
        try:
            account_ids, skipped = _local_bulk_ids(data, limit=5000, label="删除")
        except ValueError as exc:
            return jsonify({"ok": False, "error": str(exc)}), 400
        return _submit_local_account_bulk("account_delete", account_ids, {}, skipped=skipped, deleted=True)

    @bp.post("/api/accounts/<int:acc_id>/note")
    def api_account_note(acc_id: int):
        """更新单个已注册账号备注。Body {note: "..."}，空字符串表示清空。"""
        data = request.get_json(silent=True) or {}
        note = str(data.get("note") or "")
        if len(note) > 2000:
            return jsonify({"ok": False, "error": "备注最多 2000 个字符"}), 400
        items = account_bulk_mutations.update_note_many([acc_id], note=note)
        if not any(item.status == "updated" for item in items):
            return jsonify({"ok": False, "error": "账号不存在"}), 404
        return jsonify({"ok": True, "updated": True, "id": acc_id, "note": note})

    @bp.post("/api/accounts/note-bulk")
    def api_accounts_note_bulk():
        """批量更新已注册账号备注。Body {account_ids: [...], note: "..."}，空字符串表示清空。"""
        data = request.get_json(silent=True) or {}
        note = str(data.get("note") or "")
        if len(note) > 2000:
            return jsonify({"ok": False, "error": "备注最多 2000 个字符"}), 400
        try:
            account_ids, skipped = _local_bulk_ids(data, limit=5000, label="备注")
        except ValueError as exc:
            return jsonify({"ok": False, "error": str(exc)}), 400
        return _submit_local_account_bulk("account_note", account_ids, {"note": note}, skipped=skipped)
