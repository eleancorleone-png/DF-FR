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
// Deliberately no write path in this candidate. Provider service auth is not independently visible here.
export async function readPost3(db,subject){if(!subject)return unknown('DENIED_NO_DATA_OR_CHANGE',Date.now());return view(db,Date.now(),!!db)}
export function probeDispatch(req,subject){
 const u=new URL(req.url);
 if(req.method!=='GET')return json({status:'WRITER_DISABLED_NO_CHANGE'},405);
 if(u.search||req.body!==null||subject||['oai-authenticated-user-id','oai-authenticated-user-email','oai-authenticated-user-full-name'].some(k=>req.headers.has(k)))return json({status:'DENIED_NO_DATA_OR_CHANGE'},403);
 // Constant no-data response only. Arrival is NOT authentication. A real platform negative control is required.
 return json({status:'DISPATCH_PROBE_NO_DATA_WRITER_HOLD',provider_auth_verified:false,writer_enabled:false});
}
