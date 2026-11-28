// @vitest-environment jsdom
import {afterEach,expect,it,vi} from 'vitest';
import {flushPromises,mount,type VueWrapper} from '@vue/test-utils';
import TeamMembersTab from './TeamMembersTab.vue';
import type {TeamsApi} from '../../api/teams';
import type {TeamsHostCallbacks} from './contracts';

let wrapper:VueWrapper;
afterEach(()=>wrapper?.unmount());

it('未关联本地账号的成员明确标记外部账号且不提供本地账号入口',async()=>{
  const listMembers=vi.fn<TeamsApi['listMembers']>(async()=>({
    items:[{id:'901',team_id:'7',remote_user_id:'remote-friend',email:'friend@example.test',account:null,
      role:'member',membership_state:'joined',joined_at:null,last_verified_at:null,updated_at:'2026-11-28T00:00:00Z',latest_task:null}],
    total:1,page:1,page_size:20,revision:'members:external',
  }));
  const callbacks:TeamsHostCallbacks={
    notify:vi.fn(),formatDateTime:value=>value||'—',openTask:vi.fn(),openTasksForTeam:vi.fn(),
    openAccountDetail:vi.fn(),openAccountsCandidateMode:vi.fn(),onNavigation:vi.fn(),
  };
  wrapper=mount(TeamMembersTab,{props:{api:{listMembers} as unknown as TeamsApi,teamId:'7',visible:true,callbacks}});
  await flushPromises();
  const row=wrapper.get('tbody tr');
  expect(row.text()).toContain('外部账号');
  expect(row.text()).toContain('非本系统管理');
  expect(row.findAll('button').map(button=>button.text())).not.toContain('查看本地账号');
});
