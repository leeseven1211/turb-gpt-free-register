export const record = (value: unknown): Record<string, unknown> =>
  value && typeof value === 'object' && !Array.isArray(value) ? (value as Record<string, unknown>) : {};
export const display = (value: unknown, fallback = '—') =>
  typeof value === 'string' || typeof value === 'number' ? String(value) : fallback;
export const objects = (value: unknown): Record<string, unknown>[] => (Array.isArray(value) ? value.map(record) : []);

export const waitReason = (value: unknown) => {
  const item = record(value);
  const code = display(item.code || item.reason || value);
  const count = item.occupied != null && item.limit != null ? `（${item.occupied}/${item.limit}）` : '';
  const labels: Record<string, string> = {
    global_capacity: '等待全局空位',
    type_capacity: '等待本类空位',
    batch_capacity: '等待当前批次空位',
    account_busy: '账号正由其他任务使用',
    email_busy: '邮箱资源忙碌',
    runtime_not_ready: '执行服务尚未就绪',
    concurrency_policy_migration_required: '等待配置并发迁移策略',
    not_due: '等待下次平台查询',
    fairness_turn: '等待公平调度轮次',
    executor_capacity: '等待执行承载空位',
    resource_capacity: '等待业务资源空位',
    scheduler_store_unavailable: '调度存储暂不可用',
    permit_owner_lost: '执行许可归属已变化',
    execution_active: '上一执行仍在退出或清理',
  };
  return labels[code] ? labels[code] + count : `调度等待原因未登记（${code || '缺少原因代码'}）`;
};
