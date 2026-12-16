import { afterEach, expect, it, vi } from 'vitest';
import { createConsoleNavigation } from '../app/navigation';

type Entry = { hash: string; state: Record<string, unknown> };
const tick = async () => {
  await Promise.resolve();
  await Promise.resolve();
};

const cleanups: Array<() => void> = [];
afterEach(() => {
  cleanups.splice(0).forEach((fn) => fn());
});

// 按真实导航组合式状态机执行。浏览器历史用可控异步回退，页面回调只记录调用。
function host(hash = '#overview', narrow = true, restored?: Entry[]) {
  const doc = document.implementation.createHTMLDocument();
  const tabs = [
    'overview',
    'register',
    'bulk',
    'teams',
    'accounts',
    'codex',
    'outlook',
    'proxy-traffic',
    'config',
  ];
  doc.body.innerHTML = `
    <aside><nav class="sidebar-nav">
      <button data-tab="overview"></button><button data-tab="tasks"></button><button data-tab="codex"></button>
      <div data-module-subnav="codex"><button data-view="archived"></button></div>
    </nav></aside>
    <button id="mobileNavToggle" aria-expanded="false"></button><button id="navHistoryBack"></button>
    <div id="sidebarScrim"></div><dialog class="tc-detail-dialog"></dialog>
    ${tabs.map((tab) => `<section id="tab-${tab}"></section>`).join('')}`;
  const button = (selector: string) => doc.querySelector<HTMLButtonElement>(selector)!;
  const toggle = button('#mobileNavToggle');
  const detail = doc.querySelector('dialog')!;
  const closeDetail = vi.fn(() => {
    detail.open = false;
  });
  const setVisible = vi.fn();
  const scrollTo = vi.fn();
  const viewport = Object.assign(new EventTarget(), { matches: narrow });
  const events = new EventTarget();
  const stack = restored ?? [{ hash, state: { other: 1 } }];
  let index = stack.length - 1,
    pending = 0;
  const location = {
    get hash() {
      return stack[index]!.hash;
    },
  };
  const history = {
    get length() {
      return stack.length;
    },
    get state() {
      return stack[index]!.state;
    },
    replaceState(state: Entry['state'], _title: string, nextHash = location.hash) {
      stack[index] = { hash: nextHash, state };
    },
    pushState(state: Entry['state'], _title: string, nextHash = location.hash) {
      stack.splice(++index, stack.length, { hash: nextHash, state });
    },
    back: vi.fn(() => {
      pending++;
    }),
  };
  const win = {
    location,
    history,
    scrollY: 271,
    scrollX: 4,
    scrollTo,
    matchMedia: () => viewport,
    addEventListener: events.addEventListener.bind(events),
    removeEventListener: events.removeEventListener.bind(events),
  } as unknown as Window;
  const nav = createConsoleNavigation({
    doc,
    win,
    storage: { getItem: () => null, setItem: vi.fn() },
    hooks: {
      closeTaskDetail: closeDetail,
      closeDialogs: () => {
        if (detail.open) closeDetail();
      },
      onActivate: ({ tab }) => {
        setVisible(tab === 'tasks');
      },
    },
  });
  toggle.addEventListener('click', () => nav.toggleMobileSidebar());
  button('#sidebarScrim').addEventListener('click', () => nav.closeMobileSidebar());
  button('#navHistoryBack').addEventListener('click', () => nav.goBack());
  const onKeydown = (e: KeyboardEvent) => {
    if (e.key === 'Escape') nav.closeMobileSidebar();
  };
  doc.addEventListener('keydown', onKeydown);
  doc.querySelectorAll<HTMLButtonElement>('[data-tab]').forEach((el) => {
    el.addEventListener('click', () => nav.activateTab(el.dataset.tab!));
  });
  doc.querySelectorAll<HTMLButtonElement>('[data-view]').forEach((el) => {
    el.addEventListener('click', () => nav.setModuleView('codex', el.dataset.view!));
  });
  nav.initialize('overview');
  cleanups.push(() => {
    doc.removeEventListener('keydown', onKeydown);
    nav.destroy();
  });

  async function move(delta: number) {
    expect(index + delta).toBeGreaterThanOrEqual(0);
    expect(index + delta).toBeLessThan(stack.length);
    index += delta;
    events.dispatchEvent(new Event('popstate'));
    await tick();
  }
  async function settle() {
    await tick();
    expect(pending).toBe(1);
    pending--;
    await move(-1);
    expect(pending).toBe(0);
  }
  function resize(matches: boolean) {
    viewport.matches = matches;
    viewport.dispatchEvent(new Event('change'));
  }
  const click = (tab: string) => button(`[data-tab="${tab}"]`).click();
  return {
    doc,
    toggle,
    detail,
    closeDetail,
    setVisible,
    scrollTo,
    button,
    history,
    location,
    click,
    resize,
    move,
    settle,
    entries: () => stack.slice(0, index + 1),
    active: () => nav.activeTab.value,
  };
}

