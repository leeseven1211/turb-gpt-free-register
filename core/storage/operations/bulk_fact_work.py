"""受管 Run 事实钩子的有限事务能力，连接只保留在存储域。"""
from core.storage.operations import bulk_execution


class BulkFactWork:
    def __init__(self, connection):
        self.__connection = connection

    def managed_identity(self, run_id):
        return bulk_execution.managed_identity(self.__connection, run_id)

    def managed_links(self, ids, *, initialized):
        return bulk_execution.managed_links(self.__connection, ids, initialized=initialized)

    def lock_run(self, run_id, *, claim=False, identified=False):
        from core.storage.operations import bulk
        if not identified and not self.managed_identity(run_id):
            return None
        target = (bulk.ensure_managed_claim(self.__connection, int(run_id)) if claim
                  else bulk.lock_managed_target(self.__connection, int(run_id)))
        if target:
            bulk_execution.lock_run_account_then_task(self.__connection, run_id, claim=claim)
        return target

    def changed(self, target_id, *, event_kind):
        from core.storage.operations import bulk
        return bulk.record_managed_change(self.__connection, target_id, event_kind=event_kind)

    def release_queued_refresh(self, account_id, queued_at, checked_at):
        return bulk_execution.release_queued_refresh(self.__connection, account_id, queued_at, checked_at)

    def dependency_payload(self, dependency_id):
        return bulk_execution.dependency_payload(self.__connection, dependency_id)

    def inherit(self, run_id, *, source_run_id, step_key=None, parent_task_id=None):
        from core.storage.operations import bulk
        if not source_run_id or not self.managed_identity(source_run_id):
            return None
        link = bulk.inherit_managed_run(self.__connection, int(run_id), source_run_id=int(source_run_id),
                                       step_key=step_key, parent_task_id=parent_task_id)
        if link:
            target_id = int(link.get("target_round_id") or link.get("id") or 0)
            bulk_execution.project_target_round(self.__connection, run_id, target_id)
        return link


def bulk_fact_work(value):
    return value if isinstance(value, BulkFactWork) else BulkFactWork(value)
