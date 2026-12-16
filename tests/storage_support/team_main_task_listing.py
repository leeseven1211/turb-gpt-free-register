"""Team 主任务列表的父子关系与失配事实，只在隔离库中建数。"""
from core import operation_task_store
from core.storage.orm.operation_commands import change
from core.storage.orm.operation_entities import OperationRun, OperationTask
from tests.storage_support.isolation import require_isolated
from tests.storage_support.operations_query_facts import create_query_task


def create_scenario() -> dict[str, int]:
    """返回具名任务 ID，固定状态和创建顺序便于独立断言分页与分面。"""
    require_isolated()
    ids: dict[str, int] = {}
    roots: dict[str, int] = {}

    def create(name, *, parent=None, team_id=41, source="team_management",
               status="success", hidden=False, identity_child=False):
        task_id, _ = create_query_task(
            f"team-main-{name}", task_type="team_member_remove" if source == "team_management" else "read-ordinary",
            status=status, target_status="completed", stage="complete", hidden=hidden,
            created_second=len(ids) + 1,
        )
        values = {"source_system": source, "parent_task_id": ids.get(parent), "team_id": team_id,
                  "root_task_id": roots[parent] if parent else task_id,
                  "data": {"synthetic": True, "deleted_by_user": hidden, "identity_child": identity_child}}
        with operation_task_store._connect() as conn:
            change(conn, OperationTask, values, OperationTask.id == task_id)
            change(conn, OperationRun, {"source_system": source}, OperationRun.task_id == task_id)
        ids[name] = task_id
        roots[name] = roots[parent] if parent else task_id

    create("root")
    create("child", parent="root", status="failed", identity_child=True)
    create("grandchild", parent="child", status="running", identity_child=True)
    create("ordinary_root", source="native_operations", team_id=None)
    create("ordinary_child", parent="ordinary_root", source="native_operations", team_id=None)
    # 父引用受外键保护，孤立历史子任务使用缺少父引用的真实可保存状态。
    create("orphan", identity_child=True)
    create("deleted_root", hidden=True)
    create("deleted_parent_child", parent="deleted_root", identity_child=True)
    create("foreign_team_child", parent="root", team_id=42, identity_child=True)
    create("external_parent_child", parent="ordinary_root", identity_child=True)
    create("unknown_team_root", team_id=None)
    create("known_team_child", parent="unknown_team_root", identity_child=True)
    return ids


def create_search_scenario() -> dict[str, int]:
    """无账号主任务按已受理名单及有索引的深层执行目标匹配。"""
    require_isolated()
    ids: dict[str, int] = {}
    roots: dict[str, int] = {}

    def create(name, *, parent=None, team_id=41, source="team_management", email="", account_id=None,
               data=None, hidden=False, legacy_root=False, task_type=None):
        task_id, _ = create_query_task(
            f"team-search-{name}", task_type=task_type or ("team_member_remove" if source == "team_management" else "read-ordinary"),
            status="success", target_status="completed", stage="complete", hidden=hidden,
            created_second=30 + len(ids),
        )
        root_id = roots[parent] if parent else task_id
        values = {"source_system": source, "parent_task_id": ids.get(parent), "team_id": team_id,
                  "root_task_id": None if legacy_root else root_id,
                  "email_snapshot": email, "account_id": account_id,
                  "data": {"synthetic": True, "deleted_by_user": hidden, **(data or {})}}
        with operation_task_store._connect() as conn:
            change(conn, OperationTask, values, OperationTask.id == task_id)
            change(conn, OperationRun, {"source_system": source}, OperationRun.task_id == task_id)
        ids[name] = task_id
        roots[name] = root_id

    create("root", task_type="team_join_request")
    create("child", parent="root", email="manager@example.test", account_id=198, task_type="team_join")
    create("grandchild", parent="child", email="nested-member@example.test", account_id=777, task_type="team_accept")
    create("foreign_team_child", parent="root", team_id=42, email="foreign-team@example.test", account_id=888)
    create("hidden_child", parent="root", email="hidden-target@example.test", account_id=556, hidden=True)
    create("pending_root", data={"manager_account_id": 199,
                                 "member_pages": {"0": [{"email": "pending-member@example.test", "account_id": 999}]}})
    create("legacy_root")
    create("legacy_child", parent="legacy_root", email="legacy-member@example.test", account_id=778, legacy_root=True)
    create("ordinary_root", source="native_operations", team_id=None)
    create("ordinary_child", parent="ordinary_root", source="native_operations", team_id=None,
           email="ordinary-member@example.test", account_id=555)
    return ids