it('总览进入任务后第一次返回只收起侧栏并还原滚动和既有样式，第二次回总览', async () => {
  const ui = host();
  const { body, documentElement: root } = ui.doc;
  body.style.setProperty('top', '13px', 'important');
  body.style.overflow = 'clip';
  root.style.overflow = 'visible';
  ui.click('tasks');
  ui.setVisible.mockClear();
  ui.toggle.click();
  expect(body.classList.contains('sidebar-open')).toBe(true);
  expect(ui.toggle.getAttribute('aria-expanded')).toBe('true');
  expect([body.style.position, body.style.top, body.style.overflow, root.style.overflow]).toEqual([
    'fixed',
    '-271px',
    'hidden',
    'hidden',
  ]);
  expect(ui.history.state).toMatchObject({ other: 1, gptConsoleNavIndex: 1 });
  await ui.move(-1);
  expect(ui.active()).toBe('tasks');
  expect(ui.toggle.getAttribute('aria-expanded')).toBe('false');
  expect([body.style.position, body.style.top, body.style.overflow, root.style.overflow]).toEqual([
    '',
    '13px',
    'clip',
    'visible',
  ]);
  expect(body.style.getPropertyPriority('top')).toBe('important');
  expect(ui.scrollTo).toHaveBeenCalledExactlyOnceWith(4, 271);
  expect(ui.setVisible).not.toHaveBeenCalled();
  expect(ui.history.back).not.toHaveBeenCalled();
  await ui.move(-1);
  expect(ui.active()).toBe('overview');
});

it('任务详情用原桥接关闭，返回保留页面和列表，重复打开只占一个临时项', async () => {
  const ui = host();
  ui.click('tasks');
  ui.closeDetail.mockClear();
  ui.setVisible.mockClear();
  ui.detail.open = true;
  await tick();
  ui.detail.open = true;
  await tick();
  expect(ui.entries().map((item) => item.hash)).toEqual(['#overview', '#tasks', '#tasks']);
  await ui.move(-1);
  expect(ui.detail.open).toBe(false);
  expect(ui.closeDetail).toHaveBeenCalledTimes(1);
  expect(ui.setVisible).not.toHaveBeenCalled();
  expect(ui.location.hash).toBe('#tasks');
  expect(ui.history.back).not.toHaveBeenCalled();
  await ui.move(-1);
  expect(ui.location.hash).toBe('#overview');
});

it.each(['遮罩', '关闭按钮', 'Escape', '当前菜单', '转为桌面'])(
  '侧栏通过%s关闭后，下一次返回直接到总览',
  async (action) => {
    const ui = host();
    ui.click('tasks');
    ui.toggle.click();
    if (action === '遮罩') ui.button('#sidebarScrim').click();
    if (action === '关闭按钮') ui.toggle.click();
    if (action === 'Escape') ui.doc.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' }));
    if (action === '当前菜单') ui.click('tasks');
    if (action === '转为桌面') ui.resize(false);
    await ui.settle();
    expect(ui.active()).toBe('tasks');
    expect(ui.doc.body.style.position).toBe('');
    expect(ui.scrollTo).toHaveBeenCalledTimes(1);
    await ui.move(-1);
    expect(ui.active()).toBe('overview');
  },
);

it('侧栏切换菜单和子菜单直接复用历史项，返回不经过已关闭的侧栏', async () => {
  const ui = host();
  ui.toggle.click();
  ui.click('tasks');
  await tick();
  ui.toggle.click();
  ui.button('[data-view="archived"]').click();
  await tick();
  expect(ui.entries().map((item) => item.hash)).toEqual(['#overview', '#tasks', '#codex/archived']);
  expect(ui.history.state).toMatchObject({ other: 1, gptConsoleNavIndex: 2 });
  expect(ui.history.back).not.toHaveBeenCalled();
  await ui.move(-1);
  expect(ui.active()).toBe('tasks');
  await ui.move(-1);
  expect(ui.active()).toBe('overview');
});

it('直接链接和刷新不创建新页面，前进到旧临时项时不重开详情或误退', async () => {
  const ui = host('#tasks');
  expect(ui.button('#navHistoryBack').disabled).toBe(true);
  ui.detail.open = true;
  await tick();
  expect(ui.button('#navHistoryBack').disabled).toBe(false);
  const refreshed = host('#tasks', true, ui.entries());
  await refreshed.settle();
  expect(refreshed.active()).toBe('tasks');
  expect(refreshed.entries()).toHaveLength(1);
  expect(refreshed.button('#navHistoryBack').disabled).toBe(true);
  await refreshed.move(1);
  await refreshed.settle();
  expect(refreshed.detail.open).toBe(false);
  expect(refreshed.location.hash).toBe('#tasks');
});

