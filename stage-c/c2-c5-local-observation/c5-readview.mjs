// Separate local C5 row vocabulary adapter; not an HTTP service, UI, or control.
import {createHash} from 'node:crypto';
import {readFileSync} from 'node:fs';
import {pathToFileURL} from 'node:url';
const sha=b=>createHash('sha256').update(b).digest('hex');
const canon=x=>x===null?'null':Array.isArray(x)?'['+x.map(canon).join(',')+']':typeof x==='object'?'{'+Object.keys(x).sort().map(k=>JSON.stringify(k)+':'+canon(x[k])).join(',')+'}':JSON.stringify(x);
const digest=x=>sha(canon(x));
const requireOk=x=>{if(!x)throw Error('SOURCE_IDENTITY')};
const bytes=readFileSync(new URL('./source-pins.json',import.meta.url));
const PIN='51f84359cbfe50f8dfb2400038fd53094ef2c34dea1cf8c82ead326c77f81fe6';
requireOk(sha(bytes)===PIN);
const p=JSON.parse(bytes),sourcePin=digest([p.c5_ref,p.projector_sha256,PIN]),lineage=digest(['C5_R1_CLOSED_HISTORICAL_READ_ONLY',sourcePin]);
const order=['unknown-waiting','unknown-postcommit','unknown-final'];
const sample=(v,label)=>{
 const q=p.snapshot_pins[label],b=v.evidence;
 requireOk(v.evidence_sha256===q.evidence_sha256&&digest(b)===q.evidence_sha256&&b.source_db_sha256===q.db_sha256&&b.snapshot===label&&b.source_profile_ref===q.source_profile_ref&&b.source_package_sha256===q.source_package_sha256&&b.profile_scope===q.scope&&b.revision===q.revision&&b.run_id===p.run_id&&canon(b.summary)===canon(q.summary)&&v.source_fact_time==='UNKNOWN'&&v.observer_state==='CLOSED_LOCAL_READ_COMPLETED'&&b.scope.source_fact_time==='UNKNOWN'&&b.scope.source_currentness==='UNKNOWN'&&b.scope.real_execution_authorized===false&&b.scope.real_orders===0&&b.scope.real_funds===false&&b.scope.esa_granted===false&&b.scope.actual_execution_feedback==='NOT_RUN');
 const ms=Date.parse(v.observer_read_at);requireOk(Number.isSafeInteger(ms));return ms;
};
const row=(key,label,value,unit,status='OBSERVED_SCOPED',source='c5-fixed-historical')=>({key,label,value,unit,status,source});
const fail=reason=>({scope:'C5_R1_LOCAL_CLOSED_HISTORICAL_READ_ONLY',status:'UNKNOWN',reason,rows:[],source_fact_time:'UNKNOWN',source_currentness:'UNKNOWN',execution_authorized:false,controls:'READ_ONLY'});
export function readLocalC5Observation(v){
 try{
  if(v.status!=='RECENT_C_OBSERVATION_NOT_LIVE')return fail(v.reason||'NOT_AVAILABLE');
  const e=v.snapshot,c=e.content,sel=order[e.revision-1];
  requireOk(e.contract==='df-fr/owner-c5-closed-observation-sync/v0.1'&&e.source_version==='C5_R1_HISTORICAL_CLOSED_ARTIFICIAL_OBSERVATION'&&e.runtime_version==='C5_R1_FIXED_PROJECTOR'&&e.source_pin===sourcePin&&e.lineage===lineage&&e.epoch===1&&Number.isInteger(e.revision)&&sel&&c.profile==='C5_R1_CLOSED_HISTORICAL_READ_ONLY'&&c.historical_selector===sel&&c.selected_source_fact_time==='UNKNOWN'&&c.source_currentness==='UNKNOWN'&&c.combined_account===false&&c.execution_authorized===false&&v.real_execution_authorized===false&&v.controls==='READ_ONLY'&&digest(c)===e.content_sha256);
  const a=c.samples.pool,b=c.samples.unknown,ma=sample(a,'pool-final'),mb=sample(b,sel);
  requireOk(e.projection_sha256===digest([sha(canon(a)+'\n'),sha(canon(b)+'\n')])&&[v.source_read_ms,v.received_ms,v.displayed_ms].every(Number.isSafeInteger)&&ma===Date.parse(e.source_read_at)&&ma===v.source_read_ms&&ma<=mb&&mb<=v.received_ms&&v.received_ms<=v.displayed_ms&&v.displayed_ms-ma<=60000&&v.displayed_ms-v.received_ms<=60000);
  const x=a.evidence.summary,y=b.evidence.summary,rows=[
    row('c-mode','Stage C 观察模式','固定人工历史闭库，仅只读',''),
    row('c-pool-unknown','人工资金池外部未决','HOLD_EXTERNAL_UNKNOWN','','HOLD','c5-pool-final'),
    row('c-pool-reserve','人工资金池保留',x.pool_reserve,'PAPER ticks','HOLD','c5-pool-final'),
    row('c-pool-cash','人工资金池现金',x.cash,'PAPER ticks','OBSERVED_SCOPED','c5-pool-final'),
    row('c-pool-version','人工责任当前版本',x.current_version,'','OBSERVED_SCOPED','c5-pool-final'),
    row('c-unknown-selector','人工历史恢复状态',sel,'','OBSERVED_SCOPED','c5-unknown-history'),
    row('c-unknown-state','人工恢复阶段',y.phase,'',y.unknown?'HOLD':'OBSERVED_SCOPED','c5-unknown-history'),
    row('c-unknown-reserve','人工恢复保留',y.reserve,'PAPER ticks',y.unknown?'HOLD':'OBSERVED_SCOPED','c5-unknown-history'),
    row('c-unknown-remaining','人工未决数量',y.remaining,'COUPON ticks',y.unknown?'HOLD':'OBSERVED_SCOPED','c5-unknown-history'),
    row('c-unknown-effects','人工账本经济事件',y.ledger_events,'项','OBSERVED_SCOPED','c5-unknown-history'),
    row('c-unknown-history','历史 UNKNOWN 事实',y.historical_unknown_facts,'项','OBSERVED_SCOPED','c5-unknown-history'),
    row('c-observation-time','实际源事实时间','UNKNOWN','','UNKNOWN'),
    row('c-real-feedback','实际经济反馈','NOT_RUN','','HOLD'),
    row('c-recovery','实际执行及恢复授权','无','','HOLD')];
  return {scope:'C5_R1_LOCAL_CLOSED_HISTORICAL_READ_ONLY',status:v.status,revision:e.revision,historical_selector:sel,rows,source_pins:{pool:a.evidence.source_db_sha256,unknown:b.evidence.source_db_sha256},observer_read_ms:ma,received_ms:v.received_ms,displayed_ms:v.displayed_ms,source_fact_time:'UNKNOWN',source_currentness:'UNKNOWN',observer_process_alive:'UNKNOWN',combined_account:false,execution_authorized:false,real_orders:0,controls:'READ_ONLY'};
 }catch{return fail('BACKEND_OR_INTEGRITY_UNKNOWN')}
}
if(process.argv[1]&&pathToFileURL(process.argv[1]).href===import.meta.url){
 let raw='';for await(const chunk of process.stdin)raw+=chunk;
 try{console.log(JSON.stringify(readLocalC5Observation(JSON.parse(raw))))}catch{console.log(JSON.stringify(fail('SOURCE_INVALID')))}
}
