"""Local deterministic FKD knowledge candidate builder; never emit economic content."""
import argparse, hashlib, importlib.util, itertools, json, math, os, pathlib, stat, sys
from decimal import Decimal, localcontext
P=pathlib.Path
ROOT=P('/home/northstarlab')
OUTDIR=ROOT/'df-fr-fkd-local-diagnostic-20261229-private'
CFILE=ROOT/'df-fr-fkd-aggregate-publication-candidate-20261229-private/coarse-summary.py'
AFILE=ROOT/'df-fr-fkd-chan-daily-20261229-private/aggregate.py'
C_SHA='dfc437edfef36c79c8b8f8ce29ca2792c67c486897031ad86479f0583c563cf4'
A_SHA='7f3d0f8a907afde70e246c820e237344ab2568ea5ddb7327ceceb9866bd709ba'
STATUS='EXPOSED_HISTORICAL_DESCRIPTIVE_ONLY'
def need(v):
    if not v: raise ValueError('CONTRACT')
def load_code(path,expected,name):
    need(path.is_file() and not path.is_symlink() and hashlib.sha256(path.read_bytes()).hexdigest()==expected)
    spec=importlib.util.spec_from_file_location(name,path)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def private(path,max_bytes=1000000):
    need(path.is_file() and not path.is_symlink() and path.parent.is_dir() and not path.parent.is_symlink() and stat.S_IMODE(path.stat().st_mode)==0o600 and stat.S_IMODE(path.parent.stat().st_mode)==0o700 and path.stat().st_size<=max_bytes)
    return json.loads(path.read_bytes())
def dec(x):
    need(type(x) in (int,float) and math.isfinite(x))
    return Decimal(str(x))
def sign(x): return int(x>0)-int(x<0)
def text(x): return str(x)
def matrix(lanes,arms,fees,value):
    need(type(lanes) is dict and set(lanes)==set(arms))
    d={}
    for arm in arms:
        need(type(lanes[arm]) is dict and set(lanes[arm])==set(fees))
        d[arm]={f:value(lanes[arm][f]) for f in fees}
        need(all(isinstance(v,Decimal) and v.is_finite() for v in d[arm].values()))
    return d
def logval(m): return dec(m['net_log'])
def chanval(m):
    x=dec(m['wealth']);need(x>0)
    with localcontext() as c:
        c.prec=40
        return x.ln()
def diagnose(m,arms,fees):
    need(set(m)==set(arms) and all(set(m[a])==set(fees) for a in arms))
    rows={}
    pairs=list(itertools.combinations(arms,2))
    for f in fees:
        vals={a:m[a][f] for a in arms}
        ranklevels=sorted(set(vals.values()),reverse=True)
        rows[f]={'arms':{a:{'net_log':text(vals[a]),'descending_dense_rank':1+ranklevels.index(vals[a])} for a in arms},
                 'pairs':[{'left':a,'right':b,'left_minus_right':text(vals[a]-vals[b]),'direction':sign(vals[a]-vals[b])} for a,b in pairs]}
    flips=[]
    for a,b in pairs:
        seq=[sign(m[a][f]-m[b][f]) for f in fees]
        flips.append({'left':a,'right':b,'directions_in_cost_order':seq,'strict_cost_direction_reversal':1 in seq and -1 in seq})
    return {'fees_in_order':list(fees),'rows_by_fee':rows,'pairs_across_costs':flips}
def across_windows(dev,obs,arms,fees):
    need(set(dev)==set(obs)==set(arms) and all(set(dev[a])==set(obs[a])==set(fees) for a in arms))
    return [{'fee':f,'left':a,'right':b,'development_direction':sign(dev[a][f]-dev[b][f]),'observation_direction':sign(obs[a][f]-obs[b][f]),'strict_direction_reversal':sign(dev[a][f]-dev[b][f])*sign(obs[a][f]-obs[b][f])==-1}
            for f in fees for a,b in itertools.combinations(arms,2)]
def group(group_id, matrices, arms, fees, common, semantics):
    need(set(matrices)=={'development','observation'} and set(common)==set(matrices))
    need(all(v is None or type(v) is int and v>0 for v in common.values()))
    return {'group_id':group_id,'arms':list(arms),'cost_assumption':semantics,'common_reference_intervals':common,
            'status':STATUS,'qualification':'NOT_EVALUATED','independent_financial_effect':'NOT_ESTABLISHED',
            'window_diagnostics':{p:diagnose(matrices[p],arms,fees) for p in ('development','observation')},
            'window_direction_comparison':across_windows(matrices['development'],matrices['observation'],arms,fees)}
