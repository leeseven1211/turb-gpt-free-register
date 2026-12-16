import { computed } from 'vue';
import { afterEach, describe, expect, it } from 'vitest';
import catalog from '../generated/task-error-labels.json';
import diagnostic from '../generated/task-diagnostic-labels.json';
import {
  ensureDiagnosticLabels,
  resetDiagnosticLabelsForTests,
  seedDiagnosticLabelsForTests,
} from './diagnosticLabels';
import { shortErrorLabel } from './errorLabels';

afterEach(() => {
  seedDiagnosticLabelsForTests(diagnostic);
});

describe('同源错误短语适配', () => {
  it('五个结构化字段共用诊断原因和别名，保留各自的精确短语', () => {
    const reasons: Record<string, string> = diagnostic.reasonLabels;
    const aliases = Object.fromEntries(
      Object.entries(diagnostic.aliases).map(([alias, key]) => [alias, reasons[key]]),
    );
    for (const field of catalog.lookupFields) {
      const overrides = field.includes('display') ? catalog.displayOverrides : catalog.codeOverrides;
      for (const [code, expected] of Object.entries({ ...reasons, ...aliases, ...overrides })) {
        expect(shortErrorLabel({ [field]: code }), code).toBe(expected);
      }
    }
  });

  it('同码短语有差异时，显示码和原因码各自保留原有优先级', () => {
    expect(shortErrorLabel({ cause_code: 'password_recovery_unconfirmed' })).toBe('候选密码未确认');
    expect(shortErrorLabel({ cause_display_code: 'AUTH-PWD-REC-001' })).toBe('候选密码未确认');
    expect(shortErrorLabel({ code: 'AUTH-PWD-REC-001' })).toBe('密码恢复候选待确认');
    expect(shortErrorLabel({ code: 'external.email', cause_code: 'email_otp_timeout' })).toBe(
      '验证码等待超时',
    );
  });

  it('动态 HTTP 错误保留事实，未命中时沿用分类或默认短语', () => {
    expect(shortErrorLabel({ cause_display_code: 'OA-PWD-401' })).toBe('密码请求未授权');
    expect(shortErrorLabel({ cause_display_code: 'OA-PWD-429' })).toBe('密码请求受限流');
    expect(shortErrorLabel({ cause_display_code: 'OA-PWD-503' })).toBe('密码服务端异常');
    expect(shortErrorLabel({ code: 'workflow.password_recovery.checkpoint' })).toBe('密码恢复流程异常');
    for (const [category, expected] of Object.entries(catalog.categoryLabels)) {
      expect(shortErrorLabel({ category })).toBe(expected);
      expect(shortErrorLabel({ source: category })).toBe(expected);
    }
    expect(shortErrorLabel({ summary: '401 deactivated' })).toBe(catalog.fallback);
    expect(shortErrorLabel({ code: '__proto__' })).toBe(catalog.fallback);
  });

  it('词表未加载时安全回退基础目录，并在异步加载完成后响应式更新', async () => {
    resetDiagnosticLabelsForTests();
    const candidate = Object.entries(diagnostic.reasonLabels).find(
      ([code, expected]) => shortErrorLabel({ cause_code: code }) !== expected,
    );
    expect(candidate).toBeDefined();
    const [code, expected] = candidate!;
    const label = computed(() => shortErrorLabel({ cause_code: code }));
    expect(label.value).not.toBe(expected);

    await ensureDiagnosticLabels();
    expect(label.value).toBe(expected);
  });
});
