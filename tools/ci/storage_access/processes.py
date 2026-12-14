"""只检查真实进程入口的命令位置，不把普通参数或文案当作数据库执行。"""
from __future__ import annotations

import ast
from pathlib import PurePosixPath
import re
import shlex

DATABASE_PROGRAMS = {"psql", "pg_dump", "pg_dumpall", "pg_restore", "createdb", "dropdb",
                     "createuser", "dropuser", "vacuumdb", "reindexdb", "clusterdb"}
PROCESS_CALLS = {"subprocess." + name for name in (
    "run", "Popen", "call", "check_call", "check_output", "getoutput", "getstatusoutput")}
PROCESS_CALLS |= {"asyncio.create_subprocess_exec", "asyncio.create_subprocess_shell",
                  "os.system", "os.popen", "os.posix_spawn", "os.posix_spawnp"}
PROCESS_CALLS |= {"os." + name for name in (
    "execl", "execle", "execlp", "execlpe", "execv", "execve", "execvp", "execvpe",
    "spawnl", "spawnle", "spawnlp", "spawnlpe", "spawnv", "spawnve", "spawnvp", "spawnvpe")}
SHELL_CALLS = {"os.system", "os.popen", "subprocess.getoutput", "subprocess.getstatusoutput",
               "asyncio.create_subprocess_shell"}
UNKNOWN = "__unknown_argument__"


def static_value(node, values, resolve, seen=frozenset()):
    """有界求值命令字面量；未知参数不提供任何可执行程序证据。"""
    if node is None or id(node) in seen:
        return UNKNOWN
    seen = seen | {id(node)}
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    key = node.id if isinstance(node, ast.Name) else resolve(node)
    if key in values:
        return static_value(values[key], values, resolve, seen)
    if isinstance(node, (ast.List, ast.Tuple)):
        result = []
        for item in node.elts:
            value = static_value(item.value if isinstance(item, ast.Starred) else item, values, resolve, seen)
            result.extend(value if isinstance(item, ast.Starred) and isinstance(value, list) else [value])
        return result
    if isinstance(node, ast.JoinedStr):
        return "".join(str(static_value(item.value if isinstance(item, ast.FormattedValue) else item,
                                        values, resolve, seen)) for item in node.values)
    if isinstance(node, ast.BinOp):
        left = static_value(node.left, values, resolve, seen)
        right = static_value(node.right, values, resolve, seen)
        if isinstance(node.op, ast.Add) and type(left) is type(right):
            return left + right
        if isinstance(node.op, ast.Div) and isinstance(left, str) and isinstance(right, str):
            return left.rstrip("/") + "/" + right
    if isinstance(node, ast.Call):
        name = resolve(node.func)
        if name in {"str", "pathlib.Path", "pathlib.PurePath", "pathlib.PurePosixPath"} and node.args:
            return static_value(node.args[0], values, resolve, seen)
        if name == "shlex.split" and node.args:
            value = static_value(node.args[0], values, resolve, seen)
            if isinstance(value, str):
                try:
                    return shlex.split(value)
                except ValueError:
                    return UNKNOWN
        if isinstance(node.func, ast.Attribute) and node.func.attr == "split" and not node.args:
            value = static_value(node.func.value, values, resolve, seen)
            if isinstance(value, str):
                return value.split()
    return UNKNOWN


def program(value):
    return PurePosixPath(value).name if isinstance(value, str) else ""


def argv_database(argv):
    if not argv:
        return False
    head = program(argv[0])
    if head in DATABASE_PROGRAMS:
        return True
    if head in {"sh", "bash", "dash", "zsh", "ksh"}:
        for index, value in enumerate(argv[1:], 1):
            if isinstance(value, str) and value.startswith("-") and "c" in value:
                return index + 1 < len(argv) and shell_database(argv[index + 1])
    if head in {"env", "sudo", "command", "exec", "nohup", "timeout"}:
        tail = list(argv[1:])
        argument_options = {
            "env": {"-u", "--unset", "-C", "--chdir"},
            "sudo": {"-u", "--user", "-g", "--group", "-h", "--host", "-p", "--prompt"},
            "timeout": {"-s", "--signal", "-k", "--kill-after"}, "exec": {"-a"},
        }.get(head, set())
        while tail:
            value = tail.pop(0)
            if not isinstance(value, str):
                return False
            if head == "command" and value in {"-v", "-V"}:
                return False
            if head == "env" and value in {"-S", "--split-string"}:
                return bool(tail) and shell_database(tail[0])
            if value in argument_options:
                if tail:
                    tail.pop(0)
            elif value.startswith("-") or re.match(r"^[A-Za-z_]\w*=", value):
                continue
            else:
                if head == "timeout":
                    return argv_database(tail)
                return argv_database([value, *tail])
    return False


