// Local candidate only. No Site token, credential, network, dispatch integration or production auth.
const LINEAGE='61eb8c383133a40332ebfadf27efecc9b2855bf435af0f44db927ae4ddec2dbd',PIN='064d5284207f0e212a179570942a2eb8b8cb8b7f490bc9f46779534a4e056620',CONTENT='d14627a6ed0f5cd7a1a2d5a6e00b54076315da74f3c167b8cbc74da34fa841b6';
const KEYS=['contract','source_version','runtime_version','source_pin','lineage','epoch','revision','source_read_at','source_times','projection_sha256','content_sha256','content'].sort().join(',');
const TTL=60000;
const canon=x=>JSON.stringify(Array.isArray(x)?x.map(sort):sort(x)).replace(/[\u0080-\uffff]/g,ch=>'\\u'+ch.charCodeAt(0).toString(16).padStart(4,'0'));
function sort(x){return Array.isArray(x)?x.map(sort):x!==null&&typeof x==='object'?Object.fromEntries(Object.keys(x).sort().map(k=>[k,sort(x[k])])):x}
const sha=async x=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(x))),b=>b.toString(16).padStart(2,'0')).join('');
const enc=x=>JSON.stringify(x),safe=x=>Number.isSafeInteger(x)&&x>=0,hex=x=>typeof x==='string'&&/^[a-f0-9]{64}$/.test(x);
const reqOK=(x)=>{if(!x)throw Error('INVALID_NO_CHANGE')};
const json=(x,status=200)=>new Response(enc(x),{status,headers:{'Content-Type':'application/json;charset=utf-8','Cache-Control':'no-store','X-Content-Type-Options':'nosniff'}});
const unknown=(reason,now)=>({status:'UNKNOWN',reason,snapshot:null,displayed_ms:now,controls:'READ_ONLY',real_execution_authorized:false});
const row=(db)=>db.prepare('SELECT * FROM b_owner_projection WHERE lineage=? AND epoch=1 AND revision=1').bind(LINEAGE).first();
async function check(e){
 reqOK(e&&Object.keys(e).sort().join(',')===KEYS&&e.contract==='df-fr/owner-research-display-sync/v0.5'&&e.source_version==='df-fr/runtime-seven-domain/v0.1'&&e.runtime_version==='0.5.14.post3'&&e.source_pin===PIN&&e.lineage===LINEAGE&&e.epoch===1&&e.revision===1&&hex(e.projection_sha256)&&e.content_sha256===CONTENT&&await sha(canon(e.content))===CONTENT);
 const source=Date.parse(e.source_read_at),times=e.source_times;
 reqOK(safe(source)&&typeof e.source_read_at==='string'&&e.source_read_at.endsWith('Z')&&Object.keys(times).sort().join(',')===Object.keys(e.content.sources).sort().join(','));
 for(const [k,v] of Object.entries(times))reqOK(typeof v==='string'&&v.endsWith('Z')&&(k==='ura-reference'?safe(Date.parse(v))&&Date.parse(v)>=source&&Date.parse(v)-source<=5000:v===e.source_read_at));
 return {source,latest:Math.max(...Object.values(times).map(Date.parse)),body:canon(e),hash:await sha(canon(e))};
}
async function put(db,e,now,clock){
 let a;try{a=await check(e);reqOK(safe(now)&&a.latest<=now&&now-a.source<=TTL)}catch{return json({status:'REFUSED_SOURCE_NO_CHANGE'},400)}
 try{
  // Already consumed: no further write statement for repeat submissions; the conditional INSERT still resolves a concurrent first arrival.
  const existing=await row(db);
  if(existing){reqOK(existing.envelope_sha===await sha(existing.envelope));return existing.envelope_sha===a.hash?json({status:'ALREADY_RECORDED',received_ms:existing.received_ms}):json({status:'REPLAY_CONTENT_NO_CHANGE',received_ms:existing.received_ms},409)}
  // Recheck after async hash and lookup, then guard the actual SQL statement independently.
  const submitAt=clock();
  if(!safe(submitAt)||submitAt<now||submitAt>=PILOT_SQL_END_MS)return json({status:'PILOT_WINDOW_CLOSED_NO_CHANGE'},410);
  if(submitAt-a.source>TTL)return json({status:'REFUSED_SOURCE_NO_CHANGE'},400);
  const w=await db.prepare("INSERT OR IGNORE INTO b_owner_projection(lineage,epoch,revision,envelope,envelope_sha,content_sha,source_ms,received_ms) SELECT ?,1,1,?,?,?,?,? WHERE CAST(strftime('%s','now') AS INTEGER) < ? AND NOT EXISTS(SELECT 1 FROM b_owner_projection WHERE lineage=? AND epoch=1)").bind(LINEAGE,a.body,a.hash,CONTENT,a.source,submitAt,PILOT_SQL_END_MS/1000,LINEAGE).run();
  const r=await row(db);
  if(w.meta.changes===0&&!r)return json({status:'DB_GUARD_REFUSED_NO_CHANGE_NO_RETRY'},410);
  reqOK(r&&r.envelope_sha===await sha(r.envelope));
  if(w.meta.changes===1&&r.envelope_sha===a.hash)return json({status:'RECORDED_READ_ONLY',received_ms:r.received_ms});
  if(r.envelope_sha===a.hash)return json({status:'ALREADY_RECORDED',received_ms:r.received_ms});
  if(r.content_sha===CONTENT)return json({status:'REPLAY_CONTENT_NO_CHANGE',received_ms:r.received_ms},409);
  return json({status:'VERSION_CONFLICT_NO_CHANGE'},409);
 }catch{return json({status:'BACKEND_UNKNOWN_NO_RETRY'},503)}
}
async function view(db,now,connected=true){
 if(!connected)return unknown('DISCONNECTED',now);
 try{
  const r=await row(db);if(!r)return unknown('NOT_RECORDED',now);
  const e=JSON.parse(r.envelope),a=await check(e);
  reqOK(r.lineage===LINEAGE&&r.epoch===1&&r.revision===1&&r.envelope_sha===a.hash&&r.content_sha===CONTENT&&r.source_ms===a.source&&safe(r.received_ms)&&a.latest<=r.received_ms);
  if(!safe(now)||now<r.received_ms)return unknown('CLOCK_UNKNOWN',now);
  if(now-a.source>TTL||now-r.received_ms>TTL)return unknown('EXPIRED',now);
  return {status:'RECENT_LOCAL_FIXTURE_NOT_LIVE',source_read_ms:a.source,received_ms:r.received_ms,displayed_ms:now,snapshot:e,controls:'READ_ONLY',real_execution_authorized:false};
 }catch{return unknown('BACKEND_OR_INTEGRITY_UNKNOWN',now)}
}
// Only one scoped synthetic transport on the existing owner-private Site. Upstream provider dispatch is the authorization boundary; no visitor absence claim as standalone auth.
export async function readPost3(db,subject){if(!subject)return unknown('DENIED_NO_DATA_OR_CHANGE',Date.now());return view(db,Date.now(),!!db)}
export function probeDispatch(req,subject){
 const u=new URL(req.url);
 if(req.method!=='GET')return json({status:'WRITER_DISABLED_NO_CHANGE'},405);
 if(u.search||req.body!==null||subject||['oai-authenticated-user-id','oai-authenticated-user-email','oai-authenticated-user-full-name'].some(k=>req.headers.has(k)))return json({status:'DENIED_NO_DATA_OR_CHANGE'},403);
 // Constant no-data response only. Arrival is NOT authentication. A real platform negative control is required.
 return json({status:'DISPATCH_PROBE_NO_DATA_WRITER_HOLD',provider_auth_verified:false,writer_enabled:false});
}