def build(c,a,ds,bs,cs):
    # Prior validators check full group/schema/units; rounded returns are discarded here.
    c.build(ds,bs);a.chan(cs)
    groups=[]
    for asset in c.DAILY_ASSETS:
        mm={p:matrix(ds[p]['individual_asset_results'][asset],c.DAILY_ARMS,c.FEES,logval) for p in c.PHASES}
        groups.append(group('supertrend_daily:'+asset,mm,c.DAILY_ARMS,c.FEES,c.DAILY_N,'hypothetical bp per gross drift L1 including artificial cash; daily opening-reference marked path'))
    mm={p:matrix(bs[p]['private_economics'],c.BTC_ARMS,c.FEES,logval) for p in c.PHASES}
    groups.append(group('btc_common_4h',mm,c.BTC_ARMS,c.FEES,c.BTC_N,'hypothetical bp per gross drift L1 including artificial cash; segment sum, gaps excluded; not continuous NAV'))
    for asset in a.ASSETS:
        mm={p:matrix(cs[asset]['lanes'][q],a.CHAN_ARMS,a.COSTS,chanval) for p,q in [('development','DEV'),('observation','OBS')]}
        groups.append(group('chan_partial_daily:'+asset,mm,a.CHAN_ARMS,a.COSTS,{'development':None,'observation':None},'hypothetical bp per full target exposure change; source formatter does not certify interval count; wealth converted to log; partial Chan only'))
    need(len(groups)==5)
    return {'schema':'DF-FR.FKD.LOCAL_COMPARISON_KNOWLEDGE_CANDIDATE.v1','groups':groups,'status':STATUS,
            'knowledge_use':'Private retrospective diagnostics only. No validated economic rule, no URA admission, no trading signal; all fixed arms retained.',
            'limits':['No significance, causal effects, independent OOS, actual fills, risk-adjusted superiority, or formal qualification established.',
                      'Ranks are descriptive within the same group, phase, and assumed cost only, with ties preserved. Phase sign comparisons do not compare absolute returns across unequal windows.',
                      'Pair signs and reversal flags are conditional hypotheses, not directives. Distinct group cost semantics never pooled.',
                      'No inference on missing interval coverage, no dropped failures or forced winner. No between-group ranking.'],
            'source_attribution':{'source':'Binance Vision historical klines','url':'https://data.binance.vision/','license':'CC BY-NC-SA 4.0','license_url':'https://creativecommons.org/licenses/by-nc-sa/4.0/','transformation':'Local private retrospective comparison diagnostics; no third-party endorsement.'}}
def controls():
    n=0
    fees=('0','5','25')
    mm={'A':{'0':Decimal('3'),'5':Decimal('2'),'25':Decimal('0')},'B':{'0':Decimal('2'),'5':Decimal('2'),'25':Decimal('1')},'C':{'0':Decimal('-1'),'5':Decimal('-1'),'25':Decimal('-1')}}
    out=diagnose(mm,('A','B','C'),fees)
    need(out['rows_by_fee']['0']['arms']['A']['descending_dense_rank']==1);n+=1
    need(out['rows_by_fee']['5']['arms']['A']['descending_dense_rank']==out['rows_by_fee']['5']['arms']['B']['descending_dense_rank']==1);n+=1
    z=out['pairs_across_costs'][0];need(z['directions_in_cost_order']==[1,0,-1] and z['strict_cost_direction_reversal']);n+=1
    need(out['pairs_across_costs'][1]['strict_cost_direction_reversal']==False);n+=1
    reverse={'A':dict(mm['B']),'B':dict(mm['A']),'C':dict(mm['C'])}
    x=across_windows(mm,reverse,('A','B','C'),fees);need(x[0]['strict_direction_reversal'] and not x[3]['strict_direction_reversal']);n+=1
    need(len(x)==9);n+=1
    need(group('synthetic',{'development':mm,'observation':reverse},('A','B','C'),fees,{'development':3,'observation':5},'synthetic')['qualification']=='NOT_EVALUATED');n+=1
    for bad in ({'A':{'0':{'net_log':1}},'B':{}},{'A':{'0':{'net_log':float('nan')}},'B':{'0':{'net_log':1}}},{'A':{'0':{'net_log':None}},'B':{'0':{'net_log':1}}}):
        try:matrix(bad,('A','B'),('0',),logval)
        except (ValueError,TypeError,KeyError):n+=1
        else:raise AssertionError('invalid passed')
    try:group('synthetic',{'development':mm,'observation':reverse},('A','B','C'),fees,{'development':0,'observation':5},'synthetic')
    except ValueError:n+=1
    else:raise AssertionError('invalid common intervals')
    need(chanval({'wealth':1})==0);n+=1
    return n
def main():
    os.umask(0o077);sys.dont_write_bytecode=True
    p=argparse.ArgumentParser();p.add_argument('mode',choices=('controls','generate'));args=p.parse_args()
    n=controls()
    if args.mode=='controls':
        print(json.dumps({'status':'PASS_SYNTHETIC_ONLY','checks':n,'economic_values_output':0,'uploads':0}));return
    need(OUTDIR.is_dir() and not OUTDIR.is_symlink() and stat.S_IMODE(OUTDIR.stat().st_mode)==0o700)
    dst=OUTDIR/'private-comparative-knowledge.json'
    need(not dst.exists())
    c=load_code(CFILE,C_SHA,'existing_coarse')
    a=load_code(AFILE,A_SHA,'existing_chan')
    ds={p:private(c.DAILY/p/'private-summary.json') for p in c.PHASES}
    bs={p:private(c.BTC/p/'private-report.json') for p in c.PHASES}
    cs=private(ROOT/'df-fr-fkd-chan-daily-20261229-private/actual-local/report.private.json',max_bytes=67108864)
    o=build(c,a,ds,bs,cs)
    with dst.open('x',encoding='utf8') as f:
        json.dump(o,f,sort_keys=True,indent=2,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
    need(stat.S_IMODE(dst.stat().st_mode)==0o600)
    print(json.dumps({'status':'LOCAL_DIAGNOSTIC_CREATED_NOT_PUBLISHED','synthetic_checks':n,'fixed_families':3,'fixed_groups':5,'fixed_group_windows':10,'fixed_cost_rows':32,'economic_values_output':0,'derived_hashes_output':0,'market_reruns':0,'uploads':0}))
if __name__=='__main__':
    try:main()
    except Exception:
        print(json.dumps({'status':'HOLD_CONTRACT_OR_LOCAL_IO','economic_values_output':0,'derived_hashes_output':0,'uploads':0}));raise SystemExit(1) from None
