"""One focused synthetic native shared Writer callback check only."""
import ast,hashlib,importlib.util,json,os,sys,sqlite3,time
from decimal import Decimal,InvalidOperation
from pathlib import Path
from fractions import Fraction as Q
import partial as C
from direct import DirectRoute
ROOT=Path(__file__).resolve().parent;N=Path.home()/'df-fr-market-scale-native-20261230-synthetic'
PINS={'journal_candidate.py':'7a337880a140beceb53697be572e632d2b259d25d0b903e6f015689665756fc1','shared_bridge.py':'e5e6eca28a377fe9e9292ad9902f99c76ad00514edf9295f4c730fabf691cf74','capture.py':'4bcc7e9380e7a1b3fa449b90a4d2f8d774000da24961c69e3fe678cb2455d0b3','parser.py':'f7b44eea4418b804c6660ae383a049110151671afae66ebcaac6e87a1da69ab6'}
for name,sha in PINS.items():assert hashlib.sha256((N/name).read_bytes()).hexdigest()==sha
def load(name):
 p=N/(name+'.py');s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);sys.modules[s.name]=m;s.loader.exec_module(m);return m
J=load('journal_candidate');B=load('shared_bridge')
ns={'json':json,'Decimal':Decimal,'InvalidOperation':InvalidOperation};nodes=[]
for node in ast.parse((N/'capture.py').read_text()).body:
 if isinstance(node,ast.Assign) and any(isinstance(x,ast.Name) and x.id=='ERRORS' for x in node.targets):nodes.append(node)
 if isinstance(node,(ast.ClassDef,ast.FunctionDef)) and node.name in ('ContractError','need','safe_json'):nodes.append(node)
exec(compile(ast.Module(body=nodes,type_ignores=[]),'pinned-parser-primitives','exec'),ns)
exec(compile((N/'parser.py').read_text(),'pinned-native-parser','exec'),ns)
n=0
def ck(x):
 global n
 if not x:raise AssertionError('CHECK')
 n+=1