// Fixed short-lived deployment pilot only. No general auth or configurable writer activation.
const PILOT_END_MS=Date.parse('2026-12-28T01:15:00Z'),PILOT_START_MS=Date.parse('2026-12-28T00:31:52Z'),PILOT_SQL_END_MS=Date.parse('2026-12-28T01:14:30Z'),PILOT_BODY_LIMIT=32768;
async function limitedCanonicalBody(req){
 const header=req.headers.get('Content-Length');
 if(header!==null&&(!/^\d+$/.test(header)||Number(header)>PILOT_BODY_LIMIT))throw Error('BODY_LIMIT');
 if(!req.body)throw Error('BODY_INVALID');
 const reader=req.body.getReader(), decoder=new TextDecoder('utf-8',{fatal:true});let total=0,text='';
 try{while(true){const {done,value}=await reader.read();if(done)break;total+=value.byteLength;if(total>PILOT_BODY_LIMIT){await reader.cancel();throw Error('BODY_LIMIT')}text+=decoder.decode(value,{stream:true})}text+=decoder.decode();if(header!==null&&Number(header)!==total)throw Error('BODY_INVALID');const e=JSON.parse(text);if(canon(e)!==text)throw Error('BODY_INVALID');return e}finally{reader.releaseLock()}
}
// Actual route adapter is mounted only in the specific one-pilot artifact. No arbitrary runtime flag or caller assertion can activate it.
export function createPilotReceiver(db,{clock=()=>Date.now()}={}){return async function submit(req,subject){
 const now=clock(),u=new URL(req.url);
 if(req.method!=='POST')return json({status:'INVALID_NO_CHANGE'},405);
 if(u.search||subject||['oai-authenticated-user-id','oai-authenticated-user-email','oai-authenticated-user-full-name','oai-sites-authorization','authorization'].some(k=>req.headers.has(k)))return json({status:'DENIED_NO_DATA_OR_CHANGE'},403);
 if(!safe(now)||now<PILOT_START_MS||now>PILOT_END_MS)return json({status:'PILOT_WINDOW_CLOSED_NO_CHANGE'},410);
 if(req.headers.get('Content-Type')!=='application/json'||req.headers.get('X-Research-Intent')!=='bounded-post3-readmodel-v1')return json({status:'INVALID_NO_CHANGE'},400);
 let e;try{e=await limitedCanonicalBody(req)}catch(err){return json({status:'INVALID_NO_CHANGE'},err?.message==='BODY_LIMIT'?413:400)}
 const received=clock();if(!safe(received)||received<now||received>PILOT_END_MS)return json({status:'PILOT_WINDOW_CLOSED_NO_CHANGE'},410);
 if(!db)return json({status:'BACKEND_UNKNOWN_NO_RETRY'},503);
 if(Date.parse(e?.source_read_at)<PILOT_START_MS)return json({status:'REFUSED_SOURCE_NO_CHANGE'},400);
 return put(db,e,received,clock);
}}
