"""账号凭据导入、按需复制与 Session 下载接口。"""
from __future__ import annotations

import io
import json
import re
import time
import zipfile
from datetime import datetime
import pyotp
from flask import Response, jsonify, request
from core.storage.accounts import bulk_reads as account_bulk_reads
from core.storage.accounts import manual_import
from core.storage.runtime_config import RuntimeConfigStoreError
from core import db
from webui.runtime import WebUIContext
from webui.route_helpers import _account_secret_value


def register_credentials_routes(bp, context: WebUIContext):
    logger = context.logger
    _put_prepared_download = context.put_prepared_download

    def _account_secret_value_for_api(acc_id: int, acc: dict, field: str) -> str:
        """读取账号敏感字段；完整 ChatGPT session 只在复制时按需读取。"""
        if field == "manual_import_line":
            materials = manual_import.read_import_materials(acc_id)
            if not materials:
                return ""
            fields = [materials[key] for key in ("email", "password", "totp_secret")]
            if materials.get("code_url"):
                fields.append(materials["code_url"])
            return "----".join(fields)
        if field == "chatgpt_session":
            session = db.get_account_chatgpt_session(acc_id)
            if session is None:
                return ""
            return json.dumps(session, ensure_ascii=False, indent=2)
        return _account_secret_value(acc, field)

    @bp.post("/api/accounts/import")
    def api_accounts_import():
        data = request.get_json(silent=True)
        if not isinstance(data, dict) or not isinstance(data.get("text"), str) or not data["text"].strip():
            return jsonify(ok=False, error="请填写要导入的账号，每行一个。"), 400
        try:
            receipt = manual_import.import_accounts(data["text"])
        except RuntimeConfigStoreError as exc:
            return jsonify(ok=False, code=exc.code, error="无法加密导入资料，请检查运行配置密钥后重试。"), 503
        except Exception as exc:
            if not manual_import.is_database_error(exc):
                raise
            return jsonify(ok=False, code="account_import_database_error", error="数据库未能确认导入结果，可重新提交，已有账号会跳过。"), 503
        return jsonify(ok=True, **receipt)

    @bp.post("/api/accounts/<int:acc_id>/import-credentials/restore")
    def api_account_restore_import_credentials(acc_id: int):
        if request.get_data(cache=True):
            data = request.get_json(silent=True)
            if not isinstance(data, dict) or data:
                return jsonify(ok=False, error="补齐导入凭据不接受额外参数。"), 400
        try:
            receipt = manual_import.restore_account_credentials(acc_id)
        except manual_import.ImportCredentialsError as exc:
            return jsonify(ok=False, code=exc.code, error=str(exc)), exc.status
        except RuntimeConfigStoreError as exc:
            return jsonify(ok=False, code=exc.code, error="无法解密导入资料，请检查运行配置密钥后重试。"), 503
        except Exception as exc:
            if not manual_import.is_database_error(exc):
                raise
            return jsonify(ok=False, code="account_import_database_error", error="数据库未能确认凭据补齐结果，可重新提交。"), 503
        return jsonify(ok=True, **receipt)

    @bp.get("/api/accounts/<int:acc_id>/secret")
    def api_account_secret(acc_id: int):
        """按需读取单账号敏感值，避免账号列表一次性下发完整 Token/整行。"""
        field = str(request.args.get("field") or "").strip()
        acc = db.get_account(acc_id)
        if not acc:
            return jsonify({"ok": False, "error": "账号不存在"}), 404
        try:
            value = _account_secret_value_for_api(acc_id, acc, field)
        except RuntimeConfigStoreError as exc:
            message = (
                "导入资料无法解密，请检查运行配置密钥。"
                if exc.code in {"decryption_failed", "encryption_key_missing", "encryption_key_invalid"}
                else "保存的导入资料无法读取，请检查该账号的导入记录。"
            )
            return jsonify(ok=False, code=exc.code, error=message), 503
        except ValueError as exc:
            return jsonify({"ok": False, "error": str(exc)}), 400
        response = jsonify({"ok": True, "id": acc_id, "field": field, "value": value})
        response.cache_control.no_store = True
        return response

    @bp.get("/api/accounts/<int:acc_id>/totp-code")
    def api_account_totp_code(acc_id: int):
        """按需生成当前 TOTP 验证码，不向前端返回原始密钥。"""
        acc = db.get_account(acc_id)
        if not acc:
            return jsonify({"ok": False, "error": "账号不存在"}), 404
        secret = str(acc.get("totp_secret") or "").strip()
        if not secret:
            return jsonify({"ok": False, "error": "该账号未设置 TOTP"}), 400
        now = int(time.time())
        try:
            code = pyotp.TOTP(secret).at(now)
        except Exception:
            return jsonify({"ok": False, "error": "该账号的 TOTP 密钥无效"}), 400
        return jsonify({
            "ok": True,
            "id": acc_id,
            "code": code,
            "remaining_seconds": 30 - (now % 30),
        })

    @bp.post("/api/accounts/secret-bulk")
    def api_accounts_secret_bulk():
        """按需批量读取账号敏感值。Body {account_ids:[...], field}."""
        data = request.get_json(silent=True) or {}
        ids = data.get("account_ids") or data.get("ids") or []
        field = str(data.get("field") or "").strip()
        if not isinstance(ids, list) or not ids:
            return jsonify({"ok": False, "error": "account_ids 必须是非空数组"}), 400
        if len(ids) > 5000:
            return jsonify({"ok": False, "error": "单次最多读取 5000 个账号"}), 400
        values = []
        skipped = []
        seen = set()
        accounts = account_bulk_reads.read_accounts(ids, include_session=field == "chatgpt_session")
        for raw in ids:
            try:
                acc_id = int(raw)
            except (TypeError, ValueError):
                skipped.append({"id": raw, "reason": "ID 非法"})
                continue
            if acc_id in seen:
                continue
            seen.add(acc_id)
            acc = accounts.get(acc_id)
            if not acc:
                skipped.append({"id": account_bulk_reads.public_id(acc_id), "reason": "账号不存在"})
                continue
            if acc.get("__read_error_type"):
                skipped.append({"id": account_bulk_reads.public_id(acc_id), "reason": "账号素材读取失败"})
                continue
            try:
                if field == "chatgpt_session":
                    session = acc.get("chatgpt_session")
                    if isinstance(session, str):
                        try:
                            session = json.loads(session)
                        except (TypeError, ValueError):
                            session = None
                    value = json.dumps(session, ensure_ascii=False, indent=2) if isinstance(session, dict) else ""
                else:
                    value = _account_secret_value(db.decorate_account(acc), field)
            except ValueError as exc:
                return jsonify({"ok": False, "error": str(exc)}), 400
            if value:
                values.append({"id": account_bulk_reads.public_id(acc_id), "email": acc.get("email"), "value": value})
            else:
                skipped.append({"id": account_bulk_reads.public_id(acc_id), "email": acc.get("email"), "reason": "值为空"})
        response = jsonify({"ok": True, "field": field, "values": values, "count": len(values), "skipped": skipped})
        response.headers["Cache-Control"] = "no-store, max-age=0"
        response.headers["Pragma"] = "no-cache"
        return response

    @bp.post("/api/accounts/download-session-bulk")
    def api_accounts_download_session_bulk():
        """将选中账号已保存的 Session 原样打包；缺失记录列入结果清单。"""
        data = request.get_json(silent=True)
        ids = data.get("account_ids") if isinstance(data, dict) else None
        if not isinstance(ids, list) or not ids:
            return jsonify({"ok": False, "error_code": "invalid_account_ids", "error": "account_ids 必须是非空数组"}), 400
        if len(ids) > 5000:
            return jsonify({"ok": False, "error_code": "invalid_account_ids", "error": "单次最多下载 5000 个账号"}), 400
        if any(not (type(acc_id) is int and 0 < acc_id < 2**63
                    or isinstance(acc_id, str) and re.fullmatch(r"[1-9][0-9]*", acc_id)
                    and 0 < int(acc_id) < 2**63) for acc_id in ids):
            return jsonify({"ok": False, "error_code": "invalid_account_ids", "error": "账号 ID 必须是有效正整数"}), 400
        ids = list(dict.fromkeys(int(value) for value in ids))
        accounts = account_bulk_reads.read_accounts(ids, include_session=True)

        added = []
        skipped = []
        now = datetime.now()
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            for acc_id in dict.fromkeys(ids):
                email = ""
                try:
                    account = accounts.get(acc_id)
                    if account is None:
                        skipped.append({"id": account_bulk_reads.public_id(acc_id), "error_code": "account_not_found", "reason": "账号不存在"})
                        continue
                    email = str(account.get("email") or "").strip()
                    if account.get("__read_error_type"):
                        raise RuntimeError("账号素材读取失败")
                    session = account.get("chatgpt_session")
                except Exception as exc:
                    logger.warning("批量导出 Session：账号 #%s 读取失败（%s）", acc_id, type(exc).__name__)
                    skipped.append({
                        "id": account_bulk_reads.public_id(acc_id), "email": email, "error_code": "session_read_failed",
                        "reason": f"读取 Session 失败，请重试（{type(exc).__name__}）",
                    })
                    continue
                if session is None:
                    skipped.append({
                        "id": account_bulk_reads.public_id(acc_id), "email": email, "error_code": "session_missing",
                        "reason": "未保存 Session，请先刷新 AT 重新登录补齐",
                    })
                    continue
                if isinstance(session, str):
                    try:
                        session = json.loads(session)
                    except json.JSONDecodeError:
                        session = False
                if not isinstance(session, dict) or not isinstance(session.get("accessToken"), str) or not session["accessToken"].strip():
                    skipped.append({
                        "id": account_bulk_reads.public_id(acc_id), "email": email, "error_code": "session_invalid",
                        "reason": "已保存的 Session 缺少有效 accessToken，请先刷新 AT",
                    })
                    continue

                # 固定 ID 前缀并清理邮箱中的路径字符，确保 ZIP 内文件名唯一且不含目录。
                safe_email = re.sub(r"[^A-Za-z0-9@._+-]", "_", email)[:120] or "account"
                filename = f"{acc_id}-{safe_email}.json"
                archive.writestr(filename, json.dumps(session, ensure_ascii=False, indent=2) + "\n")
                added.append({"id": account_bulk_reads.public_id(acc_id), "email": email, "filename": filename})

            manifest = {
                "exported_at": now.isoformat(timespec="seconds"), "source": "accounts-session",
                "count": len(added), "skipped_count": len(skipped), "files": added, "skipped": skipped,
            }
            archive.writestr("manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")

        filename = f"accounts-session-bulk-{now.strftime('%Y%m%d-%H%M%S')}.zip"
        content = buf.getvalue()
        if data.get("prepare"):
            download_id = _put_prepared_download(content, filename, "application/zip")
            response = jsonify({
                "ok": True, "prepared": True, "download_id": download_id,
                "download_url": f"/api/downloads/{download_id}", "filename": filename,
                "added_count": len(added), "skipped_count": len(skipped), "skipped": skipped,
            })
        else:
            response = Response(content, mimetype="application/zip", headers={
                "Content-Disposition": f'attachment; filename="{filename}"',
                "Content-Length": str(len(content)),
                "X-Content-Type-Options": "nosniff", "X-Download-Options": "noopen",
            })
        response.headers["Cache-Control"] = "no-store, max-age=0"
        response.headers["Pragma"] = "no-cache"
        return response
