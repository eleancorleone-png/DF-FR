"""Small metadata routing layer; existing material, no optimizer or registry."""
import json,hashlib,subprocess
from pathlib import Path
from df_fr_runtime.contract import canonical,digest
from df_fr_runtime import typed_rank_contract as C,typed_rank_generator as G
R=Path(__file__).resolve().parent;HOME=Path.home()
def need(x,m):
 if not x:raise ValueError(m)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load():
 return json.loads((R/'catalog.json').read_bytes())
def verify_knowledge(cat):
 root=HOME/'df-fr-ura234-increment-20261229-private';out=[]
 for e in cat['reviewed_knowledge']:
  z=subprocess.run([str(root/'venv/bin/df-fr'),'ura-reference',str(root/'reference234'),e['id'],'--manifest-sha256','bbb22a9eb61c454213ca37c817b1174b34f7064e5a5d3a80cb9780dea8489fab','--topic-catalog-sha256','2bf9a97c64f4279475ea2600dfcdd4dd9308ea2d897ca8deec83fd2f715e56b7'],capture_output=True,timeout=15)
  need(z.returncode==0 and not z.stderr,'KNOWLEDGE_LOOKUP')
  a=json.loads(z.stdout);v=a['asset']
  need(v['asset_id']==e['id'] and v['lifecycle_status'] in ('evidenced','reviewed') and 'research' in v['reuse_scope'] and a['registry_admission'] is False and a['task_admission'] is False and a['real_orders']==0,'KNOWLEDGE_SCOPE')
  out.append({'id':e['id'],'asset_content_hash':v['content_hash'],'status':v['epistemic_status'],'use':e['use'],'candidate_exclusion':False})
 return out
def material(cat):
 need(canonical(cat)==canonical(load()),'CATALOG_MISMATCH')
 out=[]
 for s in cat['sources']:
  p=HOME/s['path'];need(sha(p)==s['sha256'],'MATERIAL_PIN')
  m=json.loads(p.read_bytes())
  rs=m['rows'] if s['adapter']=='NATIVE_TYPED_AST' else m['entries']
  for r in rs:
   if s['adapter']=='NATIVE_TYPED_AST':
    cid=r['native_candidate_id'];need(C.astid(r['ast'])==G.contentid(r['ast'])==cid and C.ast_count(r['ast'])==G.validate_ast(r['ast'])==r['nodes'],'AST_IDENTITY')
    parents=r['condition_component_ids'];label=r['label'];lineage=r['ancestry_semantics']
   elif s['adapter']=='EXISTING_DAILY_PROTOTYPE':
    cid=r['candidate_id'];parents=[] if r['parent_id'] is None else [r['parent_id']];label=r['mechanism'];lineage=r['role']
    payload={'manifest_sha256':m['manifest_sha256'],'mechanism':label,'target_risk_fraction':r['target_risk_fraction'],'role':r['role'],'parent_id':r['parent_id'],'timeframe_seconds':r['timeframe_seconds'],'scope':'RESEARCH_ONLY_RETAINED','qualification':'NOT_EVALUATED'}
    need(digest(payload)==cid,'DAILY_IDENTITY')
   else:
    cid=r['candidate_id'];parents=[] if r['parent_id'] is None else [r['parent_id']];label=r['mechanism'];lineage=m['lineage']
    need(digest({k:v for k,v in r.items() if k!='candidate_id'})==cid,'CHAN_IDENTITY')
   need(r['qualification']=='NOT_EVALUATED','QUALIFICATION_SCOPE')
   out.append({'candidate_id':cid,'source_group':s['key'],'source_sha256':s['sha256'],'label':label,'parent_ids':parents,'lineage':lineage,'period':s['period'],'warmup':s['warmup'],'inputs':s['inputs'],'domain':s['domain'],'adapter':s['adapter']})
 ids=[x['candidate_id'] for x in out]
 need(all(p in ids for x in out for p in x['parent_ids']),'MISSING_LINEAGE')
 # Identity duplicate suppression only; economic-behavior equality UNKNOWN.
 return out
def _route(rows,ctx,budget,knowledge):
 need(type(budget)is int and budget>=0,'BUDGET')
 need(set(ctx)=={'period','domain','inputs','warmup_complete_count','purpose'} and type(ctx['period'])is int and type(ctx['warmup_complete_count'])is int and ctx['warmup_complete_count']>=0 and type(ctx['inputs'])is list and all(type(z)is str for z in ctx['inputs']) and ctx['purpose']=='SYNTHETIC_CONTEXT_PROPOSAL_ONLY','CONTEXT')
 seen=set();eligible={};held=[]
 for row in rows:
  cid=row['candidate_id']
  if cid in seen:
   held.append({'candidate_id':cid,'reason':'IDENTITY_ALREADY_SUPPLIED'});continue
  seen.add(cid)
  reason=None
  if row['period']!=ctx['period']:reason='TIMEFRAME_MISMATCH'
  elif row['domain']!=ctx['domain']:reason='DOMAIN_MISMATCH'
  elif not set(row['inputs'])<=set(ctx['inputs']):reason='INPUT_EVIDENCE_INCOMPLETE'
  elif row['warmup']>ctx['warmup_complete_count']:reason='WARMUP_INSUFFICIENT'
  if reason:held.append({'candidate_id':cid,'reason':reason})
  else:eligible.setdefault(row['source_group'],[]).append(row)
 selected=[];q=[v[:] for _,v in sorted(eligible.items())]
 while any(q) and len(selected)<budget:
  for lane in q:
   if lane and len(selected)<budget:selected.append(lane.pop(0))
 for lane in q:
  held.extend({'candidate_id':row['candidate_id'],'reason':'RESEARCH_BUDGET_DEFERRED_NOT_REJECTED'} for row in lane)
 return {'selected':selected,'held':held,'knowledge':knowledge,'budget':budget,'economic_ranking':False,'formal_qualification':'NOT_EVALUATED','task_admission':False,'real_orders':0}

def synthetic_proposer():
 # Public synthetic proposal caller supplies only hypothetical ctx and budget.
 # Actual rows and knowledge are resolved internally once and remain captured.
 cat=load();rows=material(cat);knowledge=verify_knowledge(cat)
 def propose(ctx,budget):
  result=_route(rows,ctx,budget,knowledge)
  # Copy rather than returning references into the captured source state.
  return json.loads(canonical(result))
 return propose
