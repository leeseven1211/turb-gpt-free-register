"""HME 固定路由迁移会话；凭据和回执由调用方负责持久化。"""
from psycopg.rows import dict_row

from core.storage import postgres, records
from core.storage.email.inbox_cutover import apply_cutover, plan_cutover


def execute(*, apply, api_base, mailbox_email, credential_ref,
            include_unpinned_parents, save_secret, save_receipt):
    if apply:
        records.init()
    with postgres.connect(row_factory=dict_row) as conn:
        if not apply:
            conn.execute("SET TRANSACTION READ ONLY")
        plan = plan_cutover(api_base=api_base, mailbox_email=mailbox_email,
                            credential_ref=credential_ref,
                            include_unpinned_parents=include_unpinned_parents, conn=conn)
        if apply:
            save_secret()
            save_receipt(apply_cutover(plan, conn=conn))
    return plan


def rollback(receipt):
    """恢复前仍执行原工具的行表初始化前提。"""
    from core.storage.email.inbox_cutover import rollback_cutover
    records.init()
    return rollback_cutover(receipt)
