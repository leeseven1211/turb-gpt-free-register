import { describe, it, expect } from 'vitest';
// 测试快照来自禁用 dotenv 和数据库连接时的配置 API 元数据。
// 字段值使用空占位符；导航预期保留人工核对的字段归属，不由被测函数生成。
import fixture from '../../../tests/support/config/schemaNavigation.fixture.json';
import type { ConfigField } from './contracts';
import {
  projectedFields,
  fieldDomain,
  menuFor,
  subsectionFor,
  findDestination,
  orderedMenus,
} from './navigation';
const fields = fixture as ConfigField[];
describe('complete legacy configuration navigation', () => {
  it('将链动小铺凭证归入服务集成并支持字段搜索定位', () => {
    const sample = fields;
    expect(orderedMenus(sample)).toEqual([
      '注册与账号',
      '代理与网络',
      '邮箱与验证码',
      '浏览器',
      '服务集成',
      '系统与维护',
    ]);
    expect(findDestination('SALES_LIANDONG_TOKEN', sample)).toEqual({
      menu: '服务集成',
      domain: '链动小铺',
      section: '',
    });
  });
  it('所有配置 API 字段均定位到对应配置菜单', () => {
    expect(fixture).toHaveLength(256);
    for (const field of fixture) {
      const item = field.legacyNavigation;
      expect(fieldDomain(field), field.key).toBe(item.domain);
      expect(menuFor(fieldDomain(field)), field.key).toBe(item.menu);
      expect(subsectionFor(field, fields), field.key).toBe(item.section);
    }
  });
  it('六个配置菜单中每个可见字段只投影一次', () => {
    const duplicate = [...fields, fields[0]!];
    const projected = projectedFields(duplicate);
    expect(projected).toHaveLength(255);
    expect(projected.find((field) => field.key === 'CONCURRENCY_POLICY_REVISION')).toBeUndefined();
    expect(new Set(projected.map((field) => field.key)).size).toBe(projected.length);
    expect(orderedMenus(fields)).toEqual([
      '注册与账号',
      '代理与网络',
      '邮箱与验证码',
      '浏览器',
      '服务集成',
      '系统与维护',
    ]);
  });
  it('finds exact keys before prefix matches and old aliases/help in hidden sections', () => {
    for (const key of [
      'PLAN_CHECK_AUTO_REFRESH_AT_ENABLED',
      'CODEX_OAUTH_AUTO_UPLOAD_SUB2API',
      'C2A_API_KEY',
      'ACCOUNT_AT_REFRESH_COUNTRY',
      'EMAIL_BUTLER_API_KEY',
      'SUB2API_MONITOR_GROUP_IDS',
      'SUB2API_UPLOAD_GROUP_IDS',
    ]) {
      const field = fields.find((field) => field.key === key)!;
      expect(findDestination(key, fields)?.domain).toBe(fieldDomain(field));
    }
    expect(findDestination('网站配置', fields)?.domain).toBe('WebUI 授权');
  });
  it('已退役的协议版本配置不再提供导航入口', () => {
    for (const key of [
      'OPENAI_PROTOCOL_VERSION',
      'ACCOUNT_TOKEN_REFRESH_DRIVER',
      'ACCOUNT_AUTH_V2_ENABLED',
    ]) {
      expect(fields.find((field) => field.key === key)).toBeUndefined();
      expect(findDestination(key, fields)).toBeNull();
    }
  });
});
