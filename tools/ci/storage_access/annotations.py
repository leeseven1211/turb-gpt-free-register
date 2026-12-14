"""有限工作单元的联合注解与仅供注解使用的类型导入。"""
from __future__ import annotations

import ast

from .symbols import assignment_reference


def value_annotation(annotation):
    if isinstance(annotation, ast.Constant):
        if annotation.value is None:
            return True
        if isinstance(annotation.value, str):
            try:
                return value_annotation(ast.parse(annotation.value, mode='eval').body)
            except SyntaxError:
                return False
    if isinstance(annotation, ast.BinOp) and isinstance(annotation.op, ast.BitOr):
        return value_annotation(annotation.left) and value_annotation(annotation.right)
    if isinstance(annotation, ast.Subscript):
        return isinstance(annotation.value, ast.Name) and annotation.value.id in {'dict', 'list'}
    return isinstance(annotation, ast.Name) and annotation.id in {'dict', 'list', 'str', 'int', 'bool'}


def annotation_unit(root, module, annotation):
    from .catalog_flow import finite_type

    def alternatives(value):
        if isinstance(value, ast.Constant):
            if value.value is None:
                return [None]
            if isinstance(value.value, str):
                try:
                    return alternatives(ast.parse(value.value, mode='eval').body)
                except SyntaxError:
                    return []
        if isinstance(value, ast.BinOp) and isinstance(value.op, ast.BitOr):
            left, right = alternatives(value.left), alternatives(value.right)
            return left + right if left and right else []
        if isinstance(value, ast.Subscript):
            name = assignment_reference(root, module, value.value)
            if name == 'typing.Optional':
                members = alternatives(value.slice)
                return members + [None] if members else []
            if name == 'typing.Union':
                parts = value.slice.elts if isinstance(value.slice, ast.Tuple) else [value.slice]
                members = [alternatives(part) for part in parts]
                return [member for group in members for member in group] if all(members) else []
            return []
        if isinstance(value, (ast.Name, ast.Attribute)):
            name = assignment_reference(root, module, value)
            return [name] if finite_type(root, name) else []
        return []

    members = alternatives(annotation)
    return bool(members) and any(member is not None for member in members)


def annotation_import(scanner, node, full):
    if not isinstance(node, ast.ImportFrom):
        return False
    from .catalog_flow import finite_type
    if not finite_type(scanner.root, full):
        return False
    imported = next((alias.asname or alias.name for alias in node.names if scanner.absolute_module(node) + '.' + alias.name == full), None)
    module = next((parent for parent in scanner.parents if isinstance(parent, ast.Module)), None)
    if not imported or module is None:
        return False
    allowed, used = set(), False
    for value in ast.walk(module):
        annotation = value.annotation if isinstance(value, (ast.arg, ast.AnnAssign)) else value.returns if isinstance(value, (ast.FunctionDef, ast.AsyncFunctionDef)) else None
        if annotation is not None:
            allowed.update(id(part) for part in ast.walk(annotation))
            if isinstance(annotation, ast.Constant) and isinstance(annotation.value, str):
                try:
                    used |= any(isinstance(part, ast.Name) and part.id == imported for part in ast.walk(ast.parse(annotation.value, mode='eval')))
                except SyntaxError:
                    return False
    for value in ast.walk(module):
        if isinstance(value, ast.Name) and value.id == imported:
            if not isinstance(value.ctx, ast.Load) or id(value) not in allowed:
                return False
            used = True
    return used
