import { computed } from 'vue';
import type { ConfigOption } from './contracts';
import type { ConfigFieldProps, useConfigFieldValue } from './configFieldValue';
import { schemaOptions, registrationDriverValue } from './navigation';

// 模块级复用 ICU 地区名称实例与默认国家选项缓存，避免切组时重复构造。
let sharedRegionDisplayNames: Intl.DisplayNames | undefined;

const regionLabelCache = new Map<string, string>();

const defaultCountryOptionsCache = new Map<string, readonly ConfigOption[]>();

function resolveDefaultCountryLabel(code: string): string {
  const cached = regionLabelCache.get(code);
  if (cached !== undefined) return cached;
  let label: string;
  try {
    sharedRegionDisplayNames ??= new Intl.DisplayNames(['zh-CN'], { type: 'region' });
    label = `${sharedRegionDisplayNames.of(code) || code} · ${code}`;
  } catch {
    label = code;
  }
  regionLabelCache.set(code, label);
  return label;
}

function buildCountryOptions(
  codes: readonly string[],
  customNames?: Readonly<Record<string, string>>,
): ConfigOption[] {
  if (customNames && Object.keys(customNames).length > 0) {
    return codes.map((code) => {
      const name = customNames[code];
      return { value: code, label: name ? `${name} · ${code}` : resolveDefaultCountryLabel(code) };
    });
  }
  const cacheKey = codes.join(',');
  let cached = defaultCountryOptionsCache.get(cacheKey);
  if (!cached) {
    if (defaultCountryOptionsCache.size >= 16) defaultCountryOptionsCache.clear();
    cached = codes.map((code) => ({ value: code, label: resolveDefaultCountryLabel(code) }));
    defaultCountryOptionsCache.set(cacheKey, cached);
  }
  return cached as ConfigOption[];
}

export function useConfigFieldOptions(
  props: ConfigFieldProps,
  state: ReturnType<typeof useConfigFieldValue>,
) {
  const { value, readonly, countryList, multi } = state;

  const isCountry = computed(() => countryList.value && !!props.field.country_codes?.length);

  const singleCountry = computed(
    () =>
      ['PROXY_POOL_DEFAULT_COUNTRY', 'REGISTRATION_COUNTRY', 'ACCOUNT_AT_REFRESH_COUNTRY'].includes(
        props.field.key,
      ) && !!props.field.country_codes?.length,
  );

  const parsedSchemaOptions = computed(() => schemaOptions(props.field));

  const list = computed(() => {
    const separator = ['EMAIL_SOURCE', 'ROXY_RANDOM_OS_CHOICES'].includes(props.field.key)
      ? /[,\n]+/
      : isCountry.value || multi.value
        ? /[,\n\s]+/
        : /\n/;
    const raw = (Array.isArray(value.value) ? value.value : String(value.value ?? '').split(separator))
      .map((item) => item.trim())
      .filter(Boolean);
    const values = countryList.value ? [...new Set(raw.map((item) => item.toUpperCase()))] : raw;
    return props.field.key === 'EMAIL_SOURCE' && Array.isArray(props.field.options)
      ? values.filter((item) => parsedSchemaOptions.value.some((option) => option.value === item))
      : values;
  });

  const baseOptions = computed<ConfigOption[]>(() => {
    let result: ConfigOption[] =
      isCountry.value || singleCountry.value
        ? buildCountryOptions(props.field.country_codes || [], props.field.country_names)
        : parsedSchemaOptions.value;
    if (!result.length && props.field.csv_options)
      result = props.field.csv_options.map((item) => ({ value: item, label: item }));
    if (
      props.field.key === 'ACCOUNT_LIVE_CHECK_DRIVER' &&
      !props.owner.readField('ACCOUNT_LIVE_CHECK_BROWSER_ENABLED')
    ) {
      result = result.filter((item) => item.value !== 'browser_roxy' || item.disabled);
    }
    if (['ACCOUNT_AT_REFRESH_COUNTRY', 'PLAN_CHECK_COUNTRIES'].includes(props.field.key)) {
      result = [{ value: '', label: '跟随注册国家' }, ...result];
    }
    return result;
  });

  const selectValue = computed(() => {
    const current =
      props.field.key === 'REGISTRATION_DRIVER'
        ? registrationDriverValue(value.value)
        : String(value.value ?? '');
    return (
      baseOptions.value.find((item) => item.value.toLowerCase() === current.trim().toLowerCase())?.value ??
      current
    );
  });

  const options = computed<ConfigOption[]>(() => {
    const result = baseOptions.value;
    const current = selectValue.value;
    return !multi.value && !isCountry.value && current && !result.some((item) => item.value === current)
      ? [{ value: current, label: `当前配置（${current}）` }, ...result]
      : result;
  });

  const hasSelect = computed(() => singleCountry.value || !!props.field.options?.length);

  const searchableSingleSelect = computed(
    () =>
      !multi.value &&
      !isCountry.value &&
      hasSelect.value &&
      (singleCountry.value || options.value.length >= 5),
  );

  const isCountryPicker = computed(
    () =>
      isCountry.value ||
      singleCountry.value ||
      ['PROXY_1024_REGION', 'BROWSER_LOCALE_PROFILE'].includes(props.field.key),
  );

  const pickerDisabled = computed(
    () =>
      readonly.value ||
      (searchableSingleSelect.value &&
        (options.value.length <= 1 || options.value.every((item) => item.disabled))),
  );

  return {
    isCountry,
    singleCountry,
    parsedSchemaOptions,
    list,
    baseOptions,
    selectValue,
    options,
    hasSelect,
    searchableSingleSelect,
    isCountryPicker,
    pickerDisabled,
  };
}
