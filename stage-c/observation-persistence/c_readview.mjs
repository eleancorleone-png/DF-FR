// Additive C-only read view. No authentication, deployment or control endpoint.
import {createHash} from 'node:crypto';
const REF='0ef08fa8b2ee6e0538e18ed4dbab8af11c189c1f';
const SRC='stage-c/observability/observation-actual.json';
const BLOB='547e8ed6e2549f648c7fb0b0ad36df4a306cd1aa';
const REPORT='6ad2f79fb94848568e9a384fa5b12d99bf07998c21024091017849029b546289';
const RECEIPT='711c56474160f050b102c8574c4f8c3ece593db9dc3da4d4b57a0c6f8570cff0';
const sha=b=>createHash('sha256').update(b).digest('hex');
const row=(key,label,value,unit,status='OBSERVED_SCOPED')=>({key,label,value,unit,status,source:'c-fixed-observation'});
const source={commit:REF,path:SRC,blob:BLOB};
const fail=(reason,read_at)=>({scope:'C_FIXED_ARCHIVE_READ_VIEW_ONLY',status:'HOLD',reason,read_at,version:REF,observation_at:'UNKNOWN',rows:[],sources:{}});
export async function readCObservation(readReport,readReceipt,now=()=>new Date().toISOString()){
 const read_at=now();
 let a,b;try{[a,b]=await Promise.all([readReport(),readReceipt()])}catch{return fail('SOURCE_UNAVAILABLE',read_at)}
 try{
  if(sha(a)!==REPORT||sha(b)!==RECEIPT)return fail('SOURCE_PIN_MISMATCH',read_at);
  const receipt=JSON.parse(b),d=JSON.parse(a);
  if(receipt.artifact_sha256['observation-actual.json']!==REPORT||receipt.status!=='PASS_SCOPED_C_READ_ONLY_INDEPENDENT_PARTITIONS'||
     d.scope!=='STAGE_C_READ_ONLY_FIXED_SYNTHETIC_PARTITIONS'||d.status!=='RECONCILED_PARTITIONS_ONLY'||
     d.real_orders!==0||d.real_funds!==false||d.recovery_authorized!==false||d.combined_account!==false||
     d.cross_partition_reconciliation!==false||d.automatic_repair!==false||d.external_dispatches!==0)return fail('SOURCE_SCOPE_MISMATCH',read_at);
  const n=d.partitions.fixed_execution,u=d.partitions.fixed_unknown,l=d.partitions.bound_artificial_ledger;
  if([n,u,l].some(p=>p.status!=='CONSISTENT_SCOPED'))return fail('PARTITION_HOLD',read_at);
  const x=n.observations,y=u.observations,z=l.observations;
  const rows=[
   row('c-mode','Stage C 运行模式','固定人工隔离证据',''),
   row('c-execution-events','独立 normal mock 事件',x.committed_events,'项'),
   row('c-execution-effects','独立 normal mock 账本影响',x.ledger_effects,'项'),
   row('c-execution-stop','独立 normal mock 停止状态',x.halted?'已停止':'未停止','',x.halted?'HOLD':'UNKNOWN'),
   row('c-unknown-events','独立 UNKNOWN mock 事件',y.events,'项'),
   row('c-unknown-status','独立 UNKNOWN mock 未决',y.unknown?'存在':'无','',y.unknown?'HOLD':'OBSERVED_SCOPED'),
   row('c-unknown-reserve','独立 UNKNOWN mock 保留',y.conservative_cash_reserve,'人工单位'),
   row('c-ledger-sources','独立绑定账本来源事实',z.source_facts,'项'),
   row('c-ledger-links','独立绑定账本确认关联',z.confirmed_links,'项'),
   row('c-ledger-postings','独立绑定账本分录',z.posting_rows,'项'),
   row('c-ledger-unknown','独立绑定账本历史/未决 UNKNOWN',z.historical_unknown_facts+' / '+z.unresolved_unknown_facts,'项',z.unresolved_unknown_facts?'HOLD':'OBSERVED_SCOPED'),
   row('c-observation-time','原始观察时间','未在报告记录','','UNKNOWN'),
   row('c-recovery','真实执行及恢复授权','无','','HOLD')
  ];
  return {scope:'C_FIXED_ARCHIVE_READ_VIEW_ONLY',status:'OBSERVED_SCOPED',version:REF,read_at,observation_at:'UNKNOWN',
          snapshot_sha256:REPORT,sources:{'c-fixed-observation':source},rows};
 }catch{return fail('SOURCE_INVALID',read_at)}
}
export const panelId='c-readview';
export function addCReadviewUI(html){
 const start='<section><h2>Owner 关注</h2>',i=html.indexOf(start);
 if(i<0||html.includes('id="'+panelId+'"'))throw Error('C_PANEL_BINDING_REFUSED');
 const end=html.indexOf('</section>',i);
 if(end<0||!html.includes('id="overview-attention"',i))throw Error('C_PANEL_BINDING_REFUSED');
 const panel='<aside id="c-readview" class="overview-domain"><h3>Stage C · 独立人工证据</h3><p>非实时、非真实账户、不合并 A/B 或 C 分区余额；只读。</p><button type="button" id="c-readview-refresh">刷新 C 固定证据</button><p id="c-readview-state">读取中</p><p id="c-readview-time"></p><div id="c-readview-rows"></div></aside>';
 // Separate sibling of original overview-attention, so old search/refresh cannot overwrite C.
 return (html.slice(0,end)+panel+html.slice(end)).replace('</style>','#c-readview{border-top:1px solid #34465c;margin-top:14px;padding-top:12px;min-width:0}#c-readview-time{overflow-wrap:anywhere;font-size:14px}</style>').replace('</body>','<script>'+clientScript+'</script></body>');
}
// Same existing row vocabulary and article structure; isolated source and URL.
export const clientScript=`(()=>{const state=document.getElementById('c-readview-state'),time=document.getElementById('c-readview-time'),list=document.getElementById('c-readview-rows');let generation=0;
function clear(msg){list.textContent='';time.textContent='本次未建立可用证据；旧值不冒充当前状态';state.textContent=msg}
async function refresh(){const own=++generation;clear('读取中');try{const r=await fetch('/api/c-observation',{cache:'no-store'});if(!r.ok)throw Error('unavailable');const d=await r.json();if(own!==generation)return;if(d.status!=='OBSERVED_SCOPED'||d.scope!=='C_FIXED_ARCHIVE_READ_VIEW_ONLY'||!Array.isArray(d.rows)){clear('HOLD / C 证据不可用');return}const s=d.sources['c-fixed-observation'];if(!s||s.commit!==${JSON.stringify(REF)}||s.blob!==${JSON.stringify(BLOB)}||s.path!==${JSON.stringify(SRC)}||d.version!==${JSON.stringify(REF)}||d.snapshot_sha256!==${JSON.stringify(REPORT)})throw Error('source');for(const row of d.rows){if(row.source!=='c-fixed-observation')throw Error('row');const item=document.createElement('article'),title=document.createElement('strong'),v=document.createElement('p'),a=document.createElement('a');title.textContent=row.label;v.textContent=String(row.value)+(row.unit?' '+row.unit:'')+' · '+row.status;a.href='https://github.com/eleancorleone-png/DF-FR/blob/'+s.commit+'/'+s.path;a.target='_blank';a.rel='noopener';a.textContent='证据 '+s.commit.slice(0,12)+' / '+s.blob.slice(0,12);item.append(title,v,a);list.append(item)}state.textContent='C 固定归档 '+d.version.slice(0,12)+' · 不代表真实运行';time.textContent='原观察时间 '+d.observation_at+'；本次读取 '+d.read_at}catch(e){if(own===generation)clear('UNKNOWN / C 后台断连或来源不一致')}}document.getElementById('c-readview-refresh').onclick=refresh;refresh()})();`;

