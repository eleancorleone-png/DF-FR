"""Pure typed synthetic rule snapshot/version + paper feasibility seam.
No requests/accounts/actual eligibility, no ledger or order adapter."""
from pathlib import Path
from dataclasses import dataclass
from fractions import Fraction as Q
import hashlib,json,importlib.util,sys,ast,types
from datetime import datetime,timezone
H=Path.home();AD=H/'df-fr-um-causal-reference-admission-20270101-synthetic-r2/admission.py';SG=H/'df-fr-signed-linear-reference-20270101-synthetic-r2/leverage.py'
PINS={AD:'e36bc008b88d68c2c527e75246ba9faf0601f7c7a7f9c1aa6b78c6a82d16f510',SG:'da466e7281e7e0484922b63f2403df24d5fb9018dfabfe7c9e2c7cca28e83824'}
O=H/'df-fr-okx-adapter-semantic-r2-20270101-synthetic/product_semantics.py';OPIN='bdae227c35e389eee5e383322dd8f9d0ab5f9e94c3d505fc58bcd09616a270e2'
SCOPE='SYNTHETIC_TYPED_RULES_FEASIBILITY_ONLY';UNKNOWN='UNKNOWN_ACCOUNT_SPECIFIC';META_AGE=600*10**9;MARK_AGE=15*10**9
# Same-venue label gap bound from selected mark-stream documented cadence;
# independent of the unchanged local monotonic availability bound.
OKX_MARK_EVENT_MAX_MS=10000
ACTUAL={k:UNKNOWN for k in ('fee','configured_leverage','initial_margin','maintenance_tiers','margin_mode','permission','liquidation','funding_payment','borrow','account_capacity')}
def need(v,c):
 if not v:raise ValueError(c)
def i(v):return type(v)is int and v>=0
def q(x):
 need(type(x)is str and 0<len(x)<=48,'NUMBER')
 try:v=Q(x)
 except (ValueError,ZeroDivisionError):raise ValueError('NUMBER')
 need(abs(v)<=10**14,'NUMBER_BOUND');return v
