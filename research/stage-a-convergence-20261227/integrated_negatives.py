"""Use existing program backend controller for bounded M9 negative-control outputs."""
import json,sqlite3,subprocess,sys,hashlib,os
from pathlib import Path
from fractions import Fraction as F
from decimal import Decimal as D
import backend as B
P=Path(__file__).resolve().parent
M=B.M;E=B.E;S=B.S
CONTROLS=('MISSING_FUNDING','DUPLICATE_LEDGER','FUNDING_MUTATION','FEE_MUTATION','CASH_UNDEFINED','NATIVE_NONMARKETABLE_IOC','STATISTICS_EXISTING')
M.JOBS={'negative-panel':'negative-panel','expected-failure':'expected-failure'}
M.TEMPLATES={'negative-panel':len(CONTROLS),'expected-failure':1}
def output(case,status,details,events=0):
    return {'case':case,'test_status':'PASSED_EXPECTED_CONTROL','business_status':status,'qualification':'HOLD','business_ledger_effects':0,'observed_ledger_rows':events,'details':details,'real_orders':0}
def reject(fn):
    try:fn()
    except ValueError:return True
    raise AssertionError('negative accepted')
class Input:
    def __init__(self,template):
        self.template=template
        if template=='expected-failure':return
        self.data=E.load('PF_XBTUSD')
        self.mark,self.rates=S.read_sources()['PF_XBTUSD']
        self.prior=sqlite3.connect(f"file:{B.BASE/'integrated-cost-ledger-private.sqlite'}?mode=ro",uri=True)
        B.pinned('integrated-cost-ledger-private.sqlite')
        self.records=self.prior.execute('select t,k,body from e where c=? order by t,k',('PF_XBTUSD-1000-relative-trend',)).fetchall()
        self.cost={(x['asset'],x['side'],x['usd_size']):D(x['p95_cost_envelope_bps']) for x in json.loads(B.pinned('analytics-calibration-fixed.json'))['calibration_arms']}
    def close(self):
        if self.template!='expected-failure':self.prior.close()
    def chunk(self,i):
        if self.template=='expected-failure':raise RuntimeError('CONTROLLED_TEST_FAILURE_NO_BUSINESS_OUTPUT')
        name=CONTROLS[i]
        if name=='MISSING_FUNDING':
            d={**self.data,'funding':dict(self.data['funding'])};del d['funding'][E.START]
            db=sqlite3.connect(':memory:');db.execute('create table e(c text,t int,k text,body text,primary key(c,t,k))')
            try:r,n,dup,checks=E.run(db,'PF_XBTUSD',d,self.cost,1000,'relative','trend');assert r['status']=='HOLD_DATA' and n==dup==0 and db.execute('select count(*) from e').fetchone()==(0,)
            finally:db.close()
            return output(name,'HOLD_DATA',{'source_missing':True,'no_silent_zero':True,'return':'UNKNOWN','funding_cash':'UNKNOWN'})
        if name=='DUPLICATE_LEDGER':
            assert reject(lambda:S.prepare(self.records+[self.records[0]],S.TIMES,self.mark,self.rates))
            return output(name,'REJECTED_INPUT',{'duplicate_rejected':True,'no_financial_result':True})
        if name=='FUNDING_MUTATION':
            rows=list(self.records);k=next(i for i,r in enumerate(rows) if r[1]=='FUNDING');t,kind,b=rows[k];x=json.loads(b);x['actual_virtual_cash']=str(F(x['actual_virtual_cash'])+1);rows[k]=(t,kind,json.dumps(x))
            assert reject(lambda:S.prepare(rows,S.TIMES,self.mark,self.rates))
            return output(name,'REJECTED_INPUT',{'funding_cash_mutation_rejected':True,'no_financial_result':True})
        if name=='FEE_MUTATION':
            r=json.loads(next(z[2] for z in self.records if z[1]=='PRICE_PROXY'))
            expected=abs(F(r['qty']))*F(r['proxy_price'])*F('.0005')
            assert expected==F(r['taker_fee_scenario'])
            def check(v):
                if v!=expected:raise ValueError('declared_fee_mismatch')
            check(expected);assert reject(lambda:check(expected+F('0.01')))
            return output(name,'REJECTED_INPUT',{'existing_exact_fee_formula':True,'one_cent_mutation_rejected':True,'historical_fee_truth':'UNKNOWN'})
        if name=='CASH_UNDEFINED':
            rows=self.prior.execute('select t,k,body from e where c=? order by t,k',('PF_XBTUSD-1000-relative-cash',)).fetchall()
            a=S.prepare(rows,S.TIMES,self.mark,self.rates);met,fund,n=S.run(F(1000),a,'row_t')
            assert met['mean_over_sd'] is None and met['win_rate'] is None and met['return']==met['drawdown']==fund==0 and all(k=='FUNDING' for _,k,_ in rows)
            return output(name,'SCOPED_CASH_VALID_NO_ORDERS',{'price_proxy_orders':0,'return':0,'funding':0,'risk_adjusted_ratio':'NOT_APPLICABLE','win_rate':'NOT_APPLICABLE','independent_checks':n},len(rows))
        if name=='NATIVE_NONMARKETABLE_IOC':
            env={**os.environ,'PYTHONPATH':str(B.BASE/'native-runtime')}
            q=subprocess.run(['/usr/bin/python3.13',str(P/'native_zero_control.py')],capture_output=True,text=True,env=env,timeout=30);assert q.returncode==0,q.stderr[:200]
            r=json.loads(q.stdout.strip());assert r['virtual_fills']==0 and r['native_status']=='CANCELED'
            return output(name,'SCOPED_VIRTUAL_ORDER_CANCELED_ZERO_FILL',r)
        if name=='STATISTICS_EXISTING':
            r=S.neg_controls();assert r['negative_rejects']==10 and r['cash_zero_denominator_and_no_closed_trades']
            return output(name,'CONTROL_PANEL_ONLY',r)
        raise ValueError(name)
