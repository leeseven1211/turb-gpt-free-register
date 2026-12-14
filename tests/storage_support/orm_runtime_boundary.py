"""运行仓储边界替身编译真实实体语句，保留原游标回执和故障注入。"""
from contextlib import contextmanager
from sqlalchemy.dialects.postgresql import psycopg


@contextmanager
def boundary_session(connection, **schemas):
    class Session:
        def execute(self, statement, **options):
            compiled = statement.compile(dialect=psycopg.dialect())
            with connection.cursor() as cursor:
                cursor.execute(str(compiled), compiled.params)
                class Result:
                    rowcount = cursor.rowcount

                    def mappings(self):
                        return self

                    def first(self):
                        return cursor.fetchone()
                return Result()
    yield Session()
