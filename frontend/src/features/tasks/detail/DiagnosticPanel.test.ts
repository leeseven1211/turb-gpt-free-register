import { mount } from '@vue/test-utils';
import { describe, expect, it } from 'vitest';
import type { TaskDiagnostic } from '../../../api/tasks';
import DiagnosticPanel from './DiagnosticPanel.vue';

function scanDiagnostic(aggregate: TaskDiagnostic['aggregate']): TaskDiagnostic {
  return {
    schema_version: 1,
    catalog_version: 1,
    origin: 'structured',
    scope: {
      task_type: 'sub2api_scan',
      task_id: '51',
      run_id: '52',
      run_uuid: 'scan-run',
      execution_id: 'scan-worker',
      attempt_id: null,
    },
    basis: {
      source_token: 'scan-source',
      terminal_status: 'success',
      execution_id: 'scan-worker',
      completed_at: null,
      evidence_tokens: [],
    },
    primary: null,
    last_success: null,
    last_observed_stage: null,
    actions: [],
    issues: [],
    related_causes: [],
    aggregate,
  };
}

describe('扫描诊断的稀疏汇总', () => {
  it.each([
    ['缺失', undefined],
    ['null', null],
  ])('计数 %s 时保留原因与子任务入口，不伪造总计', async (_name, counts) => {
    const wrapper = mount(DiagnosticPanel, {
      props: {
        state: 'ready',
        diagnostic: scanDiagnostic({
          ...(counts === undefined ? {} : { counts }),
          reason_groups: [
            {
              reason_code: 'remote_scan_failed',
              count: 2,
              samples: [{ kind: 'run_result', task_id: '61', run_id: '62' }],
            },
          ],
        }),
      },
    });
    try {
      const aggregate = wrapper.get('[aria-label="逐项结果汇总"]');
      expect(aggregate.text()).toContain('未记录逐项数量统计');
      expect(aggregate.text()).toContain('远端账号扫描失败：2');
      expect(aggregate.text()).not.toContain('总计 0');
      await aggregate.get('button').trigger('click');
      expect(wrapper.emitted('child')).toEqual([['61', '62']]);
      expect(wrapper.get('.tc-technical pre').text()).toContain('"reason_code": "remote_scan_failed"');
    } finally {
      wrapper.unmount();
    }
  });

  it('完整汇总仍显示后端保存的数量与结果', () => {
    const wrapper = mount(DiagnosticPanel, {
      props: {
        state: 'ready',
        diagnostic: scanDiagnostic({
          observed_outcome: 'partial_failure',
          counts: { total: 6, succeeded: 3, failed: 2, skipped: 1 },
          reason_groups: [{ reason_code: 'remote_scan_failed', count: 2, samples: [] }],
          detail_ref: null,
        }),
      },
    });
    try {
      const aggregate = wrapper.get('[aria-label="逐项结果汇总"]');
      expect(aggregate.text()).toContain('部分失败');
      expect(aggregate.text()).toContain('总计 6 · 成功 3 · 失败 2 · 跳过 1');
      expect(aggregate.text()).toContain('远端账号扫描失败：2');
      expect(aggregate.text()).not.toContain('未记录逐项数量统计');
    } finally {
      wrapper.unmount();
    }
  });
});
