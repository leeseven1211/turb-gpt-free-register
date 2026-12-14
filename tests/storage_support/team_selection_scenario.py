"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""
from core.storage.operations import bulk_common
from tests.storage_support.isolation import require_isolated


def operation_team_revision_and_expiration_have_distinct_errors_database_6(selected):
    require_isolated()
    with bulk_common.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {bulk_common.table('operation_selections')} SET expires_at=now()-interval '1 second' WHERE id=%s",
                    (selected["id"],))


def old_query_selection_replay_accepts_missing_default_account_scopes_database_4(selected):
    require_isolated()
    with bulk_common.connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"""UPDATE {bulk_common.table('operation_selections')}
                SET query_spec=query_spec #- '{{source,query,team_scope}}' #- '{{source,query,plus_scope}}'
                WHERE id=%s""", (selected["id"],))
