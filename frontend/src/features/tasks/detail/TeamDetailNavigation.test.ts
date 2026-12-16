import { flushPromises, mount, type VueWrapper } from '@vue/test-utils';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { tasksApi, type OperationTask, type TaskId } from '../../../api/tasks';
import TaskDetail from './TaskDetail.vue';

const wrappers: VueWrapper[] = [];
const mainId = '9007199254740993';
const mainRun = '9007199254741001';
const childId = '9007199254740995';
const childRun = '9007199254741003';
const tasks = new Map<string, OperationTask>();
const showModal = Object.getOwnPropertyDescriptor(HTMLDialogElement.prototype, 'showModal');
const close = Object.getOwnPropertyDescriptor(HTMLDialogElement.prototype, 'close');

beforeEach(() => {
  Object.defineProperty(HTMLDialogElement.prototype, 'showModal', {
    configurable: true,
    value(this: HTMLDialogElement) {
      this.open = true;
    },
  });
  Object.defineProperty(HTMLDialogElement.prototype, 'close', {
    configurable: true,
    value(this: HTMLDialogElement) {
      this.open = false;
      this.dispatchEvent(new Event('close'));
    },
  });
  tasks.clear();
  tasks.set(mainId, {
    id: mainId,
    task_type: 'team_member_remove',
    source_system: 'team_management',
    status: 'success',
    last_run_id: '9007199254741009',
    runs: [
      { id: mainRun, status: 'success', run_no: 1 },
      { id: '9007199254741009', status: 'success', run_no: 2 },
    ],
  });
  tasks.set(childId, {
    id: childId,
    task_type: 'team_member_remove',
    source_system: 'team_management',
    status: 'success',
    parent_task_id: mainId,
    last_run_id: childRun,
    runs: [
      {
        id: childRun,
        status: 'success',
        run_no: 1,
        data: { coordinator_task_id: mainId, coordinator_run_id: mainRun },
      },
    ],
  });
  vi.spyOn(tasksApi, 'detail').mockImplementation(async (id) => ({ ok: true, task: tasks.get(String(id))! }));
  vi.spyOn(tasksApi, 'progress').mockImplementation(async (id, run) => ({
    ok: true,
    progress: {
      task_id: id,
      run_id: run,
      revision: String(run),
      main_steps: [],
      outcome: {
        status: 'success',
        is_coordinator: String(id) === mainId,
        child_tasks:
          String(id) === mainId
            ? [
                {
                  task_id: childId,
                  run_id: childRun,
                  task_type: 'team_member_remove',
                  status: 'success',
                  available: true,
                },
              ]
            : [],
      },
    },
  }));
  vi.spyOn(tasksApi, 'events').mockResolvedValue({ ok: true, items: [], next_after_id: 0, has_more: false });
  vi.spyOn(tasksApi, 'logs').mockResolvedValue({
    ok: true,
    items: [],
    next_cursor: 0,
    available: false,
    has_more: false,
    run_terminal: true,
  });
});

afterEach(() => {
  wrappers.splice(0).forEach((wrapper) => wrapper.unmount());
  vi.restoreAllMocks();
  document.body.replaceChildren();
  for (const [key, descriptor] of [
    ['showModal', showModal],
    ['close', close],
  ] as const) {
    if (descriptor) Object.defineProperty(HTMLDialogElement.prototype, key, descriptor);
    else Reflect.deleteProperty(HTMLDialogElement.prototype, key);
  }
});

async function open(id: TaskId, run: TaskId, filter: string | null = null) {
  const wrapper = mount(TaskDetail, { attachTo: document.body });
  wrappers.push(wrapper);
  await wrapper.vm.open(id, run, filter);
  await flushPromises();
  return wrapper;
}

