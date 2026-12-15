import type { ConfigField, ConfigOption, ConfigDraftOwner } from './contracts';
import {
  menus,
  aliases,
  plans,
  proxyPrefixes,
  subsectionOrder,
  sectionKeys,
  type Destination,
} from './navigationDefinitions';
import { overrides } from './navigationAssignments';
import {
  emailConfigSectionForKey,
  proxyConfigSectionForKey,
  smsConfigSectionForKey,
  cpaConfigSectionForKey,
  sub2apiConfigSectionForKey,
} from './navigationSections';

const overridesMap = new Map(overrides);

const planKeys = new Set(plans);

const aliasesByDomain = new Map<string, readonly string[]>();

for (const [alias, target] of Object.entries(aliases)) {
  const existing = aliasesByDomain.get(target);
  if (existing) (existing as string[]).push(alias);
  else aliasesByDomain.set(target, [alias]);
}

interface CachedSearchEntry {
  label?: string;
  help?: string;
  group?: string;
  text: string;
}

// 按 schema 数组引用缓存投影字段与小写搜索索引；配置重载替换数组时自动失效回收。
const projectedFieldsCache = new WeakMap<readonly ConfigField[], readonly ConfigField[]>();

const searchTextCache = new WeakMap<readonly ConfigField[], Map<string, CachedSearchEntry>>();

export function fieldDomain(field: ConfigField): string {
  return planKeys.has(field.key) ? '注册与账号' : overridesMap.get(field.key) || field.group || '其他';
}

export function menuFor(name: string): string {
  if (menus[name]) return name;
  const domain = aliases[name] || name || '其他';
  return Object.keys(menus).find((menu) => menus[menu]!.includes(domain)) || domain;
}

function readProjectedFields(fields: readonly ConfigField[]): readonly ConfigField[] {
  let cached = projectedFieldsCache.get(fields);
  if (!cached) {
    const seen = new Set<string>();
    cached = fields
      .filter((field) => !field.hidden && !seen.has(field.key) && !!seen.add(field.key))
      .map((field) => ({ ...field, group: fieldDomain(field) }));
    projectedFieldsCache.set(fields, cached);
  }
  return cached;
}

export function projectedFields(fields: readonly ConfigField[]): ConfigField[] {
  return readProjectedFields(fields).slice();
}

export function orderedMenus(fields: readonly ConfigField[]): string[] {
  const available = [...new Set(readProjectedFields(fields).map((field) => menuFor(field.group)))];
  return [
    ...Object.keys(menus).filter((menu) => available.includes(menu)),
    ...available.filter((menu) => !menus[menu]),
  ];
}

export function domainsFor(menu: string, fields: readonly ConfigField[]): string[] {
  const available = [
    ...new Set(
      readProjectedFields(fields)
        .filter((field) => menuFor(field.group) === menu)
        .map((field) => field.group),
    ),
  ];
  return [
    ...(menus[menu] || []).filter((domain) => available.includes(domain)),
    ...available.filter((domain) => !(menus[menu] || []).includes(domain)),
  ];
}

export function schemaOptions(field?: ConfigField): ConfigOption[] {
  return (field?.options || []).flatMap((item) =>
    typeof item === 'string'
      ? [{ value: item, label: item }]
      : item && item.value != null
        ? [{ ...item, value: String(item.value), label: String(item.label ?? item.value) }]
        : [],
  );
}

export function registrationDriverValue(value: unknown): string {
  const current =
    String(value ?? 'roxy')
      .trim()
      .toLowerCase() || 'roxy';
  return (
    (
      { protocol: 'protocol_oss_2', protocol_oss: 'protocol_oss_2', roxy_oss: 'roxy' } as Record<
        string,
        string
      >
    )[current] || current
  );
}

export function subsectionFor(field: ConfigField, _fields: readonly ConfigField[]): string {
  const domain = fieldDomain(field),
    key = field.key;
  if (domain === '邮箱 / OTP') return emailConfigSectionForKey(key)[0]!;
  if (domain === '代理与网络') return proxyConfigSectionForKey(key)[0]!;
  if (domain === '接码平台') return smsConfigSectionForKey(key)[0]!;
  if (domain === 'CPA') return cpaConfigSectionForKey(key)[0]!;
  if (domain === 'Sub2API') return sub2apiConfigSectionForKey(key)[0]!;
  return '';
}

export function subsectionsFor(domain: string, fields: readonly ConfigField[]): string[] {
  const available = [
    ...new Set(
      readProjectedFields(fields)
        .filter((field) => field.group === domain)
        .map((field) => subsectionFor(field, fields)),
    ),
  ].filter(Boolean);
  const order = subsectionOrder[domain] || [];
  if (domain === '代理与网络') available.unshift('任务用池');
  return [
    ...order.filter((section) => available.includes(section)),
    ...available.filter((section) => !order.includes(section)),
  ];
}

