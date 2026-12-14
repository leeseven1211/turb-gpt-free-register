"""离线结算观测：编译映射表达式，仅模拟既有行结果，不建立连接。"""
from contextlib import contextmanager
from types import SimpleNamespace
from unittest.mock import Mock, patch
from sqlalchemy.dialects import postgresql
from core.storage import postgres, records
from core.storage.orm.record_entities import record_model


@contextmanager
def cleanup_orm_sessions(cursor):
    class Session:
        def execute(self, statement):
            compiled = statement.compile(dialect=postgresql.dialect(), compile_kwargs={'render_postcompile': True})
            sql = str(compiled).replace('turb.', postgres.quote_identifier(postgres.schema_name()) + '.')
            for name in ('codex_credentials', 'proxy_leases'):
                sql = sql.replace('.' + name, '.' + postgres.quote_identifier(name))
            cursor.execute(sql, tuple(compiled.params.values()))
            result = Mock()
            result.rowcount = cursor.rowcount
            if statement.is_select:
                row = cursor.fetchone()
                descriptions = statement.column_descriptions
                if descriptions[0]['expr'] is record_model(records.CODEX_CREDENTIALS):
                    entity = SimpleNamespace(**{name: (row or {}).get(name) for name in
                        ('id', *records.CODEX_CREDENTIALS.promoted, 'data')})
                    result.first.return_value = (entity, row['__record_version']) if row else None
                else:
                    result.mappings.return_value.first.return_value = row
            return result

    @contextmanager
    def scope(connection):
        yield Session()

    with patch('core.storage.codex.refresh_markers.orm_session', scope), patch(
        'core.storage.proxy.settlement_reads.orm_session', scope):
        yield