def blob(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def digest(x):return hashlib.sha256(blob(x)).hexdigest()
def load(p,n):
 need(p.resolve()==p and p.is_file() and hashlib.sha256(p.read_bytes()).hexdigest()==PINS[p],'FIXED_SOURCE');sp=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(sp);sys.modules[n]=m;sp.loader.exec_module(m);return m
A=load(AD,'rule_existing_um_admission');L=load(SG,'rule_existing_signed_model')
# Reuse exact prior reviewed ordinary OKX dated/SWAP identity predicate,
# not a copy of its entire source stack or an actual Product constructor.
def ordinary_identity(symbol,family,typ,expiry):
 need(O.resolve()==O and O.is_file() and hashlib.sha256(O.read_bytes()).hexdigest()==OPIN,'OKX_ORDINARY_PIN')
 fn=[x for x in ast.parse(O.read_text()).body if isinstance(x,ast.FunctionDef) and x.name=='economic_metadata'];need(len(fn)==1,'OKX_IDENTITY_ANCHOR')
 nodes=[x for x in fn[0].body if isinstance(x,ast.If) and ast.unparse(x.test)=="p.inst_type == 'SWAP'"];need(len(nodes)==1,'OKX_IDENTITY_ANCHOR')
 p=types.SimpleNamespace(symbol=symbol,family=family,inst_type=typ,expiry_ms=expiry)
 try:exec(compile(ast.Module(body=nodes,type_ignores=[]),'pinned-ordinary-okx-expiry','exec'),{'need':need,'p':p,'datetime':datetime,'timezone':timezone})
 except (OverflowError,OSError):raise ValueError('OKX_EXPIRY_OUT_OF_RANGE') from None

def band(x):
 need(type(x)in (tuple,list) and len(x)==3,'FILTER');a,b,c=map(q,x);need(0<a<=b and 0<c<=b,'FILTER');return [str(a),str(b),str(c)]
def um(U,S,pair,symbol,cut,wall,boot,clock):
 c=A.product_from_pair(U,S,pair,symbol,cut_mono=cut,cut_wall=wall,boot=boot,clock=clock);A.contract_ok(c)
 row=[x for x in U.full_raw(pair.um_raw)['symbols'] if x['symbol']==symbol];need(len(row)==1,'PRODUCT_ROW')
 return {'venue':'BINANCE','kind':'UM_PERPETUAL','symbol':symbol,'base':c['base'],'quote':c['quote'],'settlement':c['settle'],'qty_unit':'SIGNED_BASE','face':'1','face_ccy':c['base'],'notional_unit':c['quote'],'public_leverage_ceiling':None,'listing_ms':c['listing_event_ms'],'expiry_ms':None,'status':row[0]['status'],'price_filter':band(c['price_filter']),'limit_qty':band(c['lot_filter']),'market_qty':band(c['market_lot_filter']),'min_order_notional':c['min_notional'],'funding_kind':'REGULAR_MARK_HISTORY_REQUIRED','mark_kind':'UM_MARK_INDEX','settlement_kind':'LINEAR_QUOTE','public_evidence':{'kind':'SYNTHETIC_EXACT_DUAL_DIRECTORY','contract_id':c['contract_id'],'pair_digest':c['directory_source_pair_digest'],'boot':boot,'clock':clock,'known_cut_ns':cut},'actual':dict(ACTUAL)}
def okx(raw):
 # No access, only explicit synthetic normalized public instruments fixture.
 need(type(raw)is dict and set(raw)=={'instId','instType','instFamily','ctType','ctVal','ctValCcy','ctMult','settleCcy','listTime','expTime','state','lever','tickSz','lotSz','minSz','maxLmtSz','maxMktSz'},'OKX_PARTIAL')
 typ=raw['instType'];ct=raw['ctType'];need(typ in ('SWAP','FUTURES') and ct in ('linear','inverse'),'OKX_PRODUCT_UNSUPPORTED')
 fam=raw['instFamily'].split('-');need(len(fam)==2 and all(fam) and raw['instId'].startswith(raw['instFamily']+'-'),'OKX_ID')
 base,quote=fam
 face=q(raw['ctVal']);need(face>0 and q(raw['ctMult'])==1,'OKX_MULTIPLIER_UNSUPPORTED')
 if ct=='linear':need(raw['ctValCcy']==base and raw['settleCcy']==quote,'OKX_LINEAR_UNITS')
 else:need(quote=='USD' and raw['ctValCcy']=='USD' and raw['settleCcy']==base,'OKX_INVERSE_UNITS')
 def label(x):need(type(x)is str and x.isascii() and x.isdigit() and int(x)>0,'OKX_EVENT_LABEL');return int(x)
 listing=label(raw['listTime']);expiry=None if typ=='SWAP' and raw['expTime']=='' else label(raw['expTime']);need((typ=='SWAP' and expiry is None) or (typ=='FUTURES' and expiry>listing),'OKX_EXPIRY')
 ordinary_identity(raw['instId'],raw['instFamily'],typ,expiry)
 minq,step,maxl,maxm,tick,lever=map(q,(raw['minSz'],raw['lotSz'],raw['maxLmtSz'],raw['maxMktSz'],raw['tickSz'],raw['lever']));need(0<minq<=min(maxl,maxm) and 0<step<=min(maxl,maxm) and tick>0 and lever>=1,'OKX_FILTER')
 need(raw['state'] in ('live','suspend','preopen','test'),'OKX_STATE_UNSUPPORTED')
 return {'venue':'OKX','kind':'OKX_'+typ+'_'+ct.upper(),'symbol':raw['instId'],'base':base,'quote':quote,'settlement':raw['settleCcy'],'qty_unit':'SIGNED_CONTRACTS','face':str(face),'face_ccy':raw['ctValCcy'],'notional_unit':quote,'public_leverage_ceiling':str(lever),'listing_ms':listing,'expiry_ms':expiry,'status':raw['state'],'price_filter':[None,None,str(tick)],'limit_qty':[str(minq),str(maxl),str(step)],'market_qty':[str(minq),str(maxm),str(step)],'min_order_notional':None,'funding_kind':'OKX_FUNDING_PROOF_REQUIRED' if typ=='SWAP' else 'DELIVERY_NOT_PERPETUAL_FUNDING','mark_kind':'OKX_MARK','settlement_kind':'LINEAR_QUOTE' if ct=='linear' else 'INVERSE_BASE','public_evidence':{'kind':'SYNTHETIC_EXACT_OKX_PUBLIC_INSTRUMENT_ROW','row_digest':digest(raw)},'actual':dict(ACTUAL)}
def key(m):return [m[k] for k in ('venue','kind','symbol','base','quote','settlement','qty_unit','face','face_ccy','listing_ms','settlement_kind')]
@dataclass(frozen=True)
class Version:
 scope:str;instrument:tuple;seq:int;prev:str|None;boot:str;clock:str;received:int;witness:int;effective_ms:int|None;metadata:bytes;rule_id:str;version_id:str
 def material(self):return [self.scope,list(self.instrument),self.seq,self.prev,self.boot,self.clock,self.received,self.witness,self.effective_ms,self.metadata.hex(),self.rule_id]
def seal(m,seq,prev,boot,clock,received,witness,effective_ms=None):
 need(m['actual']==ACTUAL and m['public_evidence']['kind'].startswith('SYNTHETIC_'),'NO_ACTUAL_RULE_ADMISSION')
 need(type(boot)is str and boot and type(clock)is str and clock and i(seq) and seq>=1 and i(received) and i(witness) and received<witness and (effective_ms is None or i(effective_ms) and effective_ms>=m['listing_ms']),'VERSION_CLOCK')
 if m['venue']=='BINANCE':need(m['public_evidence']['boot']==boot and m['public_evidence']['clock']==clock and m['public_evidence']['known_cut_ns']<=received,'UM_PROOF_CLOCK')
 # Rule identity excludes transport evidence but captures actual normalized semantics.
 rid=digest({k:v for k,v in m.items() if k!='public_evidence'});z=Version(SCOPE,tuple(key(m)),seq,prev,boot,clock,received,witness,effective_ms,blob(m),rid,'');return Version(SCOPE,z.instrument,seq,prev,boot,clock,received,witness,effective_ms,z.metadata,rid,digest(z.material()))
def unpack(v):
 need(type(v)is Version and v.scope==SCOPE and v.version_id==digest(v.material()),'VERSION_DIGEST');m=json.loads(v.metadata);need(blob(m)==v.metadata and tuple(key(m))==v.instrument and m['actual']==ACTUAL and v==seal(m,v.seq,v.prev,v.boot,v.clock,v.received,v.witness,v.effective_ms),'VERSION_BINDING');return m
def asof(history,instrument,boot,clock,cut,event_ms):
 need(type(history)in (tuple,list) and type(instrument)is tuple and i(cut) and i(event_ms),'ASOF_INPUT')
 known=[]
 for v in history:
  need(type(v)is Version and i(v.witness),'VERSION_HEADER')
  if v.witness>=cut:continue # no reading future metadata
  need(v.instrument==instrument and v.boot==boot and v.clock==clock,'VERSION_IDENTITY_OR_CLOCK');unpack(v);known.append(v)
 known.sort(key=lambda v:v.seq);need(bool(known),'NO_KNOWN_RULES');need(known[0].seq==1 and known[0].prev is None,'VERSION_START')
 for a,b in zip(known,known[1:]):need(a.seq+1==b.seq and b.prev==a.version_id and a.witness<b.received and (a.effective_ms is None or b.effective_ms is None or a.effective_ms<=b.effective_ms),'VERSION_GAP_OR_REORDER')
 candidates=[v for v in known if v.effective_ms is None or v.effective_ms<=event_ms];need(bool(candidates),'RULE_NOT_EFFECTIVE')
 v=candidates[-1];m=unpack(v);need(0<cut-v.witness<=META_AGE and event_ms>=m['listing_ms'] and (m['expiry_ms'] is None or event_ms<m['expiry_ms']),'STALE_OR_EXPIRED')
 need(m['status']==('TRADING' if m['venue']=='BINANCE' else 'live'),'LIFECYCLE_HOLD');return v,m
def notional(m,amount,mark):
 return abs(amount)*q(m['face'])*(mark if m['settlement_kind']=='LINEAR_QUOTE' else Q(1))
def hypothetical_signed_um(m):
 # Model-only reuse of exact existing signed R2 profile, no venue inference.
 p=L.product();need(m['kind']=='UM_PERPETUAL' and p['qty_unit']==m['qty_unit'],'MODEL_PRODUCT')
 return {'scope':SCOPE,'instrument':list(key(m)),'basis':'HYPOTHETICAL_EXISTING_SIGNED_R2_NOT_VENUE_FACT','known_at_ns':0,'margin_mode':'ISOLATED_MODEL_ONLY','equity_unit':m['settlement'],'tier_unit':m['notional_unit'],'fee_rate':p['fee_rate'],'risk_cap':p['max_nominal_exposure_ratio'],'model_leverage_cap':p['max_leverage'],'tiers':[{'floor':'0','cap':'1000000','im':p['initial_margin_ratio'],'mm':p['maintenance_margin_ratio'],'max_leverage':p['max_leverage']}]}
def feasibility(history,instrument,boot,clock,policy,mark_fact,*,cut,event_ms,existing_qty,target_qty,order_type,limit_price,equity):
 v,m=asof(history,instrument,boot,clock,cut,event_ms)
 need(m==unpack(v) and i(cut) and i(event_ms) and v.witness<cut and cut-v.witness<=META_AGE and (v.effective_ms is None or v.effective_ms<=event_ms) and m['listing_ms']<=event_ms and (m['expiry_ms'] is None or event_ms<m['expiry_ms']) and m['status']==('TRADING' if m['venue']=='BINANCE' else 'live'),'RULE_ASOF')
 need(type(mark_fact)is dict and set(mark_fact)=={'scope','instrument','kind','boot','clock','received','witness','event_ms','price'} and mark_fact['scope']==SCOPE and mark_fact['instrument']==list(v.instrument) and mark_fact['kind']==m['mark_kind'] and mark_fact['boot']==v.boot and mark_fact['clock']==v.clock and all(i(mark_fact[k]) for k in ('received','witness','event_ms')) and mark_fact['received']<mark_fact['witness']<cut and cut-mark_fact['witness']<=MARK_AGE and m['listing_ms']<=mark_fact['event_ms']<=event_ms,'MARK_PIT')
 event_gap=event_ms-mark_fact['event_ms'];need(0<=event_gap<=(A.MARK_SCHEDULE_INTERVAL_MS if m['venue']=='BINANCE' else OKX_MARK_EVENT_MAX_MS),'MARK_EVENT_LABEL_STALE')
 mk=q(mark_fact['price']);need(mk>0,'MARK');old,new,eq=map(q,(existing_qty,target_qty,equity));need(eq>0 and order_type in ('MARKET','LIMIT'),'PAPER_INPUT')
 # Existing position lot may differ after rule change; delta is order size.
 delta=abs(new-old);px=mk
 if order_type=='LIMIT':
  px=q(limit_price);a,b,t=m['price_filter'];need(px>0 and (a is None or px>=q(a)) and (b is None or px<=q(b)) and (px/q(t)).denominator==1,'PRICE_FILTER')
 else:need(limit_price is None,'MARKET_NO_LIMIT')
 if delta:
  a,b,t=map(q,m['market_qty'] if order_type=='MARKET' else m['limit_qty']);need(a<=delta<=b and (delta/t).denominator==1,'ORDER_QTY_FILTER')
  if m['min_order_notional'] is not None:need(notional(m,delta,px)>=q(m['min_order_notional']),'MIN_NOTIONAL')
 need(type(policy)is dict and set(policy)=={'scope','instrument','basis','known_at_ns','margin_mode','equity_unit','tier_unit','fee_rate','risk_cap','model_leverage_cap','tiers'} and policy['scope']==SCOPE and policy['instrument']==list(v.instrument) and policy['basis'] in ('HYPOTHETICAL_EXISTING_SIGNED_R2_NOT_VENUE_FACT','HYPOTHETICAL_PREDECLARED_NOT_VENUE_FACT') and i(policy['known_at_ns']) and policy['known_at_ns']<cut and policy['margin_mode']=='ISOLATED_MODEL_ONLY' and policy['equity_unit']==m['settlement'],'MODEL_POLICY')
 need(policy['basis']!='HYPOTHETICAL_EXISTING_SIGNED_R2_NOT_VENUE_FACT' or policy==hypothetical_signed_um(m) and abs(new)<=q(L.product()['max_abs_qty']),'SIGNED_MODEL_PIN')
 expected_unit=m['notional_unit'] if m['venue']=='BINANCE' else 'CONTRACTS';need(policy['tier_unit']==expected_unit,'TIER_UNIT')
 fee,risk,cap=map(q,(policy['fee_rate'],policy['risk_cap'],policy['model_leverage_cap']));need(0<=fee<1 and 0<risk<=cap and cap>=1,'MODEL_CAP')
 tiers=policy['tiers'];need(type(tiers)is list and 0<len(tiers)<=32,'MODEL_TIERS');prior=Q(0);choice=None;nom=notional(m,new,mk);ex=nom if expected_unit!='CONTRACTS' else abs(new)
 for idx,t in enumerate(tiers):
  need(type(t)is dict and set(t)=={'floor','cap','im','mm','max_leverage'},'TIER_SCHEMA');fl,hi,im,mm,lev=map(q,(t['floor'],t['cap'],t['im'],t['mm'],t['max_leverage']));need(fl==prior and fl<hi and 0<mm<=im<=1 and lev>=1 and im*lev>=1,'TIER_DOMAIN');prior=hi
  if fl<=ex<hi or idx==len(tiers)-1 and ex==hi:need(choice is None,'TIER_OVERLAP');choice=(im,mm,lev)
 need(choice is not None,'TIER_COVERAGE');im,mm,lev=choice;eq_quote=eq*(mk if m['settlement_kind']=='INVERSE_BASE' else 1);public=q(m['public_leverage_ceiling']) if m['public_leverage_ceiling'] is not None else cap
 # Public maximum is a ceiling, not risk target. Pure quote-equivalent model
 # margin diagnostic, not actual exchange margin, position-mode or fee math.
 need(nom<=eq_quote*min(risk,cap,lev,public),'RISK_CAP');need(nom*im+notional(m,delta,px)*fee<=eq_quote and nom*mm<=eq_quote,'MODEL_MARGIN')
 return {'status':'PAPER_RULE_FEASIBILITY_ONLY','version_id':v.version_id,'rule_id':v.rule_id,'signed_quantity':str(new),'quantity_unit':m['qty_unit'],'notional_quote':str(nom),'notional_unit':m['notional_unit'],'modeled_fee_quote_equivalent':str(notional(m,delta,px)*fee),'modeled_initial_quote_equivalent':str(nom*im),'modeled_maintenance_quote_equivalent':str(nom*mm),'fee_provenance':policy['basis'],'model_policy_id':digest(policy),'tier_unit':policy['tier_unit'],'funding_kind':m['funding_kind'],'settlement_kind':m['settlement_kind'],'mark_kind':m['mark_kind'],'actual':dict(ACTUAL),'actual_feasibility':'HOLD_NO_ACCOUNT_RULES_OR_AUTHORITY','formal_qualification':'NOT_EVALUATED'}
