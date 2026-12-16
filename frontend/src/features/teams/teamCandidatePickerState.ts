import type { TeamsApi } from '../../api/teams';
import type { TeamCandidateDTO, TeamDTO } from './contracts';
import { teamReasonLabel } from './statusLabels';

export interface TeamCandidatePickerProps {
  open: boolean;
  api: TeamsApi;
  team: TeamDTO | null;
  visible: boolean;
}

export interface CandidateResolveSummary {
  matchedIneligible: Array<{ email: string; account_id: string; reason: string }>;
  notFound: string[];
  ambiguous: Array<{ input: string; candidates: TeamCandidateDTO[] }>;
}

export function isAbortError(err: unknown): boolean {
  return err instanceof DOMException && err.name === 'AbortError';
}

export function rowReasonText(row: TeamCandidateDTO): string {
  if (row.category === 'another_team' && row.other_teams.length) {
    return `已归属「${row.other_teams.map((team) => team.display_name || team.name || team.workspace_id).join('、')}」`;
  }
  return row.reason_code ? teamReasonLabel(row.reason_code) : badgeFor(row.category).label;
}

export function badgeFor(state: TeamCandidateDTO['category']) {
  const badges = {
    new: { label: '可加入', tone: 'success' },
    resume_invite: { label: '可续邀请', tone: 'active' },
    already_member: { label: '已是成员', tone: 'neutral' },
    same_team_active: { label: '执行中可复用', tone: 'active' },
    another_team: { label: '已属其他Team', tone: 'warning' },
    missing_auth: { label: '缺认证材料', tone: 'danger' },
    unavailable: { label: '账号不可用', tone: 'danger' },
  };
  return badges[state] ?? { label: '状态待核对', tone: 'neutral' };
}
