"""纯连接参数解析；不读配置、不建立会话。"""


def parse_parameters(raw, *, fallback):
    try:
        from psycopg.conninfo import conninfo_to_dict
        parsed = conninfo_to_dict(raw)
        return {str(key).lower(): str(value) for key, value in parsed.items() if value is not None}
    except Exception:
        return fallback(raw)
