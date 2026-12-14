"""准入原始连接契约的离线固定场景；回调仅拿到身份观察和执行ID。"""
from unittest.mock import patch
from core.storage.operations import permits
from tests.storage_support.permit_offline_database import _AdmissionDatabase


def admit_original_claim(*, key, metadata, claimed, observe_claim):
    database = _AdmissionDatabase()

    def claim(connection, execution_id):
        observe_claim(database is connection, execution_id)
        database.claimed = True
        return claimed

    with patch.object(permits.postgres, "connect", return_value=database), \
            patch.object(permits, "ensure_tables"):
        result = permits.try_admit(
            execution_key=key, task_type="plan_check", execution_id="execution-original", run_id=7,
            batch_key="", owner={"host_id": "offline-host", "pid": 101, "process_start": "original-start"},
            metadata=metadata, policy=lambda connection: ([], 11, []), claim=claim)
    return result, database


def admit_with_environment_drift(schema, url):
    database = _AdmissionDatabase()

    def claim(connection, execution_id):
        database.claimed = True
        schema[0] = "permit_changed"
        url[0] = "postgresql://offline/changed"
        return {"id": 7, "task_id": 3, "task_uuid": "task-original", "run_uuid": "run-original"}

    with patch.object(permits.postgres, "schema_name", side_effect=lambda: schema[0]), \
            patch.object(permits.postgres, "database_url", side_effect=lambda: url[0]), \
            patch.object(permits.postgres, "connect", return_value=database), \
            patch.object(permits, "ensure_tables"):
        result = permits.try_admit(
            execution_key="operation_run:7", task_type="plan_check", execution_id="execution-original", run_id=7,
            batch_key="", owner={"pid": 101}, metadata={}, policy=lambda connection: ([], 11, []), claim=claim)
    return result, database
