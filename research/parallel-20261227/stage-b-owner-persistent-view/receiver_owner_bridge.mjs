// Local-only adapter: no network, storage, authorization, or new service.
const PIN='215dfc347ab33c9a94318296a901afeaf0b990e2b90a3009d3a50d4387c608db';
const CONTENT='e1540007e05b0e270a1bb1344f7921f52f63a7a94d9a70d98dcce63586ce6e26';
const SOURCE_PIN='e7d86afcdf6428bca594f01e403db2954405e9d2c48c7f2bc170d7dd0bb6eea6';
const COMMIT='0d63be3131612a20e2106933b7131406edbcc89c',BLOB='1e9dd4f5c274db1a2657df970b3fc0bd6737318c';
const CANON=x=>Array.isArray(x)?x.map(CANON):x!==null&&typeof x==='object'?Object.fromEntries(Object.keys(x).sort().map(k=>[k,CANON(x[k])])):x;
const eq=(a,b)=>JSON.stringify(CANON(a))===JSON.stringify(CANON(b));
const sha=async x=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(x))),b=>b.toString(16).padStart(2,'0')).join('');
const fail=(reason)=>Response.json({scope:'B_FIXED_LOCAL_SQLITE_AGGREGATE_PREVIEW_ONLY',status:'HOLD',source_id:'feedback_child',reason,preview_read_at:new Date().toISOString(),domains:{},details:[]});
const must=x=>{if(!x)throw Error('SYNC_SOURCE_INVALID')};
export async function readThroughReceiver(request,subject,{existingRoute,readSyncView}){
 const u=new URL(request.url);
 const isChild=u.pathname==='/api/b-observation'&&u.searchParams.get('source')==='feedback_child'&&[...u.searchParams.keys()].length===1;
 // Keep actual existing route and its identity/method refusal, and do not change other sources.
 if(!isChild)return existingRoute(request,subject);
 const base=await existingRoute(request,subject);
 if(base.status!==200)return base;
 try{
  const v=await readSyncView();
  if(v?.status!=='ARCHIVED_OBSERVATION_NOT_CURRENT')return fail('SYNC_'+(v?.reason??'UNAVAILABLE'));
  const s=v.snapshot,c=s?.content;
  must(v.controls==='READ_ONLY'&&v.real_execution_authorized===false&&s.contract==='df-fr/owner-research-display-sync/v0.2'&&s.runtime_version==='0.5.9'&&s.projection_sha256===PIN&&s.content_sha256===CONTENT&&s.source_pin===SOURCE_PIN&&s.lineage===await sha('df-fr-owner-local-persistent-archive-059')&&s.epoch===1&&s.revision===1);
  must(await sha(JSON.stringify(CANON(c)))===CONTENT);
  must(Number.isSafeInteger(v.received_ms)&&Number.isSafeInteger(v.displayed_ms)&&Number.isSafeInteger(v.source_read_ms)&&v.source_read_ms===Date.parse(s.source_read_at)&&v.source_read_ms<=v.received_ms&&v.received_ms<=v.displayed_ms);
  // Existing fixed projection is only the prevalidated label/unit/source dictionary.
  // Its display values are never returned without the persistent receiver.
  const dictionary=await base.json();
  must(dictionary.status==='OBSERVED_SCOPED'&&dictionary.snapshot_sha256===PIN&&dictionary.runtime_version==='0.5.9'&&dictionary.original_scope===c.scope&&dictionary.real_orders===0&&dictionary.esa_granted===false);
  must(eq(Object.keys(dictionary.domains).sort(),Object.keys(c.domains).sort()));
  const domains={};
  for(const [key,rows] of Object.entries(dictionary.domains)){
    must(eq(rows.map(x=>x.key).sort(),Object.keys(c.domains[key]).sort()));
    domains[key]=rows.map(row=>{const rr=c.domains[key][row.key];must(eq({status:row.status,value:row.value},rr));return {...row,status:rr.status,value:rr.value}});
  }
  must(dictionary.details.length===c.receipts.length&&new Set(c.receipts.map(x=>x.result_sha256)).size===c.receipts.length);
  const receipts=new Map(c.receipts.map(x=>[x.result_sha256,x]));
  const details=dictionary.details.map(d=>{const r=receipts.get(d.result_sha256);must(r&&r.classification===d.classification&&r.scope===d.scope&&r.receipt_status===d.receipt_status&&r.ura_asset_id===d.ura_asset_id);receipts.delete(d.result_sha256);return {...d,classification:r.classification,scope:r.scope,receipt_status:r.receipt_status,result_sha256:r.result_sha256,ura_asset_id:r.ura_asset_id}});
  must(receipts.size===0);
  const child=c.child_evidence,old=dictionary.child_engineering;
  must(child.unobserved_status==='UNKNOWN_NOT_OBSERVED'&&child.scientific_result===false&&child.financial_inference===false&&eq(old.parent,child.parent)&&eq(old.resource_counters,child.resource_counters)&&old.task_key===child.task_key&&old.clock_scope===child.clock_scope);
  return Response.json({...dictionary,domains,details,child_engineering:{...old,parent:child.parent,resource_counters:child.resource_counters,task_key:child.task_key,clock_scope:child.clock_scope,scientific_result:false,financial_inference:false},preview_read_at:new Date(v.displayed_ms).toISOString(),receiver_sync:{status:v.status,source_read_ms:v.source_read_ms,received_ms:v.received_ms,displayed_ms:v.displayed_ms,archive_commit:COMMIT,archive_blob:BLOB,content_sha256:CONTENT,controls:'READ_ONLY',real_execution_authorized:false}});
 }catch{return fail('SYNC_SOURCE_INVALID')}
}
// Exact narrow patch to the existing v7 client script, not a new view.
export function markReceiverUI(html){
 const original="state.textContent='B 固定本地聚合 '+id+' · '+d.runtime_version;time.textContent='原投影读取 '+d.projection_read_at+'；本次预览读取 '+d.preview_read_at+(d.archive_copy?'；公开归档副本 '+d.archive_copy.commit.slice(0,12):'；本地固定读取候选（尚非归档副本）')+'；摘要 '+d.snapshot_sha256.slice(0,12);";
 const next="if(id==='feedback_child'){const q=d.receiver_sync;if(!q||q.status!=='ARCHIVED_OBSERVATION_NOT_CURRENT'||q.controls!=='READ_ONLY'||q.real_execution_authorized!==false||q.archive_commit!=='0d63be3131612a20e2106933b7131406edbcc89c'||q.archive_blob!=='1e9dd4f5c274db1a2657df970b3fc0bd6737318c'||q.content_sha256!=='e1540007e05b0e270a1bb1344f7921f52f63a7a94d9a70d98dcce63586ce6e26'||q.source_read_ms!==1798356983060||!Number.isSafeInteger(q.received_ms)||!Number.isSafeInteger(q.displayed_ms)||q.received_ms<q.source_read_ms||q.displayed_ms<q.received_ms)throw Error('receiver');state.textContent='B 持久归档观察 · 非当前状态 · '+d.runtime_version;time.textContent='源读取 '+new Date(q.source_read_ms).toISOString()+'；本地收录 '+new Date(q.received_ms).toISOString()+'；本次接收库只读 '+new Date(q.displayed_ms).toISOString()+'；归档 '+q.archive_commit.slice(0,12)+'；'+q.status;}else{"+original+"}";
 if(html.split(original).length!==2)throw Error('V7_CLIENT_PATCH_REFUSED');
 return html.replace(original,next);
}
