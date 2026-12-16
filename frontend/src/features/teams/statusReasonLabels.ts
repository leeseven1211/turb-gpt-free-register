/** Team 业务错误原因与工作区可用性展示。 */
import { shortErrorLabel } from '../../shared/errorLabels';

export type BadgeTone = 'neutral' | 'success' | 'warning' | 'danger' | 'active';

export const TEAM_REASON_LABELS: Readonly<Record<string, string>> = Object.freeze({
  probe_expired: '核验结果已过期',
  probe_not_found: '核验记录不存在',
  team_workspace_unavailable: '工作区暂不可用',
  team_workspace_mismatch: '工作区身份不符',
  team_workspace_deactivated: '工作区已停用',
  manager_permission_unconfirmed: '管理权限待核验',
  team_permission_denied: '母号无管理权限',
  team_already_bound: '工作区已绑定',
  team_auth_required: '账号登录待完成',
  revision_conflict: '工作区状态已变',
  team_limit_required: '需先设本地上限',
  team_invite_rate_limited: '发送邀请被限流',
  team_invite_rejected: '邀请被远端拒绝',
  team_invitation_revoked: '邀请已被撤回',
  team_invitation_expired: '邀请已过期',
  missing_auth_materials: '缺少认证材料',
  account_identity_changed: '账号身份已变化',
  account_unavailable: '账号不可用',
  account_not_found: '账号不存在',
  already_in_another_team: '已归属其他Team',
  already_member: '已是本组成员',
  team_member_unconfirmed: '成员关系待确认',
  team_save_failed: '本地保存失败',
  team_execution_lost: '执行租约已失效',
  team_store_unavailable: '团队存储不可用',
  waiting_account: '等待账号空闲',
  waiting_child: '等待执行步骤',
  waiting_sync: '等待完整同步',
  waiting_capacity: '等待可用名额',
  waiting_remote: '等待远端回执',
  waiting_external_acceptance: '等待对方接受邀请',
  external_invite_only: '仅发送邀请，由对方接受',
  account_managed: '邮箱已关联本系统账号',
  same_team_active: '本组已有活跃执行',
  team_active_tasks: '工作区仍有活跃任务，稍后删除',
  no_eligible_targets: '没有可处理目标',
  selection_expired: '固定名单已过期',
  selection_consumed: '固定名单已使用',
});

export function teamReasonLabel(
  code?: string | null,
  error?: { code?: string; message?: string } | null,
): string {
  const value = String(code || error?.code || '').trim();
  return (
    TEAM_REASON_LABELS[value] ||
    (value ? shortErrorLabel({ code: value, error_code: value }) : error?.message || '状态待核对')
  );
}

export function teamAvailabilityLabel(status?: string | null): string {
  return (
    (
      {
        available: '工作区可用',
        deactivated: '工作区已停用',
        unavailable: '工作区不可用',
        unknown: '可用性待核验',
      } as Readonly<Record<string, string>>
    )[status || 'unknown'] || '可用性待核验'
  );
}

export function teamAvailabilityTone(status?: string | null): BadgeTone {
  if (status === 'available') return 'success';
  if (status === 'deactivated') return 'danger';
  return status === 'unavailable' ? 'warning' : 'neutral';
}

export type TeamAvailabilityFacts = {
  availability?: { reason_code?: string | null; message?: string | null } | null;
  last_sync_error?: { code?: string; message?: string } | null;
};

export function teamAvailabilityReason(team: TeamAvailabilityFacts): string {
  const availability = team.availability;
  return (
    availability?.message?.trim() ||
    (availability?.reason_code ? teamReasonLabel(availability.reason_code) : '')
  );
}

export function teamSyncFailureReason(team: TeamAvailabilityFacts): string {
  const error = team.last_sync_error;
  return (
    error?.message?.trim() ||
    (error?.code ? teamReasonLabel(error.code) : '') ||
    teamAvailabilityReason(team) ||
    '同步任务未返回失败原因，请查看最近同步任务'
  );
}
