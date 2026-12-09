import {readFileSync} from 'node:fs';
import {resolve} from 'node:path';
import {runInNewContext} from 'node:vm';
import {mount} from '@vue/test-utils';
import {describe,expect,it} from 'vitest';
import {legacyFacetLabel,runAccountScript} from '../../shared/legacyAccountScriptsTestSupport';
import {accountFilters,facetOptions,filterChips} from './filterDefinitions';
import AccountsTable from './AccountsTable.vue';
import {createAccountPresentation,type AccountRenderRow,type LegacyAccountPresenters} from './presentation';
import {accountRow,realAdapter} from './uiTestSupport';

function script(path:string):string {
  return readFileSync(resolve(process.cwd(),'../webui/static/js',path),'utf8');
}
describe('需要修改密码状态',()=>{
  it('密码列使用结构化状态显示本地凭据与远端结果，详情保留同一状态和色调',()=>{
    const sandbox={
      $:()=>({addEventListener(){}}),closeLiveLogModal:()=>{},CONFIG:[],document,window:{},URLSearchParams,
      esc:(value:unknown)=>String(value??'').replaceAll('&','&amp;').replaceAll('"','&quot;').replaceAll('<','&lt;'),
      short:(value:string,length:number)=>value.slice(0,length),facetLabel:legacyFacetLabel(),
    };
    runAccountScript('account-query.js',sandbox);
    const createPresenters=runInNewContext(
      script('pages/accounts/page.js')+'\ncreateAccountVuePresentation',sandbox,
    ) as ()=>LegacyAccountPresenters & {detailMarkup(row:AccountRenderRow):string};
    const legacy=createPresenters();
    const accountPresentation=createAccountPresentation(legacy);
    const displayCases=[
      ['change_required','需改密','需要修改密码','warning'],
      ['verified','已验证','登录验证通过','success'],
      ['accepted','设置已接受','密码设置被接受','success'],
      ['rejected','被拒绝','密码被拒绝','danger'],
      ['unknown','记录不完整','密码验证记录不完整','warning'],
      ['skipped','未提交','未提交','neutral'],
      [undefined,'未验证','未验证','neutral'],
    ] as const;
    const rows=displayCases.map(([status],index)=>accountRow(index+7,{
      last_password_auth_status:status,
      has_account_password:index<2,
      email_source:index===1||index===2?' MANUAL_IMPORT ':'outlook',
    }));
    const table=mount(AccountsTable,{props:{
      items:rows,selected:new Set<string>(),query:realAdapter().normalize({}),facets:{},
      presentation:{...accountPresentation,cell:(key,row)=>String(key)==='password'?'':accountPresentation.cell(key,row)},
      loading:false,error:'',invalidSearch:false,stale:false,visible:true,
      pageSelected:false,pageIndeterminate:false,openFilter:null,
    }});
    try {
      const cells=table.findAll('.col-password[data-label="账号密码"]');
      expect(cells).toHaveLength(rows.length);
      displayCases.forEach(([,label,fullLabel,tone],index)=>{
        const passwordStatus=cells[index]!.find('.account-cell-line--sub > span');
        expect(passwordStatus.exists()).toBe(true);
        expect(passwordStatus.text()).toBe(label);
        expect(passwordStatus.attributes('title')).toBe(
          `最近远端密码结果：${fullLabel}；最近一次有记录的认证结果，不代表当前密码或登录态仍有效。`,
        );
        const detail=document.createElement('div');
        detail.innerHTML=legacy.detailMarkup(rows[index]!);
        const state=[...detail.querySelectorAll('.account-detail-state')].find(item=>item.querySelector('.account-detail-label')?.textContent==='最近远端密码结果');
        expect(state?.querySelector('strong')?.textContent).toBe(fullLabel);
        expect(state?.querySelector(`.account-detail-dot--${tone}`)).not.toBeNull();
      });
      const saved=cells[0]!.get('button[data-account-copy-secret="account_password"][data-account-id="7"]');
      expect(saved.text()).toBe('复制');
      expect(saved.attributes('title')).toBe('本地已保存；点击复制账号密码。本地保存不代表远端已接受。');
      const imported=cells[1]!.get('button[data-account-copy-secret="account_password"][data-account-id="8"]');
      expect(imported.attributes('title')).toBe('手动导入资料已保存；点击复制账号密码。本地材料不代表远端已验证。');
      expect(cells[1]!.get('.account-cell-line--sub').text()).toBe('已导入密码');
      expect(cells[2]!.get('.acc-v2-muted').text()).toBe('已导入密码');
      expect(cells[2]!.find('button').exists()).toBe(false);
      expect(cells[3]!.get('.acc-v2-muted').text()).toBe('本地未保存');
      expect(cells[3]!.find('button').exists()).toBe(false);
    } finally {
      table.unmount();
    }
  });

  it('筛选优先展示需要修改密码，保留计数和中文已选条件',()=>{
    const query=realAdapter().normalize({filters:{password:['change_required']}});
    const column=accountFilters.find(item=>item.key==='password')!;
    const facets={password:[{value:'has',count:4},{value:'none',count:2},{value:'change_required',count:3}]};
    const label=legacyFacetLabel();
    expect(facetOptions(query,facets,column,label).map(item=>[item.value,item.label,item.count])).toEqual([
      ['change_required','需要修改密码',3],['has','本地已保存',4],['none','本地未保存',2],
    ]);
    expect(filterChips(query,label,facets)).toContainEqual(expect.objectContaining({key:'password',label:'账号密码：需要修改密码'}));
    expect(realAdapter().toLegacy(query,{page:2}).get('password')).toBe('change_required');
  });


});
