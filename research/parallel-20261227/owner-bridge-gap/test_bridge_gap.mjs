import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import {DatabaseSync} from 'node:sqlite';
import {overviewRoute} from './overview.mjs';
import {researchRoute} from './research.mjs';
const dir=process.argv[2], projections=process.argv.slice(3);
assert.equal(projections.length,3);
const temp=fs.mkdtempSync(path.join(os.tmpdir(),'df-fr-bridge-gap-'));
const dbPath=path.join(temp,'snapshot.sqlite');
let db=new DatabaseSync(dbPath);
let accessed=0;
const env=()=>({DB:{prepare(sql){accessed++;const p=db.prepare(sql);return{bind(...a){return{first:async()=>p.get(...a)||null,all:async()=>({results:p.all(...a)}),run:async()=>({meta:{changes:p.run(...a).changes}})}}}}}});
const localUrl='https://fixture.invalid';
const request=(route,method,body,intent)=>new Request(localUrl+route,{method,headers:method==='POST'?{'X-Research-Intent':intent,'Content-Type':'application/json'}:undefined,body:body===undefined?undefined:JSON.stringify(body)});
const get=()=>overviewRoute(request('/api/overview','GET'),env(),'fixture-subject');
const post=body=>overviewRoute(request('/api/overview-service','POST',body,'bounded-overview-v1'),env(),null);
const cases=[];
async function check(name,f){await f();cases.push(name)}
try{
 db.exec(fs.readFileSync(path.join(dir,'0006_overview_snapshots.sql'),'utf8'));
 const one=JSON.parse(fs.readFileSync(path.join(dir,'overview-revision-1.json'))),two=JSON.parse(fs.readFileSync(path.join(dir,'overview-revision-2.json')));
 await check('fixture_existing_archive_versions',async()=>{assert.equal((await(await post(one)).json()).status,'SYNCED');assert.equal((await(await post(two)).json()).status,'SYNCED')});
 const prior=await(await get()).json();
 for(let i=0;i<projections.length;i++){
   const payload=JSON.parse(fs.readFileSync(projections[i]));
   await check('projection_'+i+'_overview_contract_rejects_before_database',async()=>{const before=accessed;assert.equal((await post(payload)).status,400);assert.equal(accessed,before)});
   await check('projection_'+i+'_research_contract_rejects_before_database',async()=>{const before=accessed;const r=await researchRoute(request('/api/research/service','POST',payload,'bounded-backend-v1'),env(),null);assert.equal(r.status,400);assert.equal(accessed,before)});
 }
 await check('owner_read_only',async()=>{const r=await overviewRoute(request('/api/overview-service','POST',two,'bounded-overview-v1'),env(),'fixture-subject');assert.equal(r.status,403)});
 await check('read_without_subject_denied',async()=>{const r=await overviewRoute(request('/api/overview','GET'),env(),null);assert.equal(r.status,403)});
 await check('old_replay_not_current_refresh',async()=>{assert.equal((await(await post(two)).json()).status,'ALREADY_RECORDED');const after=await(await get()).json();assert.equal(after.received_ms,prior.received_ms);assert.equal(after.digest,prior.digest);assert.equal(after.snapshot.version,2);assert.deepEqual(after.history,prior.history)});
 await check('reopen_prior_archive_unchanged',async()=>{db.close();db=new DatabaseSync(dbPath);const after=await(await get()).json();assert.equal(after.digest,prior.digest);assert.equal(after.received_ms,prior.received_ms);assert.deepEqual(after.history,prior.history)});
 await check('disconnect_unknown_no_snapshot',async()=>{const r=await overviewRoute(request('/api/overview','GET'),{DB:{prepare(){throw Error('fixture-disconnect')}}},'fixture-subject');assert.equal(r.status,503);const v=await r.json();assert.equal(v.status,'BACKEND_UNKNOWN');assert.equal(v.snapshot,null)});
 console.log(JSON.stringify({status:'PASS_SCOPED_LOCAL_CONTRACT_GAP',checks:cases.length,cases,actual_v6_bundled_module_bytes_tested:true,network_calls:0,actual_gateway_tested:false,online_changes:0,live_capital:false},null,2));
} finally {db.close();fs.rmSync(temp,{recursive:true,force:true})}
