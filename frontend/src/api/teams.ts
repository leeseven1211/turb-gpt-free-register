/** Team HTTP 公共入口，保持原 API、单例与错误类型兼容。 */
import type { TeamsApi } from './teams/contracts';
import { createTeamQueries } from './teams/queries';
import { createTeamCommands } from './teams/commands';

export { TeamApiError } from './teams/request';
export type { FrozenTeamSelection, TeamsApi } from './teams/contracts';

export function createTeamsApi(): TeamsApi {
  const queries = createTeamQueries();
  const commands = createTeamCommands();
  return {
    list: queries.list,
    detail: queries.detail,
    createBindingProbe: commands.createBindingProbe,
    getBindingProbe: queries.getBindingProbe,
    createTeam: commands.createTeam,
    updateTeam: commands.updateTeam,
    deleteTeam: commands.deleteTeam,
    syncTeam: commands.syncTeam,
    syncTeamsBulk: commands.syncTeamsBulk,
    reverifyTeam: commands.reverifyTeam,
    listMembers: queries.listMembers,
    changeMemberRoles: commands.changeMemberRoles,
    leaveMembers: commands.leaveMembers,
    removeMembers: commands.removeMembers,
    listInvitations: queries.listInvitations,
    getInvitation: queries.getInvitation,
    listCandidates: queries.listCandidates,
    resolveCandidates: queries.resolveCandidates,
    previewJoin: queries.previewJoin,
    submitJoin: commands.submitJoin,
    inviteExternal: commands.inviteExternal,
    getJoinRequest: queries.getJoinRequest,
    continueInvitation: commands.continueInvitation,
    retryInvitation: commands.retryInvitation,
    continueInvitationsBulk: commands.continueInvitationsBulk,
    retryInvitationsBulk: commands.retryInvitationsBulk,
    freezeAccountSelection: commands.freezeAccountSelection,
  };
}

export const teamsApi = createTeamsApi();
