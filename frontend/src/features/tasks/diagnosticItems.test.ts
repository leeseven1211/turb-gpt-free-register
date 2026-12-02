// @vitest-environment jsdom
import {afterEach, describe, expect, it, vi} from 'vitest';
import {tasksApi, type DiagnosticDetailRef} from '../../api/tasks';
import {actionFacts} from './diagnostic';

afterEach(() => vi.restoreAllMocks());
describe('诊断事实与分页明细', () => {
  it('保存失败不覆盖已确认的远端成功', () => {
    expect(actionFacts({operation: 'credential_persist', request_id: null, evidence_ref: null,
      submission: 'submitted', response: 'received', business_result: 'confirmed_success', local_result: 'save_failed'}))
      .toEqual([{axis: '提交', text: '已提交'}, {axis: '响应', text: '已收到响应'}, {axis: '远端结果', text: '已确认成功'}, {axis: '本地保存', text: '保存失败'}]);
  });
  it('批量引用保持大ID并沿原API读取下一页', async () => {
    const fetch = vi.spyOn(globalThis, 'fetch').mockResolvedValue(new Response(JSON.stringify({ok: true, items: [{key: '7', status: 'failed'}], item_count: 30, next_offset: 25}), {status: 200, headers: {'Content-Type': 'application/json'}}));
    const result = await tasksApi.diagnosticItems({kind: 'bulk_items', task_id: '9007199254740993', run_id: '9007199254740994', command_id: '9007199254740995'});
    expect(String(fetch.mock.calls[0]![0])).toContain('/api/bulk-mutations/9007199254740995?offset=0&limit=25');
    expect(result).toMatchObject({total: 30, next_offset: 25, items: [{key: '7', status: 'failed'}]});
  });
  it.each(['task_results', 'child_runs'] as const)('%s 的每页请求固定历史 Task/Run 并由服务端分页', async kind => {
    const fetch = vi.spyOn(globalThis, 'fetch').mockImplementation(async input => {
      const url = new URL(String(input), 'http://localhost');
      const offset = Number(url.searchParams.get('offset'));
      return new Response(JSON.stringify({ok: true, items: [{task_id: '9007199254740997', run_id: '9007199254740998', ordinal: offset}],
        total: 10000, offset, next_offset: offset + 25, task: {runs: []}, progress: {outcome: {}}}),
        {status: 200, headers: {'Content-Type': 'application/json'}});
    });
    const ref = {kind, task_id: '9007199254740993', run_id: '9007199254740995'} as DiagnosticDetailRef;
    const first = await tasksApi.diagnosticItems(ref, 0, 25);
    const second = await tasksApi.diagnosticItems(ref, 25, 25);
    expect(fetch.mock.calls.map(call => String(call[0]))).toEqual([
      `/api/operations/9007199254740993/runs/9007199254740995/diagnostic-items?kind=${kind}&offset=0&limit=25`,
      `/api/operations/9007199254740993/runs/9007199254740995/diagnostic-items?kind=${kind}&offset=25&limit=25`,
    ]);
    expect(first.items).toEqual([{task_id: '9007199254740997', run_id: '9007199254740998', ordinal: 0}]);
    expect(second).toMatchObject({items: [{ordinal: 25}], total: 10000, offset: 25, next_offset: 50});
  });
});
