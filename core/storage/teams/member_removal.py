"""管理母号移除成员后的本地关系投影和独立回执读取。"""
from __future__ import annotations

from datetime import datetime

from core.storage.teams.join_members import (
    _account_by_email, _refresh_known_counts, _release_departed_ownership, _timestamp,
)
from core.storage.teams.read_common import _connection, _rows, _table


def find_member_remove_receipt(team_id, member_id, *, account_id, remote_user_id, workspace_id, conn=None):
    """只复用同一成员、关联账号及工作区的已核验管理移除回执。"""
    with _connection(conn) as db:
        rows = _rows(db, f"""
            SELECT * FROM {_table('team_execution_receipts')}
            WHERE team_id=%s AND workspace_id=%s AND kind='member_remove'
              AND facts->>'member_id'=%s AND facts ? 'account_id'
              AND facts->>'account_id' IS NOT DISTINCT FROM %s
              AND facts->>'remote_user_id'=%s AND facts->'verified'='true'::jsonb
            ORDER BY id DESC
        """, (int(team_id), workspace_id, str(member_id),
              str(int(account_id)) if account_id is not None else None, remote_user_id))
        for row in rows:
            try:
                checked = datetime.fromisoformat(str(row['facts'].get('checked_at')).replace('Z', '+00:00'))
            except (TypeError, ValueError):
                continue
            if checked.tzinfo is not None:
                return row
        return None


def _identity_clause(alias, *, email_column='email'):
    return (f"({alias}.account_id=%s OR ({alias}.account_id IS NULL AND %s "
            f"AND lower(btrim(COALESCE({alias}.{email_column},'')))=%s))")


def _state(db, team_id, member, account_id, at):
    """账号为空时按已核验邮箱匹配外部关系，不改写账号关联。"""
    from core.storage.teams import repository as r

    email = str(member.get('email') or '').strip().casefold()
    match_email = bool(email and _account_by_email(db, email) == account_id)
    values = (account_id, match_email, email)
    members = r._all(db, f"""
        SELECT * FROM {r.table('team_members')} m WHERE team_id=%s
          AND (m.id=%s OR {_identity_clause('m')}) ORDER BY id FOR UPDATE
    """, (int(team_id), member['id'], *values))
    invitations = r._all(db, f"""
        SELECT * FROM {r.table('team_invitations')} i WHERE team_id=%s
          AND {_identity_clause('i', email_column='email_snapshot')} ORDER BY id FOR UPDATE
    """, (int(team_id), *values))
    newer = any(item['membership_state'] == 'joined' and (
        (item['last_verified_at'] is not None and item['last_verified_at'] > at)
        or item['remote_user_id'] not in (None, member['remote_user_id'])
    ) for item in members) or any(
        item['invitation_state'] == 'accepted' and item['membership_state'] == 'joined'
        and item['last_verified_at'] is not None and item['last_verified_at'] > at
        for item in invitations
    )
    return email, match_email, values, members, invitations, newer


def _apply_departure(db, team_id, members, invitations, *, at, task_id, run_id):
    from core.storage.teams import repository as r

    with db.cursor() as cur:
        cur.execute(f"""
            UPDATE {r.table('team_members')} SET membership_state='left',last_verified_at=%s,
              last_task_id=%s,last_run_id=%s,execution_status='success',updated_at=now()
            WHERE team_id=%s AND id=ANY(%s::bigint[])
              AND (last_verified_at IS NULL OR last_verified_at<=%s)
        """, (at, task_id, run_id, int(team_id), [item['id'] for item in members], at))
    for invitation in invitations:
        if invitation['last_verified_at'] is not None and invitation['last_verified_at'] > at:
            continue
        ongoing = (invitation['invitation_state'] == 'pending'
                   or invitation['execution_status'] in r.ACTIVE_STATUSES)
        r._one(db, f"""
            UPDATE {r.table('team_invitations')} SET membership_state='left',last_verified_at=%s,
              active=CASE WHEN %s THEN active ELSE FALSE END,
              seat_reserved=CASE WHEN %s THEN seat_reserved ELSE FALSE END,
              execution_fence=execution_fence+CASE WHEN %s THEN 0 ELSE 1 END,updated_at=now()
            WHERE id=%s AND team_id=%s RETURNING id
        """, (at, ongoing, ongoing, ongoing, invitation['id'], int(team_id)))


def apply_member_remove_receipt(team_id, member_id, *, account_id, remote_user_id, workspace_id,
                                checked_at, task_id, run_id, conn=None):
    """投影已确认的母号移除；停用或未关联本地账号的目标同样适用。"""
    from core.storage.teams import repository as r

    at = _timestamp(checked_at)
    if at is None or at.tzinfo is None:
        raise ValueError('移除核验时间必须包含时区')
    account_id = int(account_id) if account_id is not None else None
    with r._write_connection(conn) as db:
        if account_id is not None:
            r._lock_account(db, account_id)
        team = r._require_team(db, team_id, lock=True)
        if team['workspace_id'] != workspace_id:
            r._error('team_workspace_mismatch', '移除回执工作区不符')
        member = r.get_member(team_id, member_id, conn=db, for_update=True)
        if member is None:
            r._error('team_member_remove_member_missing', '移除成员记录不存在', status=404)
        if member['account_id'] != account_id or member['remote_user_id'] != remote_user_id:
            r._error('team_member_remove_target_changed', '移除成员的账号或远端身份已变化')
        manager = r._one(db, f"SELECT email FROM {r.table(r.records.ACCOUNTS.name)} WHERE id=%s",
                         (team['manager_account_id'],))
        manager_email = str((manager or {}).get('email') or '').strip().casefold()
        if (account_id == team['manager_account_id'] or manager_email
                and str(member.get('email') or '').strip().casefold() == manager_email):
            r._error('team_member_remove_manager', '请先更换管理母号，再移出原管理母号')
        email, match_email, values, members, invitations, newer = _state(db, team_id, member, account_id, at)
        if newer:
            return {'member': member, 'local_binding_released': False,
                    'reason_code': 'team_member_remove_newer_evidence', 'superseded': True}
        _apply_departure(db, team_id, members, invitations, at=at, task_id=task_id, run_id=run_id)
        invitation_active = r._one(db, f"""
            SELECT 1 FROM {r.table('team_invitations')} i WHERE team_id=%s
              AND {_identity_clause('i', email_column='email_snapshot')}
              AND (active OR seat_reserved OR invitation_state='pending' OR membership_state='joined'
                OR execution_status=ANY(%s::text[])) LIMIT 1
        """, (int(team_id), *values, list(r.ACTIVE_STATUSES))) is not None
        if account_id is not None and not invitation_active:
            _release_departed_ownership(db, team_id, account_id, email, match_email)
        join_pending = r._one(db, f"""
            SELECT 1 FROM {r.table('team_join_request_items')} item
            JOIN {r.table('team_join_requests')} request ON request.id=item.request_id
            WHERE request.team_id=%s AND request.created_at<=%s
              AND request.status IN ('preparing','queued','running','waiting')
              AND item.acceptance_status='pending'
              AND {_identity_clause('item', email_column='email_snapshot')} LIMIT 1
        """, (int(team_id), at, *values)) is not None
        _refresh_known_counts(db, team_id)
        reason = ('team_member_remove_invitation_active' if invitation_active else
                  'team_member_remove_join_pending' if join_pending else None)
        return {'member': r.get_member(team_id, member_id, conn=db),
                'local_binding_released': not invitation_active,
                'reason_code': reason, 'superseded': False}
