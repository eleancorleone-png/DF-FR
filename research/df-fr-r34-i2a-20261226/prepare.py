import pathlib,json,hashlib
from decimal import Decimal as D
import ir
p=pathlib.Path(__file__).parent
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
raw=(p/"parent_native.py").read_bytes();assert sha(raw)=="c2b7d851dd6a7c52680ae142d8994f3fa641cde50a2a88f97a3fe2b7204ff8d3"
s=raw.decode()
patches=[
("from importlib.metadata import version","from importlib.metadata import version\nimport ir"),
("need(depth==2 and rule=='proportional','FIXED_DEPTH_AND_POLICY')","need(capital==5000 and rule=='proportional','FIXED_DEPTH_AND_POLICY')"),
("size=depths[i]*1000","size=int(D(depths[i])*1000)"),
("def verify(actual,oracle,source_rows,seq):","def verify(actual,oracle,source_rows,seq,capital):"),
("Q8/D(100000)","Q8/D(capital)"),
("capital,depth,rule=100000,2,'proportional'","capital,depth,rule=5000,2,'proportional'"),
("all(type(x) is int and x in (2,3) for x in depths)","all(type(x) is str and x in ('0.100','0.300') for x in depths)"),
("self.prefix.append(row);self.current_signal=seq[idx];self.reveals.append((ms,self.current_signal));self.events.append(('BAR',t))","self.prefix.append(row);self.current_signal=None;self.events.append(('BAR',t))"),
("need(self.reveals[-1][0]==t,'SIGNAL_TIME');s=self.current_signal;",
 """idx=len(self.prefix)-1
   if idx<5:computed=None
   else:
    feature={'value':str(D(self.prefix[-1][6])-D(self.prefix[-2][6])),'unit':'synthetic_quote_delta','closed_ms':t,'observed_ms':t,'published_ms':t,'recorded_ms':t}
    d=ir.evaluate(case['compiled'],t+1,{'delta1':feature})
    need(d['status'] in ('LONG_RESEARCH_INTENT','CASH_RESEARCH_INTENT') and d['active_virtual_eligible'] is False,'IR_INTENT')
    computed=d['status']=='LONG_RESEARCH_INTENT'
   need(computed is seq[idx],'ONLINE_PREFIX_PARITY')
   self.current_signal=computed;self.reveals.append((t,computed));s=computed;"""),
("dep==ask.size.as_decimal()==D(depths[len(self.prefix)-1])","dep==ask.size.as_decimal()==D(depths[len(self.prefix)-1])"),
("metrics=verify(actual,oracle,source_rows,seq)","metrics=verify(actual,oracle,source_rows,seq,capital)")
]
for a,b in patches:
 assert s.count(a)==1,(a,s.count(a));s=s.replace(a,b)
compile(s,"native_i2.py","exec");(p/"native_i2.py").write_text(s)
old=json.loads((p/"ir-freeze.json").read_bytes())
base={"version":old["version"],"claim_id":"SYNTH-PLANTED-PREDICATE","domain":"SYNTHETIC_ONLY","decision_ms":old["decision_ms"],"allocation":old["allocation"],"max_age_ms":old["max_age_ms"],"feature_unit":"synthetic_quote_delta","ast":old["noncash_ast"],"qualification":old["qualification"],"parent_source_sha256":old["parent_source_sha256"]}
cp={"positive":ir.compile_candidate(base),"counter":ir.compile_candidate({**base,"claim_id":"SYNTH-I2-COUNTER", "ast":["lt",["term","n","delta1"],["term","n","0"]]}),"cash":ir.compile_candidate({**base,"claim_id":"SYNTH-CASH-CONTROL","ast":old["cash_ast"]})}
assert cp["positive"]["ir_id"]=="ea318724c09b1ca6c341ea37318a7c51fb55811850b19ed61976aa5e4887fbac" and cp["cash"]["ir_id"]=="fb60d83392df15c7ad96f29f82bb4b5a367f4269d5e2363e685b4de7159fd553"
start=1735862400000
close=[1000]*5
pat=[1001,1001,1000,1000,999,1000,1001,1000,1000,999,999,1000]
close.extend(pat[(i-5)%len(pat)] for i in range(5,120))
rows=[]
for i,c in enumerate(close):
    o=close[i-1] if i else c
    rows.append([start+i*60000,start+(i+1)*60000-1,start+(i+1)*60000,str(o),str(max(o,c)),str(min(o,c)),str(c),"1","0",0,"0","0"])
depths=["0.300" if 9<=i%24<=14 else "0.100" for i in range(120)]
cases=[]
for arm in ("positive","counter","cash"):
 seq=[None if i<5 else (close[i]>close[i-1] if arm=="positive" else close[i]<close[i-1] if arm=="counter" else False) for i in range(120)]
 cases.append({"arm":arm,"scene":"SYNTH_I2_REPEAT_MOVE","candidate":cp[arm]["ir_id"],"case_id":sha(canon([arm,rows,depths,seq,cp[arm]["ir_id"]])),"signals":seq,"signal_sha":sha(canon(seq)),"rows_sha":sha(canon(rows)),"compiled":cp[arm]})
panel={"scope":"SYNTHETIC_TEST_ONLY_NOT_ACTIVE_ESA","rows":rows,"depths":depths,"cases":cases}
(p/"panel.json").write_bytes(canon(panel))
f={"scope":panel["scope"],"parent_sha":sha(raw),"native_sha":sha((p/"native_i2.py").read_bytes()),"panel_sha":sha((p/"panel.json").read_bytes()),"ir_sha":sha((p/"ir.py").read_bytes()),"ast_sha":sha((p/"bounded_ast.py").read_bytes()),"capital":5000,"arms":[{"name":x["arm"],"candidate":x["candidate"],"signal_sha":x["signal_sha"]}for x in cases],"acceptance":"compute IR from observed prefix at every minute cutoff; all 120 rows per arm match independent sign rule and original native integer ledger; cash no orders; no cross-world sharing; at least one partial or zero fill in active arms; no active qualification"}
(p/"freeze.json").write_bytes(canon(f));print(json.dumps(f,sort_keys=True))
