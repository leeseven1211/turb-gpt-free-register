import { computed } from 'vue';
import type { ConfigDraftOwner, ConfigField as Field } from './contracts';
import type { Destination } from './navigation';

export interface ConfigSettingsPresentationInput {
  owner: ConfigDraftOwner;
  current: Destination;
  fields: Field[];
  groups: { title: string; fields: Field[] }[];
}

export function useConfigSettingsPresentation(props: ConfigSettingsPresentationInput) {
  const proxyPrimaryKeys = new Set([
    'PROXY_POOL_SOURCE',
    'PROXY_POOL_DEFAULT_COUNTRY',
    'PROXY_POOL',
    ...['PROXY_1024_', 'PROXY_711_'].flatMap((prefix) =>
      ['API_URL', 'PROTOCOL', 'SESSION_MINUTES'].map((key) => `${prefix}${key}`),
    ),
  ]);
  const proxyPrimary = computed(() => props.fields.filter((field) => proxyPrimaryKeys.has(field.key)));
  const proxyAdvanced = computed(() => props.fields.filter((field) => !proxyPrimaryKeys.has(field.key)));

  /** 判断字段是否归类为功能开关，兼容保留项与只读派生字段按参数项展示。 */
  function isSwitchField(field: Field, isLegacy = false): boolean {
    return field.type === 'bool' && !isLegacy && field.key !== 'ACCOUNT_CODEX_DRIVER';
  }

  /** 按开关与参数两类拆分字段列表，保持各自原有的相对顺序。 */
  function partitionFields(items: Field[], isLegacy = false) {
    const switches: Field[] = [];
    const inputs: Field[] = [];
    for (const item of items) {
      if (isSwitchField(item, isLegacy)) switches.push(item);
      else inputs.push(item);
    }
    return { switches, inputs };
  }

  const proxyPrimaryParts = computed(() => partitionFields(proxyPrimary.value));
  const proxyAdvancedParts = computed(() => partitionFields(proxyAdvanced.value));
  const groupSections = computed(() => {
    const legacy = props.current.domain === '代理与网络' && props.current.section === '高级兼容';
    return props.groups.map((group) => ({
      title: group.title,
      legacy,
      ...partitionFields(group.fields, legacy),
    }));
  });

  const tool = computed<'roxy' | 'proxy' | 'butler' | 'sentinel' | 'sub2api' | 'c2a' | 'concurrency' | null>(
    () => {
      if (props.current.domain === 'RoxyBrowser') return 'roxy';
      if (
        props.current.domain === '代理与网络' &&
        props.current.section === '代理来源' &&
        props.owner.readField('PROXY_POOL_SOURCE') !== 'manual'
      ) {
        return 'proxy';
      }
      if (props.current.domain === '邮箱 / OTP' && props.current.section === 'Email Butler') return 'butler';
      if (props.current.domain === '通用配置') return 'sentinel';
      if (props.current.domain === 'Sub2API') return 'sub2api';
      if (props.current.domain === 'C2A') return 'c2a';
      if (props.current.domain === '并发控制') return 'concurrency';
      return null;
    },
  );

  const poolRules = [
    ['注册与账号认证', '注册主链路的注册国家；账号认证沿用账号历史国家', '独占租约'],
    ['查询套餐', '业务国家顺序（逐国申请）', '按池用途策略复用'],
    ['查活', '账号历史国家；缺失时使用池默认国家', '认证链路保持同一线路'],
    [
      '刷新 AT',
      '优先使用独立的 AT 刷新国家；留空时跟随账号注册国家',
      '单次登录保持同线；网络故障换线重新登录',
    ],
    ['补密码 / 2FA / 换绑 / Codex', '账号历史国家；缺失时使用池默认国家', '独占租约'],
  ];

  return {
    proxyAdvanced,
    proxyPrimaryParts,
    proxyAdvancedParts,
    groupSections,
    tool,
    poolRules,
  };
}
