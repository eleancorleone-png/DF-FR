import fs from 'node:fs';
import vm from 'node:vm';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
const src=fs.readFileSync(process.argv[2],'utf8');
const sha=s=>createHash('sha256').update(s).digest('hex');
assert.equal(sha(src),'3442d15ec43a91ab8811b105ff960fe5035fb222488ce6df21373fc127548172');
const mod=await import('data:text/javascript;base64,'+Buffer.from(src).toString('base64'));
const script=mod.bClientScript;
const keys=['overview','arena','market','research','resources','attention','controls'];
const epoch=1700000000000;
const epochText=new Date(epoch).toISOString();
const pin='b8d4cdc92e540c9ad462fe300bee1668866c17aa4dcc5bf24063dc5e8364673b';
const lineage='c1158073c779856ca732a96ff2a06b11510fc54ef7bd27f4e0f1e5c489315477';
const local=(age=0)=>({status:'OBSERVED_SCOPED',scope:'B_DYNAMIC_LOCAL_FIXTURE_PREVIEW_ONLY',source_id:'local_fixture',archive_copy:null,runtime_version:'0.5.11.post1',snapshot_sha256:'a'.repeat(64),real_orders:0,esa_granted:false,projection_read_at:epochText,preview_read_at:epochText,domains:Object.fromEntries(keys.map(k=>[k,[{source:'tasks',label:'synthetic',value:1,status:'OBSERVED_SCOPED',unit:''}]])),sources:{tasks:{source_type:'LOCAL_SQLITE_RUNTIME'}},details:[{source:'tasks',experiment_id:'alpha',classification:'SYNTHETIC_FIXTURE',qualification:'NOT_EVALUATED',receipt_status:'PENDING_NO_RECEIPT',ura_binding_status:'NOT_APPLICABLE',result_sha256:null}],receiver_sync:{status:'RECENT_LOCAL_FIXTURE_NOT_LIVE',source_pin:pin,lineage,projection_sha256:'a'.repeat(64),content_sha256:'b'.repeat(64),revision:1,controls:'READ_ONLY',real_execution_authorized:false,source_read_ms:epoch,received_ms:epoch,displayed_ms:epoch+age}});
function archived(){let x=local();return {...x,scope:'B_FIXED_LOCAL_SQLITE_AGGREGATE_PREVIEW_ONLY',source_id:'family',runtime_version:'0.5.6',snapshot_sha256:mod.PINS.family,archive_copy:{commit:mod.ARCHIVE_REF,path:'research/parallel-20261227/runtime-0.5.6-owner-research/family-owner-research-projection.json',blob:'e3c44399a70aa5815918c050bac404cbcb95efc6'},details:[]}}
class E{constructor(){this.children=[];this._text='';this.value=''}set textContent(v){this._text=String(v);this.children=[]}get textContent(){return this._text+this.children.map(x=>x.textContent).join('')}append(...x){this.children.push(...x)}}
const flush=()=>new Promise(r=>setImmediate(r));
function harness(response,id='local_fixture'){
 let wall=epoch,mono=0,seq=0,calls=0,res=response;const timers=new Map(),events={},devents={};
 class Clock extends Date{constructor(...a){super(...(a.length?a:[wall]))}static now(){return wall}}
 const nodes=Object.fromEntries(['state','time','rows','source','refresh'].map(k=>['b-readview-'+k,new E()]));
 const sel=nodes['b-readview-source'];sel.value=id;
 const set=(fn,delay)=>{const k=++seq;timers.set(k,{fn,at:mono+delay});return k};
 const clear=k=>timers.delete(k);
 vm.runInNewContext(script,{document:{getElementById:k=>nodes[k],createElement:()=>new E(),addEventListener:(k,f)=>devents[k]=f},window:{addEventListener:(k,f)=>events[k]=f},Date:Clock,performance:{now:()=>mono},setTimeout:set,clearTimeout:clear,fetch:async u=>{calls++;const data=await res(u);return {ok:true,json:async()=>data}}});
 function advance(n,run=true){wall+=n;mono+=n;if(run){for(const [k,t] of [...timers])if(t.at<=mono){timers.delete(k);t.fn()}}}
 return {advance,wallOnly:n=>{wall+=n},emit:k=>(events[k]||devents[k])(),refresh:()=>nodes['b-readview-refresh'].onclick(),select:async id=>{sel.value=id;await sel.onchange()},replace:f=>{res=f},get calls(){return calls},get timers(){return timers.size},get state(){return nodes['b-readview-state'].textContent},get rows(){return nodes['b-readview-rows'].children.length}};
}
let checks=[];function passed(n){checks.push(n)}
const shown=h=>h.state.includes('revision 1')&&h.rows>0,held=h=>h.state.includes('HOLD')&&h.rows===0;
{
 const h=harness(()=>local(59000));await flush();assert(shown(h)&&h.timers===1);h.advance(999);assert(shown(h));h.advance(1);assert(held(h)&&h.calls===1&&h.timers===0);passed('idle expiry clears without fetch');
}
{
 const h=harness(()=>local(59000));await flush();h.advance(1000,false);h.emit('visibilitychange');assert(held(h)&&h.calls===1);passed('visibility return catches delayed timer');
}
{
 const h=harness(()=>local(59000));await flush();h.wallOnly(1001);h.emit('pageshow');assert(held(h));passed('pageshow catches elapsed wall time while monotonic suspended');
}
{
 let complete;const h=harness(()=>new Promise(r=>{complete=r}));await flush();h.advance(1100);complete(local(59000));await flush();assert(held(h)&&h.timers===0);passed('late response not rendered');
}
{
 const h=harness(()=>local(0));await flush();h.advance(30000);h.emit('offline');assert(held(h)&&h.timers===0);passed('offline immediately clears dynamic only');
}
{
 const h=harness(u=>u.includes('family')?archived():local(59000));await flush();await h.select('family');assert(h.state.includes('0.5.6')&&h.rows>0&&h.timers===0);h.advance(90000);h.emit('focus');h.emit('offline');assert(h.state.includes('0.5.6')&&h.rows>0&&h.calls===2);passed('archive view unaffected by old timer or offline');
}
{
 const h=harness(()=>local(59000));await flush();h.advance(800);h.replace(()=>local(59800));await h.refresh();assert(shown(h));h.advance(200);assert(held(h)&&h.calls===2);passed('manual refresh same source age cannot extend TTL');
}
{
 const h=harness(()=>{let x=local();x.receiver_sync.lineage='0'.repeat(64);return x});await flush();assert(h.state.includes('UNKNOWN')&&h.rows===0&&h.timers===0);passed('wrong source rejected');
}
{
 const h=harness(()=>local(0));await flush();h.wallOnly(-1);h.emit('focus');assert(held(h));passed('backwards local clock fails closed');
}
{
 let done;const h=harness(()=>new Promise(r=>{done=r}));await flush();h.emit('offline');done(local(0));await flush();assert(held(h)&&h.rows===0&&h.timers===0);passed('offline fences in-flight response');
}
console.log(JSON.stringify({status:'PASS_SCOPED_DETERMINISTIC_UI_TIMER_CONTROLS',checks:checks.length,controls:checks,actual_browser:'NOT_RUN',old_25_rerun:false,network_requests:0,actual_data_read:false,source_sha256:sha(src)},null,2));