def main():
 os.umask(0o077);d=ROOT/'fixture-private';d.mkdir(mode=0o700);J.R=ROOT
 sym='FIXAUSDT';base='FIXA';stream=sym.lower()+'@kline_1m'
 r=DirectRoute(('UM',sym),'wss://fstream.binance.com/market/ws/'+stream,sym,stream,ns['validate'],ns['safe_json'])
 x={'venue':'BINANCE','product':'USDM_PERPETUAL','symbol':sym,'base_asset':base,'quote_asset':'USDT','settle_asset':'USDT','contract_family':'LINEAR','source_id':'BINANCE.USDM.PUBLIC','asset_key':None}
 cfg={'identity':x,'market_id':C.I.digest({k:x[k] for k in sorted(x) if k not in ('source_id','asset_key')}),'metadata':{'symbol':sym,'pair':sym,'contractType':'PERPETUAL','baseAsset':base,'quoteAsset':'USDT','marginAsset':'USDT','underlyingType':'COIN','status':'TRADING'},'source':'wss://fstream.binance.com/market/ws/'+stream}
 now=time.monotonic_ns()
 profile={'scope':C.SR.SCOPE,'instrument':['BINANCE','UM_PERPETUAL',sym,base,'USDT','USDT'],'source_class':'HYPOTHETICAL_PREDECLARED','basis':'VIRTUAL_POLICY_NOT_VENUE_RULE','margin_mode':'ISOLATED_VIRTUAL_REFERENCE_ONLY','position_mode':'ONE_WAY_VIRTUAL_REFERENCE_ONLY','known_at':now-10,'valid_until':now+1000000000000,'tier_unit':'USDT','virtual_ratio_cap':None,'fixed_fee_reference':'1/2000','tiers':[{'floor':'0','cap':'1000','max_initial_leverage':'8','initial_margin_ratio':'1/5','mmr':'1/50','cum':'0'},{'floor':'1000','cap':'1000000','max_initial_leverage':'5','initial_margin_ratio':'1/4','mmr':'3/100','cum':'10'}],'leverage_fractions':['1/2','1'],'exposure_fractions':['1/2','1']}
 units={'basis':'VIRTUAL_UNITS_NOT_VENUE_LOT','capital_anchor':'1000','quantity_step':'1/1000','max_abs_qty':'1000','fixed_comparator_ratio':'2'}
 rule=C.F.observation(hashlib.sha256(b'SYNTHETIC_FIXTURE_ONLY_NOT_OWNER_ORIGINAL').hexdigest(),'boot','clock',now-2,now-1,1000000000000)
 fn=C.bind(r,cfg,'0'*64,profile,units,rule,C.F.R.digest(rule),'boot','clock',mode=C.I.HOST)
 db=d/'signed-intent.sqlite';J.init(db,'SYNTHETIC_CONTROL',64,source=r.source)
 T=1700000040000
 with r.writer(J,db,time.monotonic_ns(),time.time_ns(),0) as w:
  # Synthetic raw wire through unchanged native writer, no socket.
  for idx,(j,px) in enumerate(zip([0,1,2,3,4,5,6,7,8,9,11,12,13,14],[100,103,106,108,110,112,109,106,112,115,100,97,94,90])):
   t=T+j*60000
   raw={'e':'kline','E':t+60000,'s':sym,'st':1,'k':{'s':sym,'t':t,'T':t+59999,'i':'1m','x':True,'o':str(px),'h':str(px),'l':str(px),'c':str(px),'v':'1','q':'1'}}
   wire=json.dumps(raw,indent=1);out=w.observe(wire,time.time_ns(),time.monotonic_ns(),fn)
   ck(out['status']=='COMMITTED_SHARED_OBSERVATION_AND_CONSUMER')
 with J.opened(db,'ro',source=r.source) as q:
  rows=q.execute('select segment,record_index,received_mono,witness_mono,receipt from observations order by seq').fetchall()
  envelopes=[json.loads(v[0]) for v in q.execute('select envelope from observations order by seq')]
  ck(len(envelopes)==14 and all('combined_wire_text' not in e and json.loads(e['wire_text'])==e['payload'] and chr(10) in e['wire_text'] for e in envelopes))
 ck(len(rows)==14 and len({z[0] for z in rows})==2)
 signs=set();fee_steps=0;gross_nonzero=0;old=None;prior={};prior_locks={};prior_qty={};prior_reference=None;exposed_refusal_ids=set();held_later=0;flat_refusals=0
 for seg,idx,rx,wit,receipt in rows:
  z=json.loads(receipt);ri=z['intent_receipt'];ck(rx<wit and (old is None or old[3]<rx))
  ck(z['session'].endswith('SEG-'+str(seg)) and z['record_index']==idx and z['net'] is None and z['funding_status']=='UNKNOWN_NOT_CALCULATED_NOT_ZERO' and z['actual_fill'] is None)
  ck(z['real_orders']==z['actual_fills']==0 and ri['pnl'] is None)
  if seg!=rows[0][0]:
   ck(z['component_status']=='HOLD_NEW_SEGMENT_WITHOUT_GAP_RECONCILIATION' and not z['partial_components'])
  elif idx==1:ck(not z['partial_components'])
  else:
   for cid,c in z['partial_components'].items():
    ck(c['rule_lock_id']==prior_locks[cid]['rule_lock_id'] and c['actual_executable_leverage']=='UNKNOWN')
    ck(c['prior_intent_id']==prior[cid]['intent_id'] and c['older_source_index']==idx-1 and c['reference_source_index']==idx)
    q=Q(c['modeled_signed_qty']);signs.add((q>0)-(q<0));fee=Q(c['modeled_fee_component_interval']);fee_steps+=fee>0
    ck(fee==abs(Q(c['modeled_executed_delta']))*Q(c['reference_price'])/2000 and c['funding'] is None and c['net'] is None and c['actual_execution_price'] is None)
    ck(Q(c['gross_price_component_interval'])==prior_qty.get(cid,Q(0))*(Q(c['reference_price'])-prior_reference))
    prior_qty[cid]=q
    gross_nonzero+=Q(c['gross_price_component_cumulative'])!=0
  raw_targets={cid:t for a in ri['arms'].values() for cid,t in a['targets'].items()}
  if seg==rows[0][0]:
   for cid in exposed_refusal_ids:
    ck(cid not in z['partial_components'] and cid not in z['virtual_rule_locks'])
    held_later+=cid in raw_targets
   for cid,refusal in z['virtual_rule_refusals'].items():
    held=z['held_reference_paths'].get(cid)
    if held and held.get('phase')=='RULE_LOCK_REFUSAL_EXPOSED':
     exposed_refusal_ids.add(cid);ck(held['prior_intent']==raw_targets[cid] and (Q(held['reference_book']['quantity'])!=0 or Q(held['reference_book']['reserve'])!=0))
    else:flat_refusals+=1
  prior=raw_targets;prior_locks=z['virtual_rule_locks']
  old=(seg,idx,rx,wit)
  prior_reference=Q([100,103,106,108,110,112,109,106,112,115,100,97,94,90][rows.index((seg,idx,rx,wit,receipt))])
 ck(signs=={-1,0,1} and fee_steps>0 and gross_nonzero>0 and exposed_refusal_ids and held_later>0)
 with J.opened(db,'ro',source=r.source) as q:
  segs=q.execute('select segment,consumer_state from segments order by segment').fetchall()
  ck(len(segs)==2)
  first=json.loads(segs[0][1]);last=json.loads(segs[1][1])
  ck(first['pending'] is not None and first['component_books'] and all('funding' not in b for b in first['component_books'].values()))
  ck(last['pending'] is None and not last['component_books'] and last['status']=='HOLD_NEW_SEGMENT_WITHOUT_GAP_RECONCILIATION')
 report={'status':'PASS_DIRECT_RAW_SHARED_WRITER_TIER_PROFILE_PARTIAL_GROSS_MODELED_FEE_ONLY_SYNTHETIC','checks':n,'durable_source_rows':len(rows),'segments':2,'actual_economic_evaluations':0,'reference_fee_positive_steps':fee_steps,'gross_nonzero_component_steps':gross_nonzero,'exposed_rule_refusals_held':len(exposed_refusal_ids),'held_later_raw_intents_no_component':held_later,'flat_refusals_not_forced_held':flat_refusals,'post_gap_economics':'HOLD','funding':'UNKNOWN_NOT_ZERO','net':'NOT_CALCULATED','actual_market_reads':0,'account_reads':0,'network_calls':0,'real_orders':0,'actual_authority':'HOLD'}
 with (ROOT/'technical.synthetic.json').open('x') as f:json.dump(report,f,sort_keys=True);f.write('\n');f.flush();os.fsync(f.fileno())
 print(json.dumps(report,sort_keys=True))
