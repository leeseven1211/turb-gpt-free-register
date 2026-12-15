import {describe,expect,it} from 'vitest';
import {accountHelperSource,accountHostSource} from '../../shared/legacyHostScriptsTestSupport';
import {runInNewContext} from 'node:vm';
import {runAccountScript} from '../../shared/legacyAccountScriptsTestSupport';
import {actionFromTarget,createAccountPresentation,type LegacyAccountPresenters} from './presentation';
import {accountRow} from './uiTestSupport';
const {renderMenu,renderRisk}=runInNewContext(accountHelperSource('status-actions.js')+'\n({renderMenu:_accountsV2MoreMenu,renderRisk:_deactivationMailCell})',{
  esc:String,accountIsDeactivated:()=>false,accountAtRefreshUiSettings:()=>({title:'刷新'}),
}) as {renderMenu:LegacyAccountPresenters['menu'];renderRisk:LegacyAccountPresenters['cells']['risk']};
function legacy():LegacyAccountPresenters{return{cells:{token:()=>'',account_status:()=>'<div class="account-cell-lines"><div class="account-cell-line"><span class="is-fail">Token 异常 · HTTP 403</span></div><div class="account-cell-line--sub">详细错误</div></div>',quota:()=>'',promotion:()=>'<span data-accounts-tooltip="完整优惠">优惠原语义</span>',totp:()=>'',risk:renderRisk,time:()=>''},passwordAuthDisplay:()=>({label:'未验证',cellLabel:'未验证',tone:'neutral'}),plan:()=>'<span>free</span>',codex:()=>'<span>失败</span>',menu:renderMenu,emailInvalidBadge:()=>'',registrationDriverLabel:String,facetLabel:(_g,v)=>v,escape:value=>String(value).replaceAll('&','&amp;').replaceAll('"','&quot;').replaceAll('<','&lt;'),short:(value,length)=>value.slice(0,length),htmlText:html=>{const el=document.createElement('div');el.innerHTML=html;return el.textContent||'';}};}
function html(value:string){const el=document.createElement('div');el.innerHTML=value;return el;}
describe('账号旧presenter边界',()=>{
 it('注册驱动名称跟随生成的筛选标签，兼容历史大小写和未知值',()=>{
  const source=accountHostSource();
  const body=source.slice(source.indexOf('function accountRegistrationDriverLabel('),source.indexOf('function _accountEmailInvalidBadge('));
  const sandbox={window:{} as {AccountFilterMetadata:{fields:{registration_driver:{labels:Record<string,string>}}}},URLSearchParams};
  runAccountScript('account-query.js',sandbox);
  sandbox.window.AccountFilterMetadata.fields.registration_driver.labels.future_driver='新增历史驱动';
  const label=runInNewContext(`${body}\naccountRegistrationDriverLabel`,sandbox) as (value:unknown)=>string;
  expect(label(' FUTURE_DRIVER ')).toBe('新增历史驱动');
  expect(label(' ClOaKbRoWsEr ')).toBe('CloakBrowser（历史）');
  expect(label(' unrecognized_driver ')).toBe('未记录');
  expect(label('constructor')).toBe('未记录');
  expect(label(null)).toBe('未记录');
 });
 it('实际菜单直接标记行操作和功能开关，拒绝内联处理器',()=>{
  const old=legacy(),p=createAccountPresentation(old),menu=html(p.menu(accountRow(7)));
  expect(menu.querySelector('[onclick]')).toBeNull();
  const live=menu.querySelector('[data-account-live-check="7"]');
  const refresh=menu.querySelector('[data-account-refresh-token="7"][data-account-token-refresh="7"]');
  expect(actionFromTarget(live)?.action).toBe('account-live-check');
  expect(actionFromTarget(refresh)?.action).toBe('account-refresh-token');
  old.menu=()=>'<button onclick="unexpected()">危险</button>';
  expect(()=>createAccountPresentation(old).menu(accountRow())).toThrow();
 });
 it('长错误和执行结果均≤10字，全文留在title且优惠展示不改写',()=>{const old=legacy(),p=createAccountPresentation(old),error='这是一个包含完整原始诊断细节的长错误消息';const row=accountRow(1,{codex_error:error,token_state:'invalid_other',token_verification_cause_code:error,live_check_status:'failed',live_check_error:error});const codex=html(p.cell('codex',row)),status=html(p.cell('account_status',row)),plan=html(p.cell('plan',row));expect(Array.from(codex.querySelector('.account-cell-line--sub')?.textContent||'').length).toBeLessThanOrEqual(10);expect(codex.querySelector('[title]')?.getAttribute('title')).toBe(error);expect(Array.from(status.querySelector('.account-cell-line--sub')?.textContent||'').length).toBeLessThanOrEqual(10);expect(Array.from(status.querySelector('.is-fail')?.textContent||'').length).toBeLessThanOrEqual(10);expect(plan.textContent).toBe('free');expect(p.cell('promotion',row)).toBe('<span data-accounts-tooltip="完整优惠">优惠原语义</span>');});
 it('真实旧账号状态已恢复查活时历史停用原因不覆盖成功时间',()=>{
  const source=accountHostSource();
  const functionSource=(name:string)=>{const start=source.indexOf(`function ${name}(`);const next=source.slice(start+1).search(/\n(?:async )?function /);return source.slice(start,next<0?undefined:start+1+next);};
  const context:Record<string,unknown>={esc:(value:unknown)=>String(value??''),formatDateTime:String,short:(value:string,length:number)=>value.slice(0,length)};
  runInNewContext(['accountIsDeactivated','_tokenVerificationHttpStatus','_tokenDisplayState','_fmtPlanTime','compactAccountStatus','accountHealthDisplay','accountStatusLines','_accountStatusCellV2'].map(functionSource).join('\n'),context);
  const old=legacy();old.cells.account_status=context._accountStatusCellV2 as LegacyAccountPresenters['cells']['account_status'];
  const row=accountRow(1,{has_access_token:true,token_state:'has',account_status:'active',account_status_reason:'用户确认该账号已经成功恢复访问权限',live_check_status:'live',token_verification_checked_at:'2026-11-15T10:20:00'});
  const result=html(createAccountPresentation(old).cell('account_status',row));expect(result.querySelector('.account-cell-line--sub')?.textContent).toBe('11-15 10:20');expect(result.textContent).toContain('Token 有效');
 });
 it('封号邮件原样输出行操作和能力标识，禁用按钮不派发',()=>{
  const p=createAccountPresentation(legacy()),row=accountRow(7,{email_source:'cloudflare'});
  const markup=p.cell('risk',row);
  expect(markup).toBe(renderRisk(row));
  const mail=html(markup).querySelector<HTMLButtonElement>('[data-deactivation-mail-check="7"][data-account-deactivation-mail="7"]')!;
  expect(actionFromTarget(mail)?.action).toBe('deactivation-mail-check');
  mail.setAttribute('aria-disabled','true');
  expect(actionFromTarget(mail)).toBeUndefined();
  const busy=html(p.cell('risk',{...row,deactivation_mail_scan_status:'running'})).querySelector('button')!;
  expect(busy.disabled).toBe(true);
  expect(actionFromTarget(busy)).toBeUndefined();
  const token=html(p.menu(row)).querySelector<HTMLElement>('[data-account-token-refresh]')!;
  token.classList.add('feature-unavailable');
  expect(actionFromTarget(token)).toBeUndefined();
 });
 it('真实多国优惠聚合为固定三标签并保留全部国家和历史tooltip内容',()=>{
  const source=accountHostSource();const section=source.slice(source.indexOf('function _plusPromotionKind('),source.indexOf('function _planAction('));const context:Record<string,unknown>={esc:(value:unknown)=>String(value??'').replaceAll('&','&amp;').replaceAll('"','&quot;'),_fmtPlanTime:(value:unknown)=>String(value||'')};runInNewContext(section,context);
  const old=legacy();old.cells.promotion=context._promotionCell as LegacyAccountPresenters['cells']['promotion'];const row=accountRow(1,{plan_check_status:'failed',plan_check_country_results:[
    {country:'US',status:'success',checked_at:'2026-11-01T10:00:00Z',result:{account_promotions:[{plan:'plus',kind:'free_trial',eligible:true,duration_num_periods:1,duration_period:'month'}]}},
    {country:'JP',status:'success',checked_at:'2026-11-14T10:00:00Z',result:{account_promotions:[{plan:'plus',kind:'discount',eligible:true,discount_percentage:50,duration_num_periods:2,duration_period:'month'}]}},
    {country:'DE',status:'failed',checked_at:'2026-11-15T10:00:00Z',error:'本次网络故障',last_success_at:'2026-11-12T10:00:00Z',result:{account_promotions:[{plan:'plus',kind:'discount',eligible:true,discount_percentage:25,duration_num_periods:1,duration_period:'month'}]}},
  ]});
  const value=createAccountPresentation(old).cell('promotion',row);expect(value).toBe(old.cells.promotion(row));const result=html(value);
  expect([...result.querySelectorAll('.account-promotion-label')].map(node=>node.textContent)).toEqual(['Team','Plus','Go']);
  expect(result.textContent).not.toMatch(/JP|DE|US/);
  const plus=result.querySelector('[data-promotion-plan="plus"]');
  expect(plus?.classList.contains('is-free')).toBe(true);
  expect(plus?.getAttribute('data-accounts-tooltip')).toMatch(/US[\s\S]*JP[\s\S]*DE（历史）[\s\S]*本次网络故障/);
 });
 it('动态action保留动作和邮箱无关值，disabled不派发',()=>{const el=html('<button data-account-action="password">密码</button><button data-account-email-invalid="1" data-invalid="0">解除</button><button data-account-action="password" disabled>禁用</button>');const buttons=el.querySelectorAll('button');expect(actionFromTarget(buttons[0]!)?.action).toBe('account-action:password');expect(actionFromTarget(buttons[1]!)?.action).toBe('account-email-invalid:0');expect(actionFromTarget(buttons[2]!)).toBeUndefined();});
 it('uses mainline compact health and Codex presenters for HTTP, confirmed deactivation and legacy execution state',()=>{
  const source=accountHostSource();
  const functionSource=(name:string)=>{const start=source.indexOf(`function ${name}(`);const next=source.slice(start+1).search(/\n(?:async )?function /);return source.slice(start,next<0?undefined:start+1+next);};
  const context:Record<string,unknown>={formatDateTime:String,esc:(value:unknown)=>String(value??'').replaceAll('&','&amp;').replaceAll('"','&quot;').replaceAll('<','&lt;')};
  runInNewContext(['accountIsDeactivated','_tokenVerificationHttpStatus','_tokenDisplayState','_fmtPlanTime','compactAccountStatus','accountCodexDisplay','accountHealthDisplay','accountStatusLines'].map(functionSource).join('\n'),context);
  const old=legacy();old.healthDisplay=context.accountHealthDisplay as NonNullable<LegacyAccountPresenters['healthDisplay']>;old.codexDisplay=context.accountCodexDisplay as NonNullable<LegacyAccountPresenters['codexDisplay']>;old.statusLines=context.accountStatusLines as NonNullable<LegacyAccountPresenters['statusLines']>;
  const view=createAccountPresentation(old);const health=html(view.cell('account_status',accountRow(1,{has_access_token:true,token_state:'invalid_403',token_verification_http_status:403,token_verification_cause_code:'token_rejected',live_check_status:'failed',live_check_http_status:401,live_check_error:'historical failure'})));
  expect(health.querySelector('.account-cell-line--sub')?.textContent).toBe('HTTP 403');expect(health.querySelector('.account-cell-line > span')?.textContent).toBe('Token 异常');
  expect(html(view.cell('codex',accountRow(1,{codex_status:'completed'}))).textContent).toBe('已通过');expect(html(view.cell('codex',accountRow(1,{codex_status:'running'}))).textContent).toContain('补跑中');
  expect(html(view.cell('codex',accountRow(1,{account_status:'deactivated',codex_execution_status:'running'}))).textContent).toContain('封号');
  expect(view.rowTone(accountRow(1,{account_status:'deactivated'}))).toBe('bad');
 });

});
