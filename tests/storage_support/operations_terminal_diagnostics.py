"""父任务诊断测试的单事务领域操作与独立 SQL 断言。"""
from contextlib import contextmanager
from core.storage.operations import runtime, registration_completion, store
from tests.storage_support.isolation import require_isolated


class TerminalDiagnosticFacts:
    def __init__(self, connection):
        self.__connection = connection
        self.__cursor = connection.cursor()

    def close(self):
        self.__cursor.close()
        self.__cursor = self.__connection = None

    def set_status(self, task, status):
        self.__cursor.execute(f"UPDATE {store._table('operation_runs')} SET status=%s WHERE id=%s", (status, task["run"]["id"]))
        self.__cursor.execute(f"UPDATE {store._table('operation_tasks')} SET status=%s WHERE id=%s", (status, task["id"]))

    def run_snapshot(self, task):
        self.__cursor.execute(f"SELECT * FROM {store._table('operation_runs')} WHERE id=%s", (task["run"]["id"],))
        return self.__cursor.fetchone()

    def bind_registration_source(self, parent, job_id):
        self.__cursor.execute(f"UPDATE {store._table('operation_runs')} SET source_id=%s WHERE id=%s",
                              (str(job_id), parent["run"]["id"]))

    def set_run_error(self, task, error_code):
        self.__cursor.execute(f"UPDATE {store._table('operation_runs')} SET error_code=%s WHERE id=%s",
                              (error_code, task["run"]["id"]))

    def reconcile_parent(self, parent, *, child=None):
        arguments = {"child_task_id": child["id"]} if child else {}
        return runtime._reconcile_parent_task_cur(self.__cursor, parent["id"], **arguments)

    def reconcile_registration(self, parent):
        return registration_completion.reconcile(self.__cursor, parent["run"]["id"])

    def reconcile_followup(self, child):
        return registration_completion.reconcile_parent_registration_job_for_child(
            self.__cursor, child["id"], child_run_id=child["run"]["id"])

    def validity(self, parent):
        from core.storage.operations.diagnostic_reads import diagnostic_validity_sql, selected_diagnostic_source_cur
        sources = selected_diagnostic_source_cur(self.__cursor, run_alias="r", source_systems=("registration_chains",))
        query = f"SELECT {diagnostic_validity_sql(run_alias='r', sources=sources)} AS check "
        query += f"FROM {store._table('operation_runs')} r WHERE r.id=%s"
        self.__cursor.execute(query, (parent["run"]["id"],))
        return self.__cursor.fetchone()["check"]["state"]

    def prior_diagnostic(self, parent):
        self.__cursor.execute(f"SELECT before_diagnostic FROM {store._table('operation_diagnostic_revisions')} WHERE run_id=%s",
                              (parent["run"]["id"],))
        return self.__cursor.fetchone()["before_diagnostic"]

    def apply_manual_correction(self, parent):
        from core.storage.operations.diagnostic_revisions import prepare_diagnostic_proposal_cur, apply_diagnostic_correction_cur
        proposal = prepare_diagnostic_proposal_cur(
            self.__cursor, run_id=parent["run"]["id"], observation={"primary": {"reason_code": "internal.storage"}},
            rule_id="verified_manual", reason="已核验人工更正")
        return apply_diagnostic_correction_cur(self.__cursor, proposal=proposal, change_key="manual-completion-proof")

    def write_initial_diagnostic(self, parent):
        from core.storage.operations.diagnostics import write_terminal_diagnostic_cur
        return write_terminal_diagnostic_cur(
            self.__cursor, run=self.run_snapshot(parent), observation={"primary": {"reason_code": "internal.storage"}},
            legacy={}, include_legacy=False)

    def discard_terminal_changes(self):
        self.__connection.rollback()


@contextmanager
def terminal_scope():
    require_isolated()
    with store._connect() as conn:
        facts = TerminalDiagnosticFacts(conn)
        try:
            yield facts
        finally:
            facts.close()
