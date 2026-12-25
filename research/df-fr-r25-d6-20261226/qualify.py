"""No exchange calls: upstream normalized CSV loader qualification."""
import json,hashlib,pathlib
from importlib.metadata import version
from decimal import Decimal
from nautilus_trader.adapters.binance import load_binance_order_book_deltas as load
P=pathlib.Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
def expect(ok,msg):
 if not ok:raise ValueError(msg)
def norm(d):
 out=[]
 for ts,row in d.iterrows():
  out.append({'timestamp_ns':int(ts.value),'instrument':row['instrument_id'],'action':row['action'],'side':row['side'],'price':str(Decimal(str(row['price']))),'size':str(Decimal(str(row['size']))),'order_id':int(row['order_id']),'flags':int(row['flags']),'sequence':int(row['sequence'])})
 return out
def main():
 checks=[]
 def check(n,x):expect(x,n);checks.append(n)
 check('versions',version('nautilus-trader')=='2.0.0rc11' and version('pandas')=='2.2.3' and version('numpy')=='2.3.5')
 paths={n:P/n for n in ['synthetic.csv','invalid.csv','changed-first.csv']}
 check('original-fixture',sha(paths['synthetic.csv'].read_bytes())=='ba283ee737aa9a98a9beafe31df6d82cba7ed6bd4b8ba7ee5213a4e95f457412')
 full=load(str(paths['synthetic.csv']));rows=norm(full)
 check('five-native-rows',len(rows)==5)
 check('actions',[r['action'] for r in rows]==['ADD','ADD','UPDATE','DELETE','UPDATE'])
 check('sides',[r['side'] for r in rows]==['BUY','SELL','BUY','SELL','SELL'])
 check('timestamps',[r['timestamp_ns'] for r in rows]==[1735862400000000000]*2+[1735862401000000000]*2+[1735862402000000000])
 check('sequences',[r['sequence'] for r in rows]==[100,100,101,101,102])
 check('fixture-price-size',[(Decimal(r['price']),Decimal(r['size'])) for r in rows]==[(Decimal('1000'),Decimal('2')),(Decimal('1000.1'),Decimal('3')),(Decimal('1000'),Decimal('1.5')),(Decimal('1000.1'),Decimal('0')),(Decimal('1000.2'),Decimal('4.25'))])
 check('truncated-nrows',norm(load(str(paths['synthetic.csv']),2))==rows[:2])
 try:load(str(paths['invalid.csv']))
 except RuntimeError as e:check('invalid-side-rejected',"unrecognized side" in str(e))
 else:raise AssertionError('invalid side')
 check('first-id-different',paths['synthetic.csv'].read_bytes()!=paths['changed-first.csv'].read_bytes())
 check('normalized-output-does-not-bind-first-id',norm(load(str(paths['changed-first.csv'])))==rows)
 check('first-id-absent','first_update_id' not in full.columns)
 check('receipt-time-absent','ts_init' not in full.columns)
 check('float-columns',str(full.dtypes['price'])=='float64' and str(full.dtypes['size'])=='float64')
 check('snapshot-flag-and-no-clear-f-last',[r['flags'] for r in rows]==[32,32,0,0,0] and 'CLEAR' not in [r['action'] for r in rows] and not any(r['flags']&128 for r in rows))
 print(json.dumps({'status':'PASS_SCOPED_INHERITED_LOADER','checks':checks,'rows':rows,'dtypes':{str(k):str(v) for k,v in full.dtypes.items()},'source_pins':{n:sha(x.read_bytes()) for n,x in paths.items()},'qualification':'PARSE_ONLY','native_event_reconstruction':'HOLD','historical_data':'HOLD','real_data':False,'real_requests':0,'real_orders':0,'precision':'FIXTURE_ONLY_FLOAT_OUTPUT','availability':'UNKNOWN'},sort_keys=True,separators=(',',':')))
if __name__=='__main__':main()
