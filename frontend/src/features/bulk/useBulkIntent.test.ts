import { expect, it, vi } from 'vitest';
import { createBulkIntent } from './useBulkIntent';
import { BulkApiError } from '../../api/bulk';
import type { BulkApi, BulkStorage } from './contracts';
function memory(): BulkStorage {
  const map = new Map<string, string>();
  return {
    getItem: (key) => map.get(key) ?? null,
    setItem: (key, value) => {
      map.set(key, value);
    },
    removeItem: (key) => {
      map.delete(key);
    },
    key: (index) => [...map.keys()][index] ?? null,
    get length() {
      return map.size;
    },
  };
}
function api(reply: () => Promise<unknown>) {
  const calls: { path: string; options?: RequestInit }[] = [];
  const value: BulkApi = {
    async request<T>(path: string, options?: RequestInit) {
      calls.push({ path, options });
      return (await reply()) as T;
    },
  };
  return { value, calls };
}
it('storage denial prevents transmission before any idempotency request is sent', async () => {
  const store = memory();
  store.setItem = () => {
    throw new Error('blocked');
  };
  const network = api(async () => ({ id: '1' }));
  await expect(
    createBulkIntent(network.value, store, () => 'key-1').submit('create', '/batches', { name: 'A' }),
  ).rejects.toThrow('blocked');
  expect(network.calls).toHaveLength(0);
});
it('uncertain receipt reuses exact key/path/body and blocks changed content within scope', async () => {
  const store = memory();
  let fail = true;
  const network = api(async () => {
    if (fail) throw new Error('network');
    return { id: '9007199254740993' };
  });
  const random = vi.fn(() => 'key-original');
  const intent = createBulkIntent(network.value, store, random),
    body = { operation: { key: 'plan_check', version: 1 }, selection_id: '9007199254740994' };
  await expect(intent.submit('create', '/batches', body)).rejects.toThrow('network');
  await expect(intent.submit('create', '/batches', { name: 'changed' })).rejects.toMatchObject({
    code: 'request_receipt_pending',
  });
  expect(network.calls).toHaveLength(1);
  fail = false;
  const pending = intent.pending()[0]!;
  await expect(intent.recover(pending)).resolves.toEqual({ id: '9007199254740993' });
  expect(network.calls[1]).toEqual(network.calls[0]);
  expect(random).toHaveBeenCalledOnce();
  expect(intent.pending()).toHaveLength(0);
});
it('401 and 5xx retain request identity; explicit rejection releases it', async () => {
  for (const status of [401, 500, 409]) {
    const store = memory(),
      network = api(async () => {
        throw new BulkApiError('error', status);
      }),
      intent = createBulkIntent(network.value, store, () => 'key');
    await expect(intent.submit('control:1', '/batches/1/control', { action: 'pause' })).rejects.toMatchObject(
      { status },
    );
    expect(intent.pending()).toHaveLength(status === 409 ? 0 : 1);
  }
});
it('duplicate in-flight requests share one POST and accepted receipts survive storage cleanup failure', async () => {
  let resolve!: (value: unknown) => void;
  const network = api(
      () =>
        new Promise((done) => {
          resolve = done;
        }),
    ),
    store = memory(),
    intent = createBulkIntent(network.value, store, () => 'key');
  const first = intent.submit('create', '/batches', { name: 'A' }),
    second = intent.submit('create', '/batches', { name: 'A' });
  expect(network.calls).toHaveLength(1);
  resolve({ id: '1' });
  await expect(first).resolves.toEqual({ id: '1' });
  await expect(second).resolves.toEqual({ id: '1' });
  const accepted = api(async () => ({ id: '2' })),
    blocked = memory();
  blocked.removeItem = () => {
    throw new Error('storage unavailable');
  };
  await expect(
    createBulkIntent(accepted.value, blocked, () => 'key').submit('create', '/batches', { name: 'B' }),
  ).resolves.toEqual({ id: '2' });
});

const retryScope = 'retry:35';
const retryPath = '/batches/35/rounds';
const current = { view: 'current', round_id: null, observed_summary_revision: 7, observed_target_count: 2 };
const originalRetry = {
  source: current,
  selection: { kind: 'targets', target_ids: ['90', '11'] },
  retry_mode: 'automatic',
};

it('刷新后可重跑其他名单，旧版回执仍能用原键和原正文独立找回', async () => {
  const store = memory();
  store.setItem(
    'turb_bulk_intent:retry:35',
    JSON.stringify({
      key: 'legacy-key',
      signature: JSON.stringify({ path: retryPath, body: originalRetry }),
    }),
  );
  let offline = true;
  const network = api(async () => {
    if (offline) throw new BulkApiError('暂时不可用', 503);
    return { id: '53' };
  });
  const random = vi.fn(() => 'new-key');
  const first = createBulkIntent(network.value, store, random);
  const other = { ...originalRetry, selection: { kind: 'targets', target_ids: ['91'] } };
  await expect(first.submit(retryScope, retryPath, other)).rejects.toMatchObject({ status: 503 });

  offline = false;
  const restored = createBulkIntent(network.value, store, random);
  const pending = restored.pending();
  expect(pending.map((record) => record.key).sort()).toEqual(['legacy-key', 'new-key']);
  await restored.recover(pending.find((record) => record.key === 'new-key')!);
  expect(network.calls[1]).toEqual(network.calls[0]);
  expect(restored.pending().map((record) => record.key)).toEqual(['legacy-key']);

  await restored.submit(retryScope, retryPath, {
    ...originalRetry,
    source: { ...current, observed_summary_revision: 10, observed_target_count: 3 },
    selection: { kind: 'targets', target_ids: ['11', '90', '11'] },
  });
  expect(network.calls[2]?.options).toMatchObject({
    headers: { 'Idempotency-Key': 'legacy-key' },
    body: JSON.stringify(originalRetry),
  });
  expect(restored.pending()).toEqual([]);
  expect(random).toHaveBeenCalledOnce();
});

