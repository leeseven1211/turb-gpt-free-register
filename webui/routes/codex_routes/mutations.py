"""状态修改和批量控制接口。"""
from __future__ import annotations

from flask import jsonify, request
from core.storage.codex import bulk_mutations as codex_bulk_mutations
from webui.runtime import WebUIContext
from webui.routes.codex_routes.common import _bulk_request_data, _codex_mutation_item, _submit_codex_mutation


def register_mutations_routes(bp, context: WebUIContext):
    @bp.post("/api/codex/archive")
    def api_codex_archive():
        """归档/取消归档一条 Codex 授权凭证。Body {filename, archived}。"""
        data = request.get_json(silent=True) or {}
        filename = str(data.get("filename") or "").strip()
        archived = bool(data.get("archived", True))
        if not filename:
            return jsonify({"ok": False, "error": "filename 必填"}), 400
        try:
            item = _codex_mutation_item(codex_bulk_mutations.archive_many([filename], archived))
        except ValueError as exc:
            return jsonify({"ok": False, "error": str(exc)}), 400
        if item.status != "updated":
            return jsonify({"ok": False, "error": f"凭证不存在: {filename}"}), 404
        return jsonify({"ok": True, "filename": filename, "archived": archived, "record": item.data})

    @bp.post("/api/codex/archive-bulk")
    def api_codex_archive_bulk():
        """批量归档/取消归档 Codex 授权凭证。Body {filenames:[...], archived}。"""
        data = _bulk_request_data()
        filenames = data.get("filenames") or []
        archived = bool(data.get("archived", True))
        if not isinstance(filenames, list) or not filenames:
            return jsonify({"ok": False, "error": "filenames 必须是非空数组"}), 400
        if len(filenames) > 1000:
            return jsonify({"ok": False, "error": "单次最多 1000 个"}), 400
        return _submit_codex_mutation("codex_archive", filenames, {"archived": archived})

    @bp.post("/api/codex/reset-export")
    def api_codex_reset_export():
        """清掉某个 codex 凭证的导出状态（重新标为未导出）。body {filename}。"""
        data = request.get_json(silent=True) or {}
        fname = (data.get("filename") or "").strip()
        if not fname:
            return jsonify({"ok": False, "error": "filename 为空"}), 400
        try:
            item = _codex_mutation_item(codex_bulk_mutations.reset_exported_many([fname]))
            if item.status != "updated":
                raise ValueError(f"凭证不存在: {fname}")
        except Exception as exc:
            return jsonify({"ok": False, "error": str(exc)}), 400
        return jsonify({"ok": True})

    @bp.post("/api/codex/reset-export-bulk")
    def api_codex_reset_export_bulk():
        data = _bulk_request_data()
        filenames = data.get("filenames") or []
        if not isinstance(filenames, list) or not filenames:
            return jsonify({"ok": False, "error": "filenames 必须是非空数组"}), 400
        if len(filenames) > 1000:
            return jsonify({"ok": False, "error": "单次最多 1000 个"}), 400
        return _submit_codex_mutation("codex_reset_export", filenames, {})

    @bp.post("/api/codex/delete")
    def api_codex_delete():
        """删除一个 codex 凭证文件。body {filename}。"""
        data = request.get_json(silent=True) or {}
        fname = (data.get("filename") or "").strip()
        if not fname:
            return jsonify({"ok": False, "error": "filename 为空"}), 400
        try:
            item = _codex_mutation_item(codex_bulk_mutations.delete_many([fname]))
        except Exception as exc:
            return jsonify({"ok": False, "error": str(exc)}), 400
        if item.status != "updated":
            return jsonify({"ok": False, "error": "凭证文件不存在"}), 404
        return jsonify({"ok": True, "deleted": fname})

    @bp.post("/api/codex/delete-bulk")
    def api_codex_delete_bulk():
        """批量删除 codex 凭证文件。body {filenames:[...]}。"""
        data = _bulk_request_data()
        filenames = data.get("filenames") or []
        if not isinstance(filenames, list) or not filenames:
            return jsonify({"ok": False, "error": "filenames 必须是非空数组"}), 400
        if len(filenames) > 1000:
            return jsonify({"ok": False, "error": "单次最多删除 1000 个"}), 400
        return _submit_codex_mutation("codex_delete", filenames, {})
