// Local fixed B0.5.6 aggregate consumer, independent of original A and C views.
import {createHash} from 'node:crypto';
const sha=b=>createHash('sha256').update(b).digest('hex');
export const PINS={
 evidence:'cf393d056ff58a2425c0d61d0e058426ff2f0758012ad7c5475457a808f22aed',
 experiment:'a1bb7a2abeba76930f566f5a39b740567a6530593a8b05469314480269b10581',
 family:'135397eb69cc010ed182edd36765e31357f16a05ee05762aada6883beabd7387',
};
export const RECEIPT='5ca9521ce1fdf6c94b51b14987f97d3053dadc424aca98ce896ce7fc41c54f01';
export const ARCHIVE_REF='270688b63406b4daa4f79b289b76a594eea2a5a9';
const ARCHIVE_BASE='research/parallel-20261227/runtime-0.5.6-owner-research/';
const ARCHIVE_BLOBS={evidence:'0f3cdfdb96a0467cb5021f70ea46c00c528182d6',experiment:'9f511027d291d3ab9f932c44f414adbeb122d26a',family:'e3c44399a70aa5815918c050bac404cbcb95efc6'};
const archive=id=>({commit:ARCHIVE_REF,path:ARCHIVE_BASE+id+'-owner-research-projection.json',blob:ARCHIVE_BLOBS[id]});