it('详情手动关闭和立即导航都不回退新页面', async () => {
  const ui = host();
  ui.click('tasks');
  ui.detail.open = true;
  await tick();
  ui.detail.open = false;
  await tick();
  ui.click('codex');
  await ui.settle();
  expect(ui.entries().map((item) => item.hash)).toEqual(['#overview', '#tasks', '#codex/active']);
  await ui.move(-1);
  expect(ui.active()).toBe('tasks');
  await ui.move(-1);
  expect(ui.active()).toBe('overview');
});

it('手动收起后马上重新打开，延迟到达的回退保留新侧栏', async () => {
  const ui = host('#tasks');
  ui.toggle.click();
  ui.toggle.click();
  await tick();
  ui.toggle.click();
  await ui.settle();
  expect(ui.entries()).toHaveLength(2);
  expect(ui.doc.body.classList.contains('sidebar-open')).toBe(true);
  await ui.move(-1);
  expect(ui.doc.body.classList.contains('sidebar-open')).toBe(false);
  expect(ui.entries()).toHaveLength(1);
});

it('桌面沿用页面导航，关闭详情与切页不创建临时历史项', async () => {
  const ui = host('#overview', false);
  ui.click('tasks');
  ui.toggle.click();
  ui.detail.open = true;
  await tick();
  expect(ui.entries()).toHaveLength(2);
  expect(ui.doc.body.classList.contains('sidebar-open')).toBe(false);
  await ui.move(-1);
  expect(ui.active()).toBe('overview');
  expect(ui.detail.open).toBe(false);
  expect(ui.history.back).not.toHaveBeenCalled();
  expect(ui.scrollTo).not.toHaveBeenCalled();
});

it('从别的模块打开任务详情时，顶栏返回只收详情，原子视图和地址不变', async () => {
  const ui = host('#codex/archived');
  ui.detail.open = true;
  await tick();
  ui.button('#navHistoryBack').click();
  await ui.settle();
  expect(ui.detail.open).toBe(false);
  expect(ui.active()).toBe('codex');
  expect(ui.location.hash).toBe('#codex/archived');
  expect(ui.button('#navHistoryBack').disabled).toBe(true);
});

it('详情打开时直接切页，关闭通知不得把新页面退回去', async () => {
  const ui = host();
  ui.click('tasks');
  ui.detail.open = true;
  await tick();
  ui.click('codex');
  await tick();
  expect(ui.detail.open).toBe(false);
  expect(ui.history.back).not.toHaveBeenCalled();
  expect(ui.entries().map((item) => item.hash)).toEqual(['#overview', '#tasks', '#codex/active']);
  await ui.move(-1);
  expect(ui.active()).toBe('tasks');
  expect(ui.detail.open).toBe(false);
});

it('刷新只恢复到孤立浮层记录时就地清掉标记，禁止误退到站外', async () => {
  const ui = host();
  ui.click('tasks');
  ui.toggle.click();
  const restored = host('#tasks', true, ui.entries().slice(-1));
  await tick();
  expect(restored.history.back).not.toHaveBeenCalled();
  expect(restored.active()).toBe('tasks');
  expect(restored.button('#navHistoryBack').disabled).toBe(true);
  expect(restored.history.state).not.toHaveProperty('gptConsoleNavOverlay');
});

it('桌面与手机互转只调整临时项，保留已打开的详情', async () => {
  const ui = host('#tasks', false);
  ui.detail.open = true;
  await tick();
  ui.resize(true);
  expect(ui.entries()).toHaveLength(2);
  ui.resize(false);
  await ui.settle();
  expect(ui.detail.open).toBe(true);
  expect(ui.entries()).toHaveLength(1);
  ui.detail.open = false;
  await tick();
  expect(ui.history.back).toHaveBeenCalledTimes(1);
});

it('手机筛选返回只请求取消控件，不离开列表或重新读取', async () => {
  const ui = host();
  ui.click('tasks');
  ui.setVisible.mockClear();
  const picker = ui.doc.createElement('dialog');
  picker.className = 'choice-sheet';
  ui.doc.body.append(picker);
  const cancel = vi.fn((event: Event) => {
    event.preventDefault();
    picker.open = false;
  });
  picker.addEventListener('cancel', cancel);
  picker.open = true;
  await tick();
  expect(ui.entries().map((entry) => entry.hash)).toEqual(['#overview', '#tasks', '#tasks']);
  await ui.move(-1);
  expect(cancel).toHaveBeenCalledTimes(1);
  expect(picker.open).toBe(false);
  expect(ui.active()).toBe('tasks');
  expect(ui.setVisible).not.toHaveBeenCalled();
  expect(ui.history.back).not.toHaveBeenCalled();
  await ui.move(-1);
  expect(ui.active()).toBe('overview');
});
