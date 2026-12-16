import { flushPromises, mount } from '@vue/test-utils';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import RegistrationPage from './RegistrationPage.vue';
import RegistrationProgress from './RegistrationProgress.vue';
import type { JobProgressResponse, JobsResponse, RegistrationJob } from '../../api/registration';
import type { RegistrationDeps, RegistrationHandle } from './contracts';
import { resetDialogStateForTests } from '../../shared/dialogService';
import {
  launchBatch,
  registrationPageApi,
} from '../../../tests/support/registration/registrationTestSupport';
const wrappers: ReturnType<typeof mount>[] = [];
function setup(extraDeps: Partial<RegistrationDeps> = {}) {
  const api = registrationPageApi();
  const wrapper = mount(RegistrationPage, {
    attachTo: document.body,
    props: { deps: { api, visible: false, ...extraDeps } },
  });
  wrappers.push(wrapper);
  (wrapper.vm as unknown as RegistrationHandle).setVisible(true);
  return { wrapper, api };
}
function progressResponse(id: number, label: string, operation_run_id?: string): JobProgressResponse {
  return {
    ok: true,
    job: { id, operation_run_id, progress: { main_steps: [{ id: 'probe', label, state: 'success' }] } },
  };
}
beforeEach(() => {
  Object.defineProperty(document, 'hidden', { configurable: true, value: false });
  HTMLDialogElement.prototype.showModal = function () {
    this.setAttribute('open', '');
  };
  HTMLDialogElement.prototype.close = function () {
    this.removeAttribute('open');
  };
  vi.spyOn(window, 'scrollTo').mockImplementation(() => {});
});
afterEach(() => {
  resetDialogStateForTests();
  wrappers.splice(0).forEach((w) => w.unmount());
  document.body.replaceChildren();
});
describe('registration batch display', () => {
  it('注册批次对过期诊断使用统一提示', async () => {
    const job: RegistrationJob = {
      id: 7,
      status: 'failed',
      diagnostic_state: 'stale',
      diagnostic: null,
      error_message: '来源已经变化',
      error_info: { code: 'internal.storage' },
    };
    const { wrapper, api } = setup();
    await flushPromises();
    launchBatch(api, 'diagnostic-batch', [job]);
    await (wrapper.vm as any).load();
    await flushPromises();
    expect(wrapper.get('.registration-batch-result').text()).toContain('诊断已过期');
  });
  it('retains clickable conditional phases, dependency evidence and native log dismissal', async () => {
    const { wrapper, api } = setup();
    vi.mocked(api.jobs).mockResolvedValue({
      progress_batch: {
        batch_id: 'batch-test',
        items: [{ id: 8, email: 'steps@example.test', status: 'success' }],
      },
    });
    vi.mocked(api.progress).mockResolvedValue({
      ok: true,
      job: {
        id: 8,
        status: 'success',
        progress: {
          main_steps: [
            { id: 'prepare', label: '准备', state: 'success' },
            {
              id: 'verify',
              label: '核验',
              state: 'skipped',
              depends_on: ['prepare'],
              execution: {
                kind: 'conditional',
                condition: { label: '已获得凭证', state: 'not_met' },
                dependency_state: 'satisfied',
              },
            },
          ],
        },
      },
    });
    await (wrapper.vm as unknown as { load(): Promise<void> }).load();
    await flushPromises();
    expect(wrapper.find('.registration-progress').exists()).toBe(false);
    expect(api.progress).not.toHaveBeenCalled();
    await wrapper.get('button[aria-label="查看阶段 · steps@example.test"]').trigger('click');
    await flushPromises();
    expect(api.progress).toHaveBeenCalledWith(8, expect.any(AbortSignal));
    const phase = wrapper
      .findAll('.registration-steps button')
      .find((button) => button.text().includes('核验'))!;
    expect(phase.text()).toContain('条件未满足');
    expect(wrapper.get('.registration-progress details').text()).toContain('准备');
    expect(wrapper.get('.registration-progress details').text()).toContain('已获得凭证');
    await phase.trigger('click');
    await flushPromises();
    expect(api.log).not.toHaveBeenCalled();
    const log = wrapper
      .get('.registration-stage-selected')
      .findAll('button')
      .find((button) => button.text() === '阶段日志')!;
    await log.trigger('click');
    await flushPromises();
    expect(api.log).toHaveBeenCalled();
    expect(wrapper.find('dialog[open][aria-labelledby="registration-log-title"]').exists()).toBe(true);
    await wrapper.get('dialog[aria-labelledby="registration-log-title"]').trigger('cancel');
    await flushPromises();
    expect(wrapper.find('dialog[open][aria-labelledby="registration-log-title"]').exists()).toBe(false);
  });
  it('opens a single failed account and its recorded stage from the batch summary', async () => {
    const { wrapper, api } = setup();
    vi.mocked(api.jobs).mockResolvedValue({
      progress_batch: {
        batch_id: 'batch-test',
        total: 3,
        status_counts: { success: 1, failed: 1, pending: 1, active: 1 },
        items: [
          { id: 7, email: 'success@example.test', status: 'success' },
          {
            id: 8,
            email: 'failure@example.test',
            status: 'failed',
            retryable: true,
            progress: {
              failure: { step_id: 'set_twofa', label: '配置 2FA' },
            },
          },
          { id: 9, email: 'queued@example.test', status: 'pending' },
        ],
      },
    });
    vi.mocked(api.progress).mockResolvedValue({
      ok: true,
      job: {
        id: 8,
        status: 'failed',
        progress: {
          failure: { step_id: 'set_twofa', label: '配置 2FA', message: '校验失败的详细记录' },
          main_steps: [
            { id: 'set_twofa', label: '配置 2FA', state: 'failed', message: '校验失败的详细记录' },
          ],
        },
      },
    });
    await (wrapper.vm as any).load();
    await flushPromises();
    expect(wrapper.get('[aria-pressed="false"][data-batch-filter="running"]').text()).toBe('运行 0');
    expect(wrapper.get('[aria-pressed="false"][data-batch-filter="queued"]').text()).toBe('排队 1');
    expect(wrapper.get('.registration-batch').text()).not.toContain('校验失败的详细记录');
    expect(api.progress).not.toHaveBeenCalled();
    await wrapper.get('[data-batch-filter="failed"]').trigger('click');
    await flushPromises();
    expect(api.progress).toHaveBeenCalledTimes(1);
    expect(wrapper.findAll('.registration-batch-card')).toHaveLength(1);
    expect(wrapper.get('.registration-batch-card').text()).toContain('failure@example.test');
    expect(wrapper.get('.registration-stage-selected').text()).toContain('配置 2FA');
    expect(wrapper.get('.registration-stage-selected').text()).toContain('校验失败的详细记录');
    expect(api.log).not.toHaveBeenCalled();
    await wrapper.get('[data-batch-filter="queued"]').trigger('click');
    expect(wrapper.get('.registration-batch-card').text()).toContain('queued@example.test');
    expect(wrapper.find('.registration-progress').exists()).toBe(false);
  });
  it('同批次单条重跑等待刷新时保留失败筛选和现有卡片', async () => {
    const confirm = vi.fn().mockResolvedValue(true);
    const { wrapper, api } = setup({ confirm });
    const retried: RegistrationJob = {
      id: 8,
      root_job_id: 8,
      batch_id: 'retry-same-batch',
      email: 'retry@example.test',
      status: 'failed',
      retryable: true,
      retry_label: '继续注册',
    };
    const unchanged: RegistrationJob = {
      id: 9,
      root_job_id: 9,
      batch_id: 'retry-same-batch',
      email: 'unchanged@example.test',
      status: 'failed',
      retryable: true,
    };
    launchBatch(api, 'retry-same-batch', [retried, unchanged]);
    await (wrapper.vm as any).load();
    await flushPromises();
    await wrapper.get('[data-batch-filter="failed"]').trigger('click');
    const meter = wrapper.get('.registration-batch-meter').element;
    const filters = wrapper.get('.registration-batch-filters').element;
    const [retriedCard, unchangedCard] = wrapper
      .findAll('.registration-batch-card')
      .map((card) => card.element);
    expect(wrapper.get('[data-batch-filter="failed"]').text()).toBe('失败 2');

    let resolve!: (value: JobsResponse) => void;
    vi.mocked(api.jobs).mockImplementationOnce(
      () =>
        new Promise((done) => {
          resolve = done;
        }),
    );
    vi.mocked(api.action).mockResolvedValueOnce({
      ok: true,
      created: true,
      job: { id: 10, root_job_id: 8, batch_id: 'retry-same-batch', status: 'pending' },
    });
    await wrapper
      .findAll('.registration-batch-card')[0]!
      .findAll('button')
      .find((button) => button.text() === '继续注册')!
      .trigger('click');
    await flushPromises();

    expect(confirm).toHaveBeenCalledTimes(1);
    expect(api.action).toHaveBeenCalledExactlyOnceWith('/api/jobs/8/retry', { debug_enabled: false });
    expect(wrapper.find('.registration-batch-meter').exists()).toBe(true);
    expect(wrapper.get('.registration-batch-meter').element).toBe(meter);
    expect(wrapper.get('.registration-batch-filters').element).toBe(filters);
    expect(wrapper.get('[data-batch-filter="failed"]').attributes('aria-pressed')).toBe('true');
    expect(wrapper.get('[data-batch-filter="failed"]').text()).toBe('失败 2');
    const pendingCards = wrapper.findAll('.registration-batch-card');
    expect(pendingCards).toHaveLength(2);
    expect(pendingCards[0]!.element).toBe(retriedCard);
    expect(pendingCards[1]!.element).toBe(unchangedCard);
    expect(wrapper.get('.registration-batch').text()).not.toContain('正在读取任务批次');

    resolve({
      progress_batch: {
        batch_id: 'retry-same-batch',
        total: 2,
        items: [
          {
            id: 10,
            root_job_id: 8,
            batch_id: 'retry-same-batch',
            email: 'retry@example.test',
            status: 'pending',
          },
          unchanged,
        ],
      },
    });
    await flushPromises();
    expect(wrapper.get('[data-batch-filter="failed"]').attributes('aria-pressed')).toBe('true');
    expect(wrapper.get('[data-batch-filter="failed"]').text()).toBe('失败 1');
    expect(wrapper.get('[data-batch-filter="queued"]').text()).toBe('排队 1');
    expect(wrapper.findAll('.registration-batch-card')).toHaveLength(1);
    expect(wrapper.get('.registration-batch-card').element).toBe(unchangedCard);
    expect(wrapper.get('.registration-batch-card').text()).toContain('unchanged@example.test');
  });
  it('未传入自定义 confirm 时使用声明式确认弹窗处理重跑确认', async () => {
    const { wrapper, api } = setup();
    launchBatch(api, 'confirm-dialog-batch', [
      {
        id: 12,
        batch_id: 'confirm-dialog-batch',
        email: 'confirm@example.test',
        status: 'failed',
        retryable: true,
      },
    ]);
    await (wrapper.vm as any).load();
    await flushPromises();

    const retryBtn = wrapper
      .get('.registration-batch-card')
      .findAll('button')
      .find((button) => button.text() === '重试')!;
    await retryBtn.trigger('click');
    await flushPromises();
    expect(document.body.querySelector('[data-app-confirm-dialog][open]')).not.toBeNull();
    expect(api.action).not.toHaveBeenCalled();

    document.body.querySelector<HTMLButtonElement>('[data-app-confirm-cancel]')?.click();
    await flushPromises();
    expect(api.action).not.toHaveBeenCalled();

    await retryBtn.trigger('click');
    await flushPromises();
    document.body
      .querySelector<HTMLFormElement>('.app-confirm-dialog__form')
      ?.dispatchEvent(new Event('submit', { cancelable: true }));
    await flushPromises();
    expect(api.action).toHaveBeenCalledExactlyOnceWith('/api/jobs/12/retry', { debug_enabled: false });
  });
  it('以当前显示状态分组批次任务并隐藏成功任务的历史失败摘要', async () => {
    const { wrapper, api } = setup();
    launchBatch(api, 'display-status-batch', [
      {
        id: 7,
        email: 'recovered@example.test',
        status: 'partial_success',
        display_status: 'success',
        error_info: { label: '旧失败原因' },
      },
      { id: 8, email: 'running@example.test', status: 'running', display_status: 'running' },
      { id: 9, email: 'queued@example.test', status: 'pending', display_status: 'queued' },
    ]);
    await (wrapper.vm as any).load();
    await flushPromises();
    expect(wrapper.get('[data-batch-filter="success"]').text()).toBe('成功 1');
    expect(wrapper.get('[data-batch-filter="running"]').text()).toBe('运行 1');
    expect(wrapper.get('[data-batch-filter="queued"]').text()).toBe('排队 1');
    const recovered = wrapper
      .findAll('.registration-batch-card')
      .find((card) => card.text().includes('recovered@example.test'))!;
    const queued = wrapper
      .findAll('.registration-batch-card')
      .find((card) => card.text().includes('queued@example.test'))!;
    expect(recovered.get('.registration-state').text()).toBe('成功');
    expect(recovered.text()).not.toContain('旧失败原因');
    expect(recovered.attributes('data-tone')).toBe('success');
    expect(queued.get('.registration-state').text()).toBe('排队中');
  });
  it('从批次摘要展示运行耗时和执行时间，失败原因仍然可见', async () => {
    const { wrapper, api } = setup();
    const now = Date.parse('2026-11-20T10:04:00Z');
    vi.spyOn(Date, 'now').mockReturnValue(now);
    launchBatch(api, 'timed-batch', [
      {
        id: 7,
        status: 'failed',
        started_at: '2026-11-20T10:00:00Z',
        completed_at: '2026-11-20T10:01:30Z',
        retry_count: 2,
        progress: { failure: { label: '配置 2FA' } },
      },
      {
        id: 8,
        status: 'running',
        started_at: '2026-11-20T10:02:00Z',
        progress: { current: { label: '登录验证' } },
      },
      { id: 9, status: 'pending' },
      {
        id: 10,
        status: 'success',
        started_at: '2026-11-20T10:00:00Z',
        completed_at: '2026-11-20T10:00:19Z',
        retry_count: 0,
      },
      { id: 11, status: 'cancelled', completed_at: '2026-11-20T10:02:00Z' },
      { id: 12, status: 'failed', started_at: '无效时间' },
    ]);
    await (wrapper.vm as any).load();
    await flushPromises();
    const [failed, running, pending, success, cancelled, legacy] =
      wrapper.findAll('.registration-batch-card');
    expect(failed!.text()).toContain('配置 2FA');
    expect(failed!.text()).toContain('#7');
    expect(failed!.text()).toContain('人工重试 2 次');
    expect(failed!.get('.registration-batch-timing').text()).toContain('运行耗时 1 分 30 秒');
    expect(failed!.get('.registration-batch-timing').text()).toMatch(/开始 .+结束 /);
    expect(running!.text()).toContain('登录验证');
    expect(running!.get('.registration-batch-timing').text()).toContain('运行耗时 2 分 0 秒');
    expect(running!.get('.registration-batch-timing').text()).not.toContain('结束');
    expect(pending!.find('.registration-batch-timing').exists()).toBe(false);
    expect(success!.text()).toContain('人工重试 0 次');
    expect(success!.get('.registration-batch-timing').text()).toContain('运行耗时 19.0 秒');
    expect(cancelled!.get('.registration-batch-timing').text()).toMatch(/^结束 /);
    expect(legacy!.find('.registration-batch-timing').exists()).toBe(false);
    expect(legacy!.text()).not.toContain('人工重试');
    expect(api.progress).not.toHaveBeenCalled();
  });
  it('keeps every card in a large batch and opens only the selected job with its exact id', async () => {
    const { wrapper, api } = setup();
    const items: RegistrationJob[] = Array.from({ length: 205 }, (_, index) => ({
      id: index + 1,
      status: 'success',
    }));
    items.push({ id: '9007199254740993', status: 'failed', retryable: true });
    launchBatch(api, 'large-batch', items);
    await (wrapper.vm as any).load();
    await flushPromises();
    expect(wrapper.findAll('.registration-batch-card')).toHaveLength(206);
    expect(api.progress).not.toHaveBeenCalled();
    await wrapper.get('[aria-controls="registration-stages-9007199254740993"]').trigger('click');
    await flushPromises();
    expect(api.progress).toHaveBeenCalledExactlyOnceWith('9007199254740993', expect.any(AbortSignal));
  });
  it('indicates an in-flight request and lets the same card retry a rejected read', async () => {
    const { wrapper, api } = setup();
    let reject!: (reason: Error) => void;
    launchBatch(api, 'retry-batch', [{ id: 8, status: 'failed', progress: { current: { label: '摘要' } } }]);
    vi.mocked(api.progress)
      .mockImplementationOnce(
        () =>
          new Promise((_, fail) => {
            reject = fail;
          }),
      )
      .mockResolvedValueOnce({ ok: true, job: { id: 8, progress: { current: { label: '只有摘要' } } } })
      .mockResolvedValueOnce(progressResponse(8, '已读取的阶段'));
    await (wrapper.vm as any).load();
    await flushPromises();
    await wrapper.get('[aria-controls="registration-stages-8"]').trigger('click');
    expect(wrapper.get('[data-progress-state="loading"]').text()).toContain('正在读取阶段详情');
    expect(wrapper.find('.registration-progress').exists()).toBe(false);
    reject(new Error('详情请求暂不可用'));
    await flushPromises();
    const error = wrapper.get('[data-progress-state="error"]');
    expect(error.text()).toContain('详情请求暂不可用');
    await error.get('button').trigger('click');
    await flushPromises();
    expect(wrapper.find('.registration-progress').exists()).toBe(false);
    await wrapper.get('[data-progress-state="error"] button').trigger('click');
    await flushPromises();
    expect(wrapper.get('[data-progress-state="ready"] .registration-steps').text()).toContain('已读取的阶段');
  });
  it('shows an empty stage history only after a complete detail response', async () => {
    const { wrapper, api } = setup();
    launchBatch(api, 'empty-history-batch', [{ id: 8, status: 'success' }]);
    vi.mocked(api.progress).mockResolvedValueOnce({ ok: true, job: { id: 8, progress: { main_steps: [] } } });
    await (wrapper.vm as any).load();
    await flushPromises();
    await wrapper.get('[aria-controls="registration-stages-8"]').trigger('click');
    await flushPromises();
    expect(wrapper.get('[data-progress-state="ready"]').text()).toContain('暂无阶段记录');
  });
  it('refreshes an expanded terminal card after explicitly reloading the batch', async () => {
    const { wrapper, api } = setup();
    launchBatch(api, 'manual-refresh-batch', [{ id: 8, status: 'success' }]);
    vi.mocked(api.progress)
      .mockResolvedValueOnce(progressResponse(8, '已保存阶段'))
      .mockResolvedValueOnce(progressResponse(8, '补齐证据的阶段'));
    await (wrapper.vm as any).load();
    await flushPromises();
    await wrapper.get('[aria-controls="registration-stages-8"]').trigger('click');
    await flushPromises();
    expect(wrapper.get('[data-progress-state="ready"]').text()).toContain('已保存阶段');
    await (wrapper.vm as any).load({ automatic: true });
    await flushPromises();
    expect(api.progress).toHaveBeenCalledTimes(1);
    await (wrapper.vm as any).load();
    await flushPromises();
    expect(wrapper.get('[data-progress-state="ready"]').text()).toContain('补齐证据的阶段');
    expect(api.progress).toHaveBeenCalledTimes(2);
  });
  it('cancels obsolete details on a same-job run change and clears expansion after a retry replaces the current job', async () => {
    const { wrapper, api } = setup();
    let resolve!: (value: JobProgressResponse) => void;
    const row = { id: 8, status: 'running', operation_run_id: '5' };
    launchBatch(api, 'changing-batch', [row]);
    vi.mocked(api.progress)
      .mockImplementationOnce(
        () =>
          new Promise((done) => {
            resolve = done;
          }),
      )
      .mockResolvedValueOnce(progressResponse(8, '当前阶段', '6'));
    await (wrapper.vm as any).load();
    await flushPromises();
    await wrapper.get('[aria-controls="registration-stages-8"]').trigger('click');
    const firstSignal = vi.mocked(api.progress).mock.calls[0]![1]!;
    launchBatch(api, 'changing-batch', [{ ...row, operation_run_id: '6' }]);
    await (wrapper.vm as any).load({ automatic: true });
    await flushPromises();
    expect(firstSignal.aborted).toBe(true);
    resolve(progressResponse(8, '旧阶段', '5'));
    await flushPromises();
    expect(wrapper.get('[data-progress-state="ready"] .registration-steps').text()).toContain('当前阶段');
    expect(wrapper.text()).not.toContain('旧阶段');
    launchBatch(api, 'changing-batch', [{ ...row, id: 9, operation_run_id: '7' }]);
    await (wrapper.vm as any).load({ automatic: true });
    await flushPromises();
    expect(wrapper.get('[aria-controls="registration-stages-9"]').attributes('aria-expanded')).toBe('false');
    expect(api.progress).toHaveBeenCalledTimes(2);
  });
  it('refreshes only the expanded running card on batch polling and cancels it when the batch changes', async () => {
    const { wrapper, api } = setup();
    let resolve!: (value: JobProgressResponse) => void;
    const row = { id: 8, status: 'running', operation_run_id: '5' };
    launchBatch(api, 'first-batch', [row, { id: 9, status: 'running' }]);
    vi.mocked(api.progress)
      .mockResolvedValueOnce(progressResponse(8, '初始阶段', '5'))
      .mockImplementationOnce(
        () =>
          new Promise((done) => {
            resolve = done;
          }),
      );
    await (wrapper.vm as any).load();
    await flushPromises();
    await wrapper.get('[aria-controls="registration-stages-8"]').trigger('click');
    await flushPromises();
    launchBatch(api, 'first-batch', [{ ...row }, { id: 9, status: 'running' }]);
    await (wrapper.vm as any).load({ automatic: true });
    await flushPromises();
    expect(vi.mocked(api.progress).mock.calls.map(([id]) => id)).toEqual([8, 8]);
    const signal = vi.mocked(api.progress).mock.calls[1]![1]!;
    launchBatch(api, 'second-batch', [{ id: 8, status: 'running', operation_run_id: '8' }]);
    await (wrapper.vm as any).setBatch('second-batch');
    await flushPromises();
    expect(signal.aborted).toBe(true);
    resolve(progressResponse(8, '上一批阶段', '5'));
    await flushPromises();
    expect(wrapper.get('[aria-controls="registration-stages-8"]').attributes('aria-expanded')).toBe('false');
    expect(wrapper.text()).not.toContain('上一批阶段');
    expect(api.progress).toHaveBeenCalledTimes(2);
  });
  it('preserves compact duration, diagnostic text and pause timing evidence', async () => {
    const wrapper = mount(RegistrationProgress, {
      attachTo: document.body,
      props: {
        active: true,
        job: {
          id: 1,
          progress: {
            main_steps: [
              {
                id: 'network',
                label: '分配网络',
                state: 'success',
                duration_ms: 2200,
                started_at: '2026-11-17T01:00:00Z',
                completed_at: '2026-11-17T01:00:02.200Z',
                message: '<img src=x onerror=alert(1)>',
              },
              {
                id: 'auth',
                label: '登录验证',
                state: 'debug_paused',
                started_at: '2026-11-17T01:00:00Z',
                debug_pause: {
                  state: 'paused',
                  paused_at: '2026-11-17T01:00:03Z',
                  hold_until: '2026-11-17T02:00:00Z',
                },
              },
            ],
          },
        },
      },
    });
    wrappers.push(wrapper);
    expect(wrapper.get('[data-registration-step-duration]').text()).toContain('2.2');
    const step = wrapper.get('.registration-steps button');
    expect(step.attributes('title')).toContain('开始：');
    expect(step.attributes('title')).toContain('结束：');
    expect(step.attributes('title')).toContain('<img src=x onerror=alert(1)>');
    expect(wrapper.find('img').exists()).toBe(false);
    const paused = wrapper.findAll('.registration-steps li')[1]!;
    expect(paused.text()).toContain('暂停于');
    expect(paused.text()).toContain('保留至');
    await paused.get('[aria-label="查看登录验证的关系与证据"]').trigger('click');
    await flushPromises();
    expect(wrapper.get('dialog[open]').text()).toContain('等待结束调试');
  });
});
