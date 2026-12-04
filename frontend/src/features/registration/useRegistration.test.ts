import {afterEach,describe,expect,it,vi} from 'vitest';
import {useRegistration} from './useRegistration';
import type {RegistrationApi} from '../../api/registration';
const owners:ReturnType<typeof useRegistration>[]=[];
const makeOwner=(deps:Parameters<typeof useRegistration>[0])=>{const owner=useRegistration(deps);owners.push(owner);return owner;};
afterEach(()=>{owners.splice(0).forEach(owner=>owner.dispose());});
function apiFixture():RegistrationApi{
  return {
    metadata:vi.fn(async()=>({sources:[],registration_drivers:[],capabilities:{features:{register:{enabled:true}}}})),
    summary:vi.fn(async()=>({accounts:4,email_supply:{total:2,available:1,used:1,failed:0}})),
    jobs:vi.fn(async()=>({items:[{id:'9007199254740993'}],total:1})),
    progress:vi.fn(async(id)=>({ok:true,job:{id}})),
    create:vi.fn(async()=>({submitted:1,jobs:[{id:'9007199254740993',batch_id:'b-1'}]})),
    action:vi.fn(async()=>({ok:true,message:'已受理'})),
    log:vi.fn(async()=>({job:{status:'running'},log:'x'})),
    debug:vi.fn(async()=>({enabled:false})),
    diagnostics:vi.fn(async()=>({enabled:false})),
    compare:vi.fn(async()=>({baseline_job_id:'1',difference_count:0,differences:[]})),
  };
}
describe('registration owner lifecycle',()=>{
  it('keeps the first jobs read loading until its response arrives',async()=>{
    const api=apiFixture();let resolve!: (value:any)=>void;
    vi.mocked(api.jobs).mockImplementationOnce(()=>new Promise(done=>{resolve=done;}));
    const owner=makeOwner({api,visible:false,view:'tasks'});
    owner.setVisible(true);
    expect(owner.state.loading).toBe(true);
    resolve({items:[],total:0});
    await Promise.resolve();await Promise.resolve();
    expect(owner.state.loading).toBe(false);
    expect(owner.state.jobs).toEqual([]);
    owner.setVisible(false);
  });
  it('keeps an automatic refresh error visible until a later refresh succeeds',async()=>{
    const api=apiFixture(),owner=makeOwner({api,visible:false,view:'tasks'});
    owner.setVisible(true);
    await Promise.resolve();await Promise.resolve();
    owner.state.error='上一次读取失败';
    let reject!: (reason:Error)=>void;
    vi.mocked(api.jobs).mockImplementationOnce(()=>new Promise((_,fail)=>{reject=fail;}));
    const failed=owner.load({automatic:true});
    expect(owner.state.error).toBe('上一次读取失败');
    reject(new Error('本次读取仍失败'));await failed;
    expect(owner.state.error).toBe('本次读取仍失败');
    vi.mocked(api.jobs).mockResolvedValueOnce({items:[{id:'9007199254740993'}],total:1});
    await owner.load({automatic:true});
    expect(owner.state.error).toBe('');
    owner.setVisible(false);
  });
  it('恢复同一列表范围时保持旧数据和错误提示稳定',async()=>{
    const api=apiFixture(),owner=makeOwner({api,visible:false,view:'tasks'});
    owner.setVisible(true);
    await Promise.resolve();await Promise.resolve();
    owner.state.error='上一次读取失败';
    owner.setVisible(false);
    let resolve!: (value:{items:any[];total:number})=>void;
    vi.mocked(api.jobs).mockImplementationOnce(()=>new Promise(done=>{resolve=done;}));
    owner.setVisible(true);
    expect(owner.state.loading).toBe(false);
    expect(owner.state.jobs).toEqual([{id:'9007199254740993'}]);
    expect(owner.state.error).toBe('上一次读取失败');
    resolve({items:[{id:'9007199254740993'}],total:1});
    await Promise.resolve();await Promise.resolve();
    expect(owner.state.error).toBe('');
    owner.setVisible(false);
  });
  it('首次读取和切换列表范围时仍显示加载状态',async()=>{
    const api=apiFixture(),owner=makeOwner({api,visible:false,view:'tasks'});
    let firstResolve!: (value:{items:any[];total:number})=>void;
    vi.mocked(api.jobs).mockImplementationOnce(()=>new Promise(done=>{firstResolve=done;}));
    owner.setVisible(true);
    expect(owner.state.loading).toBe(true);
    firstResolve({items:[{id:'9007199254740993'}],total:1});
    await Promise.resolve();await Promise.resolve();
    let nextResolve!: (value:{progress_batch:{batch_id:string;items:any[]}})=>void;
    vi.mocked(api.jobs).mockImplementationOnce(()=>new Promise(done=>{nextResolve=done;}));
    owner.setView('launch');
    expect(owner.state.loading).toBe(true);
    nextResolve({progress_batch:{batch_id:'batch-1',items:[]}});
    await Promise.resolve();await Promise.resolve();
    let launchResolve!: (value:{progress_batch:{batch_id:string;items:any[]}})=>void;
    vi.mocked(api.jobs).mockImplementationOnce(()=>new Promise(done=>{launchResolve=done;}));
    owner.setView('tasks');
    expect(owner.state.loading).toBe(true);
    launchResolve({progress_batch:{batch_id:'batch-1',items:[]}});
    await Promise.resolve();await Promise.resolve();
    owner.setVisible(false);
  });
  it('does not read while hidden and ignores a late response after hiding',async()=>{
    const api=apiFixture();let resolve!: (value:any)=>void;
    vi.mocked(api.jobs).mockImplementationOnce(()=>new Promise(done=>{resolve=done;}));
    const owner=makeOwner({api,visible:false,view:'tasks'});
    await owner.load();
    expect(api.jobs).not.toHaveBeenCalled();
    owner.setVisible(true);
    const pending=owner.load();
    owner.setVisible(false);
    resolve({items:[{id:'9007199254740993'}],total:1});
    await pending;
    expect(owner.state.jobs).toEqual([]);
    owner.setVisible(true);
    await owner.load();
    expect(owner.state.jobs[0]?.id).toBe('9007199254740993');
    owner.setVisible(false);
  });
  it('keeps create acceptance receipt separate from the follow-up read',async()=>{
    const api=apiFixture(),notify=vi.fn(),owner=makeOwner({api,visible:true,notify});
    await owner.ensureMeta();
    await owner.create({count:1,workers:3,email_source:'outlook',debug_enabled:false});
    expect(notify).toHaveBeenCalledWith('已提交 1 个任务',{tone:'success'});
    expect('receipt' in owner.state).toBe(false);
    owner.setVisible(false);
  });
  it('批量重跑回执按提交动作显示成功色，不因目标任务是失败状态而变红',async()=>{
    const api=apiFixture(),notify=vi.fn(),confirm=vi.fn(async()=>true),owner=makeOwner({api,visible:true,notify,confirm});
    vi.mocked(api.action).mockResolvedValueOnce({ok:true,started_count:24,skipped:[]});
    await owner.executeAction('retryBulk',undefined,[1,2]);
    expect(notify).toHaveBeenCalledWith('已提交 24 个失败任务重跑',{tone:'success'});
    owner.setVisible(false);
  });
  it('notifies errors on failed action or create and falls back to globalThis.showToast',async()=>{
    const showToast=vi.fn();
    vi.stubGlobal('showToast',showToast);
    try{
      const api=apiFixture(),owner=makeOwner({api,visible:true});
      vi.mocked(api.action).mockRejectedValueOnce(new Error('操作被拒绝'));
      await expect(owner.action('/api/jobs/1/stop',{})).rejects.toThrow('操作被拒绝');
      expect(showToast).toHaveBeenCalledWith('操作被拒绝',{tone:'error'});
      owner.setVisible(false);
    }finally{vi.unstubAllGlobals();}
  });
  it.each([false,true])('操作失败=%s 时结束后恢复批次轮询',async(failed)=>{
    vi.useFakeTimers();
    try{
      const api=apiFixture(),owner=makeOwner({api,visible:false});
      const batch={batch_id:'active-batch',items:[{id:1,status:'running'}]};
      vi.mocked(api.jobs).mockResolvedValue({progress_batch:batch});
      owner.setVisible(true);
      await vi.advanceTimersByTimeAsync(0);
      let settle!:()=>void;
      vi.mocked(api.action).mockImplementationOnce(()=>new Promise((resolve,reject)=>{
        settle=()=>failed?reject(new Error('操作暂不可用')):resolve({ok:true,batch_id:'active-batch'});
      }));
      const operation=owner.action('/api/jobs/1/retry').catch(error=>error);
      await vi.advanceTimersByTimeAsync(5000);
      expect(api.jobs).toHaveBeenCalledTimes(1);
      settle();await operation;
      await vi.advanceTimersByTimeAsync(0);
      const reads=vi.mocked(api.jobs).mock.calls.length;
      vi.mocked(api.jobs).mockResolvedValue({progress_batch:{...batch,items:[{id:1,status:'success'}]}});
      await vi.advanceTimersByTimeAsync(5000);
      expect(api.jobs).toHaveBeenCalledTimes(reads+1);
      expect(owner.state.batch?.items[0]?.status).toBe('success');
      owner.setVisible(false);
    }finally{vi.useRealTimers();}
  });
  it('并发操作全部结束后才恢复自动轮询',async()=>{
    vi.useFakeTimers();
    try{
      const api=apiFixture(),owner=makeOwner({api,visible:false,view:'tasks'});
      owner.setVisible(true);
      await vi.advanceTimersByTimeAsync(0);
      let first!:()=>void,second!:()=>void;
      vi.mocked(api.action)
        .mockImplementationOnce(()=>new Promise(resolve=>{first=()=>resolve({ok:true});}))
        .mockImplementationOnce(()=>new Promise(resolve=>{second=()=>resolve({ok:true});}));
      const one=owner.action('/api/jobs/1/stop'),two=owner.action('/api/jobs/2/stop');
      first();await one;
      await vi.advanceTimersByTimeAsync(5000);
      expect(api.jobs).toHaveBeenCalledTimes(2);
      second();await two;
      vi.mocked(api.jobs).mockResolvedValue({items:[{id:2,status:'stopped'}],total:1});
      await vi.advanceTimersByTimeAsync(5000);
      expect(api.jobs).toHaveBeenCalledTimes(4);
      expect(owner.state.jobs).toEqual([{id:2,status:'stopped'}]);
      owner.setVisible(false);
    }finally{vi.useRealTimers();}
  });
  it('全部失败批次重跑后的读取失败时保留原列表并继续自动恢复',async()=>{
    vi.useFakeTimers();
    try{
      const api=apiFixture(),owner=makeOwner({api,visible:false});
      const batch={batch_id:'failed-batch',items:[{id:1,status:'failed'}]};
      vi.mocked(api.jobs).mockResolvedValue({progress_batch:batch});
      owner.setVisible(true);
      await vi.advanceTimersByTimeAsync(0);
      vi.mocked(api.action).mockResolvedValueOnce({ok:true,job:{id:2,batch_id:'failed-batch'}});
      vi.mocked(api.jobs).mockRejectedValueOnce(new Error('批次读取暂不可用'));
      await owner.action('/api/jobs/1/retry');
      await vi.advanceTimersByTimeAsync(0);
      expect(owner.state.batch?.items[0]?.id).toBe(1);
      expect(owner.state.error).toBe('批次读取暂不可用');
      vi.mocked(api.jobs).mockResolvedValueOnce({progress_batch:{...batch,items:[{id:2,status:'pending'}]}});
      await vi.advanceTimersByTimeAsync(5000);
      expect(owner.state.batch?.items[0]).toEqual({id:2,status:'pending'});
      expect(owner.state.error).toBe('');
      vi.mocked(api.jobs).mockResolvedValueOnce({progress_batch:{...batch,items:[{id:2,status:'success'}]}});
      await vi.advanceTimersByTimeAsync(5000);
      expect(owner.state.batch?.items[0]?.status).toBe('success');
      expect(api.jobs).toHaveBeenCalledTimes(4);
      await vi.advanceTimersByTimeAsync(5000);
      expect(api.jobs).toHaveBeenCalledTimes(4);
      owner.setVisible(false);
    }finally{vi.useRealTimers();}
  });
  it('重跑回执指向新批次时仍清空旧批次并显示加载状态',async()=>{
    const api=apiFixture(),owner=makeOwner({api,visible:true});
    vi.mocked(api.jobs).mockResolvedValueOnce({progress_batch:{batch_id:'old-batch',items:[{id:1,status:'failed'}]}});
    await owner.load();
    let resolve!: (value:any)=>void;
    vi.mocked(api.jobs).mockImplementationOnce(()=>new Promise(done=>{resolve=done;}));
    vi.mocked(api.action).mockResolvedValueOnce({ok:true,job:{id:2,batch_id:'new-batch'}});
    await owner.action('/api/jobs/1/retry');
    expect(owner.state.batchId).toBe('new-batch');
    expect(owner.state.batch).toBeNull();
    expect(owner.state.loading).toBe(true);
    resolve({progress_batch:{batch_id:'new-batch',items:[{id:2,status:'pending'}]}});
    await Promise.resolve();await Promise.resolve();
    expect(owner.state.batch?.items[0]?.id).toBe(2);
  });
  it('批次重跑只提交失败与部分成功任务，取消项仍可单条重试',async()=>{
    const api=apiFixture(),confirm=vi.fn(async()=>true),owner=makeOwner({api,visible:true,confirm});
    owner.state.batchId='batch-retry';
    owner.state.batch={
      batch_id:'batch-retry',
      items:[
        {id:1,status:'failed',retryable:true},
        {id:2,status:'partial_success',retryable:true},
        {id:3,status:'cancelled',retryable:true},
        {id:4,status:'stopped',retryable:true},
        {id:5,status:'cancelled',display_status:'partial_success',retryable:true},
        {id:6,status:'stopped',display_status:'failed',retryable:true},
      ],
    };
    const cancelled=owner.state.batch.items[2]!;
    await owner.executeAction('retryBatch');
    expect(api.action).toHaveBeenCalledWith('/api/jobs/retry-bulk',{
      job_ids:[1,2],
      debug_enabled:false,
    });

    await owner.executeAction('retry',cancelled);
    expect(api.action).toHaveBeenLastCalledWith('/api/jobs/3/retry',{debug_enabled:false});
    await owner.executeAction('retryBulk',undefined,[5,6]);
    expect(api.action).toHaveBeenLastCalledWith('/api/jobs/retry-bulk',{
      job_ids:[5,6],
      debug_enabled:false,
    });
    expect(confirm).toHaveBeenCalledTimes(3);
    owner.setVisible(false);
  });
  it('does not submit before registration eligibility is confirmed',async()=>{
    const api=apiFixture(),owner=makeOwner({api,visible:true});
    await expect(owner.create({count:1,workers:3,email_source:'outlook',debug_enabled:false})).rejects.toThrow('注册资格未确认');
    expect(api.create).not.toHaveBeenCalled();
    owner.setVisible(false);
  });
  it('refreshes on visible re-entry and updates an empty inventory after the ten-second poll',async()=>{
    vi.useFakeTimers();
    try{
      const api=apiFixture(),owner=makeOwner({api,visible:false});
      vi.mocked(api.metadata)
        .mockResolvedValueOnce({sources:[],registration_drivers:[],capabilities:{features:{register:{enabled:true}}}})
        .mockResolvedValue({sources:[{value:'outlook',label:'Outlook',enabled:true}],registration_drivers:[],capabilities:{features:{register:{enabled:true}}}});
      owner.setVisible(true);
      await vi.advanceTimersByTimeAsync(0);
      expect(api.metadata).toHaveBeenCalledTimes(1);
      expect(owner.state.meta?.sources).toEqual([]);
      owner.setVisible(false);
      owner.setVisible(true);
      await vi.advanceTimersByTimeAsync(0);
      expect(api.metadata).toHaveBeenCalledTimes(2);
      expect(owner.state.meta?.sources[0]?.value).toBe('outlook');
      await vi.advanceTimersByTimeAsync(10000);
      expect(api.metadata).toHaveBeenCalledTimes(3);
      owner.setVisible(false);
    }finally{vi.useRealTimers();}
  });
  it('starts the ten-second metadata refresh from the poll deadline when the first response took 100ms',async()=>{
    vi.useFakeTimers();
    try{
      const api=apiFixture(),owner=makeOwner({api,visible:false});
      vi.mocked(api.metadata)
        .mockImplementationOnce(()=>new Promise(resolve=>{
          window.setTimeout(()=>resolve({sources:[],registration_drivers:[],capabilities:{features:{register:{enabled:true}}}}),100);
        }))
        .mockResolvedValue({sources:[{value:'outlook',label:'Outlook',enabled:true}],registration_drivers:[],capabilities:{features:{register:{enabled:true}}}});
      owner.setVisible(true);
      await vi.advanceTimersByTimeAsync(100);
      expect(api.metadata).toHaveBeenCalledTimes(1);
      await vi.advanceTimersByTimeAsync(9900);
      expect(api.metadata).toHaveBeenCalledTimes(2);
      expect(owner.state.meta?.sources[0]?.value).toBe('outlook');
      owner.setVisible(false);
    }finally{vi.useRealTimers();}
  });
  it('keeps the registration gate closed when a later metadata refresh fails',async()=>{
    const api=apiFixture(),owner=makeOwner({api,visible:false});
    owner.setVisible(true);
    await owner.ensureMeta();
    vi.mocked(api.metadata).mockRejectedValueOnce(new Error('库存暂时不可用'));
    await owner.ensureMeta(true);
    expect(owner.registrationUnavailable.value).toContain('库存暂时不可用');
    await expect(owner.create({count:1,workers:3,email_source:'outlook',debug_enabled:false})).rejects.toThrow('库存暂时不可用');
    expect(api.create).not.toHaveBeenCalled();
    owner.setVisible(false);
  });
  it('advances only the latest summary response',async()=>{
    const api=apiFixture();let first!: (value:any)=>void;let second!: (value:any)=>void;
    vi.mocked(api.summary).mockImplementationOnce(()=>new Promise(done=>{first=done;})).mockImplementationOnce(()=>new Promise(done=>{second=done;}));
    const owner=makeOwner({api,visible:true});
    const a=owner.loadSummary();const b=owner.loadSummary();
    second({accounts:2,email_supply:{available:2}});await b;
    first({accounts:99,email_supply:{available:99}});await a;
    expect(owner.state.summary?.accounts).toBe(2);
    owner.setVisible(false);
  });
  it('routes operation-backed logs to TaskCenter without opening a legacy dialog',async()=>{
    const api=apiFixture(),openTask=vi.fn(),owner=makeOwner({api,visible:true,openTask});
    owner.state.jobs=[{id:'21',operation_task_id:'9007199254740993',operation_run_id:'9007199254740995'}];
    owner.openLog('21','email_otp');
    expect(openTask).toHaveBeenCalledWith('9007199254740993','9007199254740995','email_otp');
    expect(owner.state.detail.id).toBeNull();
    owner.setVisible(false);
  });
  it('does not show a loading row while polling an expanded running log',async()=>{
    vi.useFakeTimers();
    try{
      const api=apiFixture(),owner=makeOwner({api,visible:false,view:'tasks'});
      owner.setVisible(true);
      await vi.advanceTimersByTimeAsync(0);
      vi.mocked(api.log).mockResolvedValueOnce({job:{id:'9007199254740993',status:'running'},log:'初始日志'});
      vi.mocked(api.debug).mockResolvedValue({enabled:true});
      owner.openLog('9007199254740993');
      await vi.advanceTimersByTimeAsync(0);
      expect(owner.state.detail.loading).toBe(false);
      let resolve!: (value:{job:{id:string;status:string};log:string})=>void;
      vi.mocked(api.log).mockImplementationOnce(()=>new Promise(done=>{resolve=done;}));
      await vi.advanceTimersByTimeAsync(2000);
      expect(owner.state.detail.loading).toBe(false);
      resolve({job:{id:'9007199254740993',status:'running'},log:'更新日志'});
      await vi.advanceTimersByTimeAsync(0);
      expect(owner.state.detail.loading).toBe(false);
      owner.setVisible(false);
    }finally{vi.useRealTimers();}
  });
  it('首次日志失败的自动重试保留反馈，成功后可见性恢复静默',async()=>{
    vi.useFakeTimers();
    let hidden=false;
    Object.defineProperty(document,'hidden',{configurable:true,get:()=>hidden});
    try{
      const api=apiFixture(),owner=makeOwner({api,visible:false,view:'tasks'});
      owner.setVisible(true);
      await vi.advanceTimersByTimeAsync(0);
      let reject!: (reason:Error)=>void;
      vi.mocked(api.log).mockImplementationOnce(()=>new Promise((_,fail)=>{reject=fail;}));
      vi.mocked(api.debug).mockResolvedValue({enabled:true});
      owner.openLog('9007199254740993');
      expect(owner.state.detail.loading).toBe(true);
      reject(new Error('日志暂不可用'));
      await vi.advanceTimersByTimeAsync(0);
      expect(owner.state.detail.loading).toBe(false);
      expect(owner.state.detail.error).toBe('日志暂不可用');
      let retryResolve!: (value:{job:{id:string;status:string};log:string})=>void;
      vi.mocked(api.log).mockImplementationOnce(()=>new Promise(done=>{retryResolve=done;}));
      await vi.advanceTimersByTimeAsync(2000);
      expect(owner.state.detail.loading).toBe(true);
      expect(owner.state.detail.error).toBe('日志暂不可用');
      retryResolve({job:{id:'9007199254740993',status:'running'},log:'恢复后的日志'});
      await vi.advanceTimersByTimeAsync(0);
      expect(owner.state.detail.loading).toBe(false);
      expect(owner.state.detail.error).toBe('');
      hidden=true;document.dispatchEvent(new Event('visibilitychange'));
      await vi.advanceTimersByTimeAsync(0);
      let visibleResolve!: (value:{job:{id:string;status:string};log:string})=>void;
      vi.mocked(api.log).mockImplementationOnce(()=>new Promise(done=>{visibleResolve=done;}));
      hidden=false;document.dispatchEvent(new Event('visibilitychange'));
      expect(owner.state.detail.loading).toBe(false);
      visibleResolve({job:{id:'9007199254740993',status:'running'},log:'可见性恢复后的日志'});
      await vi.advanceTimersByTimeAsync(0);
      expect(owner.state.detail.loading).toBe(false);
      owner.setVisible(false);
    }finally{
      hidden=false;
      Object.defineProperty(document,'hidden',{configurable:true,value:false});
      vi.useRealTimers();
    }
  });
});
