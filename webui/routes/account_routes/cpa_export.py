"""账号 CPA 凭证下载与打包入口。"""
from __future__ import annotations

import io
import time
import zipfile
from flask import Response, jsonify, request
from core.storage.accounts import bulk_reads as account_bulk_reads
from webui.runtime import WebUIContext
from webui.route_helpers import _feature_unavailable


def register_cpa_export_routes(bp, context: WebUIContext):
    logger = context.logger
    _put_prepared_download = context.put_prepared_download

    @bp.post("/api/accounts/download-cpa-bulk")
    def api_accounts_download_cpa_bulk():
        """
        从账号列表选中的账号直接到 CPA auth-files 下载 Codex CPA JSON，并打包为 ZIP。
        Body: {"account_ids": [1,2,...]} 或 {"ids": [...]}
        """
        unavailable = _feature_unavailable("cpa_download")
        if unavailable:
            return unavailable
        import io
        import json as _json
        import zipfile
        from datetime import datetime as _dt
        from core.codex.cpa_download import CpaDownloadError, error_payload
        from core.codex.oauth import download_cpa_codex_auth_text, find_cpa_codex_auth_file, list_cpa_codex_auth_files

        data = request.get_json(silent=True) or {}
        if not data and request.form:
            ids_text = (request.form.get("account_ids") or request.form.get("ids") or "").strip()
            try:
                ids = _json.loads(ids_text) if ids_text else []
            except Exception:
                ids = [x.strip() for x in ids_text.split(",") if x.strip()]
        else:
            ids = data.get("account_ids") or data.get("ids") or []
        if not isinstance(ids, list) or not ids:
            return jsonify({"ok": False, "error": "account_ids 必须是非空数组"}), 400
        if len(ids) > 1000:
            return jsonify({"ok": False, "error": "单次最多下载 1000 个账号"}), 400

        started_at = time.perf_counter()
        try:
            cpa_files = list_cpa_codex_auth_files(observe_web_download=True)
        except CpaDownloadError as exc:
            return jsonify({"ok": False, **error_payload(exc)}), 502
        except Exception as exc:
            return jsonify({"ok": False, "error": f"读取 CPA auth-files 失败: {type(exc).__name__}: {exc}"}), 502
        list_seconds = time.perf_counter() - started_at

        # 只集合读取选中账号及其凭证文件名；远端文件清单仍只请求一次。
        accounts = account_bulk_reads.read_accounts(ids)
        local_by_email: dict[str, str] = {}
        try:
            local_by_email = account_bulk_reads.local_codex_filenames(
                account.get("email") for account in accounts.values()
            )
        except Exception:
            local_by_email = {}

        errors = []
        added = []
        used_names = set()
        seen_ids = set()
        buf = io.BytesIO()
        match_seconds = download_seconds = zip_seconds = 0.0
        with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for raw_id in ids:
                try:
                    acc_id = int(raw_id)
                except (TypeError, ValueError):
                    errors.append({"id": raw_id, "error": "ID 非法"})
                    continue
                if acc_id in seen_ids:
                    continue
                seen_ids.add(acc_id)

                acc = accounts.get(acc_id)
                if not acc:
                    errors.append({"id": account_bulk_reads.public_id(acc_id), "error": "账号不存在"})
                    continue
                if acc.get("__read_error_type"):
                    errors.append({"id": account_bulk_reads.public_id(acc_id), "error": "账号素材读取失败"})
                    continue
                email = str(acc.get("email") or "").strip()
                if not email:
                    errors.append({"id": acc_id, "error": "账号缺少 email"})
                    continue

                local_filename = local_by_email.get(email.lower(), "")
                try:
                    match_started_at = time.perf_counter()
                    meta = find_cpa_codex_auth_file(email=email, local_filename=local_filename, files=cpa_files)
                    match_seconds += time.perf_counter() - match_started_at
                    cpa_name_hint = str((meta or {}).get("name") or "").strip()
                    if not cpa_name_hint:
                        raise RuntimeError(f"[Codex][CPA] 未在 CPA auth-files 中找到匹配的 Codex 凭证: {email}")
                    download_started_at = time.perf_counter()
                    try:
                        cpa_text, cpa_name, meta = download_cpa_codex_auth_text(
                            cpa_name=cpa_name_hint, observe_web_download=True,
                        )
                    finally:
                        download_seconds += time.perf_counter() - download_started_at
                    arcname = cpa_name
                    if arcname in used_names:
                        stem, dot, ext = arcname.rpartition(".")
                        arcname = f"{stem or arcname}-{len(used_names)+1}{dot}{ext}" if dot else f"{arcname}-{len(used_names)+1}"
                    used_names.add(arcname)
                    zip_started_at = time.perf_counter()
                    zf.writestr(arcname, cpa_text)
                    zip_seconds += time.perf_counter() - zip_started_at
                    added.append({
                        "id": account_bulk_reads.public_id(acc_id),
                        "email": email,
                        "local_filename": local_filename,
                        "cpa_filename": cpa_name,
                        "cpa_meta": meta,
                    })
                except CpaDownloadError as exc:
                    errors.append({"id": account_bulk_reads.public_id(acc_id), "email": email, **error_payload(exc)})
                except Exception as exc:
                    errors.append({"id": account_bulk_reads.public_id(acc_id), "email": email, "error": f"{type(exc).__name__}: {exc}"})

            exported_names = list(dict.fromkeys(item["local_filename"] for item in added if item["local_filename"]))
            if exported_names:
                from core.storage.codex import bulk_mutations as codex_bulk_mutations
                try:
                    codex_bulk_mutations.mark_exported_many(exported_names)
                except Exception:
                    pass

            manifest = {
                "exported_at": _dt.now().isoformat(timespec="seconds"),
                "source": "accounts-cpa",
                "count": len(added),
                "files": added,
                "errors": errors,
            }
            zip_started_at = time.perf_counter()
            zf.writestr("manifest.json", _json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")

        zip_seconds += time.perf_counter() - zip_started_at
        logger.info(
            "CPA 网页打包 source=accounts requested=%d added=%d failed=%d "
            "auth_files_ms=%.1f match_ms=%.1f download_ms=%.1f zip_ms=%.1f total_ms=%.1f",
            len(ids), len(added), len(errors), list_seconds * 1000, match_seconds * 1000,
            download_seconds * 1000, zip_seconds * 1000, (time.perf_counter() - started_at) * 1000,
        )
        if not added:
            network_error = next((item for item in errors if item.get("error_code")), None)
            if network_error:
                return jsonify({"ok": False, "error": network_error["error"], "error_code": network_error["error_code"],
                                "errors": errors}), 502
            return jsonify({"ok": False, "error": "没有成功从 CPA 下载任何凭证", "errors": errors}), 502
        now = _dt.now()
        dl_name = f"accounts-cpa-bulk-{now.strftime('%Y%m%d-%H%M%S')}.zip"
        buf.seek(0)
        zip_bytes = buf.getvalue()
        if isinstance(data, dict) and data.get("prepare"):
            download_id = _put_prepared_download(zip_bytes, dl_name, "application/zip")
            return jsonify({
                "ok": True,
                "prepared": True,
                "download_id": download_id,
                "download_url": f"/api/downloads/{download_id}",
                "filename": dl_name,
                "added_count": len(added),
                "error_count": len(errors),
            })
        return Response(
            zip_bytes,
            mimetype="application/zip",
            headers={
                "Content-Disposition": f'attachment; filename="{dl_name}"',
                "Content-Length": str(len(zip_bytes)),
                "Cache-Control": "no-store, max-age=0",
                "Pragma": "no-cache",
                "X-Content-Type-Options": "nosniff",
                "X-Download-Options": "noopen",
            },
        )
