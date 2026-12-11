"""凭证读取、下载与打包接口。"""
from __future__ import annotations

import io
import time
import zipfile
from flask import Response, jsonify, request
from core.storage.codex import bulk_reads as codex_bulk_reads
from core import db
from webui.runtime import WebUIContext
from webui.route_helpers import _feature_unavailable
from webui.routes.codex_routes.common import _mark_exported, logger


def register_exports_routes(bp, context: WebUIContext):
    logger = context.logger

    @bp.get("/api/codex/download/<path:filename>")
    def api_codex_download(filename: str):
        """
        下载一个 CPA 兼容的 codex-*.json 文件，下载即标记为已导出（计数+1）。
        前端通过浏览器原生下载触发（a 标签 / window.location）。
        """
        try:
            content, fname = db.read_codex_credential(filename)
        except ValueError as exc:
            return jsonify({"ok": False, "error": str(exc)}), 404
        _mark_exported([fname])
        return Response(
            content,
            mimetype="application/json",
            headers={"Content-Disposition": f'attachment; filename="{fname}"'},
        )

    @bp.get("/api/codex/download-from-cpa/<path:filename>")
    def api_codex_download_from_cpa(filename: str):
        """按本地 codex 文件/回执匹配 CPA auth-files，并从 CPA 下载实际 Codex JSON。"""
        unavailable = _feature_unavailable("cpa_download")
        if unavailable:
            return unavailable
        from core.codex.cpa_download import CpaDownloadError, error_payload
        from core.codex.oauth import download_cpa_codex_auth_text

        try:
            content, fname = db.read_codex_credential(filename)
            import json as _json
            try:
                local = _json.loads(content)
            except Exception:
                local = {}
            email = str(local.get("email") or "").strip()
            cpa_text, cpa_name, _meta = download_cpa_codex_auth_text(
                email=email, local_filename=fname, observe_web_download=True,
            )
        except ValueError as exc:
            return jsonify({"ok": False, "error": str(exc)}), 404
        except CpaDownloadError as exc:
            return jsonify({"ok": False, **error_payload(exc)}), 502
        except Exception as exc:
            return jsonify({"ok": False, "error": f"{type(exc).__name__}: {exc}"}), 502
        _mark_exported([fname])
        return Response(
            cpa_text,
            mimetype="application/json",
            headers={"Content-Disposition": f'attachment; filename="{cpa_name}"'},
        )

    @bp.post("/api/codex/download-bulk-from-cpa")
    def api_codex_download_bulk_from_cpa():
        """
        批量从 CPA 下载选中的 Codex 凭证，打包成 zip；zip 内每个文件都是 CPA 原始 JSON。
        Body: {"filenames": ["codex-xxx-cpa-callback.json", ...]}
        """
        unavailable = _feature_unavailable("cpa_download")
        if unavailable:
            return unavailable
        import io
        import json as _json
        import zipfile
        from datetime import datetime as _dt
        from core.codex.cpa_download import CpaDownloadError, error_payload
        from core.codex.oauth import download_cpa_codex_auth_text, list_cpa_codex_auth_files

        data = request.get_json(silent=True) or {}
        filenames = data.get("filenames") or []
        if not isinstance(filenames, list) or not filenames:
            return jsonify({"ok": False, "error": "filenames 必须是非空数组"}), 400
        if len(filenames) > 1000:
            return jsonify({"ok": False, "error": "单次最多 1000 个"}), 400

        errors = []
        added = []
        used_names = set()
        buf = io.BytesIO()
        started_at = time.perf_counter()
        list_seconds = download_seconds = zip_seconds = 0.0
        cpa_files = None
        cpa_list_error = None
        local_read_error = None
        try:
            local_credentials = codex_bulk_reads.read_many(filenames)
        except Exception as exc:
            local_credentials, local_read_error = {}, exc
        with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for fname in filenames:
                if not isinstance(fname, str):
                    errors.append({"filename": str(fname), "error": "非字符串"})
                    continue
                try:
                    if local_read_error is not None:
                        raise local_read_error
                    content, real_fname = codex_bulk_reads.read_credential(local_credentials, fname)
                    try:
                        local = _json.loads(content)
                    except Exception:
                        local = {}
                    email = str(local.get("email") or "").strip()
                    if cpa_files is None and cpa_list_error is None:
                        list_started_at = time.perf_counter()
                        try:
                            cpa_files = list_cpa_codex_auth_files(observe_web_download=True)
                        except CpaDownloadError as exc:
                            cpa_list_error = error_payload(exc)
                        except Exception as exc:
                            cpa_list_error = {"error": f"{type(exc).__name__}: {exc}"}
                        finally:
                            list_seconds += time.perf_counter() - list_started_at
                    if cpa_list_error is not None:
                        errors.append({"filename": fname, **cpa_list_error})
                        continue
                    download_started_at = time.perf_counter()
                    try:
                        cpa_text, cpa_name, _meta = download_cpa_codex_auth_text(
                            email=email, local_filename=real_fname, observe_web_download=True, files=cpa_files,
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
                    added.append({"local_filename": real_fname, "cpa_filename": cpa_name})
                except CpaDownloadError as exc:
                    errors.append({"filename": fname, **error_payload(exc)})
                except Exception as exc:
                    errors.append({"filename": fname, "error": f"{type(exc).__name__}: {exc}"})
            _mark_exported([item["local_filename"] for item in added], errors=errors)
            manifest = {
                "exported_at": _dt.now().isoformat(timespec="seconds"),
                "source": "cpa",
                "count": len(added),
                "files": added,
                "errors": errors,
            }
            zip_started_at = time.perf_counter()
            zf.writestr("manifest.json", _json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")

        zip_seconds += time.perf_counter() - zip_started_at
        logger.info(
            "CPA 网页打包 source=codex requested=%d added=%d failed=%d auth_files_ms=%.1f download_ms=%.1f "
            "zip_ms=%.1f total_ms=%.1f",
            len(filenames), len(added), len(errors), list_seconds * 1000, download_seconds * 1000, zip_seconds * 1000,
            (time.perf_counter() - started_at) * 1000,
        )
        if not added:
            network_error = next((item for item in errors if item.get("error_code")), None)
            if network_error:
                return jsonify({"ok": False, "error": network_error["error"], "error_code": network_error["error_code"],
                                "errors": errors}), 502
            return jsonify({"ok": False, "error": "没有成功从 CPA 下载任何凭证", "errors": errors}), 502
        now = _dt.now()
        dl_name = f"codex-cpa-bulk-{now.strftime('%Y%m%d-%H%M%S')}.zip"
        buf.seek(0)
        return Response(
            buf.getvalue(),
            mimetype="application/zip",
            headers={"Content-Disposition": f'attachment; filename="{dl_name}"'},
        )

    @bp.post("/api/codex/download-bulk")
    def api_codex_download_bulk():
        """
        批量下载选中的 codex 凭证，打包到一个 JSON 文件里。

        Body: {"filenames": ["codex-xxx.json", ...]}
        响应：聚合 JSON（attachment 触发浏览器下载），结构：
            {
              "exported_at": "...",
              "count": N,
              "credentials": [{"filename": "...", "data": {...原始凭证内容...}}, ...],
              "errors": [...]   // 仅当部分失败时出现
            }
        注意：聚合格式**不能直接被 CPA 读**，CPA 是按单文件加载 auths/ 目录的。
              本接口主要用途是备份 / 跨机迁移 / 二次处理。
        每个成功的凭证会自动标记 mark_exported（计数+1）。
        """
        import json as _json
        from datetime import datetime as _dt

        data = request.get_json(silent=True) or {}
        filenames = data.get("filenames") or []
        if not isinstance(filenames, list) or not filenames:
            return jsonify({"ok": False, "error": "filenames 必须是非空数组"}), 400
        if len(filenames) > 1000:
            return jsonify({"ok": False, "error": "单次最多 1000 个"}), 400

        bundle = []
        errors = []
        local_read_error = None
        try:
            local_credentials = codex_bulk_reads.read_many(filenames)
        except Exception as exc:
            local_credentials, local_read_error = {}, exc
        for fname in filenames:
            if not isinstance(fname, str):
                errors.append({"filename": str(fname), "error": "非字符串"})
                continue
            try:
                if local_read_error is not None:
                    raise local_read_error
                content, real_fname = codex_bulk_reads.read_credential(local_credentials, fname)
                parsed = _json.loads(content)
                bundle.append({"filename": real_fname, "data": parsed})
            except Exception as exc:
                errors.append({"filename": fname, "error": f"{type(exc).__name__}: {exc}"})

        _mark_exported([item["filename"] for item in bundle], errors=errors)
        now = _dt.now()
        result = {
            "exported_at": now.isoformat(timespec="seconds"),
            "count": len(bundle),
            "credentials": bundle,
        }
        if errors:
            result["errors"] = errors

        dl_name = f"codex-bulk-{now.strftime('%Y%m%d-%H%M%S')}.json"
        return Response(
            _json.dumps(result, ensure_ascii=False, indent=2),
            mimetype="application/json",
            headers={"Content-Disposition": f'attachment; filename="{dl_name}"'},
        )
