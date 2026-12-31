"""Typed ordinary OKX product metadata seam; never authorizes economics or IO."""
from pathlib import Path
import hashlib,sys
from datetime import datetime,timezone
H=Path.home();BASE=H/'df-fr-okx-adapter-native-cold-20270101/okx-adapter'
PINS={'okx_source.py':'5937268eb23ee26f1e2ede0bdd8851e4640be4e465fb15f52caabe4a1d7ba2ba','scale.py':'0c11a43b8b7ab80118bae052a3b12e3a2425eab88c6e4fb88039eadb4f0dba35','shared_bridge.py':'e5e6eca28a377fe9e9292ad9902f99c76ad00514edf9295f4c730fabf691cf74'}
# Use complete original manifest hashes for the remaining exact transitive
# files; no network, source calls, actual market identities or paths.
PINS.update({'journal_candidate.py':'34484599e5428276d64c835239b115a7d56143d580ae8c424e36378705a8573e','journal_platform.py':'111e6a7b8d3f63b9f625a944a76ad532e016077181e5beb7b5ae45b6184071ba'})
def need(v,r):
 if not v:raise ValueError(r)
for n,h in PINS.items():
 q=BASE/n;need(q.resolve()==q and q.is_file() and hashlib.sha256(q.read_bytes()).hexdigest()==h,'SOURCE_PIN')
sys.path.insert(0,str(BASE));import okx_source as S
need(Path(S.__file__).resolve()==BASE/'okx_source.py','SOURCE_IMPORT')
def economic_metadata(p,asof_ms):
 # Source discovery remains available in original adapter. This separate
 # strict ordinary-product seam refuses ambiguous/quanto rather than
 # guessing a collateral or notional conversion.
 need(type(p)is S.Product and p.source.startswith('fixture:okx:business:') and type(asof_ms)is int and p.eligible and p.start_ms<=asof_ms<p.stop_ms,'HOLD_PRODUCT_LIFECYCLE_OR_SCOPE')
 if p.inst_type=='SPOT':
  need(p.symbol==p.base+'-'+p.quote and p.base!=p.quote,'HOLD_SPOT_IDENTITY')
  return {'status':'SYNTHETIC_ORDINARY_METADATA_ONLY','product':'SPOT','base':p.base,'quote':p.quote,'quantity_unit':'BASE','settle':p.quote,'economic_admission':'HOLD_ACTUAL_RULES_FEES_EXECUTION'}
 fields=p.underlying.split('-')
 need(len(fields)==2 and all(S.matches(S.TOKEN,k) for k in fields) and fields[0]!=fields[1] and p.family==p.underlying and p.symbol.startswith(p.family+'-'),'HOLD_NONSTANDARD_UNDERLYING_OR_QUANTO')
 base,quote=fields
 if p.inst_type=='OPTION':
  # No option execution/premium/multiplier semantic approximation.
  raise ValueError('HOLD_OPTION_PREMIUM_EXERCISE_SETTLEMENT')
 need(p.inst_type in ('SWAP','FUTURES') and p.contract_type in ('linear','inverse') and p.contract_multiplier!='','HOLD_CONTRACT_TYPE_OR_MULTIPLIER')
 if p.inst_type=='SWAP':need(p.symbol==p.family+'-SWAP' and p.expiry_ms is None,'HOLD_SWAP_IDENTITY_OR_EXPIRY')
 else:
  need(p.expiry_ms is not None and p.symbol[len(p.family)+1:]==datetime.fromtimestamp(p.expiry_ms/1000,timezone.utc).strftime('%y%m%d'),'HOLD_FUTURES_IDENTITY_OR_EXPIRY')
 if p.contract_type=='linear':
  need(p.contract_value_ccy==base and p.settlement==quote,'HOLD_LINEAR_FACE_OR_SETTLEMENT_CURRENCY')
 else:
  need(quote=='USD' and p.contract_value_ccy=='USD' and p.settlement==base,'HOLD_INVERSE_FACE_OR_COLLATERAL_CURRENCY')
 return {'status':'SYNTHETIC_ORDINARY_METADATA_ONLY','product':p.product,'base':base,'quote':quote,'settle':p.settlement,'quantity_unit':'CONTRACTS','raw_face_value':p.contract_value,'raw_face_currency':p.contract_value_ccy,'raw_contract_multiplier':p.contract_multiplier,'effective_face_multiplier':'UNKNOWN_NOT_DOUBLE_MULTIPLIED','expiry_present':p.expiry_ms is not None,'tick':p.tick,'lot':p.lot,'minimum':p.minimum,'economic_admission':'HOLD_ACTUAL_CONTRACT_RULES_FEE_MARGIN_FUNDING_EXECUTION'}
