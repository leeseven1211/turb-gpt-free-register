"""隔离测试入口的数据库连通性断言；生产代码禁止导入。"""


def probe_database(environment, *, error_type):
    # 即使被直接调用，也先独立校验目标，不能复用生产放行。
    from tools.test_isolated import validate_test_database_url, _validate_schema
    validate_test_database_url(environment["DATABASE_URL"])
    _validate_schema(environment["TURB_DB_SCHEMA"])
    try:
        import psycopg
    except ImportError as exc:
        raise error_type("数据库集成测试缺少 psycopg，不能以 skip 代替失败") from exc
    try:
        with psycopg.connect(environment["DATABASE_URL"], connect_timeout=5, autocommit=True) as connection:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                if cursor.fetchone() != (1,):
                    raise RuntimeError("SELECT 1 返回异常")
    except Exception as exc:
        label = environment.get("TURB_TEST_DATABASE_LABEL", "<redacted>")
        raise error_type(f"PostgreSQL 集成测试连接失败: {label} ({type(exc).__name__})") from exc