describe('Team 主任务和子任务详情导航', () => {
  it('从历史主运行进入固定子运行，再返回原主运行和步骤筛选', async () => {
    const wrapper = await open(mainId, mainRun, 'member_remove');
    expect(document.querySelector('.tc-detail-navigation')).toBeNull();
    document.querySelector<HTMLButtonElement>('.tc-team-child-task button')!.click();
    await flushPromises();
    expect(tasksApi.progress).toHaveBeenLastCalledWith(childId, childRun, expect.any(AbortSignal));
    const back = document.querySelector<HTMLButtonElement>('.tc-detail-navigation button')!;
    expect(back.textContent?.trim()).toBe(`返回主任务 #${mainId}`);
    back.click();
    await flushPromises();
    expect(tasksApi.progress).toHaveBeenLastCalledWith(mainId, mainRun, expect.any(AbortSignal));
    expect(document.querySelector('.tc-detail-navigation')).toBeNull();
    expect(document.querySelector('.tc-detail-filter')!.textContent).toContain('member_remove');
    expect(wrapper.emitted('close')).toBeUndefined();
  });

  it('直接打开子任务时使用其父运行引用，避免跳到父任务最新一轮', async () => {
    await open(childId, childRun);
    document.querySelector<HTMLButtonElement>('.tc-detail-navigation button')!.click();
    await flushPromises();
    expect(tasksApi.progress).toHaveBeenLastCalledWith(mainId, mainRun, expect.any(AbortSignal));
  });

  it('沿两层子任务查看详情后仍能返回进入时的主运行', async () => {
    const nestedId = '9007199254741011',
      nestedRun = '9007199254741013';
    tasks.get(childId)!.task_type = 'team_join';
    tasks.set(nestedId, {
      id: nestedId,
      task_type: 'team_accept',
      source_system: 'team_management',
      status: 'success',
      parent_task_id: childId,
      last_run_id: nestedRun,
      runs: [{ id: nestedRun, status: 'success', run_no: 1 }],
    });
    vi.mocked(tasksApi.progress).mockImplementation(async (id, run) => ({
      ok: true,
      progress: {
        task_id: id,
        run_id: run,
        revision: String(run),
        main_steps: [],
        outcome: {
          status: 'success',
          is_coordinator: String(id) !== nestedId,
          child_tasks:
            String(id) === nestedId
              ? []
              : [
                  {
                    task_id: String(id) === mainId ? childId : nestedId,
                    run_id: String(id) === mainId ? childRun : nestedRun,
                    task_type: String(id) === mainId ? 'team_join' : 'team_accept',
                    status: 'success',
                    available: true,
                  },
                ],
        },
      },
    }));
    await open(mainId, mainRun);
    document.querySelector<HTMLButtonElement>('.tc-team-child-task button')!.click();
    await flushPromises();
    document.querySelector<HTMLButtonElement>('.tc-team-child-task button')!.click();
    await flushPromises();
    expect(tasksApi.progress).toHaveBeenLastCalledWith(nestedId, nestedRun, expect.any(AbortSignal));
    document.querySelector<HTMLButtonElement>('.tc-detail-navigation button')!.click();
    await flushPromises();
    expect(tasksApi.progress).toHaveBeenLastCalledWith(mainId, mainRun, expect.any(AbortSignal));
  });

  it('邀请子任务按 parent_run_id 返回加入主任务', async () => {
    const child = tasks.get(childId)!;
    child.task_type = 'team_accept';
    child.runs![0]!.data = { parent_task_id: mainId, parent_run_id: mainRun };
    await open(childId, childRun);
    document.querySelector<HTMLButtonElement>('.tc-detail-navigation button')!.click();
    await flushPromises();
    expect(tasksApi.progress).toHaveBeenLastCalledWith(mainId, mainRun, expect.any(AbortSignal));
  });

  it('缺失父运行引用时保留说明，禁止静默读取最新父运行', async () => {
    tasks.get(childId)!.runs![0]!.data = {};
    await open(childId, childRun);
    const navigation = document.querySelector('.tc-detail-navigation')!;
    expect(navigation.textContent).toContain('主任务运行引用缺失');
    expect(navigation.querySelector('button')!.disabled).toBe(true);
    expect(tasksApi.detail).toHaveBeenCalledTimes(1);
  });

  it('错误的协调任务引用不用于返回另一个任务的运行', async () => {
    tasks.get(childId)!.runs![0]!.data = {
      coordinator_task_id: '9007199254740999',
      coordinator_run_id: mainRun,
    };
    await open(childId, childRun);
    expect(document.querySelector<HTMLButtonElement>('.tc-detail-navigation button')!.disabled).toBe(true);
  });

  it('外部重新打开主任务后清空此前子任务的导航上下文', async () => {
    const wrapper = await open(mainId, mainRun);
    document.querySelector<HTMLButtonElement>('.tc-team-child-task button')!.click();
    await flushPromises();
    await wrapper.vm.open(mainId, mainRun);
    await flushPromises();
    expect(document.querySelector('.tc-detail-navigation')).toBeNull();
  });
});
