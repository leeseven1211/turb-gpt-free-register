"""源码索引与精确符号归属；不导入被扫描项目。"""
from __future__ import annotations

import ast
from functools import lru_cache
from pathlib import Path

COMPAT_TARGETS = {
    "core.db": "core.storage.db_legacy",
    "core.operation_task_store": "core.storage.operations.store",
    "core.account_task_store": "core.storage.operations.legacy_task_store",
}


def relative_module(module: str, level: int, package: str) -> str:
    return module if not level else ".".join(package.split(".")[:len(package.split(".")) - level + 1] + ([module] if module else []))


def module_source(root: Path, module: str) -> Path:
    file = root / (module.replace(".", "/") + ".py")
    return file if file.is_file() else root / module.replace(".", "/") / "__init__.py"


@lru_cache(maxsize=4096)
def source_tree(root: Path, module: str):
    file = module_source(root, module)
    return ast.parse(file.read_text()) if file.is_file() else None


@lru_cache(maxsize=4096)
def declarations(root: Path, module: str) -> dict:
    tree = source_tree(root, module)
    if tree is None:
        return {}
    file = module_source(root, module)
    package = module if file.name == "__init__.py" else module.rpartition(".")[0]
    result = {}
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            result[node.name] = node
        elif isinstance(node, ast.Import):
            for alias in node.names:
                result[alias.asname or alias.name.split(".")[0]] = alias.name if alias.asname else alias.name.split(".")[0]
        elif isinstance(node, ast.ImportFrom):
            origin = relative_module(node.module or "", node.level, package)
            for alias in node.names:
                if alias.name == "*" and origin.startswith("core.storage.") and origin != module:
                    for name in declarations(root, origin):
                        if not name.startswith("__"):
                            result[name] = origin + "." + name
                else:
                    result[alias.asname or alias.name] = origin + "." + alias.name
        elif isinstance(node, (ast.Assign, ast.AnnAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            for target in targets:
                if isinstance(target, ast.Name):
                    result[target.id] = node.value
    return result


def canonical(root: Path, full: str, seen=None):
    seen = set() if seen is None else seen
    if full in seen:
        return full, None
    seen.add(full)
    module, _, name = full.rpartition(".")
    if source_tree(root, module) is None:
        parts = full.split(".")
        for index in range(len(parts) - 2, 0, -1):
            owner = ".".join(parts[:index])
            if source_tree(root, owner) is not None:
                binding = declarations(root, owner).get(parts[index])
                if isinstance(binding, str):
                    return canonical(root, binding + "." + ".".join(parts[index + 1:]), seen)
                break
    target = COMPAT_TARGETS.get(module)
    if target:
        declaration = declarations(root, module).get("_implementation")
        if declaration != target:
            return full, None
        # 模块身份别名必须是明确 sys.modules[__name__] 赋值。
        tree = source_tree(root, module)
        valid = any(isinstance(node, ast.Assign) and isinstance(node.value, ast.Name)
                    and node.value.id == "_implementation" and any(isinstance(item, ast.Subscript)
                    and isinstance(item.value, ast.Attribute) and item.value.attr == "modules"
                    and isinstance(item.slice, ast.Name) and item.slice.id == "__name__" for item in node.targets)
                    for node in tree.body)
        if not valid:
            return full, None
        return canonical(root, target + "." + name, seen)
    declaration = declarations(root, module).get(name)
    if isinstance(declaration, str):
        return canonical(root, declaration, seen)
    if isinstance(declaration, (ast.Name, ast.Attribute)):
        reference = assignment_reference(root, module, declaration)
        if reference:
            return canonical(root, reference, seen)
    return full, declaration


class PublicSymbols:
    def __init__(self, root: Path, modules: dict):
        self.root, self.modules = root, modules
        self.entries = {module + "." + name for module, names in modules.items() for name in names}
        self.canonical = {canonical(root, entry)[0] for entry in self.entries}
        self.unit_classes = tuple(target for target in self.canonical if isinstance(canonical(root, target)[1], ast.ClassDef))
        self.prefixes = {".".join(module.split(".")[:index]) for module in modules for index in range(2, len(module.split(".")) + 1)}
        self.cache = {}

    def public(self, full: str) -> bool:
        if not full.startswith(("core.", "tools.", "webui.")) or "()" in full:
            return False
        if full in self.cache:
            return self.cache[full]
        answer = self._public(full)
        self.cache[full] = answer
        return answer

    def _public(self, full):
        if full in self.entries:
            return True
        target, declaration = canonical(self.root, full)
        if declaration is not None and target in self.canonical:
            return True
        # 仅已登记类的显式公开成员；不是任意父包属性通行证。
        parent, _, name = full.rpartition(".")
        if name.startswith("_"):
            return False
        target, declaration = canonical(self.root, parent)
        return target in self.canonical and isinstance(declaration, ast.ClassDef) and any(
            isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)) and item.name == name for item in declaration.body)

    def package(self, full: str) -> bool:
        return full in self.prefixes


def clear_caches():
    source_tree.cache_clear()
    declarations.cache_clear()
    returned_module.cache_clear()


@lru_cache(maxsize=4096)
def returned_module(root, full):
    if "()" in full or not full.startswith(("core.", "config.", "tools.", "webui.")):
        return ""
    module, _, _ = full.rpartition(".")
    _, node = canonical(root, full)
    if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return ""
    imports = {}
    returns = []
    for item in node.body:
        if isinstance(item, ast.ImportFrom):
            origin = relative_module(item.module or "", item.level, module.rpartition(".")[0])
            imports.update({alias.asname or alias.name: origin + "." + alias.name for alias in item.names})
        elif isinstance(item, ast.Return) and isinstance(item.value, ast.Name):
            returns.append(imports.get(item.value.id, ""))
        else:
            return ""
    return returns[0] if len(returns) == 1 and returns[0].startswith("core.storage.") else ""


def assignment_reference(root, module, expression, visited=None):
    visited = set() if visited is None else visited
    if isinstance(expression, ast.Name):
        if expression.id in visited:
            return ""
        visited.add(expression.id)
        binding = declarations(root, module).get(expression.id)
        if isinstance(binding, str):
            return binding
        if isinstance(binding, (ast.Name, ast.Attribute)):
            return assignment_reference(root, module, binding, visited)
        return module + "." + expression.id
    if isinstance(expression, ast.Attribute):
        origin = assignment_reference(root, module, expression.value, visited)
        return origin + "." + expression.attr if origin else ""
    return ""