it('相同来源、状态集合和筛选条件的并发重试只发送一次', async () => {
  let accept!: (value: unknown) => void;
  const network = api(
    () =>
      new Promise((done) => {
        accept = done;
      }),
  );
  const intent = createBulkIntent(network.value, memory(), () => 'filter-key');
  const selection = {
    kind: 'result_filter',
    states: ['cancelled', 'failed'],
    result_filters: { status: 'x', active: true },
  };
  const original = { ...originalRetry, selection };
  const first = intent.submit(retryScope, retryPath, original);
  const second = intent.submit(retryScope, retryPath, {
    selection: {
      ...selection,
      states: ['failed', 'cancelled', 'failed'],
      result_filters: { active: true, status: 'x' },
    },
    source: { ...current, observed_target_count: 8 },
    retry_mode: 'automatic',
  });
  const both = Promise.all([first, second]);
  expect(network.calls).toHaveLength(1);
  expect(network.calls[0]?.options?.body).toBe(JSON.stringify(original));
  accept({ round_id: '54' });
  await expect(both).resolves.toEqual([{ round_id: '54' }, { round_id: '54' }]);
});

it('不同来源轮次、状态和额外筛选条件保留各自的未决回执', async () => {
  const store = memory();
  const network = api(async () => {
    throw new Error('连接中断');
  });
  let sequence = 0;
  const intent = createBulkIntent(network.value, store, () => `retry-${++sequence}`);
  const base = {
    source: { ...current, view: 'round', round_id: '4' },
    selection: { kind: 'result_filter', states: ['failed'], reason_codes: ['timeout'] },
  };
  const attempts = [
    base,
    { ...base, source: current },
    { ...base, source: { ...base.source, round_id: '5' } },
    { ...base, selection: { ...base.selection, states: ['cancelled'] } },
    { ...base, selection: { ...base.selection, reason_codes: ['closed'] } },
    { ...base, name: '独立重跑' },
  ];
  const results = await Promise.allSettled(
    attempts.map((body) => intent.submit(retryScope, retryPath, body)),
  );
  expect(
    results.every((result) => result.status === 'rejected' && result.reason.message === '连接中断'),
  ).toBe(true);
  expect(intent.pending().map((record) => record.body)).toEqual(attempts);
  expect(new Set(intent.pending().map((record) => record.key)).size).toBe(attempts.length);
});

it('同批次坏回执保留原件，其他回执可找回，新名单可提交', async () => {
  const store = memory();
  const bad = 'turb_bulk_intent:retry:35';
  store.setItem(bad, '{');
  store.setItem(
    `${bad}:good`,
    JSON.stringify({ key: 'good', signature: JSON.stringify({ path: retryPath, body: originalRetry }) }),
  );
  const network = api(async () => ({ round_id: '54' }));
  const intent = createBulkIntent(network.value, store, () => 'new');
  expect(intent.pending().map((record) => record.key)).toEqual(['good']);
  await intent.submit(retryScope, retryPath, originalRetry);
  await intent.submit(retryScope, retryPath, {
    ...originalRetry,
    selection: { kind: 'targets', target_ids: ['91'] },
  });
  expect(network.calls.map((call) => call.options?.headers)).toEqual([
    expect.objectContaining({ 'Idempotency-Key': 'good' }),
    expect.objectContaining({ 'Idempotency-Key': 'new' }),
  ]);
  expect(store.getItem(bad)).toBe('{');
});

it('存储读取受限时传递原错误，创建和控制请求仍校验原槽', async () => {
  const store = memory();
  const network = api(async () => ({ id: '1' }));
  const intent = createBulkIntent(network.value, store, () => 'new');
  for (const scope of ['create', 'control:35:pause']) {
    const key = `turb_bulk_intent:${scope}`;
    store.setItem(key, '{');
    await expect(intent.submit(scope, '/batches', { action: 'pause' })).rejects.toThrow();
    expect(store.getItem(key)).toBe('{');
  }
  store.setItem('turb_bulk_intent:retry:35', '{');
  store.getItem = () => {
    throw new Error('读取被拒绝');
  };
  expect(() => intent.pending()).toThrow('读取被拒绝');
  await expect(intent.submit(retryScope, retryPath, originalRetry)).rejects.toThrow('读取被拒绝');
  expect(network.calls).toHaveLength(0);
});
