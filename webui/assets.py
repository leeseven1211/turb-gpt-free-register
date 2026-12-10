"""One content version for the page template, linked assets and Vue build."""
from __future__ import annotations

import hashlib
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


def page_asset_version(app: Any) -> str:
    """Invalidate linked URLs together; unchanged requests perform metadata reads only."""
    static_root = Path(app.static_folder)
    template_root = Path(app.template_folder or "templates")
    if not template_root.is_absolute():
        template_root = Path(app.root_path) / template_root
    templates, names = _template_dependencies(template_root)
    bundle = static_root / "task-center"
    if bundle.is_dir():
        names.update(path.relative_to(static_root).as_posix() for path in bundle.iterdir()
                     if path.is_file() and path.suffix in _ASSET_SUFFIXES)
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
