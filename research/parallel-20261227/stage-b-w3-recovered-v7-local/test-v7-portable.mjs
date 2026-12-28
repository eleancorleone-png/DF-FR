import {bcReadRoute} from './bc_readonly.js';
import {bcReadRoute as oldRoute} from './bc_readonly.original.js';
import {addBReadviewUI,bClientScript} from './b_readview.js';
import {execFileSync} from 'node:child_process';
import vm from 'node:vm';
import assert from 'node:assert/strict';
const base=process.env.DF_FR_W3_LOCAL_ROOT;if(!base)throw Error('W3_LOCAL_ROOT_REQUIRED');
const req=(method='GET',id='local_post3_fixture')=>new Request('https://local.invalid/api/b-observation?source='+id,{method});
const subject='SYNTHETIC_INTERNAL_TEST_SUBJECT_NOT_AUTHENTICATION';
let checks=[],calls=0;
function ck(name,cond){assert(cond,name);checks.push(name)}
const stale=()=>{calls++;return JSON.parse(execFileSync('python',['-B','post3_receiver_cli.py','view','fresh.sqlite'],{cwd:base,encoding:'utf8'}))};
let x=await bcReadRoute(req(),null,stale);ck('absent subject denied before connector',x.status===403&&calls===0);
x=await bcReadRoute(req('POST'),subject,stale);ck('non-GET denied before connector',x.status===405&&calls===0);
x=await bcReadRoute(req(),subject);let y=await x.json();ck('default no connector HOLD',y.status==='HOLD'&&y.reason==='AUTHORIZED_LOCAL_CONNECTOR_ABSENT'&&calls===0);
x=await bcReadRoute(req(),subject,stale);y=await x.json();ck('actual expired persisted receiver HOLD clears',y.status==='HOLD'&&y.reason==='SYNC_EXPIRED'&&Object.keys(y.domains).length===0&&calls===1);
const disconnected=()=>JSON.parse(execFileSync('python',['-B','post3_receiver_cli.py','view','fresh.sqlite','--disconnect'],{cwd:base,encoding:'utf8'}));
y=await (await bcReadRoute(req(),subject,disconnected)).json();ck('actual disconnected HOLD',y.status==='HOLD'&&y.reason==='SYNC_DISCONNECTED');
const old=await (await oldRoute(req('GET','family'),subject)).json();const n=await (await bcReadRoute(req('GET','family'),subject)).json();delete old.preview_read_at;delete n.preview_read_at;ck('old archive route exact',JSON.stringify(old)===JSON.stringify(n)&&old.status==='OBSERVED_SCOPED');
// Deterministic historical envelope solely for local renderer contract, not current freshness.
const historical=JSON.parse(execFileSync('python',['-B','-c',"import sqlite3,json,sync_post3_candidate as s;db=sqlite3.connect('file:fresh.sqlite?mode=ro',uri=True);print(json.dumps(s.view(db,1798416786278,True)))"],{cwd:base,encoding:'utf8'}));
const rendered=await (await bcReadRoute(req(),subject,()=>historical)).json();
ck('historical controlled-clock route exact completed fixture',rendered.status==='OBSERVED_SCOPED'&&Object.keys(rendered.domains).length===7&&rendered.details[0].receipt_status==='VERIFIED_LOCAL_RECEIPT');
class E{constructor(){this.children=[];this._text='';this.value=''}get textContent(){return this._text+this.children.map(x=>x.textContent).join('')}set textContent(x){this._text=x;this.children=[]}append(...a){this.children.push(...a)}}
const ids=Object.fromEntries(['b-readview-state','b-readview-time','b-readview-rows','b-readview-source','b-readview-refresh'].map(k=>[k,new E()]));ids['b-readview-source'].value='local_post3_fixture';
const doc={getElementById(k){return ids[k]},createElement(){return new E()},addEventListener(){}};
const html=addBReadviewUI('<style></style><section><h2>科研与实验</h2><div id="overview-research"></div></section></body>');
ck('actual render entry inserts distinct selector',html.includes('value="local_post3_fixture"')&&html.includes('id="b-readview"'));
let fetched=0;const context={document:doc,window:{addEventListener(){}},performance:{now:()=>0},Date,setTimeout:()=>1,clearTimeout(){},fetch:async()=>{fetched++;return {ok:true,json:async()=>rendered}},Error,Object,Number,Math,encodeURIComponent};vm.runInNewContext(bClientScript,context);await new Promise(r=>setImmediate(r));
ck('deterministic DOM renders seven domains and receipt',fetched===1&&ids['b-readview-rows'].children.length===8&&ids['b-readview-rows'].textContent.includes('VERIFIED_LOCAL_RECEIPT')&&ids['b-readview-time'].textContent.includes('URA 读取'));
console.log(JSON.stringify({status:'PASS_SCOPED_LOCAL_V7_ROUTE_AND_RENDER_CONTRACT',checks,actual_stale:'HOLD',actual_disconnected:'HOLD',historical_test_only:true,actual_hosted_auth:false,site_mutations:0,actual_runtime_reads:0,real_orders:0,history_clock:'FIXED_ONLY_RENDER_CONTRACT_NOT_CURRENT'}));

