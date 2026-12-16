import { asAccountRecord, formatPlanTime, type AccountRecord } from './accountFilterLabels';
import {
  accountCountryPromotionBest,
  accountCountryPromotionDetail,
  accountPromotionGroupLabel,
  accountPromotionTone,
  type CountryPromotionDisplay,
} from './accountPromotionDisplay';

export type AccountDetailTone = 'neutral' | 'info' | 'success' | 'warning' | 'danger';

export interface AccountDetailStateItem {
  label: string;
  value: string;
  tone: AccountDetailTone;
  detail?: string;
}

export interface AccountDetailNoteItem {
  label: string;
  text?: string;
  paragraphs?: string[];
  copyImportId?: string;
}

export interface AccountDetailSection {
  title: string;
  copy?: string;
  items: AccountDetailStateItem[];
  notes?: AccountDetailNoteItem[];
}

export function detailState(
  label: string,
  value: unknown,
  tone: AccountDetailTone = 'neutral',
  detail = '',
): AccountDetailStateItem {
  return {
    label,
    value: value ? String(value) : '-',
    tone,
    ...(detail ? { detail: String(detail) } : {}),
  };
}

export function buildRoxyProfileState(row: object): AccountDetailStateItem {
  const r = asAccountRecord(row);
  const profileName = String(r.roxy_profile_name ?? '').trim();
  const profileId = String(r.roxy_profile_id ?? '').trim();
  return detailState(
    'Roxy Profile 窗口名称',
    profileName || '未记录',
    profileName ? 'info' : 'neutral',
    profileId ? `Profile ID: ${profileId}` : '',
  );
}

export function buildTeamMembershipsSection(r: AccountRecord): AccountDetailSection | null {
  const list = Array.isArray(r.team_memberships)
    ? (r.team_memberships as AccountRecord[]).filter(Boolean)
    : [];
  if (!list.length) return null;
  const roleLabels: Record<string, string> = {
    owner: '所有者',
    admin: '管理员',
    member: '成员',
    unknown: '待核验',
  };
  const stateLabels: Record<string, string> = {
    joined: '已加入',
    invited: '待接受',
    joining: '入组中',
    left: '已离开',
    removed: '已移除',
    unconfirmed: '待确认',
  };
  const conflict = list.length > 1;
  const items = list.map((item) => {
    const name = String(
      item.display_name ||
        item.workspace_name ||
        item.name ||
        item.workspace_id ||
        `#${String(item.team_id)}`,
    );
    const roleKey = String(item.role ?? '').toLowerCase();
    const stateKey = String(item.membership_state ?? '').toLowerCase();
    const roleLabel = roleLabels[roleKey] || String(item.role ?? '待核验');
    const stateLabel = stateLabels[stateKey] || String(item.membership_state ?? '未知');
    const tone: AccountDetailTone =
      stateKey === 'joined'
        ? 'success'
        : stateKey === 'invited' || stateKey === 'joining'
          ? 'warning'
          : 'neutral';
    const detail = [
      `Team #${String(item.team_id)}`,
      item.workspace_id ? `工作区 ${String(item.workspace_id)}` : '',
    ]
      .filter(Boolean)
      .join(' · ');
    return detailState(name, `${roleLabel} · ${stateLabel}`, tone, detail);
  });
  return {
    title: `所属 Team 工作区${conflict ? '（归属冲突）' : ''}`,
    ...(conflict ? { copy: '检测到该账号在本地存在多条 Team 归属记录，请核对后再发起新的加入操作。' } : {}),
    items,
  };
}