export function destination(name: string, fields: readonly ConfigField[]): Destination {
  const menu = menuFor(name);
  const domain = menus[name] ? domainsFor(menu, fields)[0] || name : aliases[name] || name;
  return { menu, domain, section: subsectionsFor(domain, fields)[0] || '' };
}

export function fieldDestination(field: ConfigField, fields: readonly ConfigField[]): Destination {
  const domain = fieldDomain(field);
  return { menu: menuFor(domain), domain, section: subsectionFor(field, fields) };
}

export function searchText(field: ConfigField, fields: readonly ConfigField[]): string {
  let index = searchTextCache.get(fields);
  if (!index) {
    index = new Map();
    searchTextCache.set(fields, index);
  }
  const cached = index.get(field.key);
  if (cached && cached.label === field.label && cached.help === field.help && cached.group === field.group) {
    return cached.text;
  }
  const domain = fieldDomain(field);
  const text = [
    field.key,
    field.label,
    field.help,
    field.group,
    domain,
    menuFor(domain),
    subsectionFor(field, fields),
    ...(aliasesByDomain.get(domain) || []),
  ]
    .join(' ')
    .toLowerCase();
  index.set(field.key, { label: field.label, help: field.help, group: field.group, text });
  return text;
}

export function findDestination(
  query: string,
  fields: readonly ConfigField[],
  currentMenu = '',
): Destination | null {
  const needle = query.trim().toLowerCase();
  if (!needle) return null;
  const visible = readProjectedFields(fields);
  const exact = visible.find((field) => field.key.toLowerCase() === needle);
  if (exact) return fieldDestination(exact, fields);
  // 域名和菜单名优先于字段正文匹配；避免搜索 Sub2API/C2A 时先落到并发 worker。
  const domains = [...new Set(visible.map((field) => field.group))];
  const aliasTarget = Object.entries(aliases).find(([alias]) => alias.toLowerCase() === needle)?.[1];
  const exactDomain =
    domains.find((domain) => domain.toLowerCase() === needle) ||
    (aliasTarget && domains.includes(aliasTarget) ? aliasTarget : undefined);
  if (exactDomain)
    return {
      menu: menuFor(exactDomain),
      domain: exactDomain,
      section: subsectionsFor(exactDomain, fields)[0] || '',
    };
  const exactMenu = Object.keys(menus).find((menu) => menu.toLowerCase() === needle);
  if (exactMenu) return destination(exactMenu, fields);
  const matches = visible.filter((field) => searchText(field, fields).includes(needle));
  const hit = matches.find((field) => menuFor(field.group) === currentMenu) || matches[0];
  if (hit) return fieldDestination(hit, fields);
  const menu = orderedMenus(fields).find((name) => name.toLowerCase().includes(needle));
  return menu ? destination(menu, fields) : null;
}

export function visibleFields(
  owner: ConfigDraftOwner,
  current: Destination,
  searching: boolean,
): ConfigField[] {
  let fields = readProjectedFields(owner.fields.value).filter(
    (field) =>
      field.group === current.domain &&
      (!current.section || subsectionFor(field, owner.fields.value) === current.section),
  );
  if (current.domain === '代理与网络' && current.section === '代理来源' && !searching) {
    const source = String(owner.readField('PROXY_POOL_SOURCE') || '1024proxy');
    fields = fields.filter((field) => {
      if (field.key === 'PROXY_POOL') return source === 'manual';
      const provider = Object.keys(proxyPrefixes).find((key) => field.key.startsWith(proxyPrefixes[key]!));
      return !provider || source === provider;
    });
  }
  return fields.filter((field) => field.key !== 'CONCURRENCY_POLICY_REVISION');
}

export function settingGroups(
  domain: string,
  fields: ConfigField[],
): { title: string; fields: ConfigField[] }[] {
  if (domain === '注册与账号') return [{ title: '查询套餐', fields }];
  let definitions = sectionKeys[domain];
  if (domain === '定时任务')
    definitions = [
      ['ChatGPT AT 自动刷新', ['AT_']],
      ['Codex Token 自动刷新', ['CODEX_TOKEN_']],
      ['Sub2API 同步与异常巡检', ['SUB2API_']],
      ['C2A 异常巡检', ['C2A_MONITOR_']],
    ].map(([title, prefixes]) => [
      title as string,
      fields
        .filter((field) => (prefixes as string[]).some((prefix) => field.key.startsWith(prefix)))
        .map((field) => field.key),
    ]);
  if (!definitions) return [{ title: '', fields }];
  const seen = new Set(definitions.flatMap(([, keys]) => keys));
  return [
    ...definitions.map(([title, keys]) => ({
      title,
      fields: keys.flatMap((key) => fields.find((field) => field.key === key) || []),
    })),
    { title: '其他参数', fields: fields.filter((field) => !seen.has(field.key)) },
  ].filter((group) => group.fields.length);
}

export function navigationCategory(menu: string): string {
  return ['注册与账号', '邮箱与验证码'].includes(menu)
    ? '业务流程'
    : ['代理与网络', '浏览器', '服务集成'].includes(menu)
      ? '资源与服务'
      : '系统';
}
