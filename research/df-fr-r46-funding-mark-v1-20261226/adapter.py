"""Bounded synthetic USD-M mark settlement adapter. No exchange data; no order endpoint."""
from decimal import Decimal as D
from fractions import Fraction as F
import hashlib,json,pathlib
import funding_native_fr050 as base

P=pathlib.Path(__file__).resolve().parent
plan=json.loads((P/'freeze.json').read_bytes())
assert hashlib.sha256((P/'funding_native_fr050.py').read_bytes()).hexdigest()==plan['source_sha256']
assert base.BOUND//10**6==plan['record']['funding_label_ms']
Origin=base.FundingModule

class MarkSettlement(Origin):
    def __init__(self,iid,v,c,rows):
        super().__init__(iid,v,c)
        self.records=tuple(dict(row) for row in rows)
    def publish_rate(self,rate,known,seen):
        # Old fixture sends prospective observations. A post-hoc settled record is not a strategy input.
        self.publications+=1
    def visible_rate(self,now):
        return None
    def process(self,ts,ctx):
        if ts==base.BOUND: self.boundary_visits+=1
        if self.failed: return None
        if self.pending is not None:
            self.failed='ACK_MISSING'; return None
        if base.BOUND<ts and base.BOUND not in self.done:
            self.failed='MISSED_BOUNDARY'; return None
        if ts!=base.BOUND or ts in self.done: return None
        if not self.records:
            self.failed='MISSING_SETTLED_ROW'; return None
        r=self.records[0]
        if any(x!=r for x in self.records):
            self.failed='SETTLED_ROW_CONFLICT'; return None
        if r.get('kind')!='SYNTHETIC_SETTLED' or r.get('rate_type')!='Regular':
            self.failed='NOT_SETTLED_REGULAR'; return None
        if type(r.get('funding_label_ms')) is not int or r['funding_label_ms']*10**6!=ts:
            self.failed='WRONG_SETTLEMENT_BOUNDARY'; return None
        if r.get('instrument')!=str(self.iid) or r.get('settlement_currency')!=str(self.c):
            self.failed='UNSUPPORTED_RECORD_IDENTITY'; return None
        try:
            mark=D(r['mark']); rate=D(r['rate'])
            if not mark.is_finite() or mark<=0 or not rate.is_finite(): raise ValueError()
        except (KeyError,ValueError,ArithmeticError,TypeError):
            self.failed='MISSING_BAD_SETTLEMENT_MARK_OR_RATE'; return None
        if ctx.venue!=self.v or ctx.base_currency!=self.c:
            self.failed='UNSUPPORTED_ACCOUNT'; return None
        ps=ctx.positions
        # Unit-1 linear base quantity only. No generic non-unit multiplier or inverse claim.
        if any(p.instrument_id!=self.iid or p.settlement_currency!=self.c or p.is_inverse or p.multiplier.as_decimal()!=D(1) or p.ts_opened>=ts for p in ps):
            self.failed='UNSUPPORTED_POSITION'; return None
        qty=sum((p.signed_qty for p in ps),D(0))
        value=-qty*mark*rate
        self.pending=(ts,qty,value)
        return [base.Money.from_decimal_exact(value,self.c)] if qty!=0 else []

def make_rows(iid,c,case):
    r={'kind':'SYNTHETIC_SETTLED','rate_type':'Regular','funding_label_ms':plan['record']['funding_label_ms'],
       'instrument':str(iid),'settlement_currency':str(c),'mark':plan['record']['mark'],'rate':case['rate']}
    mode=case['mode']
    if mode=='missing': return []
    if mode=='wrong_boundary': r['funding_label_ms']+=1
    if mode=='predicted_only': r['kind']='SYNTHETIC_PROJECTED'
    if mode=='missing_mark': del r['mark']
    if mode=='duplicate': return [r,dict(r)]
    if mode=='conflict': return [r,dict(r,mark='1251')]
    return [r]

bad={'missing':'MISSING_SETTLED_ROW','wrong_boundary':'WRONG_SETTLEMENT_BOUNDARY','predicted_only':'NOT_SETTLED_REGULAR','missing_mark':'MISSING_BAD_SETTLEMENT_MARK_OR_RATE','conflict':'SETTLED_ROW_CONFLICT'}
for case in plan['cases']:
    sign,rate,mode=case['sign'],D(case['rate']),case['mode']
    base.FundingModule=lambda iid,v,c:MarkSettlement(iid,v,c,make_rows(iid,c,case))
    # Exactly the old synthetic quote/position fixture, not its index settlement.
    result=base.run_case(sign,rate,'normal')
    fs=result['fills']
    assert len(fs)==2 and [x['offset'] for x in fs]==[0,60]
    assert [F(x['qty']) for x in fs]==[F('0.1'),F('0.04')]
    assert [F(x['price']) for x in fs]==[F(1000),F(1010)]
    assert [F(x['commission']) for x in fs]==[F('0.1'),F('0.0404')]
    assert [x['side'] for x in fs]==(['BUY','SELL'] if sign>0 else ['SELL','BUY'])
    # Independent reference based on frozen fills/units, not the native settlement result.
    qty=F(sign)*F('0.06')
    fees=F('0.1')+F('0.0404')
    realized=F(sign)*F('0.04')*F(10)
    wallet_without=F(10000)+realized-fees
    funding=-(qty*F(plan['record']['mark'])*F(case['rate'])) if mode not in bad else F(0)
    assert all(a is None and b is None for _,a,b in result['observed'])
    if mode in bad:
        assert result['hold']==bad[mode] and not result['funding_events'],result
    else:
        assert result['hold'] is None and len(result['funding_events'])==1,result
        e=result['funding_events'][0]
        assert e['offset']==180 and F(e['qty'])==qty and F(e['value'])==funding and e['ack'] is True
        assert result['direct_duplicate_guard'] is True
        assert funding!=-(qty*F(plan['record']['index_observation'])*F(case['rate']))
        assert funding!=-(qty*F(plan['record']['generic_mark_observation'])*F(case['rate']))
    assert F(result['wallet'])==wallet_without+funding,result
    print(json.dumps({'case':case,'actual':result,'reference':{'signed_base_qty':str(qty),'fees':str(fees),'realized':str(realized),'funding':str(funding),'wallet':str(wallet_without+funding)},'status':'PASS_SCOPED'},sort_keys=True),flush=True)
assert base.network_attempts==0
print(json.dumps({'status':'PASS_SCOPED_SYNTHETIC_MARK_SETTLEMENT_ONLY','case_count':len(plan['cases']),'real_data':False,'real_orders':0,'python_connect_attempts':base.network_attempts,'limits':'Synthetic fixed unit-1 linear fixture; historical mark evidence not obtained; exact exchange posting timing, currency rounding, native FundingRateUpdate, real account and M4 remain unverified.'},sort_keys=True),flush=True)
