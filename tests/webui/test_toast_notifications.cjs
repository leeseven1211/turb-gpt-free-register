const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const test = require('node:test');
const vm = require('node:vm');

function loadCommonToastHarness() {
  const source = fs.readFileSync(
    path.join(__dirname, '..', '..', 'webui', 'static', 'js', 'shared', 'common.js'),
    'utf8',
  );
  const listeners = new WeakMap();
  const makeEl = (tag) => {
    const el = {
      tagName: tag.toUpperCase(),
      className: '',
      dataset: {},
      attributes: {},
      children: [],
      style: {
        props: {},
        setProperty(k, v) { this.props[k] = v; },
      },
      textContent: '',
      innerHTML: '',
      offsetWidth: 0,
      parentNode: null,
      popoverOpen: false,
      popoverCalls: [],
      classList: {
        add(...names) {
          const set = new Set(el.className.split(/\s+/).filter(Boolean));
          names.forEach(n => set.add(n));
          el.className = Array.from(set).join(' ');
        },
        remove(...names) {
          const set = new Set(el.className.split(/\s+/).filter(Boolean));
          names.forEach(n => set.delete(n));
          el.className = Array.from(set).join(' ');
        },
        contains(name) {
          return el.className.split(/\s+/).filter(Boolean).includes(name);
        },
      },
      setAttribute(k, v) { this.attributes[k] = String(v); },
      getAttribute(k) { return this.attributes[k] ?? null; },
      append(...nodes) {
        nodes.forEach(n => {
          n.parentNode = this;
          this.children.push(n);
        });
      },
      appendChild(n) { this.append(n); return n; },
      prepend(n) {
        const idx = this.children.indexOf(n);
        if (idx >= 0) this.children.splice(idx, 1);
        n.parentNode = this;
        this.children.unshift(n);
      },
      remove() {
        if (!this.parentNode) return;
        const idx = this.parentNode.children.indexOf(this);
        if (idx >= 0) this.parentNode.children.splice(idx, 1);
        this.parentNode = null;
      },
      get childElementCount() { return this.children.length; },
      get firstElementChild() { return this.children[0] || null; },
      addEventListener(type, fn) {
        const map = listeners.get(this) || new Map();
        const arr = map.get(type) || [];
        arr.push(fn);
        map.set(type, arr);
        listeners.set(this, map);
      },
      dispatch(type) {
        const arr = listeners.get(this)?.get(type) || [];
        arr.forEach(fn => fn({ target: this }));
      },
      matches(selector) {
        if (selector === ':popover-open') return this.popoverOpen;
        return false;
      },
      showPopover() {
        this.popoverOpen = true;
        this.popoverCalls.push('show');
      },
      hidePopover() {
        this.popoverOpen = false;
        this.popoverCalls.push('hide');
      },
    };
    return el;
  };

  const container = makeEl('div');
  let openDialog = false;
  let now = 1000;
  let nextTimerId = 1;
  const timers = new Map();

  const context = {
    console,
    Date: { now: () => now },
    Math,
    Number,
    String,
    Array,
    Boolean,
    RegExp,
    Error,
    Promise,
    Map,
    Set,
    URLSearchParams,
    MutationObserver: class { observe() {} disconnect() {} },
    localStorage: { getItem: () => null, setItem() {}, removeItem() {} },
    document: {
      querySelector(sel) {
        if (sel === '#toast') return container;
        if (sel === 'dialog[open]') return openDialog ? { tagName: 'DIALOG' } : null;
        return null;
      },
      querySelectorAll: () => [],
      getElementById: id => (id === 'toast' ? container : null),
      createElement: makeEl,
      addEventListener() {},
      body: makeEl('body'),
      documentElement: makeEl('html'),
    },
    window: {
      isSecureContext: false,
      addEventListener() {},
      location: { search: '', pathname: '/', hash: '' },
      history: { replaceState() {} },
    },
    navigator: {},
    requestAnimationFrame(fn) { fn(); },
    setTimeout(fn, delay) {
      const id = nextTimerId++;
      timers.set(id, { fn, runAt: now + Number(delay || 0) });
      return id;
    },
    clearTimeout(id) { timers.delete(id); },
    setInterval() { return 0; },
    clearInterval() {},
  };
  context.window.document = context.document;
  context.globalThis = context;
  vm.runInNewContext(source, context);

  return {
    showToast: context.showToast,
    container,
    setOpenDialog(v) { openDialog = Boolean(v); },
    advance(ms) {
      const target = now + ms;
      while (true) {
        let next = null;
        for (const [id, entry] of timers.entries()) {
          if (entry.runAt <= target && (!next || entry.runAt < next.entry.runAt)) {
            next = { id, entry };
          }
        }
        if (!next) break;
        timers.delete(next.id);
        now = next.entry.runAt;
        next.entry.fn();
      }
      now = target;
    },
  };
}

test('showToast 支持右上角堆叠、语义自动识别与自动消失', () => {
  const h = loadCommonToastHarness();
  h.showToast('配置已保存 · 数据库版本 3');
  h.showToast('连接测试失败：超时');
  assert.equal(h.container.children.length, 2);
  assert.equal(h.container.children[0].dataset.toastTone, 'error');
  assert.equal(h.container.children[0].getAttribute('role'), 'alert');
  assert.equal(h.container.children[1].dataset.toastTone, 'success');
  assert.equal(h.container.children[1].getAttribute('role'), 'status');
  assert.equal(h.container.popoverOpen, true);

  // 成功提示 3200ms + 200ms 退场后消失，错误提示 5500ms 内仍保留
  h.advance(3500);
  assert.equal(h.container.children.length, 1);
  assert.equal(h.container.children[0].dataset.toastTone, 'error');

  // 错误提示也自动消失并关闭 popover
  h.advance(2500);
  assert.equal(h.container.children.length, 0);
  assert.equal(h.container.popoverOpen, false);
});

test('showToast 去重刷新、悬停暂停、数量上限以及原生 dialog 顶层置顶', () => {
  const h = loadCommonToastHarness();
  h.showToast('已复制');
  h.showToast('已复制');
  assert.equal(h.container.children.length, 1);

  // 悬停暂停后不会在原定时长内消失
  const item = h.container.children[0];
  item.dispatch('mouseenter');
  h.advance(5000);
  assert.equal(h.container.children.length, 1);
  item.dispatch('mouseleave');
  h.advance(1600);
  assert.equal(h.container.children.length, 1);
  h.advance(2000);
  assert.equal(h.container.children.length, 0);

  // 打开 dialog 后触发通知，会重新 showPopover 置顶到 dialog 之上
  h.showToast('普通通知');
  h.setOpenDialog(true);
  h.showToast('弹窗内通知', { tone: 'warning' });
  assert.deepEqual(h.container.popoverCalls.slice(-2), ['hide', 'show']);

  // 最多堆叠 5 条
  for (let i = 0; i < 8; i += 1) h.showToast(`任务 ${i} 已启动`);
  assert.equal(h.container.children.length, 5);
});