export function buildFingerprintSection(r: AccountRecord): AccountDetailSection {
  const fingerprint =
    r.fingerprint_summary && typeof r.fingerprint_summary === 'object'
      ? (r.fingerprint_summary as AccountRecord)
      : {};
  const sourceLabels: Record<string, string> = {
    protocol: '协议认证',
    roxy: 'RoxyBrowser',
    browser: '浏览器',
    unknown: '未知来源',
  };
  const source =
    sourceLabels[String(fingerprint.source ?? '').toLowerCase()] || String(fingerprint.source ?? '未记录');
  const dpr =
    fingerprint.device_pixel_ratio == null ? '未记录' : `${String(fingerprint.device_pixel_ratio)}x`;
  const hasFingerprint = Object.keys(fingerprint).length > 0;
  return {
    title: '最近认证指纹',
    copy: '只展示最近一次认证观测的安全摘要，不代表注册时永久固定的浏览器环境。',
    items: [
      detailState('来源', hasFingerprint ? source : '未记录', hasFingerprint ? 'info' : 'neutral'),
      detailState(
        'Profile 摘要',
        fingerprint.profile_ref || '未记录',
        fingerprint.profile_ref ? 'info' : 'neutral',
      ),
      buildRoxyProfileState(r),
      detailState('浏览器 / 系统', fingerprint.browser || '未记录'),
      detailState('屏幕 / DPR', fingerprint.screen ? `${String(fingerprint.screen)} / ${dpr}` : '未记录'),
      detailState('语言', fingerprint.language || '未记录'),
      detailState('时区', fingerprint.timezone || '未记录'),
      detailState('观测国家', fingerprint.geo_country || '未记录'),
      detailState('硬件摘要', fingerprint.hardware || '未记录'),
      detailState('观测时间', fingerprint.observed_at ? formatPlanTime(fingerprint.observed_at) : '未记录'),
    ],
  };
}

export function buildCountryDetailItems(
  r: AccountRecord,
  displays: readonly CountryPromotionDisplay[],
): AccountDetailStateItem[] {
  const results = Array.isArray(r.plan_check_country_results)
    ? (r.plan_check_country_results as AccountRecord[])
    : [];
  const resultByCountry = new Map(
    results
      .filter((item) => item && String(item.country ?? '').trim())
      .map((item) => [String(item.country).trim().toUpperCase(), item]),
  );
  const statusLabels: Record<string, string> = {
    queued: '排队中',
    running: '查询中',
    success: '已完成',
    failed: '失败',
    cancelled: '已取消',
  };
  const success = [...resultByCountry.values()].filter(
    (item) => String(item.status ?? '').toLowerCase() === 'success',
  ).length;
  const total = resultByCountry.size;
  const failed = [...resultByCountry.values()].filter((item) =>
    ['failed', 'cancelled'].includes(String(item.status ?? '').toLowerCase()),
  ).length;
  const active = [...resultByCountry.values()].some((item) =>
    ['queued', 'running'].includes(String(item.status ?? '').toLowerCase()),
  );
  const overallStatus = String(r.plan_check_status ?? '').toLowerCase();
  const overallAborted = ['failed', 'cancelled'].includes(overallStatus) && active;
  const allFailed = total > 0 && success === 0 && failed >= total;
  const partial =
    !allFailed && ((success > 0 && failed > 0) || (r.plan_check_partial === true && success > 0));
  const state = allFailed
    ? ' · 全部失败'
    : overallAborted
      ? ` · ${overallStatus === 'cancelled' ? '已取消' : '查询中断'}`
      : partial
        ? ' · 部分失败'
        : active
          ? ' · 查询中'
          : '';
  const summary = total ? `${success}/${total} 个国家成功${state}` : '未记录国家结果';

  const countryItems = displays.map((display) => {
    const entry = resultByCountry.get(display.country);
    const best = accountCountryPromotionBest(display);
    const status = String(entry?.status ?? '').toLowerCase();
    const statusText =
      display.stale && ['queued', 'running'].includes(overallStatus)
        ? overallStatus === 'queued'
          ? '新任务排队中'
          : '新任务正在执行'
        : overallAborted && ['queued', 'running'].includes(status)
          ? overallStatus === 'cancelled'
            ? '已取消'
            : '查询中断'
          : statusLabels[status] || '查询结果记录缺失';
    const context = [statusText, accountCountryPromotionDetail(display)].filter(Boolean).join('；');
    return detailState(
      `${display.country} 优惠`,
      accountPromotionGroupLabel({ plan: best.plan, items: [best], lead: best }),
      accountPromotionTone(best),
      context,
    );
  });
  return [
    ...countryItems,
    detailState(
      '多国套餐检查',
      summary,
      allFailed || overallAborted ? 'danger' : partial || active ? 'warning' : 'success',
      r.plan_checked_at ? `检查于 ${formatPlanTime(r.plan_checked_at)}` : '',
    ),
  ];
}
