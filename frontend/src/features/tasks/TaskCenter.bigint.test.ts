import { DOMWrapper, flushPromises, mount } from '@vue/test-utils';
import { effectScope } from 'vue';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import TaskCenter from './TaskCenter.vue';
import { useTaskDetail } from './detail/useTaskDetail';
import { mergeEvents, orderedEvents } from './detail/model';
const task = '9007199254740993',
  first = '9007199254740995',
  second = '9007199254740997';
const wrappers: ReturnType<typeof mount>[] = [];
const scopes: ReturnType<typeof effectScope>[] = [];
const originalShow = Object.getOwnPropertyDescriptor(HTMLDialogElement.prototype, 'showModal'),
  originalClose = Object.getOwnPropertyDescriptor(HTMLDialogElement.prototype, 'close');
beforeEach(() => {
  Object.defineProperty(document, 'hidden', { configurable: true, value: false });
  Object.defineProperty(HTMLDialogElement.prototype, 'showModal', {
    configurable: true,
    value: function (this: HTMLDialogElement) {
      this.open = true;
    },
  });
  Object.defineProperty(HTMLDialogElement.prototype, 'close', {
    configurable: true,
    value: function (this: HTMLDialogElement) {
      this.open = false;
      this.dispatchEvent(new Event('close'));
    },
  });
});
afterEach(() => {
  wrappers.splice(0).forEach((w) => w.unmount());
  scopes.splice(0).forEach((scope) => scope.stop());
  vi.unstubAllGlobals();
  for (const [key, descriptor] of [
    ['showModal', originalShow],
    ['close', originalClose],
  ] as const) {
    if (descriptor) Object.defineProperty(HTMLDialogElement.prototype, key, descriptor);
    else Reflect.deleteProperty(HTMLDialogElement.prototype, key);
  }
});
function network() {
  const calls: string[] = [];
  const fetcher = vi.fn(async (input: RequestInfo | URL) => {
    const path = String(input);
    calls.push(path);
    let body: string;
    if (path.includes('include_events=0'))
      body = `{"ok":true,"task":{"id":${task},"task_type":"plan_check","status":"failed","last_run_id":${second},"runs":[{"id":${first},"status":"failed","run_no":1},{"id":${second},"status":"success","run_no":2}],"resources":[{"run_id":${first},"resource_type":"第一轮资源"},{"run_id":${second},"resource_type":"第二轮资源"}]}}`;
    else if (path.includes('/progress'))
      body = `{"ok":true,"progress":{"task_id":${task},"run_id":${path.includes(first) ? first : second},"revision":"r1","main_steps":[],"outcome":{"status":"failed","child_tasks":[{"task_id":9007199254740999,"run_id":9007199254741001,"task_type":"token_refresh","status":"failed"}]}}}`;
    else if (path.includes('/events'))
      body = `{"ok":true,"items":[{"id":9007199254741003,"message":"本轮事件"}],"next_after_id":9007199254741003,"has_more":false}`;
    else if (path.includes('/logs'))
      body = '{"ok":true,"items":[],"next_cursor":0,"has_more":false,"available":true,"run_terminal":true}';
    else body = '{"ok":true,"items":[],"total":0,"page":1,"page_size":20,"revision":"r1"}';
    return new Response(body, { headers: { 'content-type': 'application/json' } });
  });
  vi.stubGlobal('fetch', fetcher);
  return calls;
}
describe('Bulk 到 TaskCenter 大整数接收链', () => {
  it('批量列表导航关闭原详情并替换旧筛选，不读取首条任务详情', async () => {
    const calls = network(),
      w = mount(TaskCenter, { attachTo: document.body });
    wrappers.push(w);
    w.vm.setVisible(true);
    await w.vm.open({
      filters: { target: 'old@example.test', status: 'failed', created_from: '2026-11-01' },
      taskId: task,
      runId: first,
    });
    await flushPromises();
    const dom = new DOMWrapper(document.body),
      dialog = dom.get<HTMLDialogElement>('dialog');
    expect(dialog.element.open).toBe(true);
    const detailReads = calls.filter((path) => path.includes('include_events=0')).length;
    await w.vm.open({ filters: { type: 'token_refresh', target: '' } });
    await flushPromises();
    expect(dialog.element.open).toBe(false);
    const query = new URL(
      calls.filter((path) => path.startsWith('/api/operations?')).at(-1)!,
      'http://preview.test',
    ).searchParams;
    expect(query.get('type')).toBe('token_refresh');
    expect(query.get('target')).toBeNull();
    expect(query.get('status')).toBeNull();
    expect(query.get('created_from')).toBeNull();
    expect(query.get('page')).toBe('1');
    expect(calls.filter((path) => path.includes('include_events=0'))).toHaveLength(detailReads);
  });
  it('实际TaskCenter→详情选定原run，切换select和诊断资源不经Number舍入', async () => {
    const calls = network(),
      w = mount(TaskCenter, { attachTo: document.body });
    wrappers.push(w);
    await w.vm.open({ taskId: task, runId: first });
    await flushPromises();
    const dom = new DOMWrapper(document.body);
    expect(calls).toContain(`/api/operations/${task}/runs/${first}/progress`);
    expect(dom.get<HTMLSelectElement>('select[aria-label="选择执行实例"]').element.value).toBe(first);
    await dom.get('[data-detail-tab="artifacts"]').trigger('click');
    expect(dom.get('#tc-detail-panel-artifacts').text()).toContain('第一轮资源');
    expect(dom.get('#tc-detail-panel-artifacts').text()).not.toContain('第二轮资源');
    await dom.get('select[aria-label="选择执行实例"]').setValue(second);
    await flushPromises();
    expect(calls).toContain(`/api/operations/${task}/runs/${second}/progress`);
    expect(dom.get('#tc-detail-panel-artifacts').text()).toContain('第二轮资源');
    expect(dom.get('#tc-detail-panel-artifacts').text()).not.toContain('第一轮资源');
  });
  it('子任务按钮按原task/run字符串打开，事件游标也不截断', async () => {
    const calls = network(),
      w = mount(TaskCenter, { attachTo: document.body });
    wrappers.push(w);
    await w.vm.open({ taskId: task, runId: first });
    await flushPromises();
    await new DOMWrapper(document.body).get('.tc-child-tasks button').trigger('click');
    await flushPromises();
    expect(calls).toContain('/api/operations/9007199254740999?include_events=0');
    const scope = effectScope();
    scopes.push(scope);
    const detail = scope.run(() => useTaskDetail())!;
    await detail.open(task, first);
    await detail.loadEvents();
    expect(calls).toContain(
      `/api/operations/${task}/runs/${first}/events?limit=500&after_id=9007199254741003`,
    );
  });
  it('相同时间的大整数事件按精确ID排序，数字/字符串等价事件不重复', () => {
    const created_at = '2026-11-16T00:00:00Z';
    expect(
      orderedEvents([
        { id: second, created_at },
        { id: first, created_at },
      ]).map((item) => item.id),
    ).toEqual([first, second]);
    expect(
      mergeEvents([{ id: 7 }], [{ id: '7' }, { id: first }, { id: second }]).map((item) => item.id),
    ).toEqual([7, first, second]);
  });
});
