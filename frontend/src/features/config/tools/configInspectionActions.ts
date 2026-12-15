import { configToolRequests } from '../../../api/config/tools';
import type { ConfigActionRuntime } from './useConfigActionState';
import { record, text, list, count, invalid } from './configActionValues';

export function createConfigInspectionActions(runtime: ConfigActionRuntime) {
  const { states, run } = runtime;
  function sentinel(check: boolean, silent = false) {
    if (check && states.sentinel.snapshot?.running) return Promise.resolve();
    return run('sentinel', ...configToolRequests.sentinel(check), {
      posting: check,
      label: check ? 'Sentinel 检查' : undefined,
      silent,
      apply: (response, receipt) => {
        const previous = states.sentinel.snapshot;
        states.sentinel.snapshot = {
          ...response,
          candidate: response.candidate || previous?.candidate || null,
          comparison: !response.candidate && previous?.candidate ? previous.comparison : response.comparison,
        };
        states.sentinel.text = receipt
          ? `检查已入队 · 任务 #${receipt.task_id}`
          : response.running
            ? '正在检查 Sentinel 更新…'
            : '已读取 Sentinel 检查状态。';
        if (
          !response.running &&
          (['failed', 'corrupt'].includes(text(response.last_status)) || response.error_code)
        ) {
          states.sentinel.error =
            response.last_status === 'corrupt' ? '候选资源不可用，请重试。' : '检查失败，请重试。';
          return 'error';
        }
        return receipt ? 'success' : response.running ? 'info' : 'success';
      },
      error: () => (check ? '检查请求未完成，请重试。' : '状态读取失败，请重试。'),
    });
  }
  function refreshSentinel(options: { silent?: boolean } = {}) {
    return sentinel(false, Boolean(options.silent));
  }
  function checkSentinel() {
    return sentinel(true, false);
  }
  function sub2api(check: boolean) {
    return run('sub2api', ...configToolRequests.sub2api(check), {
      posting: check,
      label: check ? 'Sub2API 异常扫描' : undefined,
      apply: (response, receipt) => {
        states.sub2api.snapshot = response;
        if (receipt) {
          states.sub2api.text = `异常扫描已入队 · 任务 #${receipt.task_id}，最终结果在任务回执中更新。`;
          return 'success';
        }
        if (check) {
          const summary = record(response.result);
          const labels: Record<string, string> = {
            account_busy: '账号忙碌',
            cooldown: '冷却中',
            account_archived: '账号已归档',
            account_deactivated: '账号已停用',
            automatic_login_material_missing: '自动登录资料不足',
            unrecognized_remote_error: '远端错误原因未识别',
            remote_transient_error: '远端网络或限流错误',
            needs_reconciliation: '上次请求结果待核实',
            repair_in_progress: '修复进行中',
            sub2api_remote_deleted: '远端已删除并解除关联',
            remote_account_inventory_failed: '远端账号清单读取失败',
            local_association_state_unavailable: '本地关联读取失败',
            local_association_update_failed: '本地关联更新失败',
          };
          const reasons = Object.entries(record(summary.reasons))
            .filter(([, value]) => count(value))
            .map(([code, value]) => `${labels[code] || '其他原因'} ${value}`)
            .join('，');
          states.sub2api.text = `本轮检查 ${summary.remote_errors ?? 0} 条异常记录，已调度同步 ${summary.sync_queued ?? 0}、刷新 ${summary.refresh_queued ?? 0}、重授权 ${summary.reauth_queued ?? 0}。${reasons ? `处理说明：${reasons}。` : ''}`;
          return 'success';
        } else {
          const sync = record(response.sync),
            monitor = record(response.monitor),
            counts = record(sync.counts);
          const groupIds = list(monitor.group_ids)
              .map((id) => text(id))
              .filter(Boolean),
            scope = groupIds.length ? `分组 ID ${groupIds.join('、')}` : '全部分组';
          states.sub2api.text = `自动补传${sync.enabled ? '已开启' : '已关闭'}；异常巡检${monitor.enabled ? '已开启' : '已关闭'}；巡检范围：${scope}。待同步 ${counts.pending ?? 0}，排队 ${counts.queued ?? 0}，执行 ${counts.running ?? 0}。`;
          return 'info';
        }
      },
      error: () => 'Sub2API 状态或巡检请求未完成，请稍后重试。',
    });
  }
  function querySub2ApiGroups() {
    return run('sub2apiGroups', ...configToolRequests.sub2apiGroups(), {
      apply: (response) => {
        if (
          response.ok !== true ||
          !Array.isArray(response.groups) ||
          response.groups.some((raw) => {
            const group = record(raw);
            return !Number.isSafeInteger(group.id) || Number(group.id) <= 0 || typeof group.name !== 'string';
          })
        )
          throw new Error('分组响应格式无效，请重试');
        const groups = [
          ...new Map(
            response.groups.map((raw) => {
              const group = record(raw);
              return [group.id, group] as const;
            }),
          ).values(),
        ];
        states.sub2apiGroups.snapshot = {
          options: groups.map((group) => ({
            value: String(group.id),
            label: `${group.name}（ID ${group.id}）`,
          })),
        };
        states.sub2apiGroups.text = `已查询 ${groups.length} 个分组`;
        return 'success';
      },
      error: (error) => {
        const detail = error instanceof Error ? error.message : text(record(error).error);
        return detail === '分组响应格式无效，请重试'
          ? detail
          : `查询分组失败：${detail || '请检查已保存的连接配置后重试'}`;
      },
    });
  }
  function refreshSub2Api() {
    return sub2api(false);
  }
  function checkSub2Api() {
    return sub2api(true);
  }
  function refreshC2a() {
    return run('c2a', ...configToolRequests.c2aStatus(), {
      apply: (response) => {
        const monitor = record(response.monitor);
        if (typeof monitor.enabled !== 'boolean') invalid();
        states.c2a.snapshot = monitor;
        const enabled = `自动巡检${monitor.enabled ? '已开启' : '已关闭'}`;
        if (monitor.error_code === 'c2a_config_invalid') {
          states.c2a.text = `${enabled}。请检查并保存 C2A 连接配置。`;
          return 'warning';
        }
        if (!monitor.state_available) {
          states.c2a.text = `${enabled}。修复状态暂不可用，请稍后重试。`;
          return 'warning';
        }
        const stages = record(monitor.repair_stages);
        const stageCount = (key: string) => (count(stages[key]) ? stages[key] : 0);
        states.c2a.text = `${enabled}。待提交刷新 ${stageCount('refresh_pending')}，等待刷新 ${stageCount('refresh_wait')}，刷新冷却 ${stageCount('refresh_retry')}，刷新失败已跳过 ${stageCount('refresh_exhausted')}，同步待完成 ${stageCount('sync_wait')}，已结束 ${stageCount('done')}，已取消 ${stageCount('cancelled')}。`;
        return 'info';
      },
      error: () => '暂时无法读取 C2A 巡检状态，请稍后重试。',
    });
  }
  function checkC2a() {
    return run('c2a', ...configToolRequests.c2aCheck(), {
      posting: true,
      label: 'C2A 异常巡检',
      apply: (_response, receipt) => {
        if (!receipt) invalid();
        states.c2a.text = `C2A 异常巡检已入队 · 任务 #${receipt.task_id}。扫描结果在任务回执中更新。`;
        return 'success';
      },
      error: (error) =>
        record(error).code === 'c2a_config_invalid' || record(error).error_code === 'c2a_config_invalid'
          ? 'C2A 连接配置无效，请检查并保存 API 基址和管理员 Key。'
          : 'C2A 巡检暂时无法入队，请稍后重试。',
    });
  }
  return {
    refreshSentinel,
    checkSentinel,
    querySub2ApiGroups,
    refreshSub2Api,
    checkSub2Api,
    refreshC2a,
    checkC2a,
  };
}
