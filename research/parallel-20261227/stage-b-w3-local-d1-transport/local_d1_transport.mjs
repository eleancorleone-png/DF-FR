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
async function put(db,e,now){
 let a;try{a=await check(e);reqOK(safe(now)&&a.latest<=now&&now-a.source<=TTL)}catch{return json({status:'REFUSED_SOURCE_NO_CHANGE'},400)}
 try{
  // One conditional SQL statement; no query-then-write authorization race.
  const w=await db.prepare('INSERT OR IGNORE INTO b_owner_projection(lineage,epoch,revision,envelope,envelope_sha,content_sha,source_ms,received_ms) SELECT ?,1,1,?,?,?,?,? WHERE NOT EXISTS(SELECT 1 FROM b_owner_projection WHERE lineage=? AND epoch=1)').bind(LINEAGE,a.body,a.hash,CONTENT,a.source,now,LINEAGE).run();
  const r=await row(db);reqOK(r&&r.envelope_sha===await sha(r.envelope));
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
// Explicit externally supplied local test dispatch verifier only. Default HOLD. Never trust missing visitor identity alone.
export function createLocalTransport(db,{testVerifiedDispatch=null,clock=()=>Date.now()}={}){
 return {
  async submit(req,subject){
   if(typeof testVerifiedDispatch!=='function')return json({status:'HOLD_PROVIDER_BOUNDARY_UNVERIFIED'},503);
   if(subject||req.headers.has('oai-authenticated-user-id')||req.method!=='POST'||req.headers.get('X-Research-Intent')!=='bounded-post3-readmodel-v1'||req.headers.get('Content-Type')!=='application/json')return json({status:'DENIED_NO_DATA_OR_CHANGE'},403);
   let verified=false;try{verified=await testVerifiedDispatch(req)===true}catch{}if(!verified)return json({status:'DENIED_NO_DATA_OR_CHANGE'},403);
   let e;try{const b=await req.text();if(b.length>250000)throw Error();e=JSON.parse(b);if(b!==canon(e))throw Error()}catch{return json({status:'INVALID_NO_CHANGE'},400)}
   return put(db,e,clock());
  },
  async observe(subject,connected=true){if(!subject)return unknown('DENIED_NO_DATA_OR_CHANGE',clock());return view(db,clock(),connected)}
 }
}