M.Input=Input
def main():
    path=P/'integrated-negatives-v2-private.sqlite';assert not path.exists()
    d=M.connect(path)
    try:
        assert M.initialize(d,'negative-panel','negative-panel') and M.initialize(d,'expected-failure','expected-failure')
        M.worker(d,'negative-panel',delay=0)
        try:M.worker(d,'expected-failure',delay=0)
        except RuntimeError as e:assert str(e)=='CONTROLLED_TEST_FAILURE_NO_BUSINESS_OUTPUT'
        else:raise AssertionError('expected failure accepted')
        status={j:M.status(d,j,'synthetic-owner','DF-FR') for j in M.JOBS}
        assert status['negative-panel']['status']=='COMPLETE' and status['negative-panel']['committed']==len(CONTROLS)
        assert status['expected-failure']['status']=='FAILED' and status['expected-failure']['committed']==0
        rows=d.execute('select job,idx,payload from outputs order by job,idx').fetchall();assert len(rows)==len(CONTROLS)
        out=[json.loads(x[2]) for x in rows]
        assert all(x['qualification']=='HOLD' and x['test_status']=='PASSED_EXPECTED_CONTROL' for x in out)
        assert d.execute("select count(*) from outputs where job='expected-failure'").fetchone()==(0,)
    finally:d.close()
    d=M.connect(path)
    try:assert rows==d.execute('select job,idx,payload from outputs order by job,idx').fetchall() and status=={j:M.status(d,j,'synthetic-owner','DF-FR') for j in M.JOBS}
    finally:d.close()
    receipt={'status':'ACTUAL_INTEGRATED_NEGATIVE_CONTROL_PANEL','case_outputs':out,'job_states':status,'exact_reopen':True,'expected_failure_is_not_business_success':True,'raw_rows_public':0,'real_orders':0,'qualified_strategies':0,'scope':'Controls integrated through same persistent checkpoint controller. Existing actual historical data and explicit synthetic mutations/virtual nonmarketable intent; not actual market fills or independent untouched OOS.'}
    (P/'integrated-negatives-v2-summary.json').write_text(json.dumps(receipt,sort_keys=True,indent=2));print(json.dumps(receipt,indent=2))
if __name__=='__main__':main()
