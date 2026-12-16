import {
  accountFacetLabel,
  accountIsDeactivated,
  asAccountRecord,
  formatPlanTime,
} from './accountFilterLabels';
import { accountCountryPromotionDisplays } from './accountPromotionResults';
import {
  accountPromotionDisplay,
  accountPromotionGroupDetail,
  accountPromotionGroupLabel,
  accountPromotionGroups,
  accountPromotionTone,
  promotionPlanLabel,
} from './accountPromotionDisplay';
import {
  accountCodexDisplay,
  accountPasswordAuthDisplay,
  liveCheckHttpStatus,
  tokenDisplayState,
  tokenVerificationHttpStatus,
} from './accountStatusPresentation';
import {
  buildCountryDetailItems,
  buildFingerprintSection,
  buildRoxyProfileState,
  buildTeamMembershipsSection,
  detailState,
  type AccountDetailNoteItem,
  type AccountDetailSection,
  type AccountDetailStateItem,
  type AccountDetailTone,
} from './accountDetailSections';

export type { AccountDetailNoteItem, AccountDetailSection, AccountDetailStateItem, AccountDetailTone };
export { buildRoxyProfileState };

export const defaultAccountDetailPresentation = {
  buildSections: buildAccountDetailSections,
  sourceLabel: (value: unknown) => accountFacetLabel('source', value),
};

function authMethodLabel(value: unknown): string {
  const labels: Record<string, string> = {
    password: '密码登录',
    email_otp: '邮箱 OTP',
    token: 'Token',
    protocol: '协议认证',
    browser: '浏览器认证',
  };
  const key = String(value ?? '').toLowerCase();
  return labels[key] || String(value ?? '') || '未记录';
}

