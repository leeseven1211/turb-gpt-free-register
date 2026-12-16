export const labels: Record<string, Record<string, string>> = {
  status: {
    queued:'排队中', pending:'排队中', running:'运行中', waiting:'等待中', stopping:'停止中', cancelling:'停止中', settling:'收尾中',
    failed:'失败', partial_success:'部分成功', password_confirmation_pending:'失败', success:'成功', stopped:'已停止', cancelled:'已取消', interrupted:'执行中断',
    debug_paused:'调试暂停', deactivated:'已停用', unsupported:'不支持', attention_required:'失败', request_unknown:'失败', manual_reconcile:'失败',
    available:'可用', used:'已使用', pending_sync:'导入处理中', tombstone:'本地已删除', replaced:'换绑后邮箱', disabled:'停用', exported:'已导出', unexported:'未导出', archived:'已归档',
  },
  source: {
    outlook:'Outlook', generic_api:'通用 API', cloudflare_domain:'域名邮箱', cloudflare_temp:'Cloudflare 临时邮箱',
    icloud_hide:'iCloud 隐藏邮箱', email_butler:'Email Butler', gptmail:'GPTMail', mailnest:'MailNest', remail:'Remail', cloudmail:'CloudMail', mailcode:'域名邮箱 MailCode', xigua:'西瓜邮箱',
  },
  registration_driver: {
    roxy:'roxy', roxy_oss:'roxy-public', protocol:'proto-local',
    protocol_oss:'proto-public', protocol_oss_2:'proto-sso', sentinel_rs:'rust-kernel', cloakbrowser:'CloakBrowser（历史）', unknown:'未记录',
  },
  token: {has:'有 Token', none:'无 Token'},
  account_token: {
    has:'正常', expired:'过期', invalid_401:'失效 · 401', invalid_403:'失效 · 403',
    invalid_other:'失效 · 其他', none:'无 Token',
  },
  password: {has:'本地已保存', none:'本地未保存'},
  totp: {enabled:'已启用', disabled:'未启用'},
  promotion: {
    free_trial:'免费试用', half_price:'半价优惠', other_discount:'其他折扣', discount:'折扣优惠',
    other_promo:'其他优惠', none:'无优惠', unknown:'历史优惠待复查',
    pending:'待查询', failed:'查询失败', not_applicable:'不适用',
  },
  codex: {success:'已通过', retrying:'进行中', failed:'失败', stopped:'已停止', deactivated:'已停用', skipped:'已跳过', missing:'缺失'},
  account_status: {active:'未废号', deactivated:'已废号', unknown:'未查活'},
  task_type: {
    registration:'注册', registration_resume:'继续邮箱验证', twofa_retry:'2FA 配置补跑',
    account_setup_retry:'账号配置补跑', password_setup:'补密码', twofa_setup:'补 2FA', account_completion:'补全账号',
    email_change:'换绑邮箱', password_change:'修改密码', password_reset_required:'重置密码（登录后）', twofa_change:'修改 2FA',
    codex_retry:'Codex 补跑', codex_token_refresh:'Codex Token 刷新', sub2api_sync:'sub2api 凭据同步',
    live_check:'查活', token_refresh:'AT 刷新', plan_check:'查套餐',
    bulk_mutation:'批量数据操作', task_terminate_bulk:'批量终止任务',
    sub2api_manual_upload:'Sub2API 手动上传', sub2api_scan:'Sub2API 异常扫描',
    c2a_session_reimport:'C2A 重新导入', c2a_scan:'C2A 异常巡检',
    sentinel_maintenance_check:'Sentinel 维护检查',
    sales_sync:'店铺销售联动',
  },
  trigger: {
    manual:'手动', manual_bulk:'手动批量', manual_retry:'失败重跑', scheduled:'定时',
    registration_auto:'注册后自动', registration_job_retry:'注册任务重试', token_refresh_scheduled:'AT 定时刷新',
    c2a_monitor:'C2A 异常巡检',
    codex_token_refresh_scheduled:'Codex 定时刷新', sub2api_monitor:'sub2api 异常巡检', sub2api_sync_retry:'sub2api 自动补传',
  },
  target_status: {
    not_created:'尚未创建', in_progress:'处理中', email_verification_pending:'待邮箱验证或资料补全',
    account_available:'账号可用', credential_valid:'凭证有效', credential_pending_confirmation:'凭据核验缺失',
    attention_required:'失败', deactivated:'账号已停用', account_deactivated:'账号已停用',
    cancelled:'已取消', failed:'失败', pending:'等待执行', request_unknown:'失败',
    manual_reconcile:'失败', completed:'已完成', unknown:'状态记录缺失',
  },
  stage: {
    queued:'进入队列', running:'执行中', preflight:'配置预检', network:'分配网络', network_route:'分配网络',
    driver:'启动浏览器', email:'准备邮箱', browser:'启动浏览器', page:'打开页面', submit_email:'提交邮箱',
    authenticate:'登录验证', auth_redirect:'进入认证', email_otp:'邮箱验证', profile:'账号资料', token:'获取 Token', codex:'Codex 授权',
    login_password:'账号密码', mfa_challenge:'TOTP 验证', account_setup:'账号配置', access_token:'校验 Token', reauth:'重新登录',
    roxy_fallback:'浏览器回退', oauth:'Codex 授权', auth_url:'获取授权地址', login:'登录 OpenAI',
    phone_check:'检查手机验证', phone_acquire:'申请接码号码', phone_otp:'短信验证', consent:'确认授权',
    callback:'接收 OAuth 回调', credential_confirm:'确认远端凭证', credential_persist:'保存凭证', c2a_safety:'确认 C2A 安全策略', c2a_resolve:'定位 C2A 账号', c2a_update:'更新 C2A AT', cancelling:'正在停止',
    c2a_scan:'读取 C2A 异常账号', c2a_repair:'调度 C2A 修复',
    sub2api_scan:'扫描 Sub2API 异常账号', sub2api_repair:'调度 Sub2API 修复', sub2api_sync:'上传并启用 Sub2API',
    bulk_mutation:'执行批量变更', bulk_terminate:'执行批量终止', sentinel_check:'检查 Sentinel 资源',
    sales_sync:'同步店铺库存与订单', sales_listing:'核对与上架账号', sales_archive:'归档来源账号',
    manager_verify:'核验管理母号', member_leave:'退出工作区', member_remove:'移出成员',
    cookie_session:'恢复登录会话', token_probe:'核验凭据工作区权限',
    cookie_token_probe:'核验会话工作区权限', login_token_probe:'核验登录工作区权限',
    nested_live_check:'内联查活与刷新', remote_request:'远端请求', reconcile:'结果核验',
    device_replay:'设备证据重放', refresh_at:'改密前刷新会话', pre_login:'改密前登录准备',
    set_password:'设置账号密码', password_checkpoint:'保存密码检查点', password_reset:'重置账号密码', password_reset_otp:'验证密码重置邮件',
    send_otp:'发送重置验证码', wait_otp:'等待重置验证码', validate_otp:'校验重置验证码', reset:'提交新密码',
    password_completion:'保存与核验凭据', password_authentication:'验证新密码会话', credential_writeback:'保存新会话凭据',
    credential_readback:'读回账号凭据', private_session_readback:'读回私有协议会话', business_verification:'核验新 AT 业务身份', credential_completion:'完成改密收尾',
    twofa:'设置 2FA', plan:'套餐信息', plan_check:'查询套餐', plan_request:'请求套餐', refresh_token:'刷新 Token',
    login_mfa:'TOTP 验证', complete:'完成', interrupted:'执行中断', event:'事件',
  },
  run_count: {'0':'0 次', '1':'1 次', '2':'2 次', '3':'3 次', '4+':'4 次及以上'},
};

// 兼容历史或子项别名映射，同时保持已登记主任务类型键集合与列表短摘要契约一致。
Object.defineProperties(labels.task_type, {
  bulk_terminate: {value: '批量任务终止', configurable: true},
});

export const teamTaskTypeLabels: Record<string, string> = {
  team_probe: 'Team 工作区探测', team_reverify: 'Team 管理权限复核', team_sync: 'Team 同步',
  team_join_request: 'Team 加入请求', team_join: '加入 Team', team_invite: 'Team 发送邀请',
  team_accept: 'Team 接受邀请', team_outbox_drain: 'Team 待发任务派发',
  team_member_roles: 'Team 成员角色调整',
  team_member_leave: 'Team 成员退出',
  team_member_remove: 'Team 移出成员',
};

export function label(group: string, value: unknown): string {
  const key = String(value || '');
  if (group === 'task_type') {
    if (Object.hasOwn(teamTaskTypeLabels, key)) return teamTaskTypeLabels[key];
    return Object.hasOwn(labels.task_type, key) ? labels.task_type[key] : key || '—';
  }
  return labels[group]?.[key] || key || '—';
}
