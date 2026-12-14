"""历史仓储过滤片段的词法边界；不解析 SQL，也不接收完整执行语句。"""
import re

_TOKEN = re.compile(r"'(?:''|[^'])*'|\"(?:\"\"|[^\"])*\"|[A-Za-z_][A-Za-z_0-9$]*|[^\s]", re.S)
_FORBIDDEN = frozenset({
    'INSERT', 'UPDATE', 'DELETE', 'MERGE', 'CREATE', 'ALTER', 'DROP', 'TRUNCATE',
    'COPY', 'CALL', 'DO', 'GRANT', 'REVOKE', 'COMMIT', 'ROLLBACK', 'SAVEPOINT',
    'RELEASE', 'LOCK', 'VACUUM', 'ANALYZE', 'SET', 'RESET', 'PREPARE', 'EXECUTE',
})
_TOP_LEVEL = frozenset({
    'SELECT', 'WITH', 'VALUES', 'TABLE', 'UNION', 'INTERSECT', 'EXCEPT', 'FROM',
    'JOIN', 'WHERE', 'GROUP', 'HAVING', 'ORDER', 'LIMIT', 'OFFSET', 'RETURNING', 'FOR',
})


def validate_fragment(source):
    """仅容许条件、排序及括号内只读子查询，拒绝多语句或写入逃逸。"""
    if not isinstance(source, str) or not source.strip():
        raise ValueError('可信过滤片段必须为非空字符串')
    depth = 0
    previous = ''
    recent = ()
    for match in _TOKEN.finditer(source):
        token = match[0]
        if token.startswith(("'", '"')):
            previous = ''
            recent = ()
            continue
        upper = token.upper()
        if token == ';' or previous + token in {'--', '/*', '*/'}:
            raise ValueError('可信过滤片段禁止注释或多语句')
        # FROM 也属于空值安全比较运算符，只豁免完整且连续的操作符词组。
        distinct_from = upper == 'FROM' and (
            recent[-2:] == ('IS', 'DISTINCT') or recent == ('IS', 'NOT', 'DISTINCT'))
        if upper in _FORBIDDEN or (depth == 0 and upper in _TOP_LEVEL and not distinct_from):
            raise ValueError('可信过滤片段禁止完整执行语句')
        if token == '(':
            depth += 1
        elif token == ')':
            depth -= 1
            if depth < 0:
                raise ValueError('可信过滤片段括号不匹配')
        previous = token
        recent = (*recent[-2:], upper)
    if depth:
        raise ValueError('可信过滤片段括号不匹配')
