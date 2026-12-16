import { describe, expect, it } from 'vitest';
import { label, labels, teamTaskTypeLabels } from './presentation';
import { taskTypeGroups, taskTypeLabel } from './taskTypeGroups';

describe('任务类型分类', () => {
  it('每个已登记类型只出现一次，Team 操作与列表和详情共用中文名', () => {
    const groups = taskTypeGroups([]);
    const types = groups.flatMap((group) => group.options.map((option) => option.value));
    expect(new Set(types).size).toBe(types.length);
    expect(types).toEqual(expect.arrayContaining(Object.keys(labels.task_type)));
    expect(groups.some((group) => group.key === 'other')).toBe(false);
    const team = groups.find((group) => group.key === 'team')!;
    expect(team.options).toHaveLength(Object.keys(teamTaskTypeLabels).length);
    for (const { value, label: title } of team.options) {
      expect(title).toMatch(/[\u4e00-\u9fff]/);
      expect(label('task_type', value)).toBe(title);
    }
  });

  it('按需显示历史别名，保留已选类型、接口新增类型及零计数', () => {
    const facets = [{ value: 'future_type', label: '新任务', count: 0 }];
    const groups = taskTypeGroups(facets, ['future_type', 'bulk_terminate', 'archived_task']);
    expect(groups.find((group) => group.key === 'system')?.options.map((item) => item.value)).toContain(
      'bulk_terminate',
    );
    expect(groups.at(-1)).toMatchObject({
      key: 'other',
      options: [
        { value: 'future_type', label: '新任务', count: 0 },
        { value: 'archived_task', label: 'archived_task' },
      ],
    });
    expect(taskTypeLabel('team_invite', 'team_invite')).toBe(label('task_type', 'team_invite'));
  });

  it('母号移出成员归入 Team 管理，并提供任务和阶段中文名', () => {
    const groups = taskTypeGroups([{ value: 'team_member_remove', count: 0 }], [], '移出成员');
    expect(groups).toEqual([
      {
        key: 'team',
        label: 'Team 管理',
        options: [{ value: 'team_member_remove', label: 'Team 移出成员', count: 0 }],
      },
    ]);
    expect(taskTypeLabel('team_member_remove', 'team_member_remove')).toBe('Team 移出成员');
    expect(label('stage', 'manager_verify')).toBe('核验管理母号');
    expect(label('stage', 'member_remove')).toBe('移出成员');
  });

  it.each([
    ['cookie_session', '恢复登录会话'],
    ['token_probe', '核验凭据工作区权限'],
    ['cookie_token_probe', '核验会话工作区权限'],
    ['login_token_probe', '核验登录工作区权限'],
  ])('Team 认证阶段 %s 使用中文名称', (stage, title) => {
    expect(label('stage', stage)).toBe(title);
  });

  it('按分类名、中文名和原始类型搜索，修剪空格并忽略大小写', () => {
    expect(taskTypeGroups([], [], '账号安全').map((group) => group.key)).toEqual(['security']);
    expect(
      taskTypeGroups([], [], '接受邀请').flatMap((group) => group.options.map((item) => item.value)),
    ).toEqual(['team_accept']);
    expect(
      taskTypeGroups([], [], '  TEAM_OUTBOX  ').flatMap((group) => group.options.map((item) => item.value)),
    ).toEqual(['team_outbox_drain']);
    expect(taskTypeGroups([], [], '不存在的类型')).toEqual([]);
  });
});
