"""Retrospective sample sensitivity around actual funding event, not an exact bound."""
import hashlib,json,sqlite3,bisect
from pathlib import Path
from decimal import Decimal as D,localcontext
import pyarrow.parquet as pq
P=Path(__file__).resolve().parent
meta={x["kind"]:x for x in json.loads((P/"one-day-acquisition.json").read_bytes())}
f=P/"BTC-mark_price.parquet";assert hashlib.sha256(f.read_bytes()).hexdigest()==meta["mark_price"]["sha256"]
m=pq.read_table(f,columns=["received_time","mark_price","index_price","funding_rate"]).to_pydict();times=m["received_time"];assert times==sorted(times)
pairs=json.loads((P/"funding-oracle-proxy-private.json").read_bytes())
db=sqlite3.connect((P/"native-causal-virtual-private.sqlite").resolve().as_uri()+"?mode=ro",uri=True)
matched=0;missing=0;changed=0;pred_sign_diff=0;active=0;max_age=0;max_relative=D(0);priv=[]
with localcontext() as ctx:
    ctx.prec=50
    for f in pairs:
        t=f["settlement_ns"];i=bisect.bisect_left(times,t)
        if i>=len(times) or times[i]-t>120*10**9:missing+=1;continue
        before=D(f["oracle_preceding"]);after=D(m["index_price"][i]);actual=D(f["official_rate"]);pred=D(f["forecast_rate_preceding"])
        assert times[i]>=t and before>0 and after>0
        max_age=max(max_age,(times[i]-t)//10**6);matched+=1
        for case,pos,flow in db.execute("select scenario,pos,flow from ledger where time_ns=? and kind='FUNDING'",(t,)):
            q=D(pos);paid=D(flow);assert paid==-q*before*actual
            if q==0:continue
            active+=1;counter=-q*after*actual;pred_cash=-q*before*pred
            changed+=int(counter!=paid);pred_sign_diff+=int((pred_cash>0)!=(paid>0) or (pred_cash<0)!=(paid<0))
            if paid!=0:max_relative=max(max_relative,abs(counter-paid)/abs(paid))
            priv.append(dict(scenario=case,time_ns=t,observed_prior_proxy_cash=str(paid),retrospective_post_proxy_cash=str(counter),prior_predicted_rate_proxy_cash=str(pred_cash)))
db.close();(P/"oracle-funding-sensitivity-private.json").write_text(json.dumps(priv,sort_keys=True,separators=(",",":")))
print(json.dumps(dict(status="L1_FUNDING_REFERENCE_SAMPLE_SENSITIVITY",matched_pre_post_oracle_events=matched,missing_post_sample=missing,active_virtual_funding_rows=active,post_sample_proxy_changes=changed,predicted_vs_official_rate_cash_sign_changes=pred_sign_diff,maximum_post_sample_age_ms=max_age,maximum_relative_funding_cash_difference=str(max_relative),raw_rows_public=0,real_orders=0,scope="Retrospective prior versus subsequent observed oracle sample with same actual rate and virtual quantity, not a rigorous interval bound or settlement oracle truth. Subsequent sample never used for decisions. CryptoHFTData CC BY-NC 4.0."),sort_keys=True,indent=2))
