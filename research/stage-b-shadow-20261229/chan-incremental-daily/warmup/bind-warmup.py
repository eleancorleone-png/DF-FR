"""Same-symbol, already-exposed historical daily material; local state only."""
import sys,json,hashlib,os,importlib.util
from pathlib import Path
R=Path(__file__).resolve().parent
P=Path.home()/'df-fr-daily-prototype-public-warmup-20261229-private'
SROOT=Path.home()/'df-fr-chan-material-supply-r1-20261229-private'
CROOT=Path.home()/'df-fr-daily-arrival-consumer-20261229-private'
sys.path.insert(0,str(SROOT));import supply as S
sys.path.insert(0,str(CROOT));import consumer as C
import incremental as I
sys.path.insert(0,str(P))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):
 assert p.is_file() and not p.is_symlink() and (p.stat().st_mode&0o777)==0o600
 return json.loads(p.read_bytes())
def main():
 assert sha(P/'warmup-entry.py')=='cc1048914a3a8f41f64918777cac4c6d315cbeee1d9c34fec6b500923d814c67'
 assert sha(SROOT/'supply.py')=='29d52f93480f788835e7c0664f35a694b557b2ba501897bd76673a74160aae92'
 assert sha(R/'incremental.py')=='a0b53ca5ea1639bf680d13b7e7a84a17223a7c021fc92f454c62e48eb897ee48'
 assert sha(R/'controls-technical.json')=='868a6f8c961c1d3532704e2817212d6bb977905973aa2b4dd277cf2060c94df6'
 t=read(P/'technical.json')
 assert t['status']=='PASS_LOCAL_DAILY_PREHEAT_STATE_ONLY' and t['warmup_bars']==60 and t['observed_count']==0 and t['state_ready'] is True and t['economic_scoring'] is False
 b=read(P/'binding.private.json');src=read(P/'request-receipt.private.json');st=read(P/'warmup-state.private.json');pl=read(CROOT/'binding-lock.private.json')
 assert sha(P/'warmup-state.private.json')==pl['origin_state_sha256'] and sha(P/'binding.private.json')==pl['origin_binding_sha256']
 assert src['scope']=='LOCAL_PREHEAT_ONLY' and b['scope']=='HISTORICAL_PREHEAT_ONLY_NOT_INDEPENDENT'
 spec=importlib.util.spec_from_file_location('prev_warmup',P/'warmup-entry.py');W=importlib.util.module_from_spec(spec);spec.loader.exec_module(W)
 assert b==W.p.bind() and src['request_url']==W.url(b)
 rawp=P/'daily-klines.private.json';assert rawp.is_file() and not rawp.is_symlink() and (rawp.stat().st_mode&0o777)==0o600
 raw=rawp.read_bytes();confirmed,n=W.state_only(raw,b,src['received_mono_ns']);assert n==60 and confirmed==st
 rows=W.parse(raw);ohlc=[list(map(float,a[1:5])) for a in rows]
 m=S.read_manifest();ctx={'purpose':'SYNTHETIC_ENGINEERING','timeframe_seconds':86400,'market_domain':'SPOT_STYLE_LONG_CASH_REFERENCE_ONLY','same_symbol_source':True,'contiguous_warmup_proved':True}
 ca=S.candidates(m,ctx) # material identity only; no synthetic relabeling of real rows
 old=S.source(m);bars=[old.T.Bar(i+1,*r) for i,r in enumerate(ohlc)];sig,events=old.states(bars)
 state=I.fresh();actual_events=[]
 for i,r in enumerate(ohlc):
  state,e=I.step(state,r);assert state['sealed']==sig['sealed'][i] and state['raw_pivot']==sig['raw_pivot'][i]
  if e:actual_events.append(e)
 assert actual_events==[e for e in events if e['kind']=='RIGHT_BAR_SEALED']
 assert state['count']==60 and len(state['tail'])<=3 and len(state['raw_tail'])<=2
 C.store(R/'chan-state.private.json',{'scope':'EXPOSED_PREHEAT_ONLY','source_binding':b,'origin_preheat_sha256':sha(rawp),'origin_state_sha256':sha(P/'warmup-state.private.json'),'last_open_ms':st['last_open_ms'],'material_sha256':sha(SROOT/'material.json'),'candidate_ids':[x['candidate_id'] for x in ca],'state':state,'observation_count':0,'real_orders':0})
 receipt={'status':'PASS_LOCAL_EXPOSED_CHAN_INCREMENTAL_PREHEAT_ONLY','warmup_bars':60,'source_prior_state_reverified':True,'incremental_prefix_parity_count':60,'sealed_event_sequence_parity':True,'state_ready':True,'new_candidates_bound':2,'observations':0,'economic_scoring':False,'source_values_output':0,'signal_values_output':0,'data_hashes_output':0,'new_get':0,'new_ws':0,'real_orders':0,'live_service_consumption':'NOT_CONNECTED','qualification':'NOT_EVALUATED'}
 C.store(R/'warmup-technical.json',receipt);print(json.dumps(receipt,sort_keys=True))
if __name__=='__main__':
 try:main()
 except Exception:print(json.dumps({'status':'HOLD_LOCAL_PREHEAT_CONTRACT','new_get':0,'real_orders':0}));raise SystemExit(1) from None
