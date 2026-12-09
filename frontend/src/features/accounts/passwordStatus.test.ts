import {readFileSync} from 'node:fs';
import {resolve} from 'node:path';
import {runInNewContext} from 'node:vm';
import {describe,expect,it,vi} from 'vitest';
import {accountFilters,facetOptions,filterChips} from './filterDefinitions';
import {realAdapter} from './uiTestSupport';

function script(path:string):string {
  return readFileSync(resolve(process.cwd(),'../webui/static/js',path),'utf8');
}
function labels() {
  const sandbox={document:{querySelector:()=>null,querySelectorAll:()=>[],getElementById:()=>null,addEventListener:()=>{},body:{}},
    window:{addEventListener:()=>{},setTimeout:()=>0},MutationObserver:class{observe(){}},setInterval:()=>0,clearInterval:()=>{},console};
  runInNewContext(script('shared/common.js'),sandbox);
  return (sandbox as unknown as {facetLabel:(group:string,value:string)=>string}).facetLabel;
}

describe('需要修改密码状态',()=>{
  it('密码列和详情共用同一中文状态，并在详情显示警示',()=>{
    const source=script('pages/accounts/page.js');
    const functionSource=(name:string)=>{const start=source.indexOf(`function ${name}(`);const next=source.slice(start+1).search(/\n(?:async )?function /);return source.slice(start,next<0?undefined:start+1+next);};
    const sandbox={esc:(value:unknown)=>String(value??''),_liveCheckHttpStatus:()=>null,
      _tokenDisplayState:()=>({key:'missing'}),_accountPromotionDisplay:()=>({items:[]}),
      _accountCountryPromotionDisplays:()=>[],accountCodexDisplay:()=>({label:'-',style:'neutral'}),
      _fmtPlanTime:()=>'',facetLabel:labels(),accountIsDeactivated:()=>false,_accountDetailAuthMethod:()=>'',
      _accountTeamMembershipsMarkup:()=>'',_accountDetailFingerprintMarkup:()=>'',_accountPromotionGroups:()=>[],
    };
    runInNewContext(['_passwordCellV2','_accountPasswordAuthDisplay','_accountDetailState','_accountDetailMarkup'].map(functionSource).join('\n'),sandbox);
    const presenters=sandbox as unknown as {_passwordCellV2:(row:object)=>string;_accountDetailMarkup:(row:object)=>string};
    const row={id:7,has_account_password:true,last_password_auth_status:'change_required'};
    const cell=document.createElement('div');cell.innerHTML=presenters._passwordCellV2(row);
    expect(cell.textContent).toContain('需改密');
    expect(cell.querySelector('[title*="最近远端密码结果：需要修改密码"]')).not.toBeNull();
    expect(cell.querySelector('[data-account-copy-secret="account_password"]')).not.toBeNull();
    const detail=document.createElement('div');detail.innerHTML=presenters._accountDetailMarkup(row);
    const state=[...detail.querySelectorAll('.account-detail-state')].find(item=>item.querySelector('.account-detail-label')?.textContent==='最近远端密码结果');
    expect(state?.querySelector('strong')?.textContent).toBe('需要修改密码');
    expect(state?.querySelector('.account-detail-dot--warning')).not.toBeNull();
  });

  it('筛选优先展示需要修改密码，保留计数和中文已选条件',()=>{
    const query=realAdapter().normalize({filters:{password:['change_required']}});
    const column=accountFilters.find(item=>item.key==='password')!;
    const facets={password:[{value:'has',count:4},{value:'none',count:2},{value:'change_required',count:3}]};
    const label=labels();
    expect(facetOptions(query,facets,column,label).map(item=>[item.value,item.label,item.count])).toEqual([
      ['change_required','需要修改密码',3],['has','本地已保存',4],['none','本地未保存',2],
    ]);
    expect(filterChips(query,label,facets)).toContainEqual(expect.objectContaining({key:'password',label:'账号密码：需要修改密码'}));
    expect(realAdapter().toLegacy(query,{page:2}).get('password')).toBe('change_required');
  });

  it('批量范围没有 schema 时仍能选择并提交需要修改密码',()=>{
    const sandbox={window:{} as Record<string,unknown>,document,URLSearchParams,facetLabel:labels(),esc:String,attrEsc:String,setTimeout};
    runInNewContext(script('shared/account-query.js'),sandbox);
    Object.assign(sandbox,{AccountQuery:sandbox.window.AccountQuery});
    runInNewContext(script('shared/account-filters.js'),sandbox);
    const filters=sandbox.window.AccountFilters as {mount:(host:HTMLElement,query:object,schema:object,onChange:(query:unknown)=>void)=>void};
    const host=document.createElement('div');
    const onChange=vi.fn();
    filters.mount(host,{}, {},onChange);
    const choice=host.querySelector<HTMLInputElement>('[data-query-filter="password"][value="change_required"]');
    expect(choice?.parentElement?.textContent).toBe('需要修改密码');
    expect(choice).not.toBeNull();
    choice!.checked=true;
    host.dispatchEvent(new Event('change'));
    expect(onChange).toHaveBeenLastCalledWith(expect.objectContaining({filters:expect.objectContaining({password:['change_required']})}));
  });
});
