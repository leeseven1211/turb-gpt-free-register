"""受限的合成领域写入回调；只在被测仓储拥有的真实事务执行。"""
from psycopg.types.json import Jsonb
from core.storage.operations import bulk_common as common
from tests.storage_support.isolation import require_isolated


def set_target(cur, target, outcome):
    require_isolated()
    contribution = Jsonb({outcome: 1})
    cur.execute(f"""UPDATE {common.table('operation_batch_target_rounds')}
      SET outcome=%s,admission_state='submitted',chain_state='closed',applied_contribution=%s WHERE id=%s""",
                (outcome, contribution, target["id"]))
    cur.execute(f"UPDATE {common.table('operation_selection_targets')} SET current_contribution=%s WHERE id=%s",
                (contribution, target["canonical_target_id"]))
