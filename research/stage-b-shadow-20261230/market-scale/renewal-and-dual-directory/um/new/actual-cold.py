import sys,pathlib,os,json,time,hashlib,re,stat
sys.path.insert(0,'/home/northstarlab/df-fr-market-scale-um-directory-r2-20261230-private')
import directory as d
D=pathlib.Path(__file__).resolve().parent;n=0
def ck(v):
 global n
 assert v
 n+=1
ck(d.sha(d.R/'directory.py')=='f4a47c68a60a29ebe28f66fb68eeea4d6b950355ee8d367c3e8ddf54cef5c5ab')
u,p,s,S,sp,c,P,snap=d.modules()
r=d.private(d.R/'technical.json')
ck(r=={'status':'PASS_ACTUAL_DUAL_FULL_DIRECTORY_PRELOCK_METADATA_ONLY','requests':2,'um_directory_symbols':983,'cm_directory_symbols':30,'cross_product_symbol_overlap':0,'unsupported_non_ascii_or_encoding_um':5,'unsupported_non_ascii_or_encoding_cm':0,'eligible_um_symbols':481,'selected':10,'rank':'UNKNOWN','local_raw_values_output':0,'market_identity_values_output':0,'data_hashes_output':0,'actual_connections':0,'real_orders':0,'live_qualification':'NOT_EVALUATED'})
ck(d.private(d.R/'directory-attempt.json')=={'scope':d.SCOPE,'request_budget':2,'no_retry':True})
ck(d.private(d.R/'directory-authorized.json')==d.auth())
pr=d.private(d.R/'batch-prelock.private.json')
a=d.private(d.R/'UM-receipt.private.json');b=d.private(d.R/'CM-receipt.private.json')
ur=(d.R/'UM-raw.private.json').read_bytes();cr=(d.R/'CM-raw.private.json').read_bytes()
ck(all(stat.S_IMODE((d.R/f).stat().st_mode)==0o600 and not (d.R/f).is_symlink() for f in ('UM-raw.private.json','CM-raw.private.json','UM-receipt.private.json','CM-receipt.private.json','batch-prelock.private.json')))
ck(pr['scope']=='ACTUAL_DUAL_DIRECTORY_METADATA_PRELOCK_ONLY_NO_WS' and pr['boot']==d.boot() and pr['epoch']==a['epoch']==b['epoch'] and pr['execution_authorized'] is False)
ck(pr['receipt_private_sha']=={'UM':d.sha(d.R/'UM-receipt.private.json'),'CM':d.sha(d.R/'CM-receipt.private.json')} and pr['raw_private_sha']=={'UM':hashlib.sha256(ur).hexdigest(),'CM':hashlib.sha256(cr).hexdigest()})
ck(pr['source_code_pins']==d.auth()['pins'] and pr['author_code_sha256']==d.sha(d.R/'directory.py'))
ck(d.pair_valid(a,b,ur,cr,pr['epoch'],pr['boot'],time.monotonic_ns(),time.time_ns()))
U=u.full_raw(ur);C=u.full_raw(cr)
us={q['symbol'] for q in U['symbols']};cs={q['symbol'] for q in C['symbols']}
ck(len(us)==len(U['symbols'])==983 and len(cs)==len(C['symbols'])==30 and not us&cs)
ck(d.full_symbols(u,S,U,'UM')==us and d.full_symbols(u,S,C,'CM')==cs)
ck(sum(not S.SYM.fullmatch(q) for q in us)==5 and sum(not S.SYM.fullmatch(q) for q in cs)==0)
pins,excluded=d.collect_exclusions(sp,c,P)
# The census sees the just-created prelock itself; remove only that exact
# path and its selected bases after proving all original source pins unchanged.
oldpins=pr['source_identity_pins_private'];own={q[:-4] for q in pr['symbols']}
ck(set(pins)-set(oldpins)=={str(d.R/'batch-prelock.private.json')} and all(pins.get(k)==v for k,v in oldpins.items()))
ck(set(excluded)-set(pr['excluded_bases_private'])==own and own.isdisjoint(pr['excluded_bases_private']))
excluded=set(pr['excluded_bases_private']);pins=oldpins
ck(len(pins)==9 and len(excluded)==41 and c.FROZEN<=excluded)
ck({q[:-4] for q in c.private(sp.R/'binding.private.json')['symbols']}<=excluded)
sym=pr['symbols']
ck(len(sym)==len(set(sym))==10 and all(re.fullmatch('[A-Z0-9]{1,30}USDT',q) and q[:-4] not in excluded and q in us and q not in cs for q in sym))
# Independently reconstruct valid UM candidates via old actual source_config,
# without trusting newly introduced directory's choice order.
out=[]
for q in U['symbols']:
 z=q['symbol'];base=q['baseAsset']
 if not re.fullmatch('[A-Z0-9]{1,30}USDT',z) or z in cs or base in excluded or z!=base+'USDT':continue
 ident={'venue':'BINANCE','product':'USDM_PERPETUAL','symbol':z,'base_asset':base,'quote_asset':'USDT','settle_asset':'USDT','contract_family':'LINEAR','source_id':'BINANCE.USDM.PUBLIC','asset_key':None}
 mid=p.digest({k:ident[k] for k in sorted(ident) if k not in ('source_id','asset_key')})
 shaped={'USDM_PERPETUAL':{'schema':'df-fr/research-universe-proposals/v1','selected_market_ids':[mid],'rows':[{'market_id':mid,'identity':ident,'disposition':'RESEARCH_OBSERVATION_PROPOSAL_ONLY','execution_authorized':False,'formal_qualification':'NOT_EVALUATED','compatible_material_ids':[]}]}}
 try:out.append((z,p.source_config(shaped,U,s.D.positive)))
 except (ValueError,KeyError,TypeError,d.InvalidOperation):continue
out.sort(key=lambda z:z[0])
ck(len(out)==481 and [z[0] for z in out[:10]]==sym and [z[1] for z in out[:10]]==pr['candidate_configs_private'])
old=d.H/'df-fr-market-scale-um-directory-r1-20261230-private'
ck(d.private(old/'technical.json')['status']=='HOLD_ACTUAL_DUAL_DIRECTORY_NO_RETRY' and d.private(old/'technical.json')['requests']==1 and not any((old/x).exists() for x in ('CM-raw.private.json','CM-receipt.private.json','batch-prelock.private.json')))
# Both monotonic and wall budgets; include conservative earliest receipt.
nowm=time.monotonic_ns();noww=time.time_ns();left=min(d.AGE-(nowm-v['end_mono']) for v in (a,b));left=min(left,min(d.AGE-(noww-v['end_wall']) for v in (a,b)))
rem=left//10**9
out={'status':'PASS_ACTUAL_DUAL_DIRECTORY_COLD_METADATA_ONLY' if rem>=260 else 'HOLD_FRESH_FULL_BATCH_WINDOW_UNAVAILABLE','checks':n,'requests':2,'um_symbols':len(us),'cm_symbols':len(cs),'exact_overlap':len(us&cs),'eligible':481,'selected':10,'excluded':len(excluded),'old_attempt_retained':True,'fresh_remaining_seconds_floor':rem,'new_network_requests':0,'raw_values_output':0,'market_identity_values_output':0,'data_hashes_output':0,'auth_created':0,'real_orders':0,'live_qualification':'NOT_EVALUATED'}
print(json.dumps(out,sort_keys=True))
with (D/'actual-cold-technical.json').open('x') as f:json.dump(out,f,sort_keys=True);f.flush();os.fsync(f.fileno())