def shell_substitutions(source):
    """保留引号语义，检查双引号和普通文本中实际执行的命令替换。"""
    quote, index = None, 0
    while index < len(source):
        char = source[index]
        if char == "\\" and quote != "'":
            index += 2
            continue
        if char in {"'", '"'} and (quote is None or quote == char):
            quote = None if quote == char else char
        if quote != "'":
            match = re.match(r"\$\(([^()]*)\)|`([^`]*)`", source[index:])
            if match:
                yield match[1] if match[1] is not None else match[2]
                index += len(match[0])
                continue
        index += 1


def shell_database(source):
    if not isinstance(source, str):
        return False
    if any(shell_database(command) for command in shell_substitutions(source)):
        return True
    try:
        lexer = shlex.shlex(source, posix=True, punctuation_chars=";&|()<>\n")
        lexer.whitespace = " \t\r"
        lexer.whitespace_split = True
        tokens = list(lexer)
    except ValueError:
        return False
    variables, command = {}, []
    redirect = False
    for token in [*tokens, ";"]:
        if token and all(char in ";&|()\n" for char in token):
            if argv_database(command):
                return True
            command, redirect = [], False
            continue
        if token in {">", ">>", "<", "<<", "2>"}:
            redirect = True
            continue
        if redirect:
            redirect = False
            continue
        variable = re.fullmatch(r"\$\{?(\w+)\}?", token)
        if variable:
            token = variables.get(variable[1], UNKNOWN)
        assignment = re.match(r"^([A-Za-z_]\w*)=(.*)$", token)
        if assignment and (not command or command == ["export"]):
            variables[assignment[1]] = assignment[2]
            continue
        if token in {"if", "elif", "while", "until", "then", "else", "do", "!"} and not command:
            continue
        command.append(token)
    return False


def database_process(flow, node):
    name = flow.resolve(node.func)
    if name not in PROCESS_CALLS:
        return False
    values = flow.values.copy()
    for scope in flow.parents:
        if not isinstance(scope, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
            continue
        parameters = [*scope.args.posonlyargs, *scope.args.args, *scope.args.kwonlyargs]
        parameters.extend(argument for argument in (scope.args.vararg, scope.args.kwarg) if argument)
        for parameter in parameters:
            value = values.get(parameter.arg)
            if value is not None and getattr(value, "lineno", 0) <= scope.lineno:
                values.pop(parameter.arg)
    keywords = {item.arg: item.value for item in node.keywords}
    arguments = list(node.args)
    if name.startswith("os.spawn") and arguments:
        arguments.pop(0)  # mode 不是可执行程序。
    command_node = arguments[0] if arguments else keywords.get("args", keywords.get("program"))
    value = static_value(command_node, values, flow.resolve)
    executable = static_value(keywords.get("executable"), values, flow.resolve)
    if program(executable) in DATABASE_PROGRAMS:
        return True
    if name == "asyncio.create_subprocess_exec" or name.startswith(("os.exec", "os.spawn", "os.posix_spawn")):
        argv = [static_value(argument, values, flow.resolve) for argument in arguments]
        if name.startswith(("os.execv", "os.spawnv")) and len(argv) > 1 and isinstance(argv[1], list):
            argv = [argv[0], *argv[1][1:]]
    else:
        argv = value if isinstance(value, list) else [value]
    if executable != UNKNOWN and isinstance(executable, str):
        argv = [executable, *argv[1:]]
    shell = name in SHELL_CALLS or isinstance(keywords.get("shell"), ast.Constant) and keywords["shell"].value is True
    if shell:
        return shell_database(value[0] if isinstance(value, list) and value else value)
    return argv_database(argv)
