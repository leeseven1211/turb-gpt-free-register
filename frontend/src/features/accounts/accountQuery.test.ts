import { describe, expect, it } from 'vitest';
import { accountQuery, accountQueryFields } from './accountQuery';

describe('纯 TS accountQuery', () => {
  it('保留既有的筛选项顺序和各视图作用域映射', () => {
    expect(accountQueryFields.map((item) => item.key)).toEqual([
      'id',
      'source',
      'registration_driver',
      'token',
      'password',
      'quota',
      'promotion',
      'totp',
      'codex',
      'account_status',
      'email_status',
    ]);
    expect(accountQuery.viewScope('active')).toEqual({
      archived: '0',
      team_scope: 'non_team',
      plus_scope: 'non_plus',
    });
    expect(accountQuery.viewScope('plus')).toEqual({
      archived: '0',
      team_scope: 'all',
      plus_scope: 'plus',
    });
    expect(accountQuery.viewScope('team')).toEqual({
      archived: '0',
      team_scope: 'team',
      plus_scope: 'all',
    });
    expect(accountQuery.viewScope('archived')).toEqual({
      archived: 'only',
      team_scope: 'all',
      plus_scope: 'all',
    });
  });

  it('fromLegacy 与 toLegacy 往返保留全部查询条件与大 ID', () => {
    const parsed = accountQuery.fromLegacy(
      'archived=only&team_scope=team&plus_scope=plus&id=9007199254740993&source=outlook,icloud_hide',
    );
    expect(parsed.filters.id).toBe('9007199254740993');
    expect(parsed.filters.source).toEqual(['icloud_hide', 'outlook']);
    const params = accountQuery.toLegacy(parsed, { page: 2, page_size: 20 });
    expect(params.get('page')).toBe('2');
    expect(params.get('team_scope')).toBe('team');
    expect(params.get('plus_scope')).toBe('plus');
    expect(params.get('source')).toBe('icloud_hide,outlook');
  });
});
