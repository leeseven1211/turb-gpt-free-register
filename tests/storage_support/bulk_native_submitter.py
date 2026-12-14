"""受限的合成领域写入回调；只在被测仓储拥有的真实事务执行。"""
import uuid
from core.storage.operations import bulk_common as common
from core.storage.operations.bulk_execution_work import BulkExecutionWork
from tests.storage_support.isolation import require_isolated


def submitter(conn, targets, context):
    require_isolated()
    # 仅固定建数回调在测试数据层内使用原事务，保持原三条 SQL 的独立性。
    if isinstance(conn, BulkExecutionWork):
        conn = conn._BulkExecutionWork__connection
    output = []
    with conn.cursor() as cur:
        for target in targets:
            unique = uuid.uuid4().hex
            cur.execute(
                f"""INSERT INTO {common.table("operation_tasks")}
              (task_uuid,source_system,source_id,batch_id,task_type,target_type,target_id,account_id,requested_action)
              VALUES (%s,'bulk_test',%s,%s,'plan_check','account',%s,%s,'plan_check') RETURNING id""",
                (unique, unique, context["batch_id"], target["account_id"], target["account_id"]),
            )
            task_id = cur.fetchone()["id"]
            cur.execute(
                f"""INSERT INTO {common.table("operation_runs")}
              (run_uuid,task_id,run_no,source_system,source_id,batch_id,account_id)
              VALUES (%s,%s,1,'bulk_test',%s,%s,%s) RETURNING id""",
                (unique, task_id, unique, context["batch_id"], target["account_id"]),
            )
            run_id = cur.fetchone()["id"]
            cur.execute(
                f"UPDATE {common.table('operation_tasks')} SET last_run_id=%s WHERE id=%s", (run_id, task_id)
            )
            output.append(
                {
                    "target_round_id": target["id"],
                    "disposition": "created",
                    "task_id": task_id,
                    "run_id": run_id,
                    "step_key": "plan_check",
                    "relation": "owned_root",
                }
            )
    return output
