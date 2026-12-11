"""发布专项的纯文件和 Git 样本。"""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path


def _git_source(root: Path) -> Path:
    source = root / "source"
    source.mkdir()
    project_root = Path(__file__).resolve().parents[2]
    for name in ("requirements.in", "requirements-dev.in", "requirements.txt", "requirements-dev.txt", "pyproject.toml"):
        shutil.copy2(project_root / name, source / name)
    (source / "app.py").write_text("print('release')\n", encoding="utf-8")
    (source / ".env").write_text("PRIVATE_TOKEN=not-in-release\n", encoding="utf-8")
    (source / ".env.example").write_text("PUBLIC_EXAMPLE=1\n", encoding="utf-8")
    (source / "logs").mkdir()
    (source / "logs" / "private.log").write_text("private\n", encoding="utf-8")
    subprocess.run(["git", "init", "-q"], cwd=source, check=True)
    subprocess.run(["git", "add", "-A"], cwd=source, check=True)
    subprocess.run(
        [
            "git",
            "-c",
            "user.name=release-test",
            "-c",
            "user.email=release-test@example.invalid",
            "commit",
            "-qm",
            "initial",
        ],
        cwd=source,
        check=True,
    )
    return source


def _dashboard_source(source: Path, *, omit: str | None = None) -> dict[str, str]:
    files = {
        "frontend/package.json": '{"name": "dashboard", "private": true}\n',
        "frontend/package-lock.json": '{"name": "dashboard", "lockfileVersion": 3, "packages": {}}\n',
        "frontend/src/dashboard/main.ts": "export const dashboard = 'read-only';\n",
        "frontend/src/dashboard/App.vue": "<template><main>Overview</main></template>\n",
        "frontend/vite.config.ts": "export default {};\n",
        "webui/static/dashboard/dashboard.js": "console.log('dashboard');\n",
        "webui/static/dashboard/dashboard.css": "main { display: block; }\n",
    }
    for relative, content in files.items():
        if relative == omit:
            continue
        path = source / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    return {name: content for name, content in files.items() if name != omit}


def _commit_fixture_paths(source: Path, paths: list[str]) -> None:
    subprocess.run(["git", "add", "--", *paths], cwd=source, check=True)
    subprocess.run(
        ["git", "-c", "user.name=release-test", "-c", "user.email=release-test@example.invalid",
         "commit", "-qm", "test: dashboard release fixture"],
        cwd=source, check=True,
    )


def _manifest_only_release_fixture(root: Path, *, nested_manifest=False) -> Path:
    """Pure file fixture: no Git, database or application process."""
    import hashlib

    root.mkdir()
    contents = {
        "app.py": "VALUE = 1\n",
        "pyproject.toml": '[project]\nrequires-python = ">=3.10"\n',
        "requirements.txt": "example-runtime==1.0\n",
        "requirements-dev.txt": "example-development==1.0\n",
    }
    if nested_manifest:
        contents["docs/release-manifest.json"] = '{"document": true}\n'
    entries = []
    for name, content in contents.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        entries.append({"path": name, "size": len(path.read_bytes()),
                        "sha256": hashlib.sha256(path.read_bytes()).hexdigest()})
    manifest = {
        "schema_version": 1, "release_id": root.name, "source_commit": "a" * 40,
        "python_requires": ">=3.10", "files": entries,
        "locks": {name: hashlib.sha256((root / name).read_bytes()).hexdigest()
                  for name in ("requirements.txt", "requirements-dev.txt")},
    }
    (root / "release-manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    return root
