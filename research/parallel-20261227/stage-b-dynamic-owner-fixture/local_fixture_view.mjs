// Dynamic local fixture receiver; no archive dictionary or control path.
const PIN='b8d4cdc92e540c9ad462fe300bee1668866c17aa4dcc5bf24063dc5e8364673b';
const LINEAGE='c1158073c779856ca732a96ff2a06b11510fc54ef7bd27f4e0f1e5c489315477';
const PROFILE='FIXED_SYNTHETIC_ADMISSION_LOCAL_FIXTURE_ONLY';
const CANON=x=>Array.isArray(x)?x.map(CANON):x!==null&&typeof x==='object'?Object.fromEntries(Object.keys(x).sort().map(k=>[k,CANON(x[k])])):x;
// Python's existing sync digest uses ensure_ascii=True, including non-ASCII labels.
const canonical=x=>JSON.stringify(CANON(x)).replace(/[\u0080-\uffff]/g,ch=>'\\u'+ch.charCodeAt(0).toString(16).padStart(4,'0'));
const sha=async x=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(x))),b=>b.toString(16).padStart(2,'0')).join('');
const must=x=>{if(!x)throw Error('LOCAL_FIXTURE_SOURCE_INVALID')};
const fail=reason=>Response.json({status:'HOLD',source_id:'local_fixture',reason,domains:{},details:[]});
export async function readLocalFixture(readSyncView){
 try{
  const v=await readSyncView();
  if(v?.status!=='RECENT_LOCAL_FIXTURE_NOT_LIVE')return fail('SYNC_'+(v?.reason??'UNAVAILABLE'));
  const s=v.snapshot,c=s?.content;
  must(v.controls==='READ_ONLY'&&v.real_execution_authorized===false&&s.contract==='df-fr/owner-research-display-sync/v0.4'&&s.runtime_version==='0.5.11.post1'&&s.source_pin===PIN&&s.lineage===LINEAGE&&s.epoch===1&&Number.isSafeInteger(s.revision)&&s.revision>=1&&s.revision<=2&&c.profile===PROFILE);
  must(await sha(canonical(c))===s.content_sha256);
  must(Number.isSafeInteger(v.source_read_ms)&&Number.isSafeInteger(v.received_ms)&&Number.isSafeInteger(v.displayed_ms)&&Date.parse(s.source_read_at)===v.source_read_ms&&v.source_read_ms<=v.received_ms&&v.received_ms<=v.displayed_ms&&v.displayed_ms-v.source_read_ms<=60000&&v.displayed_ms-v.received_ms<=60000);
  must(Object.keys(c.domains).length===7&&Array.isArray(c.task_history)&&c.task_history.length===s.revision);
  const sources=Object.fromEntries(Object.entries(c.sources).map(([k,x])=>[k,{...x,read_at:s.source_read_at}]));
  for(const rows of Object.values(c.domains))for(const row of rows)must(Object.hasOwn(sources,row.source));
  const details=c.task_history.map(h=>({experiment_id:h.experiment_id+' / '+h.run_id,classification:'SYNTHETIC_FIXTURE',scope:h.scope,qualification:'NOT_EVALUATED',receipt_status:'PENDING_NO_RECEIPT',result_sha256:null,source:'tasks',ura_binding_status:'NOT_APPLICABLE',ura_asset_id:null}));
  return Response.json({scope:'B_DYNAMIC_LOCAL_FIXTURE_PREVIEW_ONLY',status:'OBSERVED_SCOPED',source_id:'local_fixture',runtime_version:s.runtime_version,snapshot_sha256:s.projection_sha256,archive_copy:null,projection_read_at:s.source_read_at,preview_read_at:new Date(v.displayed_ms).toISOString(),original_scope:c.scope,domains:c.domains,sources,details,real_orders:0,esa_granted:false,receiver_sync:{status:v.status,source_pin:PIN,lineage:LINEAGE,revision:s.revision,content_sha256:s.content_sha256,projection_sha256:s.projection_sha256,source_read_ms:v.source_read_ms,received_ms:v.received_ms,displayed_ms:v.displayed_ms,controls:'READ_ONLY',real_execution_authorized:false}});
 }catch{return fail('SYNC_SOURCE_INVALID')}
}