def route_controls():
    from dataclasses import replace
    sym='FIXAUSDT';stream=sym.lower()+'@kline_1m';base='wss://fstream.binance.com/market/ws/'+stream
    r=DirectRoute(('UM',sym),base,sym,stream,ns['validate'],ns['safe_json'])
    def hold(f):
        try:f()
        except ValueError:ck(True)
        else:raise AssertionError('HOLD')
    hold(lambda:replace(r,source='wss://other.invalid/market/ws/'+stream))
    hold(lambda:replace(r,source=base+'?x=1'))
    hold(lambda:replace(r,stream='otherusdt@kline_1m'))
    hold(lambda:replace(r,market_key=('CM',sym)))
    hold(lambda:r.validate(json.dumps({'stream':stream,'data':{'s':sym}}),1,2,1,1,1,0))
    hold(lambda:r.validate(json.dumps({'s':'OTHERUSDT'}),1,2,1,1,1,0))
    hold(lambda:r.validate(json.dumps({'s':sym,'st':2}),1,2,1,1,1,0))
    hold(lambda:r.validate(json.dumps({'s':sym,'st':True}),1,2,1,1,1,0))
    for f in ('intent.py','partial.py','generic.py','versions.py','direct.py'):
        compile((ROOT/f).read_bytes(),f,'exec');ck(True)
if __name__=='__main__':
    route_controls();main()
