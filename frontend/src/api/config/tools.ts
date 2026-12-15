import { request as apiRequest } from '../client';
import { parseTaskJson } from '../taskIds';

type ToolRequest = [path: string, options: RequestInit];
function post(body: Record<string, unknown>): RequestInit {
  return { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) };
}

/** 保留原任务ID解析和请求客户端；领域服务只选择动作与业务参数。 */
export const requestConfigTool = (path: string, options?: RequestInit) =>
  apiRequest(path, options, parseTaskJson);

export const configToolRequests = {
  roxyWorkspaces: (): ToolRequest => ['/api/roxy/workspaces', { method: 'GET' }],
  proxyTest: (body: Record<string, unknown>): ToolRequest => ['/api/proxy-provider/test', post(body)],
  butlerTest: (body: Record<string, unknown>): ToolRequest => [
    '/api/email-butler/test-connection',
    post(body),
  ],
  liandongBrowserToken: (): ToolRequest => ['/api/sales/browser-token', post({})],
  sentinel: (check: boolean): ToolRequest => [
    check ? '/api/maintenance/sentinel/check' : '/api/maintenance/sentinel',
    check ? post({}) : { method: 'GET' },
  ],
  sub2api: (check: boolean): ToolRequest => [
    check ? '/api/sub2api/automation/check' : '/api/sub2api/automation',
    check ? post({}) : { method: 'GET' },
  ],
  sub2apiGroups: (): ToolRequest => ['/api/sub2api/groups', { method: 'GET' }],
  c2aStatus: (): ToolRequest => ['/api/c2a/automation', { method: 'GET' }],
  c2aCheck: (): ToolRequest => ['/api/c2a/automation/check', post({})],
  concurrencyPreview: (): ToolRequest => ['/api/config/concurrency-preview', { method: 'GET' }],
  concurrency: (details?: boolean): ToolRequest => [
    `/api/operations/concurrency${details ? '?details=1' : ''}`,
    { method: 'GET' },
  ],
};