const VERSION='0.5.6', DOMAIN_NAMES={overview:'全局总览',arena:'策略竞技场',market:'虚拟市场',research:'科研与实验',resources:'数据与资源',attention:'Owner 关注',controls:'后台任务只读观测'};
const fail=(source_id,reason,read_at)=>({scope:'B_FIXED_LOCAL_SQLITE_AGGREGATE_PREVIEW_ONLY',status:'HOLD',source_id,reason,preview_read_at:read_at,domains:{},details:[]});
export async function readBObservation(id,readProjection,readReceipt,now=()=>new Date().toISOString()){
 const at=now();
 if(!Object.hasOwn(PINS,id))return fail(id,'SOURCE_NOT_SUPPORTED',at);
 let a,b;try{[a,b]=await Promise.all([readProjection(id),readReceipt()])}catch{return fail(id,'SOURCE_UNAVAILABLE',at)}
 try{
  if(sha(a)!==PINS[id]||sha(b)!==RECEIPT)return fail(id,'SOURCE_PIN_MISMATCH',at);
  const d=JSON.parse(a),r=JSON.parse(b),rout=r.actual_projection_outputs[id];
  if(r.status!=='SCOPED_ACTUAL_READ_ONLY_OWNER_SEVEN_DOMAIN_RESEARCH_PROJECTION_PASS'||rout.sha256!==PINS[id]||
     rout.scope!==d.scope||d.runtime_version!==VERSION||d.version!=='df-fr/runtime-seven-domain/v0.1'||
     !Number.isFinite(Date.parse(d.read_at))||Object.keys(d.domains).sort().join(',')!==Object.keys(DOMAIN_NAMES).sort().join(',')||
     r.real_orders!==0||r.esa_granted!==false||r.research_reexecuted!==false)return fail(id,'SOURCE_SCOPE_MISMATCH',at);
  // Preserve six-field rows; only explicitly known local source types go to client, no paths or Git provenance spoof.
  const sources={};
  for(const [k,s] of Object.entries(d.sources)){
   if(!['LOCAL_SQLITE_RUNTIME','RUNTIME_CAPABILITY','LOCAL_SQLITE_RESEARCH_TASK','FIXED_PUBLIC_URA_RESEARCH_REFERENCE'].includes(s.source_type))return fail(id,'SOURCE_TYPE_UNSUPPORTED',at);
   sources[k]={source_type:s.source_type,read_at:s.read_at};
  }
  const domains={};
  for(const k of Object.keys(DOMAIN_NAMES)){
   domains[k]=d.domains[k].map(row=>{
    if(Object.keys(row).sort().join(',')!=='key,label,source,status,unit,value'||!Object.hasOwn(sources,row.source))throw Error('row');
    return row;
   });
  }
  const details=d.research_task_details.map(x=>{
   if(x.branch!=='B'||x.decision_eligible!==false||x.esa_granted!==false||x.real_execution_authorized!==false||x.real_orders!==0||
      !Object.hasOwn(sources,x.source)||x.formal_acceptance!=='NOT_ESTABLISHED')throw Error('detail');
   return {experiment_id:x.experiment_id,classification:x.classification,scope:x.scope,qualification:x.qualification,
    receipt_status:x.receipt_status,result_sha256:x.result_sha256,source:x.source,ura_binding_status:x.ura_binding.status,
    ura_asset_id:x.ura_binding.asset_id??null};
  });
  if(details.length!==rout.detail_count)return fail(id,'DETAIL_COUNT_MISMATCH',at);
  return {scope:'B_FIXED_LOCAL_SQLITE_AGGREGATE_PREVIEW_ONLY',status:'OBSERVED_SCOPED',source_id:id,
   snapshot_sha256:PINS[id],archive_copy:archive(id),runtime_version:VERSION,projection_read_at:d.read_at,preview_read_at:at,
   original_scope:d.scope,domains,sources,details,real_orders:0,esa_granted:false};
 }catch{return fail(id,'SOURCE_INVALID',at)}
}
export function addBReadviewUI(html){
 const start='<section><h2>科研与实验</h2>',i=html.indexOf(start),end=html.indexOf('</section>',i);
 if(i<0||end<0||html.includes('id="b-readview"')||!html.slice(i,end).includes('id="overview-research"'))throw Error('B_PANEL_BINDING_REFUSED');
 const panel='<aside id="b-readview" class="overview-domain"><h3>Stage B · 独立本地科研任务</h3><p>固定读取聚合，非实时行情、非策略资格、不合并三个任务库。</p><label>本地任务库来源 <select id="b-readview-source"><option value="evidence">固定科研凭证</option><option value="experiment">固定合成实验</option><option value="family">固定工程族</option></select></label> <button type="button" id="b-readview-refresh">刷新 B 固定证据</button><p id="b-readview-state">读取中</p><p id="b-readview-time"></p><div id="b-readview-rows"></div></aside>';
 return (html.slice(0,end)+panel+html.slice(end)).replace('</style>','#b-readview{border-top:1px solid #34465c;margin-top:14px;padding-top:12px;min-width:0}#b-readview select{max-width:100%;font:inherit}#b-readview-time{overflow-wrap:anywhere;font-size:14px}#b-readview article p{overflow-wrap:anywhere}</style>').replace('</body>','<script>'+bClientScript+'</script></body>');
}
export const bClientScript=`(()=>{const pins=${JSON.stringify(PINS)},archives=${JSON.stringify(Object.fromEntries(Object.keys(PINS).map(id=>[id,archive(id)])))},names=${JSON.stringify(DOMAIN_NAMES)},state=document.getElementById('b-readview-state'),time=document.getElementById('b-readview-time'),list=document.getElementById('b-readview-rows'),select=document.getElementById('b-readview-source');let generation=0;
function clear(msg){list.textContent='';time.textContent='本次未建立可用证据；旧值不冒充当前状态';state.textContent=msg}
function article(label,value,source){const item=document.createElement('article'),title=document.createElement('strong'),v=document.createElement('p'),src=document.createElement('p');title.textContent=label;v.textContent=value;src.textContent=source;item.append(title,v,src);return item}
async function refresh(){const own=++generation,id=select.value;clear('读取中');try{if(!Object.hasOwn(pins,id))throw Error('source');const r=await fetch('/api/b-observation?source='+encodeURIComponent(id),{cache:'no-store'});if(!r.ok)throw Error('unavailable');const d=await r.json();if(own!==generation)return;if(d.status!=='OBSERVED_SCOPED'){clear('HOLD / B 证据不可用');return}if(!d.archive_copy||Object.keys(archives[id]).some(k=>d.archive_copy[k]!==archives[id][k])||d.scope!=='B_FIXED_LOCAL_SQLITE_AGGREGATE_PREVIEW_ONLY'||d.source_id!==id||d.snapshot_sha256!==pins[id]||d.runtime_version!=='0.5.6'||d.real_orders!==0||d.esa_granted!==false)throw Error('source');
for(const [k,title] of Object.entries(names)){const group=document.createElement('details'),head=document.createElement('summary');head.textContent=title;group.append(head);for(const row of d.domains[k]){const src=d.sources[row.source];if(!src)throw Error('row');group.append(article(row.label,(row.value===null?'未知/未初始化':String(row.value))+(row.unit?' '+row.unit:'')+' · '+row.status,id+' / '+src.source_type+' / '+row.source))}list.append(group)}
const detailGroup=document.createElement('details'),detailHead=document.createElement('summary');detailHead.textContent='本源任务凭证';detailGroup.append(detailHead);for(const x of d.details){const src=d.sources[x.source];if(!src)throw Error('detail');detailGroup.append(article(x.experiment_id,x.classification+' · '+x.qualification+' · '+x.receipt_status+' · '+x.ura_binding_status+(x.ura_asset_id?' / '+x.ura_asset_id:''),id+' / '+src.source_type+' / 凭证 '+x.result_sha256.slice(0,12)))}list.append(detailGroup);
state.textContent='B 固定本地聚合 '+id+' · '+d.runtime_version;time.textContent='原投影读取 '+d.projection_read_at+'；本次预览读取 '+d.preview_read_at+'；公开归档副本 '+d.archive_copy.commit.slice(0,12)+'；摘要 '+d.snapshot_sha256.slice(0,12);
}catch(e){if(own===generation)clear('UNKNOWN / B 后台断连或来源不一致')}}
select.onchange=refresh;document.getElementById('b-readview-refresh').onclick=refresh;refresh()})();`;
