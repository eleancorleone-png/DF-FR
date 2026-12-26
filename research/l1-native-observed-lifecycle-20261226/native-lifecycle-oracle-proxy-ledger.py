"""Independent single-writer virtual oracle-proxy ledger on actual native no-funding fills.
Do not add proxy funding to native mark-funded wallet. Exact hourly rate, prior observed index proxy.
No actual account/settlement truth; bounded one-hour scenarios.
"""
from fractions import Fraction as F
from pathlib import Path
import sqlite3,json,hashlib,bisect
import pyarrow.parquet as pq
P=Path(__file__).resolve().parent
native=(P/"native-lifecycle-first-private.json").read_bytes();assert hashlib.sha256(native).hexdigest()=="cf2ce46b6986011205fc548e80a0f5b3feb54985deb03289a3ad2968f33b59ee"
d=json.loads(native);assert len(d["rows"])==96 and not d["errors"]
raw=(P/"native-lifecycle-input-private.json").read_bytes();assert hashlib.sha256(raw).hexdigest()=="bd9252aee6b1b7f063122380349d0867f026d749963d4c5bb2dcc95d19a5f7d2"
sources={x["entry"]["decision_ns"]:x for x in json.loads(raw)};mf=P/"BTC-mark_price.parquet";assert hashlib.sha256(mf.read_bytes()).hexdigest()=="cf4b3b103c9a09cf260b8a4375e42d453d365f3a7624126cf733fefd4647a496"
m=pq.read_table(mf,columns=["received_time","mark_price"]).to_pydict();T=m["received_time"]
def mark(t):
 j=bisect.bisect_left(T,t)-1
 if j<0 or t-T[j]>120*10**9:return None
 return F(m["mark_price"][j])
db=sqlite3.connect(P/"native-lifecycle-oracle-proxy-private.sqlite");db.execute("create table if not exists record(scenario text,seq integer,kind text,payload text,primary key(scenario,seq))")
new=dup=checks=entry_count=exit_count=fund_count=partial=missing=match=0
for row in d["rows"]:
    # The native mark-funded arm is deliberately never an accounting input.
    a=row["no_post"];assert a["post"] is False
    key=f'{a["entry_ns"]}:{a["sign"]}:{a["cap"]}';x=sources[a["entry_ns"]];sign=a["sign"];cap=F(a["cap"]);wallet=cap;pos=F(0);cost=F(0);seq=0;funding=F(0)
    def append(kind,payload):
        global new,dup,checks,seq
        record=json.dumps(payload,sort_keys=True,separators=(",",":"));old=db.execute("select kind,payload from record where scenario=? and seq=?",(key,seq)).fetchone()
        if old is None:db.execute("insert into record values(?,?,?,?)",(key,seq,kind,record));new+=1
        elif old==(kind,record):dup+=1
        else:raise ValueError("IMMUTABLE_EVENT_CONFLICT")
        seq+=1;checks+=1
    with db:
        append("OPEN_ACCOUNT",dict(cap=str(cap),source="NATIVE_ZERO_FUNDING_ARM"))
        for f in a["fills"]:
            if f["label"]!="entry":continue
            q,p,fee=map(F,(f["qty"],f["price"],f["fee"]));pos+=sign*q;cost+=q*p;wallet-=fee;entry_count+=1
            append("NATIVE_ENTRY_FILL",dict(qty=str(sign*q),price=str(p),fee=str(fee),wallet=str(wallet),position=str(pos)))
        assert pos==F(a["pre_exit_position"])
        # One exact paid event represented with prior index reference as a venue-consistent proxy.
        u=x["funding"];assert u["reference_received_ns"]<u["time_ns"];funding=-pos*F(u["index"])*F(u["rate"]);wallet+=funding;fund_count+=1
        append("ORACLE_PROXY_FUNDING",dict(source_time_ns=u["time_ns"],reference_received_ns=u["reference_received_ns"],rate=str(F(u["rate"])),reference=str(F(u["index"])),posting=str(funding),position=str(pos),wallet=str(wallet)))
        avg=cost/abs(pos) if pos else F(0)
        for f in a["fills"]:
            if f["label"]!="exit":continue
            q,p,fee=map(F,(f["qty"],f["price"],f["fee"]));assert q<=abs(pos)
            realized=sign*q*(p-avg);wallet+=realized-fee;pos-=sign*q;exit_count+=1
            append("NATIVE_EXIT_FILL",dict(qty=str(-sign*q),price=str(p),fee=str(fee),gross_realized=str(realized),wallet=str(wallet),position=str(pos)))
        assert pos==F(a["ending_position"])
        assert abs(wallet-(F(a["wallet"])+funding))<=F(".000001");match+=1;partial+=int(pos!=0)
        last=mark(x["exit"]["decision_ns"]);missing+=int(last is None and pos!=0)
        nav=(wallet+pos*(last-avg)) if last is not None else wallet if not pos else None
        append("FINAL_OBSERVED_MARK_EQUITY",dict(wallet=str(wallet),position=str(pos),equity=str(nav) if nav is not None else None,observed_mark=str(last) if last is not None else None,continuous_risk="UNKNOWN"))
assert db.execute("select count(*) from record").fetchone()==(checks,)
db.close()
print(json.dumps(dict(status="L1_NATIVE_FILL_PLUS_EXTERNAL_SINGLE_ORACLE_PROXY_LEDGER",scenarios=len(d["rows"]),events=checks,new=new,duplicates=dup,native_entry_fills=entry_count,native_exit_fills=exit_count,oracle_proxy_postings=fund_count,wallet_counterpart_matches=match,remaining_positions=partial,unknown_final_equity=missing,raw_rows_public=0,real_orders=0,scope="Exact external ledger from native NO-FUNDING execution fills and one official paid event with prior recorded index proxy. Native mark-funded test arm is not used, avoiding double debit; no fee schedule claim, no feedback into native risk admission during hour, exact settlement price and continuous risk remain UNKNOWN."),sort_keys=True,indent=2))
