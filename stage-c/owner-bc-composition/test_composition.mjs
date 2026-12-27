import fs from 'node:fs/promises';
import path from 'node:path';
import vm from 'node:vm';
import {execFileSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
import {test} from 'node:test';
import {PINS,RECEIPT,readBObservation,bClientScript,addBReadviewUI} from './b_readview.mjs';
import {composePreview} from './compose_preview.mjs';
import {previewResponse as cPreviewResponse} from '../stage-c-owner-readview-20261227/preview_response.mjs';
import {readCObservation,clientScript as cClientScript} from '../stage-c-owner-readview-20261227/c_readview.mjs';
const sha=b=>createHash('sha256').update(b).digest('hex');
const W=path.resolve('..'),B=path.join(W,'stage-b-owner-research-projection-20261227'),C=path.join(W,'stage-c-observability-20261227'),V=path.join(W,'df-fr-dev-reuse-20261227/private-site-source');
const br=await fs.readFile(path.join(B,'owner-research-projection-actual-receipt.json'));
assert.equal(sha(br),RECEIPT);
const bp=Object.fromEntries(await Promise.all(Object.keys(PINS).map(async id=>[id,await fs.readFile(path.join(B,id+'-owner-research-projection.json'))])));
for(const [k,v] of Object.entries(bp))assert.equal(sha(v),PINS[k]);
const cr=await fs.readFile(path.join(C,'observation-receipt.json')),cp=await fs.readFile(path.join(C,'observation-actual.json'));
const BReaders=[async id=>bp[id],async()=>br],CReaders=[async()=>cp,async()=>cr];
const T0='2026-12-27T14:30:00.000Z',T1='2026-12-27T14:31:00.000Z';
const readB=id=>readBObservation(id,...BReaders,()=>T0);
async function fixedSource(p,pin){const content=await fs.readFile(p,'utf8');assert.equal(sha(content),pin);return content}
const original=await fixedSource(path.join(V,'site-source/worker/index.js'),'95c87beeb0cee4a18f19161e4769894ef985580b9c6dae889dac7cf56796b585');
const overview=await fixedSource(path.join(V,'v5/site-source/worker/overview.js'),'20dab1e26e0b814416ce08d8cd5e4a5c507803fb52c70bf3201409979d1fe714');
const ledger=await fixedSource(path.join(V,'site-source/worker/ledger.js'),'831fdd76443d5fcff49b136e0c1ab0f5e1c02b5a3b3e2fbb071f86c432303e69');
function zippedSource(name,pin){
 const b=execFileSync('unzip',['-p',path.join(V,'df-fr-owner-seven-domain-v5-private.zip'),'site-source/worker/'+name+'.js']);
 assert.equal(sha(b),pin);return b.toString('utf8');
}
const research=zippedSource('research','48fb05c3475bff87361fdcb970eb4ea69323e91f5253204a06e4698bd835eeba');
const metrics=zippedSource('metrics','df6981feb8a7ae9fecff5be519aefecf8bc7b64284932984dcf9a5b0895394e8');
const pub=original.slice(original.indexOf('const PUBLIC='),original.indexOf('const enc='));
const render=original.slice(original.indexOf('const CSS='),original.indexOf('export default'));
const html=vm.runInNewContext(pub+render+'\nrender(false)');
function ui(src,name){return vm.runInNewContext(src.replaceAll('export async function ','async function ').replaceAll('export function ','function ')+'\n'+name,{TextEncoder})}
const base=ui(ledger,'addLedgerUI')(ui(metrics,'addMetricUI')(ui(research,'addResearchUI')(ui(overview,'addOverviewUI')(html))));
const handle=(request,b=BReaders,c=CReaders,now=()=>T0)=>composePreview(request,base,cPreviewResponse,c,b,now);
const req=(p,method='GET')=>new Request('https://isolated-preview.invalid'+p,{method});
test('actual three B snapshots remain separate with true row semantics and no total',async()=>{
 for(const [id,count,exact] of [['evidence',2,2],['experiment',1,1],['family',3,0]]){
  const out=await readB(id);assert.equal(out.status,'OBSERVED_SCOPED');assert.equal(out.source_id,id);
  assert.equal(out.snapshot_sha256,PINS[id]);assert.equal(out.details.length,count);
  assert.equal(out.details.filter(x=>x.ura_binding_status==='EXACT_RESEARCH_ONLY_EVIDENCE_REFERENCE').length,exact);
  assert.equal(out.domains.overview.find(r=>r.key==='task-count').value,count);
  assert.equal(out.domains.resources.find(r=>r.key==='cpu').value,null);
  assert.equal(out.domains.resources.find(r=>r.key==='cpu').status,'UNKNOWN');
  assert.equal(out.domains.controls.find(r=>r.key==='control-interface').value,'READ_ONLY');
  assert.equal(out.esa_granted,false);assert.equal(out.real_orders,0);
  assert.equal(Object.keys(out.domains).length,7);
  assert.equal(out.preview_read_at,T0);
  assert.equal(out.projection_read_at,JSON.parse(bp[id]).read_at);
  assert.equal(out.archive_copy.commit,'270688b63406b4daa4f79b289b76a594eea2a5a9');
  assert(out.archive_copy.path.endsWith(id+'-owner-research-projection.json'));
  assert(Object.values(out.sources).every(s=>!Object.hasOwn(s,'commit')&&!Object.hasOwn(s,'path')));
 }
});
test('actual full archived v6 UI keeps seven domains, metrics, ledger and research controls',async()=>{
 const result=await handle(req('/'));assert.equal(result.status,200);const page=await result.text();
 for(const id of ['overview','arena','market','research','resources','attention','controls'])assert.equal(page.split('id="overview-'+id+'"').length,2);
 for(const id of ['metric-panel','virtual-ledger-panel','actual-research','b-readview','c-readview'])assert.equal(page.split('id="'+id+'"').length,2);
 const strip=(s,prefix,script)=>s.replace(new RegExp('<aside id="'+prefix+'-readview"[\\s\\S]*?<\\/aside>'),'').replace('<script>'+script+'</script>','');
 let restored=strip(strip(page,'b',bClientScript),'c',cClientScript);
 restored=restored.replace('#b-readview{border-top:1px solid #34465c;margin-top:14px;padding-top:12px;min-width:0}#b-readview select{max-width:100%;font:inherit}#b-readview-time{overflow-wrap:anywhere;font-size:14px}#b-readview article p{overflow-wrap:anywhere}','').replace('#c-readview{border-top:1px solid #34465c;margin-top:14px;padding-top:12px;min-width:0}#c-readview-time{overflow-wrap:anywhere;font-size:14px}','');
 assert(restored===base,'original full UI bytes differ');
});
test('actual isolated Request/Response separate read paths, source mismatch and all writes refused',async()=>{
 const goodB=await handle(req('/api/b-observation?source=evidence'));assert.equal(goodB.status,200);assert.equal((await goodB.json()).status,'OBSERVED_SCOPED');
 assert.equal(goodB.headers.get('cache-control'),'no-store');
 const goodC=await handle(req('/api/c-observation'));assert.equal((await goodC.json()).status,'OBSERVED_SCOPED');
 const mismatch=await handle(req('/api/b-observation?source=evidence'),[async()=>bp.family,async()=>br]);assert.equal((await mismatch.json()).reason,'SOURCE_PIN_MISMATCH');
 assert.equal((await handle(req('/api/c-observation'),[async()=>{throw Error('missing')},async()=>br])).status,200);
 assert.equal((await handle(req('/api/b-observation?source=unknown'))).status,400);
 assert.equal((await handle(req('/api/b-observation?source=evidence&source=family'))).status,400);
 for(const route of ['/api/b-observation?source=evidence','/api/c-observation','/api/control','/api/overview-service','/api/research/control'])assert.equal((await handle(req(route,'POST'))).status,405);
});
class El{constructor(tag){this.tag=tag;this.children=[];this.text='';this.value=''}set textContent(x){this.text=String(x);this.children=[]}get textContent(){return this.text+this.children.map(x=>x.textContent).join('')}append(...nodes){this.children.push(...nodes)}}
const flush=()=>new Promise(r=>setImmediate(r));
test('actual B/C client scripts coexist, select and independently refresh/disconnect/restore',async()=>{
 const nodes=Object.fromEntries(['b-readview-state','b-readview-time','b-readview-rows','b-readview-source','b-readview-refresh','c-readview-state','c-readview-time','c-readview-rows','c-readview-refresh','overview-attention','overview-research'].map(k=>[k,new El(k)]));
 nodes['b-readview-source'].value='evidence';nodes['overview-attention'].textContent='original A attention';nodes['overview-research'].textContent='original A research';
 const document={getElementById:x=>nodes[x],createElement:x=>new El(x)};
 let bDown=false,cDown=false,time=T0,bWrong=false;
 const fetch=async url=>{
  if(url.startsWith('/api/b-observation')&&bDown)throw Error('disconnect B');
  if(url==='/api/c-observation'&&cDown)throw Error('disconnect C');
  const result=await handle(req(url),BReaders,CReaders,()=>time);
  if(bWrong&&url.startsWith('/api/b-observation'))return {ok:true,json:async()=>({...await result.json(),source_id:'family'})};
  return result;
 };
 const ctx=vm.createContext({document,fetch});vm.runInContext(bClientScript,ctx);vm.runInContext(cClientScript,ctx);await flush();await flush();
 assert.equal(nodes['b-readview-rows'].children.length,8);assert.equal(nodes['c-readview-rows'].children.length,13);
 assert(nodes['b-readview-rows'].textContent.includes('X06a'));assert(nodes['b-readview-rows'].textContent.includes('未知/未初始化'));
 const cBefore=nodes['c-readview-rows'].textContent;
 nodes['b-readview-source'].value='family';time=T1;await nodes['b-readview-source'].onchange();
 assert(nodes['b-readview-rows'].textContent.includes('PROBE_ALPHA'));assert(!nodes['b-readview-rows'].textContent.includes('X06a'));assert.equal(nodes['c-readview-rows'].textContent,cBefore);
 bDown=true;await nodes['b-readview-refresh'].onclick();assert.equal(nodes['b-readview-rows'].children.length,0);assert(nodes['b-readview-state'].textContent.includes('UNKNOWN'));assert.equal(nodes['c-readview-rows'].textContent,cBefore);
 bDown=false;nodes['b-readview-source'].value='experiment';await nodes['b-readview-source'].onchange();
 assert(nodes['b-readview-rows'].textContent.includes('KNOWLEDGE_PRIOR_SCALE'));const bBefore=nodes['b-readview-rows'].textContent;
 cDown=true;await nodes['c-readview-refresh'].onclick();assert.equal(nodes['c-readview-rows'].children.length,0);assert.equal(nodes['b-readview-rows'].textContent,bBefore);
 cDown=false;await nodes['c-readview-refresh'].onclick();assert.equal(nodes['c-readview-rows'].children.length,13);assert(nodes['c-readview-time'].textContent.includes(T1));
 bWrong=true;await nodes['b-readview-refresh'].onclick();assert.equal(nodes['b-readview-rows'].children.length,0);assert.equal(nodes['c-readview-rows'].children.length,13);
 assert.equal(nodes['overview-attention'].textContent,'original A attention');assert.equal(nodes['overview-research'].textContent,'original A research');
});
