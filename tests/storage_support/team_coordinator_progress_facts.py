"""Team 协调进度回归所需的固定引用和隔离集合回执。"""
from sqlalchemy import insert, update

from core.storage import postgres, records
from core.storage.orm.operation_commands import operation_session
from core.storage.orm.operation_entities import OperationRun as Run
from core.storage.orm.team_entities import TeamInvitation as Invitation, TeamJoinItem as Item
from core.storage.orm.team_entities import TeamJoinRequest as Request, TeamWorkspace as Workspace
from tests.storage_support.isolation import require_isolated


def patch_run_data(run_id, values):
    require_isolated()
    with postgres.connect() as conn, operation_session(conn) as session:
        session.execute(update(Run).where(Run.id == int(run_id)).values(data=Run.data.op("||")(values)))


def bind_identity(parent, child):
    patch_run_data(parent["run"]["id"], {
        "identity_task_id": child["id"], "identity_run_id": child["run"]["id"],
    })


def prepare_join_request(parent, children):
    """给固定父执行保存 accepted/reused 的精确 Item 引用。"""
    require_isolated()
    from core.storage.teams import repository

    repository.init()
    manager = records.insert_row(records.ACCOUNTS, {"email": "coordinator-manager@example.test"})
    with postgres.connect() as conn, operation_session(conn) as session:
        session.execute(insert(Workspace).values(id=41, workspace_id="coordinator-test",
                                               manager_account_id=manager))
        session.execute(insert(Request).values(id=51, team_id=41, task_id=parent["id"],
            run_id=parent["run"]["id"], requested_count=len(children), unique_count=len(children)))
        for ordinal, (child, disposition) in enumerate(children):
            invitation_id = int(child["run"]["data"]["invitation_id"])
            session.execute(insert(Invitation).values(id=invitation_id, team_id=41,
                target_key=f"progress:{ordinal}", email_snapshot=f"progress-{ordinal}@example.test"))
            session.execute(insert(Item).values(request_id=51, ordinal=ordinal, invitation_id=invitation_id,
                task_id=child["id"], run_id=child["run"]["id"], acceptance_status=disposition,
                email_snapshot=f"progress-{ordinal}@example.test"))
