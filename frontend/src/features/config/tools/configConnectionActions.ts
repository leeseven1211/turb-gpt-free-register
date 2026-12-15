import { configToolRequests } from '../../../api/config/tools';
import type { ConfigDraftOwner } from '../contracts';
import type { ConfigActionRuntime } from './useConfigActionState';
import { record, text, credential, list, invalid, liandongBrowserError } from './configActionValues';

export function createConfigConnectionActions(owner: ConfigDraftOwner, runtime: ConfigActionRuntime) {
  const { states, value, secretValue, run, refuse, emitToast } = runtime;
  function loadRoxyWorkspaces() {
    return run('roxy', ...configToolRequests.roxyWorkspaces(), {
      apply: (response) => {
        const items = list(response.items)
          .map((raw) => {
            const item = record(raw);
            return {
              id: text(item.id),
              projectId: text(item.projectId),
              label: text(item.label) || `${text(item.name)} (${text(item.id)})`,
            };
          })
          .filter((item) => item.id);
        if (!items.length) invalid();
        states.roxy.snapshot = { items };
        states.roxy.text = `已获取 ${items.length} 个团队/项目`;
        return 'success';
      },
      error: () => '获取团队/项目失败，请检查已保存的 Roxy 连接配置后重试。',
    });
  }
  async function saveRoxySelection(workspaceId: string, projectId: string) {
    if (runtime.disposed || !workspaceId || states.roxy.posting || states.roxy.loading) return;
    states.roxy.posting = true;
    try {
      const outcome = await owner.saveSubset({ ROXY_WORKSPACE_ID: workspaceId, ROXY_PROJECT_ID: projectId });
      if (runtime.disposed) return outcome;
      const message =
        outcome.status === 'saved'
          ? 'Roxy 团队/项目已保存。'
          : outcome.status === 'busy'
            ? '配置正在保存，请稍后重试。'
            : '保存未完成，请检查配置反馈。';
      states.roxy.text = message;
      emitToast(
        message,
        outcome.status === 'saved' ? 'success' : outcome.status === 'busy' ? 'warning' : 'error',
      );
      return outcome;
    } catch {
      if (!runtime.disposed) {
        states.roxy.error = '保存未完成，请稍后重试。';
        emitToast(states.roxy.error, 'error');
      }
    } finally {
      if (!runtime.disposed) states.roxy.posting = false;
    }
  }
  function testProxy() {
    const provider = text(value('PROXY_POOL_SOURCE'));
    const prefix = provider === '1024proxy' ? 'PROXY_1024_' : provider === '711proxy' ? 'PROXY_711_' : '';
    if (!prefix) return refuse('proxy', '请选择支持提取测试的代理供应商。');
    return run(
      'proxy',
      ...configToolRequests.proxyTest({
        provider,
        api_url: value(`${prefix}API_URL`),
        region: value('PROXY_POOL_DEFAULT_COUNTRY', 'JP'),
        protocol: value(`${prefix}PROTOCOL`, 'http'),
        session_minutes: value(`${prefix}SESSION_MINUTES`, 30),
        ...(provider === '1024proxy' ? { validate: value('PROXY_1024_VALIDATE', true) } : {}),
      }),
      {
        posting: true,
        label: '代理提取测试',
        apply: (response, receipt) => {
          if (receipt) {
            states.proxy.text = `测试已入队 · 任务 #${receipt.task_id}`;
            return 'success';
          }
          const lease = record(response.lease);
          const endpoint = text(lease.endpoint, '—')
            .replace(/\/\/[^/]*@/, '//')
            .replace(/^[^/]*@/, '');
          states.proxy.snapshot = {
            provider: text(lease.provider, provider),
            endpoint,
            exit_ip: text(lease.exit_ip, '—'),
            region: text(lease.region, '—'),
            expires_at: text(lease.expires_at, '—'),
          };
          states.proxy.text = `测试成功 · ${text(lease.provider, provider)} · ${endpoint} · 出口 ${text(lease.exit_ip, '—')} · ${text(lease.region, '—')} · 有效至 ${text(lease.expires_at, '—')}`;
          return 'success';
        },
        error: () => '代理提取测试失败，请检查供应商配置后重试。',
      },
    );
  }
  function testButler() {
    return run(
      'butler',
      ...configToolRequests.butlerTest({
        api_base: credential(value('EMAIL_BUTLER_API_BASE')),
        api_key: secretValue('EMAIL_BUTLER_API_KEY'),
      }),
      {
        posting: true,
        apply: (response) => {
          const missing = list(response.missing_permissions)
            .map((item) => text(item))
            .filter(Boolean);
          states.butler.snapshot = {
            name: text(response.name, 'Email Butler'),
            consumer: text(response.consumer),
            service: text(response.service),
            missing_permissions: missing,
          };
          const policy =
            [text(response.consumer), text(response.service)].filter(Boolean).join(' / ') || '未绑定策略';
          states.butler.text = missing.length
            ? `连接成功，权限尚未齐全：${missing.join('、')}。请在 Butler 为原客户端补充权限。`
            : `连接成功：${text(response.name, 'Email Butler')} · ${policy}`;
          return missing.length ? 'warning' : 'success';
        },
        error: () => 'Email Butler 连接失败，请检查地址和客户端权限后重试。',
      },
    );
  }
  function getLiandongBrowserToken() {
    return run('liandongBrowserToken', ...configToolRequests.liandongBrowserToken(), {
      posting: true,
      inlineError: true,
      apply: (response) => {
        const token = credential(response.token),
          merchantId = credential(response.merchant_id);
        if (response.ok !== true || !token || !merchantId) invalid();
        runtime.applyLiandongToken(token);
        states.liandongBrowserToken.snapshot = {
          merchant_id: merchantId,
          ...(response.shop_name ? { shop_name: text(response.shop_name) } : {}),
        };
        states.liandongBrowserToken.text = '已从 Chrome 获取并校验，请保存配置后检查连接。';
        return 'success';
      },
      error: liandongBrowserError,
    });
  }
  return { loadRoxyWorkspaces, saveRoxySelection, testProxy, testButler, getLiandongBrowserToken };
}
