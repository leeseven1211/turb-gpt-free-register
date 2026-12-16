"""One content version for the page template, linked assets and Vue build."""
from __future__ import annotations

import hashlib
import json
import re
import stat
from functools import lru_cache
from pathlib import Path
from typing import Any

_STATIC_LINK = re.compile(r"url_for\(\s*['\"]static['\"]\s*,\s*filename\s*=\s*(['\"])([^'\"]+)\1")
_STATIC_INCLUDE = re.compile(
    r"{%[-+]?\s*include\s+(['\"])([^'\"]+)\1(?:\s+ignore\s+missing)?"
    r"(?:\s+(?:with|without)\s+context)?\s*[-+]?%}"
)
_ASSET_SUFFIXES = {".js", ".css"}
_CONSOLE_ASSET_SUFFIXES = {".js", ".css", ".json"}


def _stamp(path: Path) -> tuple:
    try:
        info = path.stat()
    except FileNotFoundError:
        return (str(path),)
    if not stat.S_ISREG(info.st_mode):
        return (str(path),)
    # ctime and inode detect writes/replacements even when deployment preserves mtime.
    return (str(path), info.st_size, info.st_mtime_ns, info.st_ctime_ns, info.st_ino, info.st_dev)


@lru_cache(maxsize=32)
def _template_info(stamp: tuple) -> tuple[bytes, tuple[str, ...], tuple[str, ...]]:
    if len(stamp) == 1:
        return b"missing", (), ()
    content = Path(stamp[0]).read_bytes()
    source = content.decode("utf-8")
    links = tuple(sorted({match.group(2) for match in _STATIC_LINK.finditer(source)}))
    includes = tuple(sorted({match.group(2) for match in _STATIC_INCLUDE.finditer(source)}))
    return hashlib.sha256(content).digest(), links, includes


@lru_cache(maxsize=256)
def _content_digest(stamp: tuple) -> bytes:
    if len(stamp) == 1:
        return b"missing"
    return hashlib.sha256(Path(stamp[0]).read_bytes()).digest()


@lru_cache(maxsize=16)
def _manifest_info(stamp: tuple) -> dict[str, Any]:
    if len(stamp) == 1:
        return {}
    try:
        payload = json.loads(Path(stamp[0]).read_text(encoding="utf-8"))
    except (OSError, UnicodeError, ValueError):
        return {}
    return payload if isinstance(payload, dict) else {}


def _template_dependencies(template_root: Path) -> tuple[dict[str, bytes], set[str]]:
    templates = {}
    names = set()
    pending = ["index.html"]
    visited = set()
    resolved_root = None
    while pending:
        name = pending.pop()
        if name in visited:
            continue
        visited.add(name)
        path = template_root / name
        if name != "index.html":
            relative = Path(name)
            if relative.is_absolute() or ".." in relative.parts:
                continue
            if resolved_root is None:
                resolved_root = template_root.resolve()
            try:
                path = path.resolve(strict=True)
            except (OSError, RuntimeError):
                continue
            if not path.is_relative_to(resolved_root):
                continue
        stamp = _stamp(path)
        if len(stamp) > 1:
            templates[name], links, includes = _template_info(stamp)
            names.update(links)
            pending.extend(includes)
    return templates, names


def console_entry_assets(app: Any) -> dict[str, Any]:
    """从 Vite manifest.json 解析统一控制台 SPA 的入口 JS、CSS 与预加载 chunk。"""
    empty: dict[str, Any] = {"entry_js": "", "entry_css": [], "preload_js": []}
    if not getattr(app, "static_folder", None):
        return empty
    manifest_path = Path(app.static_folder) / "console" / "manifest.json"
    manifest = _manifest_info(_stamp(manifest_path))
    if not manifest:
        return empty

    entry_key = "index.html" if isinstance(manifest.get("index.html"), dict) else None
    if entry_key is None:
        entry_key = next(
            (key for key, value in manifest.items() if isinstance(value, dict) and value.get("isEntry")),
            None,
        )
    if entry_key is None:
        return empty

    visited: set[str] = set()
    preload_js: list[str] = []
    entry_css: list[str] = []
    seen_js: set[str] = set()
    seen_css: set[str] = set()

    def normalize(rel_path: str) -> str:
        clean = str(rel_path).lstrip("/")
        return clean if clean.startswith("console/") else f"console/{clean}"

    def collect(chunk_key: str) -> None:
        if chunk_key in visited:
            return
        visited.add(chunk_key)
        chunk = manifest.get(chunk_key)
        if not isinstance(chunk, dict):
            return
        for imported in chunk.get("imports") or []:
            if isinstance(imported, str):
                collect(imported)
        if chunk_key != entry_key:
            chunk_file = chunk.get("file")
            if isinstance(chunk_file, str) and chunk_file:
                normalized = normalize(chunk_file)
                if normalized not in seen_js:
                    seen_js.add(normalized)
                    preload_js.append(normalized)
        for css_file in chunk.get("css") or []:
            if isinstance(css_file, str) and css_file:
                normalized = normalize(css_file)
                if normalized not in seen_css:
                    seen_css.add(normalized)
                    entry_css.append(normalized)

    collect(entry_key)
    entry_chunk = manifest.get(entry_key) or {}
    entry_file = entry_chunk.get("file") if isinstance(entry_chunk, dict) else ""
    entry_js = normalize(entry_file) if isinstance(entry_file, str) and entry_file else ""
    return {"entry_js": entry_js, "entry_css": entry_css, "preload_js": preload_js}


def page_asset_version(app: Any) -> str:
    """Invalidate linked URLs together; unchanged requests perform metadata reads only."""
    static_root = Path(app.static_folder)
    template_root = Path(app.template_folder or "templates")
    if not template_root.is_absolute():
        template_root = Path(app.root_path) / template_root
    templates, names = _template_dependencies(template_root)
    console_dir = static_root / "console"
    if console_dir.is_dir():
        names.update(
            path.relative_to(static_root).as_posix()
            for path in console_dir.rglob("*")
            if path.is_file() and path.suffix in _CONSOLE_ASSET_SUFFIXES
        )
    bundle = static_root / "task-center"
    if bundle.is_dir():
        names.update(
            path.relative_to(static_root).as_posix()
            for path in bundle.iterdir()
            if path.is_file() and path.suffix in _ASSET_SUFFIXES
        )
    assets = [(name, _stamp(static_root / name)) for name in sorted(names)]
    if not templates and not any(len(stamp) > 1 for _, stamp in assets):
        return "development"
    digest = hashlib.sha256()
    for name, content in [*templates.items(), *((name, _content_digest(stamp)) for name, stamp in assets)]:
        encoded = name.encode("utf-8")
        digest.update(len(encoded).to_bytes(4, "big"))
        digest.update(encoded)
        digest.update(len(content).to_bytes(4, "big"))
        digest.update(content)
    return digest.hexdigest()[:20]


def console_template_context(app: Any) -> dict[str, Any]:
    """返回统一控制台模板所需的版本号与入口构建资源。"""
    return {
        "asset_version": page_asset_version(app),
        "console_assets": console_entry_assets(app),
    }
