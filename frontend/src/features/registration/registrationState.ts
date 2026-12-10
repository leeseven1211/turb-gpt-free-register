import type {RegistrationId} from '../../api/registration';
import type {RegistrationQuery,RegistrationState} from './contracts';

export const queuedStatuses=['pending','queued','waiting'];
export const runningStatuses=['running','stopping'];
export const activeStatuses=[...queuedStatuses,...runningStatuses];
export const terminalStatuses=['success','partial_success','failed','stopped','cancelled','interrupted','request_unknown','manual_reconcile','attention_required','password_confirmation_pending','unsupported','deactivated'];
export const batchRetryStatuses=['failed','partial_success','interrupted','request_unknown','manual_reconcile','attention_required'];
export const emptyQuery=():RegistrationQuery=>({page:1,page_size:20,status:'',id:'',email:'',email_source:'',proxy:'',error:'',date_from:'',date_to:''});
export const message=(error:unknown)=>error instanceof Error?error.message:'请求失败';
export const batchString=(value:unknown)=>value==null?'':String(value).trim();
export const emptyDetail=()=>({id:null as RegistrationId|null,job:null as any,log:'',debug:null as any,diagnostics:null as any,loading:false,error:'',comparison:null as any,compareError:'',comparing:false});

export type BatchAction = 'stopBatch' | 'cancelBatch' | 'retryBatch';

export type RegistrationOwnerState = RegistrationState & {
  query: RegistrationQuery;
  batchId: string;
  batchRefreshGeneration: number;
  statusCounts: Record<string,number>;
  facets: Record<string,any>;
  creating: boolean;
  pendingActions: Record<string,boolean>;
  lastCreate: any;
  lastAction: any;
  detail: ReturnType<typeof emptyDetail>;
  metaError: string;
};

/** 前端操作与批次读取共享原有暂停/补读标志，不另建请求或任务状态。 */
export interface RegistrationMutationState {
  hold: number;
  refreshPending: boolean;
}
