"""分 schema 回归的有限任务事务能力与旧映射故障注入。"""
from contextlib import contextmanager, nullcontext
from unittest.mock import patch
from core.storage import records
from core.storage.accounts import bulk_submission as accounts, email_change_submission, plan_countries, plan_refresh
from core.storage.codex import bulk_submission as codex
from core.storage.operations import bulk_preflight, bulk_retry_registration, bulk_terminate, common
from tests.storage_support import operation_schema_domains as facts
from tests.storage_support.isolation import require_isolated


@contextmanager
def old_job_mapping():
    from core.storage.orm import operation_compatibility
    from core.storage.orm.record_entities import record_model
    with patch.object(operation_compatibility, "record_model", lambda spec, **ignored: record_model(spec)):
        yield


@contextmanager
def old_account_mapping():
    from core.storage.orm.record_entities import record_model
    with patch.object(bulk_preflight, "Account", record_model(records.ACCOUNTS)):
        yield


class _DomainWork:
    def __init__(self, connection):
        self._connection = connection

    @contextmanager
    def savepoint(self, *, borrow_operation_connection=False):
        with self._connection.transaction():
            if borrow_operation_connection:
                with patch.object(common, "_connect", lambda: nullcontext(self._connection)):
                    yield
            else:
                yield

    def project_codex(self, run):
        return bulk_terminate.project_codex(run)

    def account_snapshot(self, identity):
        return facts._fact("registered_accounts", identity, conn=self._connection)

    def run_snapshot(self, identity):
        return facts._fact("operation_runs", identity, operation=True, conn=self._connection)

    def batch_snapshot(self, identity):
        return facts._fact("operation_batches", identity, operation=True, conn=self._connection)

    def execution_facts(self, account_ids, *, narrow_accounts, ordered_runs):
        return bulk_preflight.execution_facts(self._connection, account_ids,
                                              narrow_accounts=narrow_accounts, ordered_runs=ordered_runs)

    def reconcile_registration(self, *, parent_run_ids):
        with self._connection.cursor() as cursor:
            return bulk_retry_registration.reconcile_registration_many(cursor, parent_run_ids=parent_run_ids)

    def account_active_runs(self, account_ids, resource_family):
        return accounts._active_runs_for_accounts(self._connection, account_ids, resource_family)

    def account_first_runs(self, source_system, source_ids):
        return accounts._first_runs_for_sources(self._connection, source_system, source_ids)

    def codex_active_runs(self, account_ids):
        return codex.active_runs(self._connection, account_ids)

    def reauthorization_runs(self, account_ids):
        return codex.reauthorization_runs(self._connection, account_ids)

    def refresh_fences(self, account_ids):
        return codex.refresh_fences(self._connection, account_ids)

    def existing_refresh_tasks(self, source_ids):
        return codex.existing_refresh_tasks(self._connection, source_ids)

    def changed_email_accounts(self, account_ids, resource_family):
        return email_change_submission.active_account_ids(self._connection, account_ids, resource_family)

    def write_country_progress(self, fence, progress):
        return plan_countries._write_progress(self._connection, fence, progress)

    def read_country_progress(self, fence):
        return plan_countries._read_progress(self._connection, fence)

    def write_plan_refresh(self, fence, progress):
        return plan_refresh._write(self._connection, fence, progress)

    def read_plan_refresh(self, fence):
        return plan_refresh._read(self._connection, fence)

    def create_codex_batch(self, kind, requested, trigger, title):
        return codex.create_batch(self._connection, kind, requested, trigger, title)

    def deactivation_mail_runs(self, account_ids, source_ids, *, first_run):
        from core.storage.accounts import deactivation_mail
        return deactivation_mail.submission_runs(account_ids, source_ids, first_run=first_run, conn=self._connection)

    def finish_account_batch(self, identity, outcomes):
        return accounts._finish_batch(self._connection, identity, outcomes)

    def finish_codex_batch(self, identity, outcomes, skipped):
        return codex.finish_batch(self._connection, identity, outcomes, skipped)

    def save_email_change_result(self, *, identity, fingerprint, result):
        return email_change_submission.save_result(self._connection, identity=identity,
                                                   fingerprint=fingerprint, result=result)

    def read_email_change_request(self, identity):
        return email_change_submission.lock_and_read_request(self._connection, identity)


@contextmanager
def domain_transaction():
    require_isolated()
    with common._connect() as connection:
        yield _DomainWork(connection)
