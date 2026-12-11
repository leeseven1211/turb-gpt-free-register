"""识别放在测试模块内、被其他领域复用的 Python 测试辅助。"""

import ast
from collections import defaultdict
from pathlib import Path


def test_imports(root: Path) -> dict[str, set[str]]:
    reverse: dict[str, set[str]] = defaultdict(set)
    for path in (root / "tests").rglob("*.py"):
        if not path.resolve().is_relative_to(root):
            raise ValueError("测试辅助路径越出仓库")
        module = ".".join(path.relative_to(root).with_suffix("").parts)
        if path.name == "__init__.py":
            module = module.removesuffix(".__init__")
        package = module if path.name == "__init__.py" else module.rpartition(".")[0]
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, SyntaxError) as exc:
            raise ValueError("测试依赖无法可靠解析") from exc
        imports = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imports.update(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                prefix = ""
                if node.level:
                    parts = package.split(".")
                    prefix = ".".join(parts[:len(parts) - node.level + 1])
                base = ".".join(part for part in (prefix, node.module) if part)
                imports.add(base)
                imports.update(f"{base}.{alias.name}" for alias in node.names)
        for name in imports:
            if not name.startswith("tests."):
                continue
            parts = name.split(".")
            for end in range(2, len(parts) + 1):
                reverse[".".join(parts[:end])].add(module)
    return dict(reverse)


def shared_test_fixture(reverse: dict[str, set[str]], path: str) -> bool:
    module = ".".join(Path(path).with_suffix("").parts)
    area = module.split(".")[1]
    pending, seen = [module], {module}
    while pending:
        for consumer in reverse.get(pending.pop(), set()):
            parts = consumer.split(".")
            if len(parts) < 2 or parts[1] != area:
                return True
            if consumer not in seen:
                seen.add(consumer)
                pending.append(consumer)
    return False