export function buildAccountDetailSections(
  row: object,
  sourceLabel: (value: unknown) => string = defaultAccountDetailPresentation.sourceLabel,
): AccountDetailSection[] {
  const r = asAccountRecord(row);
  const liveHttpStatus = liveCheckHttpStatus(r);
  const liveHttpLabel = liveHttpStatus ? ` (HTTP ${liveHttpStatus})` : '';
  const tokenDisplay = tokenDisplayState(r);
  const tokenHttp = tokenVerificationHttpStatus(r);
  const tokenStateLabels: Record<string, string> = {
    missing: '无 Token',
    normal: 'Token 正常',
    unverified: 'Token 待验证',
    expired: 'Token 已过期',
    invalid: `Token 已失效${tokenHttp ? ` (HTTP ${tokenHttp})` : ''}`,
  };
  const tokenState = tokenStateLabels[tokenDisplay.key] || tokenDisplay.label;
  const tokenTone: AccountDetailTone =
    tokenDisplay.key === 'normal'
      ? 'success'
      : tokenDisplay.key === 'unverified'
        ? 'warning'
        : tokenDisplay.key === 'missing'
          ? 'neutral'
          : 'danger';
  const liveState =
    r.live_check_status === 'live'
      ? '上次查活通过'
      : r.live_check_status === 'failed'
        ? `查活失败${liveHttpLabel}`
        : r.live_check_status === 'running'
          ? '查活中'
          : '未查活';
  const liveTone: AccountDetailTone =
    r.live_check_status === 'live'
      ? 'success'
      : r.live_check_status === 'failed'
        ? 'danger'
        : r.live_check_status === 'running'
          ? 'warning'
          : 'neutral';
  const manualImport =
    String(r.email_source ?? '')
      .trim()
      .toLowerCase() === 'manual_import';
  const plan = String(r.current_plan_type || r.plan_type || '未查询');
  const promotionDisplay = accountPromotionDisplay(r);
  const countryDisplays = accountCountryPromotionDisplays(r);
  const codex = accountCodexDisplay(r);
  const codexTone: AccountDetailTone =
    ({ ok: 'success', fail: 'danger', run: 'warning' } as Record<string, AccountDetailTone>)[codex.style] ||
    'neutral';
  const liveDetail = [
    r.live_checked_at ? `检查于 ${formatPlanTime(r.live_checked_at)}` : '',
    r.live_check_status === 'failed' ? String(r.live_check_error ?? '') : '',
  ]
    .filter(Boolean)
    .join('；');
  const authFallback =
    r.last_auth_fallback_used === true
      ? '已使用回退'
      : r.last_auth_fallback_used === false
        ? '未使用回退'
        : '未记录';
  const authFallbackTone: AccountDetailTone =
    r.last_auth_fallback_used === true
      ? 'warning'
      : r.last_auth_fallback_used === false
        ? 'success'
        : 'neutral';
  const passwordAuth = accountPasswordAuthDisplay(r);
  const note = String(r.note ?? '').trim();
  const teamSection = buildTeamMembershipsSection(r);

  return [
    {
      title: '账号与注册',
      items: [
        detailState('账号 ID', `#${String(r.id ?? '')}`, 'info'),
        detailState('邮箱来源', sourceLabel(r.email_source) || '未知'),
        detailState('姓名', r.user_name || '未设置'),
        detailState(
          '注册出口国家',
          r.registration_proxy_region || '未记录',
          r.registration_proxy_region ? 'info' : 'neutral',
        ),
        detailState('注册代理', r.registration_proxy_provider || '未记录'),
        detailState(
          manualImport ? '导入时间' : '注册时间',
          formatPlanTime(manualImport ? r.manual_imported_at || r.created_at : r.created_at) || '-',
        ),
      ],
      ...(note ? { notes: [{ label: '备注', text: note }] } : {}),
    },
    {
      title: '健康与安全',
      copy: '本地保存不代表远端已接受。远端密码结果是最近一次有记录的认证结果，不代表当前密码或登录态仍有效。',
      items: [
        detailState(
          '访问 Token',
          tokenState,
          tokenTone,
          r.token_expires_at
            ? `${tokenDisplay.key === 'invalid' ? 'JWT 标称到期' : '到期'} ${formatPlanTime(r.token_expires_at)}`
            : '',
        ),
        detailState('最近查活', liveState, liveTone, liveDetail),
        ...(accountIsDeactivated(r)
          ? [detailState('账号状态', '已废号', 'danger', String(r.account_status_reason ?? ''))]
          : []),
        detailState(
          '邮箱状态',
          r.email_invalid === true ? '邮箱失效' : '未标记失效',
          r.email_invalid === true ? 'danger' : 'neutral',
          r.email_invalid === true
            ? [
                r.email_invalid_reason,
                r.email_invalid_at ? `标记于 ${formatPlanTime(r.email_invalid_at)}` : '',
              ]
                .filter(Boolean)
                .join('；')
            : '未标记不代表已验证邮箱可用',
        ),
        detailState(
          '账号密码（本地）',
          manualImport ? '已导入密码' : r.has_account_password ? '本地已保存' : '本地未保存',
          manualImport || r.has_account_password ? 'info' : 'neutral',
        ),
        detailState('最近远端密码结果', passwordAuth.label, passwordAuth.tone),
        detailState(
          'Authenticator 2FA',
          manualImport ? '已导入 2FA' : r.totp_enabled ? '已启用' : '未启用',
          manualImport ? 'info' : r.totp_enabled ? 'success' : 'neutral',
        ),
        detailState('最近认证方式', authMethodLabel(r.last_auth_method)),
        detailState('认证回退', authFallback, authFallbackTone),
        detailState('归档状态', r.archived ? '已归档' : '活跃', r.archived ? 'neutral' : 'success'),
      ],
      ...(manualImport
        ? {
            notes: [
              {
                label: '手动导入凭据',
                copyImportId: String(r.id ?? ''),
                paragraphs:
                  tokenDisplay.key === 'missing' ? ['此账号尚无访问令牌（AT），当前无法在 Turb 刷新。'] : [],
              },
            ],
          }
        : {}),
    },
    ...(teamSection ? [teamSection] : []),
    buildFingerprintSection(r),
    {
      title: '套餐与授权',
      items: [
        detailState(
          '当前套餐',
          plan,
          plan.toLowerCase() === 'free' ? 'info' : 'success',
          r.plan_checked_at ? `检查于 ${formatPlanTime(r.plan_checked_at)}` : '',
        ),
        ...(countryDisplays.length
          ? buildCountryDetailItems(r, countryDisplays)
          : accountPromotionGroups(promotionDisplay.items).map((group) =>
              detailState(
                `${promotionPlanLabel(group.plan)} 优惠`,
                accountPromotionGroupLabel(group),
                accountPromotionTone(group.lead),
                accountPromotionGroupDetail(group, promotionDisplay.context),
              ),
            )),
        detailState('Codex', codex.label === '-' ? '未授权' : codex.label, codexTone, codex.secondaryTitle),
        detailState('套餐检查', r.plan_checked_at ? formatPlanTime(r.plan_checked_at) : '未检查'),
      ],
    },
  ];
}
