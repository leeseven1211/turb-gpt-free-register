import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { useAccountManualImport } from './useAccountManualImport';
import { deferred } from '../../../tests/support/accounts/uiTestSupport';

beforeEach(() => Object.defineProperty(document, 'hidden', { configurable: true, value: false }));
afterEach(() => vi.restoreAllMocks());

describe('账号手动导入状态', () => {
  it('提交原始文本并展示逐行结果，成功后刷新列表且不回显材料', async () => {
    const refresh = vi.fn(async () => undefined),
      notify = vi.fn();
    const importAccounts = vi.fn(async () => ({
      ok: true as const,
      imported_count: 1,
      duplicate_count: 1,
      invalid_count: 1,
      rows: [
        { line: 1, status: 'imported' as const, reason: '' },
        { line: 2, status: 'duplicate' as const, reason: '已存在' },
        { line: 3, status: 'invalid' as const, reason: '缺少 2FA 密钥' },
      ],
    }));
    const owner = useAccountManualImport({ importAccounts }, { refresh, notify });
    owner.setActive(true);
    owner.open();
    owner.update(
      'new@example.test----secret----totp----https://mail.test/code\nold@example.test----pw----key',
    );
    await owner.submit();
    expect(importAccounts).toHaveBeenCalledWith(
      'new@example.test----secret----totp----https://mail.test/code\nold@example.test----pw----key',
    );
    expect(refresh).toHaveBeenCalledOnce();
    expect(notify).toHaveBeenCalledExactlyOnceWith('账号导入完成：新增 1 个，跳过 1 个，无效 1 行', {
      tone: 'warning',
    });
    expect(owner.state.text).toBe('');
    expect(owner.state.result?.rows).toEqual([
      { line: 1, status: 'imported', reason: '' },
      { line: 2, status: 'duplicate', reason: '已存在' },
      { line: 3, status: 'invalid', reason: '缺少 2FA 密钥' },
    ]);
    expect(owner.state.result?.rows.some((row) => row.reason.includes('new@example.test'))).toBe(false);
    owner.dispose();
  });

  it('空白内容不发请求，关闭弹窗清除材料和结果', async () => {
    const importAccounts = vi.fn(),
      owner = useAccountManualImport({ importAccounts }, { refresh: vi.fn(), notify: vi.fn() });
    owner.setActive(true);
    owner.open();
    await owner.submit();
    expect(importAccounts).not.toHaveBeenCalled();
    expect(owner.state.error).toBe('请粘贴要导入的账号');
    owner.update('a@example.test----pw----key');
    owner.close();
    expect(owner.state.open).toBe(false);
    expect(owner.state.text).toBe('');
    expect(owner.state.result).toBeNull();
    owner.dispose();
  });

  it('提交期间只允许一次请求，失败保留输入但不生成材料回显', async () => {
    const pending = deferred<never>(),
      importAccounts = vi.fn(() => pending.promise),
      owner = useAccountManualImport({ importAccounts }, { refresh: vi.fn(), notify: vi.fn() });
    owner.setActive(true);
    owner.open();
    owner.update('a@example.test----pw----key');
    const first = owner.submit();
    await owner.submit();
    expect(importAccounts).toHaveBeenCalledOnce();
    pending.reject(new Error('服务暂不可用'));
    await first;
    expect(owner.state.error).toBe('服务暂不可用');
    expect(owner.state.text).toBe('a@example.test----pw----key');
    expect(owner.state.result).toBeNull();
    owner.dispose();
  });

  it('浏览器标签隐藏时仍记录已完成的导入，刷新失败与导入失败分开提示', async () => {
    const pending = deferred<{
      ok: true;
      imported_count: number;
      duplicate_count: number;
      invalid_count: number;
      rows: { line: number; status: 'imported' | 'duplicate' | 'invalid'; reason: string }[];
    }>();
    const refresh = vi.fn(async () => {
      throw new Error('列表读取失败');
    });
    const notify = vi.fn();
    const owner = useAccountManualImport(
      { importAccounts: vi.fn(() => pending.promise) },
      { refresh, notify },
    );
    owner.setActive(true);
    owner.open();
    owner.update('a@example.test----pw----key');
    const submit = owner.submit();
    Object.defineProperty(document, 'hidden', { configurable: true, value: true });
    pending.resolve({ ok: true, imported_count: 1, duplicate_count: 0, invalid_count: 0, rows: [] });
    await submit;
    expect(owner.state.result?.imported_count).toBe(1);
    expect(owner.state.text).toBe('');
    expect(owner.state.error).toBe('');
    expect(notify).toHaveBeenCalledExactlyOnceWith(
      expect.stringMatching(/导入完成.*账号列表刷新失败：列表读取失败/),
      { tone: 'warning' },
    );
    owner.dispose();
  });

  it('列表刷新返回失败状态时保留成功回执并单独提示刷新失败', async () => {
    const notify = vi.fn(),
      owner = useAccountManualImport(
        {
          importAccounts: vi.fn(async () => ({
            ok: true as const,
            imported_count: 1,
            duplicate_count: 0,
            invalid_count: 0,
            rows: [],
          })),
        },
        { refresh: vi.fn(async () => false), notify },
      );
    owner.setActive(true);
    owner.open();
    owner.update('a@example.test----pw----key');
    await owner.submit();
    expect(owner.state.result?.imported_count).toBe(1);
    expect(owner.state.text).toBe('');
    expect(owner.state.error).toBe('');
    expect(notify).toHaveBeenCalledExactlyOnceWith(
      '账号导入完成：新增 1 个，跳过 0 个，无效 0 行；账号列表刷新失败',
      { tone: 'warning' },
    );
    owner.dispose();
  });
});
