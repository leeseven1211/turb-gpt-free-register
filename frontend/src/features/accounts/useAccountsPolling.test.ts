// @vitest-environment jsdom
import {describe, expect, it, vi} from 'vitest';
import type {AccountStatusRow, AccountStatusesResponse, AccountsListResponse} from '../../api/accounts';
import {accountRow as row, deferred} from './uiTestSupport';
import {documentHidden, listResult, settle, setup, statusResult, statusRow} from './accountsControllerTestSupport';

describe('Accounts owner status 唯一轮询与生命周期', () => {
  it('compact plan_summary 保留每项真实 plan，缺失 plan 时回退 Plus', async () => {
    const h = setup();
    const summary = {
      promotions: [
        {kind: 'free_trial', plan: 'team'},
        {kind: 'discount'},
        {kind: 'other_promo', plan: 'go'},
      ],
      countries: [{
        country: 'US',
        status: 'success',
        promotions: [
          {kind: 'free_trial', plan: 'team'},
          {kind: 'discount'},
        ],
      }],
    } as unknown as AccountStatusRow['plan_summary'];
    h.handlers.statuses = async () => statusResult([statusRow(1, {plan_summary: summary}), statusRow(2)]);
    h.owner.setVisible(true); await settle(); await h.owner.pollStatuses();
    expect(h.owner.items.value[0]?.account_promotions).toEqual([
      {kind: 'free_trial', plan: 'team'},
      {kind: 'discount', plan: 'plus'},
      {kind: 'other_promo', plan: 'go'},
    ]);
    expect(h.owner.items.value[0]?.plan_check_country_results).toEqual([{
      country: 'US',
      status: 'success',
      result: {account_promotions: [
        {kind: 'free_trial', plan: 'team'},
        {kind: 'discount', plan: 'plus'},
      ]},
    }]);
  });

  it('只有一个 5 秒 timer，重复 visible 不增加轮询，隐藏后完全停止', async () => {
    const h = setup(); h.owner.setVisible(true); h.owner.setVisible(true); await settle();
    await vi.advanceTimersByTimeAsync(4999); expect(h.statusCalls).toHaveLength(0);
    await vi.advanceTimersByTimeAsync(1); expect(h.statusCalls).toHaveLength(1);
    h.owner.setVisible(true); h.owner.setVisible(true);
    await vi.advanceTimersByTimeAsync(5000); expect(h.statusCalls).toHaveLength(2);
    h.owner.setVisible(false); await vi.advanceTimersByTimeAsync(20000);
    expect(h.statusCalls).toHaveLength(2); expect(h.detailsCalls).toHaveLength(0);
    h.owner.setVisible(true); h.owner.setVisible(true); await settle();
    expect(h.listCalls).toHaveLength(2);
    await vi.advanceTimersByTimeAsync(5000); expect(h.statusCalls).toHaveLength(3);
  });

  it('list 未完成时不发 status，status 未完成时不重叠；刷新会失效旧 status', async () => {
    const h = setup(); const pendingList = deferred<AccountsListResponse>(); const pendingStatus = deferred<AccountStatusesResponse>();
    h.handlers.list = () => pendingList.promise; h.handlers.statuses = () => pendingStatus.promise;
    h.owner.setVisible(true); await settle(); await vi.advanceTimersByTimeAsync(10000);
    await expect(h.owner.pollStatuses()).resolves.toBe(false);
    expect(h.statusCalls).toHaveLength(0);
    pendingList.resolve(listResult()); await settle();
    const firstPoll = h.owner.pollStatuses();
    expect(h.statusCalls).toHaveLength(1); expect(h.owner.polling.value).toBe(true);
    await expect(h.owner.pollStatuses()).resolves.toBe(false);
    await vi.advanceTimersByTimeAsync(15000); expect(h.statusCalls).toHaveLength(1);
    h.handlers.list = async () => listResult([row(1, {email: 'new@example.test'}), row(2)]);
    await h.owner.refresh(); expect(h.statusCalls[0]!.signal?.aborted).toBe(true);
    pendingStatus.resolve(statusResult([statusRow(1, {email: 'stale@example.test'}), statusRow(2)]));
    await expect(firstPoll).resolves.toBe(false);
    expect(h.owner.items.value[0]?.email).toBe('new@example.test');
    expect(h.listCalls).toHaveLength(2);
  });

  it('隐藏会 abort list；隐藏期间只保存最终查询，旧读取即使忽略 abort 也不写入', async () => {
    const h = setup(); const pending = deferred<AccountsListResponse>(); h.handlers.list = () => pending.promise;
    h.owner.setVisible(true); await settle(); h.owner.setVisible(false);
    expect(h.listCalls[0]!.signal?.aborted).toBe(true);
    h.owner.setViewScope('archived'); h.owner.updateFilters({source: ['future_source']}); await h.owner.refresh();
    pending.resolve(listResult([row(99)])); await settle(); await vi.advanceTimersByTimeAsync(15000);
    expect(h.listCalls).toHaveLength(1); expect(h.statusCalls).toHaveLength(0); expect(h.owner.items.value).toEqual([]);
    h.handlers.list = async () => listResult([row(2)]); h.owner.setVisible(true); await settle();
    expect(h.listCalls).toHaveLength(2);
    expect(h.listCalls[1]!.params).toMatchObject({archived: 'only', source: 'future_source', page: '1'});
    expect(h.owner.items.value.map(item => item.id)).toEqual([2]);
  });

  it('document 隐藏会 abort status；恢复只读一次且不改变筛选和选择', async () => {
    const h = setup(); h.owner.updateFilters({source: ['outlook']}); h.owner.setVisible(true); await settle();
    h.owner.toggle('1', true); const pending = deferred<AccountStatusesResponse>(); h.handlers.statuses = () => pending.promise;
    const polling = h.owner.pollStatuses(); await settle(); documentHidden(true);
    expect(h.statusCalls[0]!.signal?.aborted).toBe(true);
    pending.resolve(statusResult([statusRow(1, {email: 'hidden@example.test'}), statusRow(2)])); await polling;
    await vi.advanceTimersByTimeAsync(15000); expect(h.statusCalls).toHaveLength(1);
    expect(h.owner.items.value[0]?.email).toBe('account-1@example.test');
    documentHidden(false); await settle();
    expect(h.listCalls).toHaveLength(2); expect(h.listCalls[1]!.params.source).toBe('outlook');
    expect([...h.owner.selected.value]).toEqual(['1']);
    h.owner.setVisible(false); documentHidden(true); documentHidden(false); await settle();
    expect(h.listCalls).toHaveLength(2);
  });

  it('scope 卸载取消 list、搜索防抖和监听；迟到请求与恢复事件均无写入或新读取', async () => {
    const h = setup(); const pending = deferred<AccountsListResponse>(); h.handlers.list = () => pending.promise;
    h.owner.setVisible(true); await settle(); h.owner.setSearchDraft('scheduled'); h.scope.stop();
    expect(h.listCalls[0]!.signal?.aborted).toBe(true);
    pending.resolve(listResult([row(99)])); await settle(); await vi.advanceTimersByTimeAsync(15000);
    documentHidden(true); documentHidden(false); h.owner.setVisible(true); await h.owner.refresh(); await settle();
    expect(h.listCalls).toHaveLength(1); expect(h.statusCalls).toHaveLength(0);
    expect(h.owner.items.value).toEqual([]); expect(h.owner.loading.value).toBe(false);
    expect(vi.getTimerCount()).toBe(0);
  });

  it('换页后的旧 status 不合并旧邮箱、不触发多余全量刷新', async () => {
    const h = setup();
    h.handlers.list = async call => listResult(call.page === 1 ? [row(1), row(2)] : [row(11), row(12)], {page: call.page, total: 40});
    h.owner.setVisible(true); await settle(); const pending = deferred<AccountStatusesResponse>(); h.handlers.statuses = () => pending.promise;
    const polling = h.owner.pollStatuses(); await settle(); h.owner.setPage(2); await settle();
    expect(h.statusCalls[0]!.signal?.aborted).toBe(true);
    pending.resolve(statusResult([statusRow(1, {email: 'old@example.test'}), statusRow(2)], {total: 40})); await polling; await settle();
    expect(h.owner.items.value.map(item => item.id)).toEqual([11, 12]); expect(h.owner.page.value).toBe(2);
    expect(h.listCalls).toHaveLength(2); expect(h.owner.error.value).toBe('');
  });

  it('status_fields 中缺失值删除旧字段，显式 null 保留，同 revision 不再次写入', async () => {
    const h = setup();
    h.handlers.list = async () => listResult([row(1, {plan_check_error: 'old failure', codex_error: 'old codex', note: 'untouched'})]);
    h.handlers.statuses = async () => statusResult([statusRow(1, {codex_error: null})],
      {fields: ['plan_check_error', 'codex_error'], revision: 'same'});
    h.owner.setVisible(true); await settle(); await h.owner.pollStatuses();
    expect(Object.hasOwn(h.owner.items.value[0]!, 'plan_check_error')).toBe(false);
    expect(h.owner.items.value[0]!.codex_error).toBeNull(); expect(h.owner.items.value[0]!.note).toBe('untouched');
    const acceptedRows = h.owner.items.value;
    h.handlers.statuses = async () => statusResult([statusRow(1, {codex_error: 'should not repaint'})],
      {fields: ['codex_error'], revision: 'same'});
    await expect(h.owner.pollStatuses()).resolves.toBe(true);
    expect(h.owner.items.value).toBe(acceptedRows); expect(h.owner.items.value[0]!.codex_error).toBeNull();
    expect(h.listCalls).toHaveLength(1); expect(h.detailsCalls).toHaveLength(0);
  });

  it('风险分类不变时合并封号扫描结果，清除旧错误并复用分面', async () => {
    const h = setup();
    const facets = {risk: [{value: 'detected', count: 1}]};
    h.handlers.list = async () => listResult([row(1, {
      deactivation_mail_detected: true, deactivation_mail_scan_status: 'running',
      deactivation_mail_error: '旧错误', note: '原备注',
    })], {facets});
    const mailFields = {
      deactivation_mail_scan_status: 'success',
      deactivation_mail_detected: true,
      deactivation_mail_checked_at: '2026-12-10T01:05:00Z',
      deactivation_mail_received_at: '2026-12-10T01:02:00Z',
      deactivation_mail_subject: '账号状态通知',
      deactivation_mail_sender: 'sender@example.test',
    };
    h.handlers.statuses = async () => statusResult([{...statusRow(1), ...mailFields}], {
      fields: [...Object.keys(mailFields), 'deactivation_mail_error'],
    });
    h.owner.setVisible(true);
    await settle();
    await expect(h.owner.pollStatuses()).resolves.toBe(true);
    expect(h.owner.getRowSnapshot('1')).toMatchObject({...mailFields, note: '原备注'});
    expect(h.owner.getRowSnapshot('1')).not.toHaveProperty('deactivation_mail_error');
    expect(h.listCalls).toHaveLength(1);
    expect(h.statusCalls).toHaveLength(1);
    expect(h.owner.facets.value).toEqual(facets);
  });

  it('原风险为未发现的复查结束仍为未发现，不重复请求分面', async () => {
    const h = setup();
    const facets = {risk: [{value: 'clear', count: 1}]};
    h.handlers.list = async () => listResult([row(1, {deactivation_mail_scan_status: 'success'})], {facets});
    h.handlers.statuses = async () => statusResult([statusRow(1, {
      deactivation_mail_scan_status: 'running', deactivation_mail_detected: false,
    })], {revision: 'running', fields: ['deactivation_mail_scan_status', 'deactivation_mail_detected']});
    h.owner.setVisible(true);
    await settle();
    await h.owner.pollStatuses();
    expect(h.owner.getRowSnapshot('1')?.deactivation_mail_scan_status).toBe('running');
    h.handlers.statuses = async () => statusResult([statusRow(1, {
      deactivation_mail_scan_status: 'success', deactivation_mail_detected: false,
    })], {revision: 'finished', fields: ['deactivation_mail_scan_status', 'deactivation_mail_detected']});
    await expect(h.owner.pollStatuses()).resolves.toBe(true);
    expect(h.owner.getRowSnapshot('1')?.deactivation_mail_scan_status).toBe('success');
    expect(h.listCalls).toHaveLength(1);
    expect(h.owner.facets.value).toEqual(facets);
  });

  it('分面补读未返回时先显示复查终态，相同 revision 仍重试超时的分面', async () => {
    const h = setup();
    const facets = {risk: [{value: 'clear', count: 1}]};
    h.handlers.list = async () => listResult([row(1, {deactivation_mail_scan_status: 'success'})], {facets});
    h.handlers.statuses = async () => statusResult([statusRow(1, {
      deactivation_mail_scan_status: 'running', deactivation_mail_detected: false,
    })], {revision: 'running', fields: ['deactivation_mail_scan_status', 'deactivation_mail_detected']});
    h.owner.setVisible(true);
    await settle();
    await h.owner.pollStatuses();
    expect(h.listCalls).toHaveLength(1);

    const resumedFacets = {risk: [{value: 'pending', count: 1}]};
    h.handlers.statuses = async () => statusResult([statusRow(1, {
      deactivation_mail_scan_status: 'failed', deactivation_mail_detected: false,
    })], {revision: 'failed', fields: ['deactivation_mail_scan_status', 'deactivation_mail_detected']});
    const facetRead = deferred<AccountsListResponse>();
    h.handlers.list = () => facetRead.promise;
    const compact = h.owner.pollStatuses();
    await settle();
    expect(h.owner.getRowSnapshot('1')?.deactivation_mail_scan_status).toBe('failed');
    await expect(compact).resolves.toBe(true);
    expect(h.owner.facets.value).toEqual(facets);
    facetRead.reject(new Error('分面读取超时'));
    await settle();
    expect(h.owner.getRowSnapshot('1')?.deactivation_mail_scan_status).toBe('failed');
    expect(h.owner.facets.value).toEqual(facets);
    h.handlers.list = async () => listResult([row(1, {deactivation_mail_scan_status: 'failed'})], {facets: resumedFacets});
    await expect(h.owner.pollStatuses()).resolves.toBe(true);
    await settle();
    expect(h.owner.facets.value).toEqual(resumedFacets);
    expect(h.listCalls.map(call => call.includeFacets)).toEqual([true, true, true]);
    await h.owner.pollStatuses();
    expect(h.listCalls).toHaveLength(3);
  });

  it('扫描在翻页期间完成，返回后复用的旧分面会重新计算', async () => {
    const h = setup();
    let scanStatus = 'running';
    const pending = {risk: [{value: 'pending', count: 40}]};
    const finished = {risk: [{value: 'pending', count: 39}, {value: 'clear', count: 1}]};
    h.handlers.list = async call => listResult([
      call.page === 1 ? row(1, {deactivation_mail_scan_status: scanStatus}) : row(21),
    ], {
      page: call.page, size: call.size, total: 40,
      facets: call.includeFacets ? (scanStatus === 'success' ? finished : pending) : {},
    });
    h.handlers.statuses = async call => statusResult([
      statusRow(1, {deactivation_mail_scan_status: scanStatus, deactivation_mail_detected: false}),
    ], {
      page: call.page, size: call.size, total: 40,
      revision: scanStatus, fields: ['deactivation_mail_scan_status', 'deactivation_mail_detected'],
    });
    h.owner.setVisible(true);
    await settle();
    h.owner.toggle('1', true);
    h.owner.setPage(2);
    await settle();
    scanStatus = 'success';
    h.owner.setPage(1);
    await settle();
    expect(h.owner.getRowSnapshot('1')?.deactivation_mail_scan_status).toBe('success');
    expect(h.owner.facets.value).toEqual(pending);
    expect(h.listCalls.map(({page, includeFacets}) => [page, includeFacets])).toEqual([
      [1, true], [2, false], [1, false],
    ]);
    await expect(h.owner.pollStatuses()).resolves.toBe(true);
    await settle();
    expect(h.owner.facets.value).toEqual(finished);
    expect(h.listCalls.map(({page, includeFacets}) => [page, includeFacets])).toEqual([
      [1, true], [2, false], [1, false], [1, true],
    ]);
    expect([...h.owner.selected.value]).toEqual(['1']);
  });

  it.each([
    ['IDs', [statusRow(1), statusRow(3)], 2],
    ['length', [statusRow(1)], 2],
    ['total', [statusRow(1), statusRow(2)], 3],
  ] as const)('status %s 变化只触发一次列表刷新并保留选择', async (_kind, items, total) => {
    const h = setup(); h.owner.setVisible(true); await settle(); h.owner.toggle('1', true);
    h.handlers.statuses = async () => statusResult([...items], {total});
    await h.owner.pollStatuses(); await settle();
    expect(h.listCalls).toHaveLength(2); expect([...h.owner.selected.value]).toEqual(['1']);
    expect(h.detailsCalls).toHaveLength(0);
  });

  it.each(['plan_check_status'] as const)('%s 从运行到终态要完整刷新一次', async field => {
    const h = setup(); let reads = 0;
    h.handlers.list = async () => listResult([row(1, {[field]: reads++ === 0 ? 'running' : 'success', note: reads > 1 ? 'after terminal' : 'before'})]);
    h.handlers.statuses = async () => statusResult([statusRow(1, {[field]: 'success'})], {fields: [field]});
    h.owner.setVisible(true); await settle(); await h.owner.pollStatuses(); await settle();
    expect(h.listCalls).toHaveLength(2); expect(h.owner.items.value[0]?.note).toBe('after terminal');
  });
});
