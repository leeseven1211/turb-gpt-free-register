"""只剪枝当前Git仓库登记、忽略且未跟踪的真实子工作树。"""
from __future__ import annotations

from pathlib import Path
import subprocess


def _git(root: Path, *arguments):
    return subprocess.run(['git', '-C', str(root), *arguments], capture_output=True, check=False)


def nested_checkouts(root: Path) -> set[Path]:
    """Git不可用或任何证据不完整时继续扫描，不能依赖目录名或.git外观。"""
    root = root.resolve()
    try:
        identity = _identity(root)
        if identity is None or identity[0] != root:
            return set()
        listed = _git(root, 'worktree', 'list', '--porcelain', '-z')
        if listed.returncode:
            return set()
        result = set()
        for field in listed.stdout.split(b'\0'):
            if not field.startswith(b'worktree '):
                continue
            try:
                candidate = Path(field[len(b'worktree '):].decode())
                if not candidate.is_absolute() or candidate == root or root not in candidate.parents:
                    continue
                if candidate.resolve() != candidate or not candidate.is_dir():
                    continue
                child = _identity(candidate)
                if child is None or child[0] != candidate or child[1] != identity[1]:
                    continue
                marker = candidate / '.git'
                # 链接工作树的反向登记须指回此checkout，拷贝别处.git文件不能借用身份。
                backlink = child[2] / 'gitdir'
                if not marker.is_file() or marker.is_symlink() or not backlink.is_file():
                    continue
                if Path(backlink.read_text().strip()).resolve() != marker.resolve():
                    continue
                relative = candidate.relative_to(root).as_posix()
                tracked = _git(root, 'ls-files', '-z', '--', ':(literal)' + relative)
                if tracked.returncode or tracked.stdout:
                    continue
                ignored = _git(root, 'check-ignore', '--quiet', '--', relative + '/')
                if ignored.returncode == 0:
                    result.add(candidate)
            except (OSError, UnicodeError, ValueError):
                continue
        return result
    except (OSError, UnicodeError, ValueError):
        return set()


def _identity(root):
    process = _git(root, 'rev-parse', '--path-format=absolute', '--show-toplevel',
                   '--git-common-dir', '--absolute-git-dir')
    if process.returncode:
        return None
    fields = process.stdout.decode().splitlines()
    if len(fields) != 3:
        return None
    paths = tuple(Path(field) for field in fields)
    if any(not path.is_absolute() for path in paths):
        return None
    return tuple(path.resolve() for path in paths)
