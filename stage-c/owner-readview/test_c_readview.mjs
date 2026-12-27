import fs from 'node:fs/promises';
import path from 'node:path';
import vm from 'node:vm';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
import {test} from 'node:test';
import {readCObservation,addCReadviewUI,clientScript} from './c_readview.mjs';
const root=path.resolve('..');
const obs=path.join(root,'stage-c-observability-20261227');
const priv=path.join(root,'df-fr-dev-reuse-20261227/private-site-source');
const report=await fs.readFile(path.join(obs,'observation-actual.json'));
const receipt=await fs.readFile(path.join(obs,'observation-receipt.json'));
const sha=b=>createHash('sha256').update(b).digest('hex');
const original=await fs.readFile(path.join(priv,'site-source/worker/index.js'),'utf8');
const overview=await fs.readFile(path.join(priv,'v5/site-source/worker/overview.js'),'utf8');
assert.equal(sha(original),'95c87beeb0cee4a18f19161e4769894ef985580b9c6dae889dac7cf56796b585');
assert.equal(sha(overview),'20dab1e26e0b814416ce08d8cd5e4a5c507803fb52c70bf3201409979d1fe714');
const T0='2026-12-27T14:00:00.000Z',T1='2026-12-27T14:01:00.000Z';
const read=(now=T0)=>readCObservation(async()=>report,async()=>receipt,()=>now);
const good=await read();
test('fixed source and row contract',()=>{
 assert.equal(good.status,'OBSERVED_SCOPED');
 assert.equal(good.rows.length,13);
 assert.equal(good.observation_at,'UNKNOWN');
 assert.equal(good.read_at,T0);
 for(const r of good.rows)assert.deepEqual(Object.keys(r).sort(),['key','label','source','status','unit','value']);
 assert.equal(good.rows.find(r=>r.key==='c-execution-stop').status,'HOLD');
 assert.equal(good.rows.find(r=>r.key==='c-recovery').status,'HOLD');
 // No actual balance aggregate or false authorization.
 assert.equal(good.rows.some(r=>r.key.includes('balance')),false);
});
test('missing and modified source deny; no old values',async()=>{
 const missing=await readCObservation(async()=>{throw Error('missing')},async()=>receipt,()=>T0);
 const modified=await readCObservation(async()=>Buffer.concat([report,Buffer.from(' ')]),async()=>receipt,()=>T0);
 const badReceipt=await readCObservation(async()=>report,async()=>Buffer.from('{}'),()=>T0);
 assert.deepEqual([missing.reason,modified.reason,badReceipt.reason],['SOURCE_UNAVAILABLE','SOURCE_PIN_MISMATCH','SOURCE_PIN_MISMATCH']);
 for(const d of [missing,modified,badReceipt]){assert.equal(d.status,'HOLD');assert.equal(d.rows.length,0)}
});
test('actual archived seven-domain page and original UI composition',()=>{
 // Run only archived pure render; not identity, routing or private database.
 const pub=original.slice(original.indexOf('const PUBLIC='),original.indexOf('const enc='));
 const render=original.slice(original.indexOf('const CSS='),original.indexOf('export default'));
 const html=vm.runInNewContext(pub+render+'\nrender(false)');
 const adaptedOverview=vm.runInNewContext(overview.replaceAll('export async function ','async function ').replaceAll('export function ','function ')+'\naddOverviewUI',{TextEncoder});
 const base=adaptedOverview(html);
 const output=addCReadviewUI(base);
 for(const k of ['overview','arena','market','research','resources','attention','controls'])assert.equal(output.split('id="overview-'+k+'"').length,2);
 const attention=output.slice(output.indexOf('<section><h2>Owner 关注'),output.indexOf('</section>',output.indexOf('<section><h2>Owner 关注')));
 assert(attention.includes('id="overview-attention"')&&attention.includes('id="c-readview"'));
 assert.equal(output.split('id="c-readview"').length,2);
 assert.throws(()=>addCReadviewUI(output),/C_PANEL_BINDING_REFUSED/);
 assert.throws(()=>addCReadviewUI('<html></html>'),/C_PANEL_BINDING_REFUSED/);
 // Remove the additive panel/script/style to establish original unchanged.
 const restored=output.replace(/<aside id="c-readview"[\s\S]*?<\/aside>/,'').replace('<script>'+clientScript+'</script>','').replace('#c-readview{border-top:1px solid #34465c;margin-top:14px;padding-top:12px;min-width:0}#c-readview-time{overflow-wrap:anywhere;font-size:14px}','');
 assert.equal(restored,base);
});
class Node{
 constructor(tag){this.tag=tag;this.text='';this.children=[]}
 set textContent(x){this.text=String(x);this.children=[]}
 get textContent(){return this.text+this.children.map(x=>x.textContent).join('')}
 append(...nodes){this.children.push(...nodes)}
}
const flush=()=>new Promise(resolve=>setImmediate(resolve));
function dom(initial){
 const nodes=Object.fromEntries(['state','time','rows','refresh'].map(k=>['c-readview-'+k,new Node(k)]));
 const document={getElementById:k=>nodes[k],createElement:k=>new Node(k)};
 const requests=[];let next=initial;
 vm.runInNewContext(clientScript,{document,fetch:(url,options)=>{requests.push([url,options.cache]);return next()}});
 return {nodes,requests,setNext:f=>next=f,refresh:()=>nodes['c-readview-refresh'].onclick()};
}
const ok=data=>async()=>({ok:true,json:async()=>data});
test('actual client script initial render, refresh, HOLD, recovery of read view',async()=>{
 const v=dom(ok(good));await flush();
 assert.equal(v.nodes['c-readview-rows'].children.length,13);
 assert(v.nodes['c-readview-time'].textContent.includes(T0));
 v.setNext(ok(await read(T1)));await v.refresh();
 assert.equal(v.nodes['c-readview-rows'].children.length,13);
 assert(v.nodes['c-readview-time'].textContent.includes(T1));
 const hold=await readCObservation(async()=>Buffer.from('{}'),async()=>receipt,()=>T1);
 v.setNext(ok(hold));await v.refresh();
 assert.equal(v.nodes['c-readview-rows'].children.length,0);
 assert(v.nodes['c-readview-state'].textContent.includes('HOLD'));
 v.setNext(async()=>{throw Error('disconnect')});await v.refresh();
 assert(v.nodes['c-readview-state'].textContent.includes('UNKNOWN'));
 assert.equal(v.nodes['c-readview-rows'].children.length,0);
 v.setNext(ok(good));await v.refresh();
 assert.equal(v.nodes['c-readview-rows'].children.length,13);
 assert(v.requests.every(x=>x[0]==='/api/c-observation'&&x[1]==='no-store'));
});
test('out-of-order and malformed provenance cannot restore previous values',async()=>{
 const v=dom(ok(good));await flush();
 let late;v.setNext(()=>new Promise(resolve=>late=resolve));
 const pending=v.refresh();
 v.setNext(ok({...good,sources:{}}));await v.refresh();
 assert.equal(v.nodes['c-readview-rows'].children.length,0);
 late({ok:true,json:async()=>good});await pending;
 assert.equal(v.nodes['c-readview-rows'].children.length,0);
 assert(v.nodes['c-readview-state'].textContent.includes('UNKNOWN'));
});
import {previewResponse} from './preview_response.mjs';
test('actual local preview Request/Response boundary, no control or writes',async()=>{
 const pub=original.slice(original.indexOf('const PUBLIC='),original.indexOf('const enc='));
 const render=original.slice(original.indexOf('const CSS='),original.indexOf('export default'));
 const page=vm.runInNewContext(pub+render+'\nrender(false)');
 const add=vm.runInNewContext(overview.replaceAll('export async function ','async function ').replaceAll('export function ','function ')+'\naddOverviewUI',{TextEncoder});
 const base=add(page);
 let reads=0;
 const handle=req=>previewResponse(req,base,async()=>{reads++;return report},async()=>receipt,()=>T0);
 const html=await handle(new Request('https://isolated-preview.invalid/'));
 assert.equal(html.status,200);assert((await html.text()).includes('id="c-readview"'));
 assert.equal(reads,0);
 const data=await handle(new Request('https://isolated-preview.invalid/api/c-observation'));
 assert.equal(data.headers.get('cache-control'),'no-store');assert.deepEqual(await data.json(),good);
 assert.equal(reads,1);
 for(const url of ['api/control','api/c-observation','api/overview-service']){
  const response=await handle(new Request('https://isolated-preview.invalid/'+url,{method:'POST'}));
  assert.equal(response.status,405);
 }
 assert.equal((await handle(new Request('https://isolated-preview.invalid/api/status'))).status,404);
 assert.equal(reads,1);
});

test('well-formed wrong fixed source, blob or report hash is rejected',async()=>{
 const v=dom(ok(good));await flush();
 const source=good.sources['c-fixed-observation'];
 const wrongVersion='1'.repeat(40),wrongBlob='2'.repeat(40),wrongHash='3'.repeat(64);
 for(const bad of [
  {...good,version:wrongVersion,sources:{'c-fixed-observation':{...source,commit:wrongVersion}}},
  {...good,sources:{'c-fixed-observation':{...source,blob:wrongBlob}}},
  {...good,snapshot_sha256:wrongHash}
 ]){
  v.setNext(ok(bad));await v.refresh();
  assert.equal(v.nodes['c-readview-rows'].children.length,0);
  assert(v.nodes['c-readview-state'].textContent.includes('UNKNOWN'));
  v.setNext(ok(good));await v.refresh();
  assert.equal(v.nodes['c-readview-rows'].children.length,13);
 }
});
