import { asAccountRecord, type AccountRecord } from './accountFilterLabels';
import type { PromotionItem } from './accountPromotionResults';

export function accountPromotionPaymentMethods(item: PromotionItem): string[] {
  // 支付方式必须属于该套餐活动，不能按国家推断或借用 Go 的结账结果。
  const methods = Array.isArray(item.payment_method_types) ? item.payment_method_types : [];
  const labels: Record<string, string> = { card: '银行卡', link: 'Link', upi: 'UPI' };
  return [
    ...new Set(
      methods
        .filter((value): value is string => typeof value === 'string')
        .map((value) => value.trim().toLowerCase())
        .filter(
          (value) =>
            /^[a-z][a-z0-9_-]{0,63}$/.test(value) &&
            !/^(?:cs_(?:live|test)|oaics|(?:pk|sk)_(?:live|test))(?:_|$)/.test(value) &&
            !value.includes('secret'),
        )
        .map((method) => (Object.hasOwn(labels, method) ? labels[method]! : method)),
    ),
  ];
}

export function accountPromotionCheckoutStatus(item: PromotionItem): string {
  const country = String(item.country ?? '')
    .trim()
    .toUpperCase();
  const checkoutCountry = String(item.checkout_country ?? '')
    .trim()
    .toUpperCase();
  if (country && checkoutCountry && country !== checkoutCountry) return 'mismatched';
  const status = String(item.checkout_status ?? '').toLowerCase();
  return ['success', 'failed', 'skipped'].includes(status) ? status : '';
}

export function accountPromotionCheckoutAmount(item: PromotionItem): string {
  const amount = item.checkout_amount_due_minor;
  const exponent = item.checkout_currency_exponent;
  const currency =
    typeof item.checkout_currency === 'string' ? item.checkout_currency.trim().toUpperCase() : '';
  if (
    typeof amount !== 'number' ||
    !Number.isSafeInteger(amount) ||
    amount < 0 ||
    typeof exponent !== 'number' ||
    !Number.isInteger(exponent) ||
    exponent < 0 ||
    exponent > 3 ||
    !/^[A-Z]{3}$/.test(currency)
  )
    return '';
  const digits = String(amount).padStart(exponent + 1, '0');
  const value = exponent
    ? `${digits.slice(0, -exponent)}.${digits.slice(-exponent)}`.replace(/\.?0+$/, '')
    : digits;
  return `${value} ${currency}`;
}

export function accountPromotionCheckoutError(item: PromotionItem): string {
  const error = typeof item.checkout_error === 'string' ? item.checkout_error : '';
  return error
    .replace(/https?:\/\/[^\s；，]+/gi, '[链接已隐藏]')
    .replace(/\b(?:cs_(?:live|test)|oaics|(?:pk|sk)_(?:live|test))_[a-z0-9_-]+\b/gi, '[结账标识已隐藏]')
    .replace(/\b[^\s；，]*secret[^\s；，]*\b/gi, '[凭据已隐藏]')
    .slice(0, 240)
    .trim();
}

export function accountPromotionCheckoutDetail(item: PromotionItem): string[] {
  const status = accountPromotionCheckoutStatus(item);
  if (status === 'failed' || status === 'skipped') {
    const error = accountPromotionCheckoutError(item);
    const httpStatus = item.checkout_http_status;
    const http =
      typeof httpStatus === 'number' && Number.isInteger(httpStatus) && httpStatus >= 100 && httpStatus <= 599
        ? `HTTP ${httpStatus}`
        : '';
    return [status === 'failed' ? '支付方式查询失败' : '支付方式待查询', error || http].filter(Boolean);
  }
  if (status === 'mismatched') return ['支付方式: 待查询'];
  const methods = accountPromotionPaymentMethods(item);
  const amount = status === 'success' ? accountPromotionCheckoutAmount(item) : '';
  const type = String(item.session_type ?? '').toLowerCase();
  const session = status === 'success' && ['cs_live', 'oaics'].includes(type) ? type : '';
  return [
    amount ? `实际应付: ${amount}` : '',
    session ? `结账会话: ${session}` : '',
    `支付方式: ${methods.join(' ') || (status === 'success' ? '未返回' : '待查询')}`,
  ].filter(Boolean);
}

export function accountCountryTaskSummaryData(r: AccountRecord) {
  const countries = Array.isArray(r.plan_check_countries)
    ? r.plan_check_countries
        .map((value) =>
          String(value ?? '')
            .trim()
            .toUpperCase(),
        )
        .filter(Boolean)
    : [];
  const totalRaw = r.country_total_count;
  const successRaw = r.country_success_count;
  const totalIsNumber = typeof totalRaw === 'number' && Number.isFinite(totalRaw) && totalRaw > 0;
  const successIsNumber = typeof successRaw === 'number' && Number.isFinite(successRaw) && successRaw >= 0;
  const failedCountries = Array.isArray(r.failed_countries)
    ? r.failed_countries
        .map((value) => (typeof value === 'object' && value ? (value as AccountRecord).country : value))
        .map((value) =>
          String(value ?? '')
            .trim()
            .toUpperCase(),
        )
        .filter(Boolean)
    : [];
  if (!totalIsNumber && !countries.length) return null;
  return {
    countries,
    total: totalIsNumber ? totalRaw : countries.length,
    success: successIsNumber ? successRaw : 0,
    failedCountries,
  };
}

export function accountCountryTaskState(row: object, overallTaskStatus = '') {
  const r = asAccountRecord(row);
  if (Array.isArray(r.plan_check_countries) && r.plan_check_countries.length === 0) return null;
  const results = Array.isArray(r.plan_check_country_results)
    ? (r.plan_check_country_results as AccountRecord[]).filter(
        (item) => item && String(item.country ?? '').trim(),
      )
    : [];
  const summaryData = accountCountryTaskSummaryData(r);
  if (!results.length && !summaryData) return null;
  const success = results.length
    ? results.filter((item) => String(item.status ?? '').toLowerCase() === 'success').length
    : summaryData!.success;
  const total = results.length ? results.length : summaryData!.total;
  const failed = results.length
    ? results.filter((item) => ['failed', 'cancelled'].includes(String(item.status ?? '').toLowerCase()))
        .length
    : summaryData!.failedCountries.length;
  const overall = String(overallTaskStatus ?? '').toLowerCase();
  const active =
    results.some((item) => ['queued', 'running'].includes(String(item.status ?? '').toLowerCase())) ||
    ['queued', 'running'].includes(overall);
  const allFailed = total > 0 && success === 0 && failed >= total;
  const interrupted = ['failed', 'cancelled'].includes(overall) && active;
  const state = allFailed
    ? '全部失败'
    : interrupted
      ? overall === 'cancelled'
        ? '已取消'
        : '查询中断'
      : failed && success
        ? '部分失败'
        : active
          ? '查询中'
          : '';
  const failedText =
    !results.length && summaryData?.failedCountries.length
      ? `失败国家：${summaryData.failedCountries.join('、')}`
      : '';
  return { state, failedText };
}
