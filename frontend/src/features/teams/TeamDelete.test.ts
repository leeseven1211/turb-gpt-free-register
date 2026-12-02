// @vitest-environment jsdom
import {DOMWrapper,flushPromises,mount,type VueWrapper} from '@vue/test-utils';
import {afterEach,beforeEach,describe,expect,it,vi} from 'vitest';
import TeamsListView from './TeamsListView.vue';
import TeamDeleteModal from './TeamDeleteModal.vue';
import type {TeamsApi} from '../../api/teams';
import type {TeamDTO,TeamsHostCallbacks} from './contracts';

const team:TeamDTO={
  id:'9007199254740993',revision:4,workspace_id:'workspace-delete-test',name:'待删除工作区',display_name:null,
  manager_account:{id:'31',email:'manager@example.test',archived:true},role:'owner',
  purchased_seats:5,planned_member_limit:null,confirmed_member_count:2,pending_invite_count:0,
  processing_count:0,last_sync_status:'success',last_synced_at:'2026-12-02T01:00:00Z',
};
const mounted:VueWrapper[]=[];
function callbacks():TeamsHostCallbacks{
  return{notify:vi.fn(),formatDateTime:value=>value||'—',openTask:vi.fn(),openTasksForTeam:vi.fn(),
    openAccountDetail:vi.fn(),openAccountsCandidateMode:vi.fn(),onNavigation:vi.fn()};
}
function deferred<T>(){
  let resolve!:(value:T)=>void,reject!:(error:unknown)=>void;
  const promise=new Promise<T>((done,fail)=>{resolve=done;reject=fail;});
  return{promise,resolve,reject};
}
function list(){
  const api={list:vi.fn(async()=>({items:[team],total:1,page:1,page_size:20,revision:'teams:1'})),
    deleteTeam:vi.fn(async()=>({team_id:team.id,deleted:true as const}))} as unknown as TeamsApi;
  const host=callbacks(),wrapper=mount(TeamsListView,{attachTo:document.body,props:{api,callbacks:host,visible:true}});
  mounted.push(wrapper);return{api,host,wrapper};
}
async function openMenu(wrapper:VueWrapper){
  await wrapper.get('[aria-label="更多操作"]').trigger('click');await flushPromises();
  return new DOMWrapper(document.body).get('.tm-list-menu__panel');
}
beforeEach(()=>{
  vi.stubGlobal('ResizeObserver',class{observe(){}unobserve(){}disconnect(){}});
  vi.spyOn(window,'scrollTo').mockImplementation(()=>{});
  HTMLDialogElement.prototype.showModal=function(){this.setAttribute('open','');};
  HTMLDialogElement.prototype.close=function(){this.removeAttribute('open');};
});
afterEach(()=>{for(const wrapper of mounted.splice(0))wrapper.unmount();vi.restoreAllMocks();vi.unstubAllGlobals();});

