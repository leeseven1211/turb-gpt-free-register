import { computed } from 'vue';
import type { ConfigDraftOwner, ConfigField as Field, ConfigValue } from './contracts';
import type { ConfigActions } from './configActions';

export interface ConfigFieldProps {
  owner: ConfigDraftOwner;
  field: Field;
  actions?: ConfigActions;
  legacy?: boolean;
}

/** 字段读取和转换只使用原草稿 owner，控件不持有值副本。 */
export function useConfigFieldValue(props: ConfigFieldProps) {
  const value = computed(() => props.owner.readField(props.field.key));

  const id = computed(() => `config-field-${props.field.key}`);

  const error = computed(() => props.owner.fieldErrors[props.field.key] || '');

  const readonly = computed(
    () =>
      !!props.field.readonly ||
      props.field.editable === false ||
      (!!props.field.disable_enable && !value.value),
  );

  const countryList = computed(() =>
    ['PROXY_POOL_COUNTRIES', 'PLAN_CHECK_COUNTRIES', 'REGISTRATION_COUNTRY'].includes(props.field.key),
  );

  const multi = computed(
    () =>
      [
        'EMAIL_SOURCE',
        'ROXY_RANDOM_OS_CHOICES',
        'BROWSER_DATA_SAVER_AUTH_FLOWS',
        'BROWSER_DATA_SAVER_BLOCKED_RESOURCE_TYPES',
      ].includes(props.field.key) ||
      (props.field.type === 'list_str_multiline' &&
        !!(props.field.options?.length || props.field.csv_options?.length)),
  );

  const composite = computed(() => {
    const saved = props.owner.readComposite(props.field.key);
    if (saved) return saved;
    if (props.field.key === 'PROXY_POOL_WAIT_TIMEOUT') {
      return {
        mode: Number(value.value) > 0 ? 'timed' : 'continuous',
        raw: Number(value.value) > 0 ? String(value.value) : '',
      };
    }
    return {
      mode: String(value.value ?? '').trim() ? 'limited' : 'unlimited',
      raw: String(value.value ?? ''),
    };
  });

  const compositeActive = computed(() => ['timed', 'limited'].includes(composite.value.mode));

  const status = computed(() =>
    props.owner.isDirty(props.field.key)
      ? props.field.secret && props.owner.secretDraft(props.field.key).mode === 'clear'
        ? '待清除'
        : '待保存'
      : props.field.invalid_env
        ? '配置值无效，未生效'
        : props.field.secret
          ? props.field.configured
            ? '密钥已配置'
            : '未配置'
          : props.field.restart
            ? '已配置 · 需重启'
            : '',
  );

  const statusTone = computed(() => {
    if (props.owner.isDirty(props.field.key)) {
      return props.field.secret && props.owner.secretDraft(props.field.key).mode === 'clear'
        ? 'is-clear'
        : 'is-pending';
    }
    if (props.field.invalid_env) return 'is-error';
    if (props.field.secret) return props.field.configured ? 'is-configured' : 'is-unconfigured';
    if (props.field.restart) return 'is-restart';
    return '';
  });

  const accountCodex = computed(() => props.field.key === 'ACCOUNT_CODEX_DRIVER');

  const isSwitch = computed(() => props.field.type === 'bool' && !props.legacy && !accountCodex.value);

  function setCompositeMode(mode: string) {
    props.owner.setComposite(props.field.key, {
      mode,
      raw:
        composite.value.raw ||
        (['timed', 'limited'].includes(mode) ? (props.field.key === 'SMS_MAX_PRICE' ? '0.1' : '60') : ''),
    });
  }

  function set(next: ConfigValue) {
    props.owner.setField(props.field.key, next);
    if (props.field.key === 'CODEX_OAUTH_DRIVER' && props.owner.field('ACCOUNT_CODEX_DRIVER')) {
      props.owner.setField('ACCOUNT_CODEX_DRIVER', next);
    }
  }

  function input(event: Event) {
    const element = event.target as HTMLInputElement;
    const type = props.field.type;
    if (type === 'bool') set(element.checked);
    else if (type === 'list_str_multiline') {
      const lines = element.value
        .split(countryList.value ? /[,\n\s]+/ : /\n/)
        .map((line) => line.trim())
        .filter(Boolean);
      set(countryList.value ? [...new Set(lines.map((line) => line.toUpperCase()))] : lines);
    } else if (type === 'int' || type === 'float') {
      set(
        props.field.group === '并发控制'
          ? element.value
          : element.value === ''
            ? null
            : Number(element.value),
      );
    } else set(element.value);
  }

  function normalizeText(event: Event) {
    if (props.field.type !== 'str' || props.field.secret) return;
    const text = (event.target as HTMLInputElement).value.trim();
    set(
      ['', '-', '—', '无', '空', 'none', 'null', 'n/a', 'na', '未设置', '未配置'].includes(text.toLowerCase())
        ? ''
        : text,
    );
  }

  function setList(values: string[]) {
    set(
      ['EMAIL_SOURCE', 'ROXY_RANDOM_OS_CHOICES', 'REGISTRATION_COUNTRY'].includes(props.field.key)
        ? values.join(',')
        : values,
    );
  }

  return {
    value,
    id,
    error,
    readonly,
    countryList,
    multi,
    composite,
    compositeActive,
    status,
    statusTone,
    accountCodex,
    isSwitch,
    setCompositeMode,
    set,
    input,
    normalizeText,
    setList,
  };
}