// Separate local C observation evidence; does not modify fixed archive route/client.
const LOCAL_REPORT_PIN='2c2a58d67738bfe7399ab4d5016cd57ebb2e0f73e4ee149b685caa88fcfcc52a';
const LOCAL_REF='fdb944e1f1dcdf5fcc0dbb8572e102baf3241d88';
const LOCAL_WHEEL='507439289f59d9f101ea51aa862fbd64e771320c4a38811d1ec69a7f598b352b';
const canonical=x=>x===null?'null':Array.isArray(x)?'['+x.map(canonical).join(',')+']':typeof x==='object'?'{'+Object.keys(x).sort().map(k=>JSON.stringify(k)+':'+canonical(x[k])).join(',')+'}':JSON.stringify(x);
const localPin=sha(canonical([LOCAL_REF,LOCAL_WHEEL,LOCAL_REPORT_PIN]));
const localLineage=sha(canonical(['C_LOCAL_CLOSED_OBSERVATION_ONLY',localPin]));
const localRow=(...args)=>({...row(...args),source:'c-local-closed-observation'});
const localFail=reason=>({scope:'C_LOCAL_CLOSED_OBSERVATION_ONLY',status:'UNKNOWN',reason,rows:[],source_fact_time:'UNKNOWN',source_currentness:'UNKNOWN',execution_authorized:false});
export async function readLocalCObservation(readReceiver){
 try{
  const v=await readReceiver();if(v.status!=='RECENT_C_OBSERVATION_NOT_LIVE')return localFail(v.reason||'NOT_AVAILABLE');
  const e=v.snapshot,c=e.content,d=c.report,o=c.observer_receipt;
  if(e.contract!=='df-fr/owner-c-closed-observation-sync/v0.1'||e.runtime_version!=='0.1.1'||e.source_pin!==localPin||e.lineage!==localLineage||e.epoch!==1||![1,2].includes(e.revision)||c.profile!=='C_LOCAL_OBSERVATION_ONLY'||c.source_snapshot_sha256!==LOCAL_REPORT_PIN||sha(canonical(d))!==LOCAL_REPORT_PIN||c.source_fact_time!=='UNKNOWN'||c.source_currentness!=='UNKNOWN'||v.real_execution_authorized!==false||v.controls!=='READ_ONLY')return localFail('SOURCE_IDENTITY');
  if(![v.source_read_ms,v.received_ms,v.displayed_ms].every(Number.isSafeInteger)||v.source_read_ms!==Date.parse(o.observer_read_at)||Date.parse(e.source_read_at)!==v.source_read_ms||v.source_read_ms>v.received_ms||v.received_ms>v.displayed_ms||v.displayed_ms-v.source_read_ms>60000||v.displayed_ms-v.received_ms>60000)return localFail('OBSERVER_CLOCK');
  const x=d.partitions.fixed_execution.observations,y=d.partitions.fixed_unknown.observations,z=d.partitions.bound_artificial_ledger.observations,q=d.partitions.fixed_c0_effect.observations;
  const rows=[
   localRow('c-mode','Stage C 运行模式','固定合成闭库观察',''),
   localRow('c-execution-events','独立 normal mock 事件',x.committed_events,'项'),
   localRow('c-execution-effects','独立 normal mock 账本影响',x.ledger_effects,'项'),
   localRow('c-execution-stop','独立 normal mock 停止状态',x.halted?'已停止':'未停止','',x.halted?'HOLD':'UNKNOWN'),
   localRow('c-unknown-events','独立 UNKNOWN mock 事件',y.events,'项'),
   localRow('c-unknown-status','独立 UNKNOWN mock 未决',y.unknown?'存在':'无','',y.unknown?'HOLD':'OBSERVED_SCOPED'),
   localRow('c-unknown-reserve','独立 UNKNOWN mock 保留',y.conservative_cash_reserve,'人工单位'),
   localRow('c-ledger-sources','独立绑定账本来源事实',z.source_facts,'项'),
   localRow('c-ledger-links','独立绑定账本确认关联',z.confirmed_links,'项'),
   localRow('c-ledger-postings','独立绑定账本分录',z.posting_rows,'项'),
   localRow('c-ledger-unknown','独立绑定账本历史/未决 UNKNOWN',z.historical_unknown_facts+' / '+z.unresolved_unknown_facts,'项',z.unresolved_unknown_facts?'HOLD':'OBSERVED_SCOPED'),
   localRow('c0-facts','独立 C0 来源事实',q.source_facts,'项'),
   localRow('c0-journals','独立 C0 账本事件',q.ledger_events,'项'),
   localRow('c0-postings','独立 C0 分录',q.posting_rows,'项'),
   localRow('c0-cash','独立 C0 人工现金',q.cash_paper_ticks,'人工单位'),
   localRow('c-observation-time','源事实时间','UNKNOWN','','UNKNOWN'),
   localRow('c-recovery','真实执行及恢复授权','无','','HOLD')
  ];
  return {scope:'C_LOCAL_CLOSED_OBSERVATION_ONLY',status:v.status,rows,source_snapshot_sha256:LOCAL_REPORT_PIN,
    revision:e.revision,observer_read_ms:v.source_read_ms,received_ms:v.received_ms,displayed_ms:v.displayed_ms,
    observer_process_alive:'UNKNOWN',source_fact_time:'UNKNOWN',source_currentness:'UNKNOWN',execution_authorized:false,real_orders:0};
 }catch{return localFail('BACKEND_OR_INTEGRITY_UNKNOWN')}
}