describe('Team 工作区删除与菜单',()=>{
  it('菜单挂在表格外，保留原动作并提供删除入口，隐藏页面后关闭',async()=>{
    const {wrapper,host}=list();await flushPromises();
    const panel=await openMenu(wrapper);
    expect(panel.element.closest('table')).toBeNull();
    expect(document.activeElement).toBe(panel.findAll('button')[0]!.element);
    expect(panel.text()).toContain('设置别名与上限');
    expect(panel.text()).toContain('更换管理母号');
    expect(panel.text()).toContain('删除工作区');
    await panel.findAll('button').find(button=>button.text()==='查看相关任务')!.trigger('click');
    expect(host.openTasksForTeam).toHaveBeenCalledWith(team.id,team.name);
    await flushPromises();expect(document.querySelector('.tm-list-menu__panel')).toBeNull();
    await openMenu(wrapper);await wrapper.setProps({visible:false});await flushPromises();
    expect(document.querySelector('.tm-list-menu__panel')).toBeNull();
  });
  it('滚动关闭浮层，删除须确认，取消不发送请求',async()=>{
    const {wrapper,api}=list();await flushPromises();
    await openMenu(wrapper);await wrapper.get('.ui-table-scroll').trigger('scroll');await flushPromises();
    expect(document.querySelector('.tm-list-menu__panel')).toBeNull();
    const panel=await openMenu(wrapper);
    await panel.findAll('button').find(button=>button.text()==='删除工作区')!.trigger('click');await flushPromises();
    const modal=wrapper.findComponent(TeamDeleteModal);
    expect(modal.get('dialog').attributes('open')).toBeDefined();
    expect(modal.text()).toContain(team.name);
    expect(modal.text()).toContain('保留账号和远端工作区');
    expect(api.deleteTeam).not.toHaveBeenCalled();
    await modal.findAll('button').find(button=>button.text()==='取消')!.trigger('click');
    expect(api.deleteTeam).not.toHaveBeenCalled();
    expect(modal.get('dialog').attributes('open')).toBeUndefined();
    await flushPromises();
    expect(document.activeElement).toBe(wrapper.get('[aria-label="更多操作"]').element);
  });
  it('删除成功清理选择并刷新工作区列表',async()=>{
    const {wrapper,api,host}=list();await flushPromises();
    await wrapper.get('tbody input[type="checkbox"]').setValue(true);
    const panel=await openMenu(wrapper);
    await panel.findAll('button').find(button=>button.text()==='删除工作区')!.trigger('click');await flushPromises();
    vi.mocked(api.list).mockResolvedValue({items:[],total:0,page:1,page_size:20,revision:'teams:2'});
    await wrapper.findComponent(TeamDeleteModal).get('form').trigger('submit');await flushPromises();
    expect(api.deleteTeam).toHaveBeenCalledWith(team.id,{expected_revision:4},expect.any(AbortSignal));
    expect(host.notify).toHaveBeenCalledWith('已删除工作区「待删除工作区」的本地管理记录');
    expect(wrapper.text()).not.toContain('已跨页选中');
    expect(wrapper.text()).toContain('还没有绑定的 Team 工作区');
  });
  it('重复提交只发送一次，失败保留弹窗并显示具体原因',async()=>{
    const pending=deferred<{team_id:string;deleted:true}>(),api={deleteTeam:vi.fn(()=>pending.promise)} as unknown as TeamsApi;
    const wrapper=mount(TeamDeleteModal,{attachTo:document.body,props:{api,team,open:true,visible:true}});
    mounted.push(wrapper);
    await wrapper.get('form').trigger('submit');await wrapper.get('form').trigger('submit');
    expect(api.deleteTeam).toHaveBeenCalledTimes(1);
    expect(wrapper.get<HTMLButtonElement>('button[type="submit"]').element.disabled).toBe(true);
    pending.reject(new Error('工作区仍有活跃任务，请稍后删除'));await flushPromises();
    expect(wrapper.get('[role="alert"]').text()).toContain('工作区仍有活跃任务');
    expect(wrapper.emitted('deleted')).toBeUndefined();
    expect(wrapper.get('dialog').attributes('open')).toBeDefined();
  });
  it('删除最后一页的唯一工作区后返回有效页码并展示保留工作区',async()=>{
    const {wrapper,api}=list();
    vi.mocked(api.list).mockResolvedValue({items:[team],total:21,page:1,page_size:20,revision:'teams:1'});
    await flushPromises();await wrapper.vm.refresh();await flushPromises();
    await wrapper.get('.list-pagination__next').trigger('click');await flushPromises();
    const panel=await openMenu(wrapper);
    await panel.findAll('button').find(button=>button.text()==='删除工作区')!.trigger('click');await flushPromises();
    vi.mocked(api.list).mockImplementation(async query=>({items:query.page===2?[]:[{...team,id:'42',name:'保留工作区'}],
      total:20,page:query.page||1,page_size:20,revision:'teams:2'}));
    await wrapper.findComponent(TeamDeleteModal).get('form').trigger('submit');await flushPromises();
    expect(vi.mocked(api.list).mock.calls.at(-1)?.[0].page).toBe(1);
    expect(wrapper.text()).toContain('保留工作区');
    expect(wrapper.get<HTMLButtonElement>('.list-pagination__next').element.disabled).toBe(true);
  });
  it('切换目标后旧删除回包不关闭新弹窗或触发删除事件',async()=>{
    const pending=deferred<{team_id:string;deleted:true}>(),api={deleteTeam:vi.fn(()=>pending.promise)} as unknown as TeamsApi;
    const wrapper=mount(TeamDeleteModal,{attachTo:document.body,props:{api,team,open:true,visible:true}});
    mounted.push(wrapper);await wrapper.get('form').trigger('submit');
    await wrapper.setProps({team:{...team,id:'42',name:'新工作区'}});
    pending.resolve({team_id:team.id,deleted:true});await flushPromises();
    expect(wrapper.emitted('deleted')).toBeUndefined();
    expect(wrapper.emitted('close')).toBeUndefined();
    expect(wrapper.text()).toContain('新工作区');
    expect(wrapper.get<HTMLButtonElement>('button[type="submit"]').element.disabled).toBe(false);
  });
  it('删除提交中保持确认框打开，取消、Escape 和遮罩都不能丢弃已提交结果',async()=>{
    const pending=deferred<{team_id:string;deleted:true}>(),api={deleteTeam:vi.fn(()=>pending.promise)} as unknown as TeamsApi;
    const wrapper=mount(TeamDeleteModal,{attachTo:document.body,props:{api,team,open:true,visible:true}});
    mounted.push(wrapper);await wrapper.get('form').trigger('submit');
    await wrapper.get('[aria-label="关闭删除工作区弹窗"]').trigger('click');
    await wrapper.get('dialog').trigger('cancel');await wrapper.get('dialog').trigger('click');
    expect(wrapper.emitted('close')).toBeUndefined();
    pending.resolve({team_id:team.id,deleted:true});await flushPromises();
    expect(wrapper.emitted('deleted')).toEqual([[team.id]]);
  });
});
