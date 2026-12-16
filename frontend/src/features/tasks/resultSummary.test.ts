import { describe, expect, it } from 'vitest';
import type { OperationTask, TaskDiagnostic } from '../../api/tasks';
import { labels, resultDetails } from './presentation';
import { taskCompletionLabels, taskResultDetails, taskResultSummary } from './resultSummary';

const task = (
  task_type: string,
  result_summary: Record<string, unknown> = {},
  patch: Partial<OperationTask> = {},
): OperationTask => ({ id: 1, task_type, status: 'success', result_summary, ...patch });
const visible = (value: ReturnType<typeof taskResultSummary>) => value.label + (value.secondary || '');
const cleanDiagnostic = (): TaskDiagnostic => ({
  schema_version: 1,
  catalog_version: 1,
  origin: 'structured',
  scope: {
    task_type: 'registration',
    task_id: '1',
    run_id: '1',
    run_uuid: null,
    execution_id: null,
    attempt_id: null,
  },
  basis: {
    source_token: 'fixture',
    terminal_status: 'success',
    execution_id: null,
    completed_at: null,
    evidence_tokens: [],
  },
  primary: null,
  last_success: null,
  last_observed_stage: null,
  actions: [],
  related_causes: [],
  issues: [],
  aggregate: null,
});

