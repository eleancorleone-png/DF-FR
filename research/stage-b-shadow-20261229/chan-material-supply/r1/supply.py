"""Data-driven retained candidate descriptors and pure source-pinned synthetic dispatch."""
from pathlib import Path
import hashlib,json,sys,importlib.util
from df_fr_runtime.contract import digest,canonical
R=Path(__file__).resolve().parent
P=Path.home()/'df-fr-fkd-chan-daily-20261229-private'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def need(x,m):
 if not x:raise ValueError(m)
def read_manifest():
 m=json.loads((R/'material.json').read_bytes())
 need(m['schema']=='df-fr/research-prototype-material/v1','SCHEMA')
 return m
def candidates(m,context):
 need(type(m)is dict and canonical(m)==canonical(read_manifest()),'MANIFEST_CONTENT_MISMATCH')
 required={'purpose':'SYNTHETIC_ENGINEERING','timeframe_seconds':86400,'market_domain':'SPOT_STYLE_LONG_CASH_REFERENCE_ONLY','same_symbol_source':True,'contiguous_warmup_proved':True}
 need(context==required,'RESEARCH_CONTEXT_HOLD')
 rows=[];ids={};manifest_sha=sha(R/'material.json')
 for row in m['entries']:
  parent=row['parent_label'];need(row['label'] not in ids and (parent is None or parent in ids),'LINEAGE')
  core={'manifest_sha256':manifest_sha,'mechanism':row['label'],'signal_key':row['signal_key'],'role':row['role'],'parent_id':None if parent is None else ids[parent],'target_risk_fraction':m['context']['target_fraction'],'timeframe_seconds':m['context']['timeframe_seconds'],'market_domain':m['context']['market_domain'],'scope':'RESEARCH_ONLY_RETAINED','qualification':'NOT_EVALUATED'}
  cid=digest(core);ids[row['label']]=cid;rows.append({**core,'candidate_id':cid})
 need(len({x['candidate_id'] for x in rows})==len(rows),'IDENTITY')
 return rows
def source(m):
 need(sha(P/'daily.py')==m['source']['daily_sha256'] and sha(P/'trial.py')==m['source']['trial_sha256'],'SOURCE_PIN')
 # Existing module defines pure states() and loads fixed MIT classes; never calls main().
 sys.path.insert(0,str(P))
 spec=importlib.util.spec_from_file_location('fixed_chan_daily',P/'daily.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
 need(Path(mod.T.__file__).resolve()==(P/'trial.py').resolve(),'TRIAL_MODULE_ID')
 return mod
def targets(m,context,rows):
 cs=candidates(m,context)
 need(type(rows)is list and len(rows)>=m['context']['warmup'] and all(type(r)is list and len(r)==4 and all(type(v)is int and v>0 for v in r) for r in rows),'SYNTHETIC_INPUT_ONLY')
 mod=source(m);bars=[mod.T.Bar(i+1,*r) for i,r in enumerate(rows)]
 sig,events=mod.states(bars)
 result={c['candidate_id']:sig[c['signal_key']] for c in cs}
 need(all(len(v)==len(rows) and all(type(x)is int and x in (0,1) for x in v) for v in result.values()),'TARGET_DOMAIN')
 return cs,result,events
