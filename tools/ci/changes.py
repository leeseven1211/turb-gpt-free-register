"""读取已提交 Git 差异，保留重命名两端及删除前的路径。"""

import subprocess
from pathlib import Path


def changed_paths(root: Path, base: str, head: str, event: str = "push") -> tuple[list[str], str | None]:
    if not base or not base.strip("0"):
        return [], "比较基线不可用"
    try:
        def git(*args: str) -> bytes:
            return subprocess.check_output(["git", "-C", str(root), *args], stderr=subprocess.DEVNULL)

        before = git("rev-parse", "--verify", "--end-of-options", base + "^{commit}").decode().strip()
        after = git("rev-parse", "--verify", "--end-of-options", head + "^{commit}").decode().strip()
        common = git("merge-base", before, after).decode().strip()
        if event != "pull_request" and common != before:
            return [], "非快进推送，完整检查被移除的旧分支内容"
        start = common if event == "pull_request" else before
        tokens = git("diff", "--name-status", "-z", "--find-renames", start, after).decode().split("\0")
        paths, index = [], 0
        while index < len(tokens) and tokens[index]:
            status = tokens[index]
            count = 2 if status.startswith(("R", "C")) else 1
            if status[0] not in "ACDMRTUXB" or index + count >= len(tokens):
                return [], "Git 差异格式无法识别"
            paths.extend(tokens[index + 1:index + count + 1])
            index += count + 1
        return paths, None if paths else "没有可靠的改动范围"
    except (subprocess.CalledProcessError, UnicodeError, OSError):
        return [], "比较历史不可用，回退完整检查"