describe('任务列表语义短摘要', () => {
  it('Sub2API 扫描只以成功终态显示完成，旧 ok 不覆盖未支持或失败状态', () => {
    expect(taskResultSummary(task('sub2api_scan', { ok: true }, { status: 'unsupported' }))).toEqual({
      label: '扫描未完成',
      tone: 'warning',
    });
    expect(taskResultSummary(task('sub2api_scan', { ok: true }, { status: 'failed' }))).toEqual({
      label: '执行异常',
      tone: 'danger',
    });
    expect(taskResultSummary(task('sub2api_scan', { ok: false }, { status: 'success' }))).toEqual({
      label: '成功',
      tone: 'success',
    });
  });
  it('C2A 扫描完成不代表子任务修复完成', () => {
    expect(taskResultSummary(task('c2a_scan', { ok: true, refresh_queued: 2, sync_queued: 3 }))).toEqual({
      label: '异常扫描完成',
      tone: 'success',
    });
    expect(taskResultSummary(task('c2a_scan', { ok: true }, { status: 'unsupported' }))).toEqual({
      label: '扫描未完成',
      tone: 'warning',
    });
  });
  it('为所有登记任务类型及未知类型提供十字以内的结果和终态兜底', () => {
    for (const type of Object.keys(labels.task_type)) expect(taskCompletionLabels[type]).toBeTruthy();
    for (const type of [...Object.keys(taskCompletionLabels), 'future_task_type']) {
      for (const status of [
        'queued',
        'running',
        'waiting',
        'settling',
        'stopping',
        'cancelled',
        'stopped',
        'interrupted',
        'failed',
        'success',
        'partial_success',
        'request_unknown',
        '',
      ]) {
        const value = taskResultSummary(task(type, {}, { status }));
        expect([...visible(value)].length, `${type}/${status}: ${visible(value)}`).toBeLessThanOrEqual(10);
        expect(visible(value)).not.toMatch(/undefined|\{|\.\.\.|…/);
      }
    }
    expect(taskResultSummary(task('future_task_type', {}, { status: '' })).label).toBe('结果未记录');
    expect(
      taskResultSummary(
        task('token_refresh', {}, { status: 'failed', error_message: '401 Unauthorized' }),
        '凭证失效',
      ).label,
    ).toBe('凭证失效');
  });

  it('保留授权、换绑、令牌刷新、上传的独立成果与后续异常', () => {
    const values = [
      taskResultSummary(task('codex_retry', { ok: true, sub2api_sync: { status: 'failed' } })),
      taskResultSummary(task('codex_retry', { ok: true, sub2api_sync: { status: 'cancelled' } })),
      taskResultSummary(task('codex_retry', { ok: true, sub2api_sync: { status: 'success' } })),
      taskResultSummary(task('codex_retry', { ok: true, credential_confirmed: true })),
      taskResultSummary(
        task('email_change', { email_change_confirmed: true, post_change_live_check: { accepted: false } }),
      ),
      taskResultSummary(
        task('email_change', { email_change_confirmed: true, post_change_live_check: { accepted: true } }),
      ),
      taskResultSummary(task('codex_token_refresh', { ok: true, sub2_sync: 'failed' })),
      taskResultSummary(task('sub2api_manual_upload', { uploaded: true, ok: false }, { status: 'failed' })),
    ];
    expect(values.map(visible)).toEqual([
      '授权成功同步失败',
      '授权成功同步已停止',
      '授权成功同步已完成',
      '成功',
      '邮箱已换绑刷新待处理',
      '邮箱已换绑刷新已排队',
      '令牌已刷新同步失败',
      '上传已完成回写待确认',
    ]);
    for (const value of values) expect([...visible(value)].length).toBeLessThanOrEqual(10);
  });

  it('套餐保留部分失败和历史快照，完整国家与优惠信息仍由详情提供', () => {
    const value = task('plan_check', {
      current_plan_type: 'free',
      plan_check_country_results: [
        {
          country: 'JP',
          status: 'success',
          result: { account_promotions: [{ plan: 'plus', kind: 'discount', discount_percentage: 50 }] },
        },
        {
          country: 'VN',
          status: 'failed',
          last_success_at: '2026-11-01',
          error: 'HTTP 429',
          result: { account_promotions: [{ plan: 'plus', kind: 'free_trial' }] },
        },
      ],
    });
    expect(taskResultSummary(value)).toEqual({ label: '部分失败', secondary: '含历史数据', tone: 'warning' });
    expect(resultDetails(value)).toContain('VN');
    expect(resultDetails(value)).toContain('HTTP 429');
    expect(resultDetails(value)).toContain('上次成功查询');
    const countries = value.result_summary!.plan_check_country_results as unknown[];
    const failed = task(
      'plan_check',
      { current_plan_type: 'free', plan_check_country_results: [countries[1]] },
      { status: 'failed' },
    );
    expect(visible(taskResultSummary(failed))).toBe('查询失败含历史数据');
    const disabled = {
      ...value,
      result_summary: {
        ...value.result_summary,
        plan_check_countries: [],
        plan_check_partial: true,
        account_promotions: [
          { plan: 'go', kind: 'none' },
          { plan: 'plus', kind: 'none' },
        ],
      },
    };
    expect(visible(taskResultSummary(disabled))).toBe('免费套餐无优惠');
  });

  it('Team 免费试用在十字套餐摘要中保留套餐名，旧 Go/Plus 无优惠含义不变', () => {
    const value = task('plan_check', {
      current_plan_type: 'free',
      account_promotions: [
        { plan: 'go', kind: 'none' },
        { plan: 'plus', kind: 'none' },
        { plan: 'team', kind: 'free_trial', campaign_id: 'team-1-month-free' },
      ],
    });
    expect(taskResultSummary(value)).toEqual({ label: '免费套餐', secondary: 'Team试用', tone: 'success' });
    expect([...visible(taskResultSummary(value))].length).toBeLessThanOrEqual(10);
    const old = task('plan_check', {
      current_plan_type: 'free',
      account_promotions: [
        { plan: 'go', kind: 'none' },
        { plan: 'plus', kind: 'none' },
      ],
    });
    expect(visible(taskResultSummary(old))).toBe('免费套餐无优惠');
  });

  it('套餐优惠摘要不截断外部套餐名称，未知优惠不说成无优惠', () => {
    for (const plan of ['free', 'plus', 'enterprise', 'future-super-long-plan-name']) {
      for (const kind of [
        'free_trial',
        'discount',
        'other_promo',
        'none',
        'not_applicable',
        'pending',
        'unknown',
        'failed',
      ]) {
        const value = taskResultSummary(
          task('plan_check', { current_plan_type: plan, account_promotions: [{ plan: 'plus', kind }] }),
        );
        expect([...visible(value)].length, visible(value)).toBeLessThanOrEqual(10);
      }
    }
    expect(visible(taskResultSummary(task('plan_check', { current_plan_type: 'free' })))).toBe(
      '免费套餐优惠待复查',
    );
    expect(
      taskResultSummary(task('plan_check', { current_plan_type: 'free' }, { status: 'partial_success' })),
    ).toEqual({ label: '部分完成', tone: 'warning' });
  });

  it('结构化具体原因优先于待确认状态，缺回执和未分类错误不伪装成已知原因', () => {
    for (const taskType of ['token_refresh', 'plan_check']) {
      const base = task(
        taskType,
        { status: 'request_unknown' },
        { status: 'failed', internal_status: 'request_unknown' },
      );
      for (const [info, label] of [
        [{ cause_code: 'email_otp_no_mail', reconcile_required: true }, '验证码未送达'],
        [{ code: 'lease_expired', remote_state_impact: 'unknown' }, '邮箱租约已过期'],
        [{ cause_code: 'password_verify_http_error', cause_display_code: 'OA-PWD-401' }, '密码请求未授权'],
      ] as const) {
        const value = taskResultSummary({ ...base, error_info: info }, label);
        expect(value).toEqual({ label, tone: 'danger' });
        expect(visible(value)).not.toContain('停用');
        expect([...visible(value)].length).toBeLessThanOrEqual(10);
        expect(base.internal_status).toBe('request_unknown');
      }
      for (const info of [
        undefined,
        { code: 'request_unknown' },
        { cause_code: 'email_otp_receipt_missing' },
        { cause_code: 'email_otp_evidence_missing' },
        { code: 'unknown.unclassified' },
        { cause_code: 'future_unknown_cause' },
      ]) {
        const value = taskResultSummary(
          { ...base, error_info: info, error_message: 'email_otp_no_mail' },
          '验证码未送达',
        );
        expect(value.label).toContain('待确认');
      }
    }
  });

  it('既有错误来自分类目录，未确认响应不伪装成成功或废号', () => {
    const value = task(
      'token_refresh',
      { status: 'request_unknown', error: 'HTTP 401' },
      { status: 'failed', error_message: 'HTTP 401' },
    );
    expect(taskResultSummary(value, '认证被拒绝')).toEqual({ label: '结果待确认', tone: 'warning' });
    expect(
      taskResultSummary({ ...value, result_summary: {}, internal_status: 'request_unknown' }, '认证被拒绝')
        .label,
    ).toBe('结果待确认');
    expect(
      taskResultSummary(
        task('token_refresh', {}, { status: 'failed', error_message: 'HTTP 401' }),
        '认证被拒绝',
      ).label,
    ).toBe('认证被拒绝');
    expect(
      taskResultSummary(task('token_refresh', {}, { status: 'failed' }), '一个未登记并且长度超限的错误摘要')
        .label,
    ).toBe('执行异常');
    expect(taskResultSummary(task('sub2api_sync', { superseded: true })).label).toBe('新凭证已接续');
  });

  it('排队与调试状态优先旧错误，等待原因使用简短分类', () => {
    const queued = task(
      'token_refresh',
      {},
      { status: 'queued', error_message: '旧错误', admission_wait_reason: 'account_busy' },
    );
    expect(taskResultSummary(queued)).toEqual({ label: '等待账号空闲', tone: 'warning' });
    expect(taskResultSummary({ ...queued, debug_pause: { reason: 'manual' } })).toEqual({
      label: '调试已暂停',
      tone: 'warning',
    });
    expect(taskResultSummary({ ...queued, status: 'waiting', admission_wait_reason: '' })).toEqual({
      label: '等待中',
      tone: 'warning',
    });
    expect(
      taskResultSummary({
        ...queued,
        status: 'waiting',
        admission_wait_reason: '',
        next_actions: [{ action: 'await_child' }],
      }),
    ).toEqual({ label: '等待子任务', tone: 'warning' });
    expect(taskResultSummary({ ...queued, status: 'waiting' })).toEqual({
      label: '等待账号空闲',
      tone: 'warning',
    });
  });
});

describe('任务结果浮窗只保留具体结果与异常证据', () => {
  it('普通成功不因通用完成消息、确认轴或凭据字段制造浮窗', () => {
    const diagnostic = cleanDiagnostic();
    diagnostic.actions = [
      {
        operation: 'register',
        request_id: null,
        submission: 'submitted',
        response: 'received',
        business_result: 'confirmed_success',
        local_result: 'saved',
        evidence_ref: null,
      },
    ];
    for (const type of [
      'registration',
      'registration_resume',
      'password_setup',
      'twofa_setup',
      'live_check',
      'token_refresh',
      'codex_retry',
      'codex_token_refresh',
      'sub2api_sync',
      'sub2api_manual_upload',
      'c2a_session_reimport',
    ]) {
      const value = task(
        type,
        { ok: true, message: '操作已完成', access_token: 'fixture-token', credential_confirmed: true },
        {
          diagnostic_state: 'ready',
          diagnostic,
          ...(type.startsWith('registration') ? { target_status: 'account_available' } : {}),
        },
      );
      expect(taskResultSummary(value), type).toEqual({ label: '成功', tone: 'success' });
      expect(taskResultDetails(value), type).toEqual([]);
    }
    expect(
      taskResultDetails(task('future_task_type', { ok: true, nested: { access_token: 'fixture-token' } })),
    ).toEqual([]);
  });

  it('空套餐摘要不制造优惠结果，只有套餐名时不推断无优惠', () => {
    for (const r of [{}, { ok: true }, { message: '查询完成' }, { account_promotions: [] }]) {
      expect(taskResultDetails(task('plan_check', r))).toEqual([]);
    }
    expect(taskResultDetails(task('plan_check', { current_plan_type: 'free' }))).toEqual(['套餐 free']);
  });

  it('ready 空诊断保留旧 account_promotions 按国家记录的全部套餐结果', () => {
    const value = task(
      'plan_check',
      {
        current_plan_type: 'free',
        account_promotions: [
          { plan: 'go', kind: 'none', country: 'JP' },
          {
            plan: 'plus',
            kind: 'discount',
            discount_percentage: 50,
            duration_num_periods: 2,
            duration_period: 'month',
            country: 'JP',
          },
          {
            plan: 'team',
            kind: 'free_trial',
            duration_num_periods: 1,
            duration_period: 'month',
            country: 'JP',
          },
        ],
      },
      { diagnostic_state: 'ready', diagnostic: cleanDiagnostic() },
    );
    const details = taskResultDetails(value).join('\n');
    for (const expected of [
      '套餐 free',
      'JP',
      'Go: 无优惠',
      'Plus: 五折 2个月',
      'Team（Business）: 免费试用 1个月',
    ])
      expect(details).toContain(expected);
    expect(details).not.toMatch(/fixture|access_token/);
  });

  it('失败套餐仍合并本次原因、历史结果与错误代码', () => {
    const value = task(
      'plan_check',
      {
        current_plan_type: 'free',
        plan_check_country_results: [
          {
            country: 'VN',
            status: 'failed',
            error: 'HTTP 429',
            last_success_at: '2026-11-01',
            result: {
              account_promotions: [
                { plan: 'plus', kind: 'free_trial', duration_num_periods: 1, duration_period: 'month' },
              ],
            },
          },
        ],
      },
      {
        status: 'failed',
        diagnostic_state: 'ready',
        diagnostic: cleanDiagnostic(),
        error_message: '本次查询受限',
        error_code: 'plan_failed',
        error_info: {
          summary: '本次查询受限',
          code: 'rate_limit',
          display_code: 'PLAN-429',
          cause_code: 'upstream_429',
          cause_display_code: 'UPSTREAM-429',
        },
      },
    );
    const details = taskResultDetails(value);
    for (const expected of [
      '套餐 free',
      'VN（历史）',
      'Plus: 免费 1个月',
      'HTTP 429',
      '本次查询受限',
      'plan_failed',
      'PLAN-429',
      'upstream_429',
      'UPSTREAM-429',
    ]) {
      expect(details.join('\n')).toContain(expected);
    }
    expect(details.filter((item) => item === '本次查询受限')).toHaveLength(1);
  });

  it('过期诊断只保留过期说明、业务结果和原始错误，不复述旧原因与确认轴', () => {
    const diagnostic = cleanDiagnostic();
    diagnostic.primary = {
      category: 'account_state',
      reason_code: 'twofa_prior_activation_unconfirmed',
      kind: 'blocked',
      resolution: 'identified',
      component: 'account_setup',
      location: null,
      evidence: { source: 'run_result', refs: [] },
    };
    diagnostic.actions = [
      {
        operation: 'mfa_activate',
        request_id: null,
        submission: 'not_submitted',
        response: 'not_applicable',
        business_result: 'not_applicable',
        local_result: 'not_attempted',
        evidence_ref: null,
      },
    ];
    const details = taskResultDetails(
      task(
        'plan_check',
        { current_plan_type: 'plus' },
        { diagnostic_state: 'stale', diagnostic, error_message: '原始记录' },
      ),
    ).join('\n');
    expect(details).toContain('诊断已过期');
    expect(details).toContain('套餐 plus');
    expect(details).toContain('原始记录');
    expect(details).not.toContain('历史激活未确认');
    expect(details).not.toContain('本次未提交');
    const successful = task(
      'plan_check',
      { current_plan_type: 'plus' },
      { diagnostic_state: 'stale', diagnostic },
    );
    expect(taskResultSummary(successful).label).toBe('Plus');
    expect(taskResultDetails(successful).join('\n')).toContain('套餐 plus');
    const plain = task(
      'registration',
      { ok: true },
      { target_status: 'account_available', diagnostic_state: 'stale', diagnostic: null },
    );
    expect(taskResultSummary(plain)).toEqual({ label: '成功', tone: 'success' });
    expect(taskResultDetails(plain)).toEqual([]);
  });

  it('独立诊断问题和异常确认轴不会被成功状态隐藏', () => {
    const diagnostic = cleanDiagnostic();
    diagnostic.issues = [
      {
        category: 'account_state',
        reason_code: 'twofa_prior_activation_unconfirmed',
        kind: 'blocked',
        resolution: 'identified',
        component: 'account_setup',
        location: null,
        evidence: { source: 'run_result', refs: [] },
      },
    ];
    diagnostic.actions = [
      {
        operation: 'mfa_activate',
        request_id: null,
        submission: 'not_submitted',
        response: 'not_received',
        business_result: 'unconfirmed',
        local_result: 'save_failed',
        evidence_ref: null,
      },
    ];
    const value = task('twofa_setup', { ok: true }, { diagnostic_state: 'ready', diagnostic });
    expect(taskResultSummary(value).tone).toBe('warning');
    const details = taskResultDetails(value).join('\n');
    for (const expected of ['历史激活未确认', '本次未提交新配置', '未收到响应', '远端结果待确认', '保存失败'])
      expect(details).toContain(expected);
  });

  it('扫描只展示显式统计和原因，显式零有效，缺失与 null 不制造零计数', () => {
    expect(taskResultDetails(task('c2a_scan', { ok: true }))).toEqual([]);
    expect(
      taskResultDetails(task('c2a_scan', { remote_errors: null, refresh_queued: '', sync_queued: -1 })),
    ).toEqual([]);
    const zero = taskResultDetails(task('c2a_scan', { remote_errors: 0 })).join('\n');
    expect(zero).toContain('异常 0 条');
    expect(zero).not.toMatch(/刷新入队|同步入队/);
    const details = taskResultDetails(
      task('c2a_scan', { refresh_queued: 2, sync_queued: 3, reasons: [{ code: 'account_busy', count: 2 }] }),
    ).join('\n');
    for (const expected of ['刷新入队 2', '同步入队 3', '账号正被占用 2'])
      expect(details).toContain(expected);
  });

  it('Sub2API 扫描展示后端真实统计与原因，零计数也保留', () => {
    const details = taskResultDetails(
      task('sub2api_scan', {
        remote_errors: 0,
        accounts: 6,
        processed: 5,
        refresh_queued: 2,
        reauth_queued: 1,
        sync_queued: 0,
        reasons: { account_busy: 2 },
      }),
    ).join('\n');
    for (const expected of [
      '异常 0 条',
      '账号数 6',
      '已处理 5',
      '刷新入队 2',
      '重新授权入队 1',
      '同步入队 0',
      '账号正被占用 2',
    ])
      expect(details).toContain(expected);
    expect(
      taskResultDetails(task('sub2api_scan', { ok: true, accounts: null, processed: -1, reauth_queued: '' })),
    ).toEqual([]);
  });

  it('国家快照只有套餐名时不生成不存在的优惠结论，混合国家仍保留真实优惠', () => {
    const value = task('plan_check', {
      plan_check_country_results: [
        { country: 'JP', status: 'success', result: { ok: true, current_plan_type: 'free' } },
        {
          country: 'VN',
          status: 'success',
          result: {
            account_promotions: [
              { plan: 'plus', kind: 'free_trial', duration_num_periods: 1, duration_period: 'month' },
            ],
          },
        },
      ],
    });
    const details = taskResultDetails(value).join('\n');
    for (const expected of ['JP', '套餐 free', 'VN', 'Plus: 免费 1个月']) expect(details).toContain(expected);
    expect(details).not.toContain('无优惠');
    expect(
      taskResultDetails(
        task('plan_check', {
          plan_check_country_results: [
            { country: 'JP', status: 'success', result: { ok: true, current_plan_type: 'free' } },
          ],
        }),
      ).join('\n'),
    ).not.toMatch(/Go|Plus|无优惠/);
  });

  it('C2A 幂等成功的无需提交不制造诊断浮窗，失败时仍保留未提交事实', () => {
    const diagnostic = cleanDiagnostic();
    diagnostic.actions = [
      {
        operation: 'c2a_resolve',
        request_id: null,
        submission: 'submitted',
        response: 'received',
        business_result: 'confirmed_success',
        local_result: 'not_applicable',
        evidence_ref: null,
      },
      {
        operation: 'c2a_update_access_token',
        request_id: null,
        submission: 'not_submitted',
        response: 'not_applicable',
        business_result: 'not_applicable',
        local_result: 'not_attempted',
        evidence_ref: null,
      },
    ];
    const successful = task(
      'c2a_session_reimport',
      { ok: true, action: 'already_synced', updated: false },
      { diagnostic_state: 'ready', diagnostic },
    );
    expect(taskResultSummary(successful)).toEqual({ label: '成功', tone: 'success' });
    expect(taskResultDetails(successful)).toEqual([]);
    expect(taskResultDetails({ ...successful, status: 'failed' })).toContain('本次未提交');
  });

  it('无优惠记录的成功国家仍参与整体状态，历史失败国家不造成全部失败', () => {
    const value = task(
      'plan_check',
      {
        current_plan_type: 'free',
        plan_check_country_results: [
          { country: 'JP', status: 'success', result: { current_plan_type: 'free' } },
          {
            country: 'VN',
            status: 'failed',
            error: 'HTTP 429',
            last_success_at: '2026-12-01T00:00:00Z',
            result: {
              account_promotions: [
                { plan: 'plus', kind: 'free_trial', duration_num_periods: 1, duration_period: 'month' },
              ],
            },
          },
        ],
      },
      { status: 'partial_success' },
    );
    const details = taskResultDetails(value).join('\n');
    for (const expected of ['部分失败', 'JP', '套餐 free', 'VN（历史）', 'Plus: 免费 1个月', 'HTTP 429'])
      expect(details).toContain(expected);
    expect(details).not.toContain('全部失败');
    expect(details).not.toContain('无优惠');
  });

  it('取消、部分失败和待确认状态不按 ok 成功精简', () => {
    for (const status of ['cancelled', 'partial_success', 'request_unknown', 'failed']) {
      expect(taskResultSummary(task('token_refresh', { ok: true }, { status })).label).not.toBe('成功');
    }
    expect(
      taskResultSummary(task('token_refresh', { ok: true }, { internal_status: 'request_unknown' })).label,
    ).not.toBe('成功');
  });
});
