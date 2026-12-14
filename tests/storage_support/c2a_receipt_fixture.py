"""C2A 刷新远端回执的固定合成事实。"""

import json
from core.storage import postgres
from tests.storage_support.isolation import require_isolated


def set_refresh_receipt(run_id, receipt_state):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"UPDATE {postgres.qualified('operation_runs')} SET data=data || %s::jsonb WHERE id=%s",
            (
                json.dumps(
                    {
                        "remote_intent": {
                            "kind": "remote_write",
                            "action": "token_refresh",
                            "receipt_state": receipt_state,
                        }
                    }
                ),
                run_id,
            ),
        )
