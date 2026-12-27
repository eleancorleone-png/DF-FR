"""Fixed independent synthetic generation and exact paired-fast selection only.
No real data, market input, arbitrary strategy source, order routing or worker claim.
"""
from pathlib import Path
import argparse,hashlib,json,runpy,time,resource,os,sys
from fractions import Fraction
from importlib.metadata import version
from collections import Counter
import numpy as np
ROOT=Path(__file__).resolve().parent
PINS={'source/fast.py':'9fc4fa6323b68107b3f6843309183bfb8e4657f1395808e8bd2da8923e08b9d3',
      'source/typed_generator.py':'d42eefe3f81c12aa11217011296ee11f71ef05f08d3ec74f8cb7762c5c79e168',
      'source/fr032_native.py':'c338bef0edba1f0881dca99188b373892e0bbf011765d19ba08a005ade88da61',
      'preregistered-protocol.json':'7260c8fb62cbe40eb5f987b95c6f1cbc5f3b81ac26ca04f60859efd2e1fa2b04',
      'pre-outcome-revision.json':'629233aba66d39decfa1bb712f10cb4e92c40bdac8c6f44c2604e4449e17fc14',
      'prior-fr015-ids.json':'d6f2de3424bc7bc0f13d78c2348701a27ef6dfc36a2556b798f37a199ef8672d'}
def need(x,s):
    if not x:raise ValueError(s)
def enc(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(x):return sha(enc(x))
def save(p,obj):
    with p.open('xb') as f:f.write(enc(obj)+b'\n');f.flush();os.fsync(f.fileno())
def fixed():
    need(version('numpy')=='2.3.5' and version('deap')=='1.4.3','DEPENDENCY_PIN')
    for p,h in PINS.items():need(sha((ROOT/p).read_bytes())==h,'FIXED_SOURCE_PIN')
    F=runpy.run_path(str(ROOT/'source/fast.py'));G=runpy.run_path(str(ROOT/'source/typed_generator.py'))
    return F,G
def make_scenes(F):
    result={}
    for name,seed,offset in [('generate',50103,0),('dev-reversal',50101,13),('dev-alternating',50102,-11),('stress-repeated-jump',50100,19)]:
        r=F['rows'](seed,120).copy()
        if name=='stress-repeated-jump':
            shift=np.array([0 if i<30 else -25 if i<45 else 15 if i<90 else -10 for i in range(120)],dtype=np.int64)
            c=r[:,6]+offset+shift;o=np.r_[c[0],c[:-1]];r[:,3]=o;r[:,4]=np.maximum(o,c)+1;r[:,5]=np.minimum(o,c)-1;r[:,6]=c
        else:r[:,3:7]+=offset
        t=F['START']+np.arange(120)*60000
        need(r.shape==(120,8) and np.array_equal(r[:,:3],np.column_stack((t,t+59999,t+60000))) and
             np.all((r[:,3]>=900)&(r[:,3]<=1100)&(r[:,6]>=900)&(r[:,6]<=1100)) and
             np.all(r[:,5]<=np.minimum(r[:,3],r[:,6])) and np.all(r[:,4]>=np.maximum(r[:,3],r[:,6])) and
             np.array_equal(r[1:,3],r[:-1,6]) and np.all(r[:,7]==3125),'FIXED_SCENE_DOMAIN')
        result[name]=r
    need(len({digest(r.tolist()) for r in result.values()})==4,'DUPLICATE_SCENE')
    return result
def seq_for(F,G,ast,rows):
    a=rows.tolist();ff,_=G['features'](a);seq=G['signals'](ast,ff)
    raw=F['signals'](ast,rows[:,6][None,:],rows[:,3][None,:])[0]
    need(raw.tolist()==[-1 if v is None else int(v) for v in seq],'TYPED_SIGNAL_DIFFERENTIAL')
    need(seq[:5]==[None]*5 and all(type(v) is bool for v in seq[5:]),'SIGNAL_DOMAIN')
    return seq
def controls(F,G,scenes):
    ast=['gt',['term','n','delta1'],['term','n','0']]
    observed={}
    for name,r in scenes.items():
        seq=seq_for(F,G,ast,r);observed[name]={'rows_sha256':digest(r.tolist()),'open_close_min':int(np.min(r[:,[3,6]])),'open_close_max':int(np.max(r[:,[3,6]])),'distinct_closes':len(set(r[:,6].tolist())),'positive_control_true':sum(v is True for v in seq)}
    r=scenes['dev-reversal'];alt=r.copy()
    # Change later OHLC within the permitted domain; check prior signal prefix only.
    alt[60:,3:7]+=1
    need(seq_for(F,G,ast,r)[:60]==seq_for(F,G,ast,alt)[:60],'FUTURE_PREFIX')
    st=F['state'](1);x=F['step'](st,r[:1,6],np.array([-1],dtype=np.int8))[0].tolist()
    need(x==[-1,0,0,10**13,0,0,0,0,0,0,0,0,10**13,0],'WARMUP_LEDGER')
    try:G['validate_ast'](['evil'])
    except ValueError:pass
    else:raise ValueError('BAD_AST_ACCEPTED')
    return {'status':'PASS_FIXED_PRE_GENERATION_CONTROLS','scenes':observed,'source_pins':PINS,
            'numpy':version('numpy'),'deap':version('deap'),'generated_candidates':0,'native_cases':0,
            'checks':['four distinct scene digests/domain/clock','typed exact signals positive control','future suffix prior prefix','warmup 14 fields','bad AST refused']}
def fast_case(F,r,seq):
    st=F['state'](1);ledger=[]
    for i,v in enumerate(seq):
        s=np.array([-1 if v is None else int(v)],dtype=np.int8)
        ledger.append(F['step'](st,r[i:i+1,6],s)[0].tolist())
    peak=10**13;dd=Fraction(0)
    for x,c in zip(ledger,r[:,6].tolist()):
        equity=x[12]+x[13]*c*100000;peak=max(peak,equity);dd=max(dd,Fraction(peak-equity,peak))
    last=ledger[-1];equity=last[12]+last[13]*int(r[-1,6])*100000
    result={'rows':len(ledger),'ledger_sha256':digest(ledger),'return_exact':str(Fraction(equity-10**13,10**13)),
            'max_drawdown_exact':str(dd),'final_marked_equity8':equity,'final_cash8':last[12],'residual_base_lot':last[13],
            'order_count':sum(x[2]!=0 for x in ledger),'positive_fills':sum(x[6]>0 for x in ledger),
            'zero_fill_orders':sum(x[2]!=0 and x[6]==0 for x in ledger),
            'partial_orders':sum(x[6]>0 and x[9]>0 for x in ledger),'fee8':sum(x[8] for x in ledger)}
    return result,ledger
def prepare(F,G,scenes):
    t=time.monotonic();gen=G['execute'](scenes['generate'].tolist())
    need(len(gen['attempts'])==48 and gen['seed']==7327,'GENERATION_COUNT')
    dev=['dev-reversal','dev-alternating'];results=[];seen={};seqs={};ledgers={}
    prior=set(json.loads((ROOT/'prior-fr015-ids.json').read_bytes())['accepted_ids'])
    cash={}
    for name in dev:
        summary,_=fast_case(F,scenes[name],[None]*5+[False]*115)
        need(summary['return_exact']=='0' and summary['max_drawdown_exact']=='0' and summary['order_count']==0,'CASH_CONTROL')
        cash[name]=summary
    for a in gen['attempts']:
        row={'attempt':a['attempt'],'generation_outcome':a['outcome']}
        if a['outcome']!='ACCEPTED':
            row.update(status='GENERATION_'+a['outcome'],reason=a.get('reason'));results.append(row);continue
        cid=a['id'];row['id']=cid;row['ast']=a['ast'];row['prior_FR015_structure']=cid in prior
        try:
            seq={name:seq_for(F,G,a['ast'],scenes[name]) for name in dev}
            row['signal_sha256']={name:digest(v) for name,v in seq.items()}
            row['dynamic']={name:True in v and False in v for name,v in seq.items()}
            key=digest([seq[name] for name in dev]);row['behavior_sha256']=key
            if key in seen:row.update(status='BEHAVIOR_DUPLICATE',representative=seen[key]);results.append(row);continue
            seen[key]=cid
            if not any(row['dynamic'].values()):row.update(status='NON_DYNAMIC',reason='NO_MIXED_BOOLEAN_BEHAVIOR_IN_ANY_DEV');results.append(row);continue
            seqs[cid]=seq;ledgers[cid]={};row['dev']={}
            for name in dev:
                try:summary,ledger=fast_case(F,scenes[name],seq[name]);row['dev'][name]={'status':'SCOPED_FAST_OK',**summary};ledgers[cid][name]=ledger
                except Exception as e:row['dev'][name]={'status':'HOLD','reason':type(e).__name__+':'+str(e)[:120]}
            if any(v['status']!='SCOPED_FAST_OK' for v in row['dev'].values()):row['status']='FAST_HOLD'
            else:
                worst=min(Fraction(v['return_exact']) for v in row['dev'].values());dd=max(Fraction(v['max_drawdown_exact']) for v in row['dev'].values());score=worst-dd
                row.update(status='SCORED',worst_return_exact=str(worst),max_drawdown_exact=str(dd),score_exact=str(score),
                           nominee_eligible=worst>0 and score>0)
        except Exception as e:row.update(status='SIGNAL_OR_FAST_HOLD',reason=type(e).__name__+':'+str(e)[:120])
        results.append(row)
    dynamic=[r for r in results if r.get('id') in seqs]
    eligible=[r for r in dynamic if r.get('nominee_eligible') is True]
    champion=max(eligible,key=lambda r:(Fraction(r['score_exact']),-r['attempt'])) if eligible else None
    audit=dynamic[0] if dynamic else None
    nominees=[]
    for r in (champion,audit):
        if r and r['id'] not in [v['id'] for v in nominees]:nominees.append(r)
    native=[]
    for n in nominees:
        cid=n['id'];ast=n['ast']
        for name in dev+['stress-repeated-jump']:
            r=scenes[name]
            try:
                seq=seqs[cid][name] if name in dev else seq_for(F,G,ast,r)
                ledger=ledgers[cid].get(name) if name in dev else None
                if name not in dev:summary,ledger=fast_case(F,r,seq);n['stress_fast']={'status':'SCOPED_FAST_OK',**summary}
                case={'scene':name,'candidate':cid,'ast':ast,'rows_sha':digest(r.tolist()),'signal_sha':digest(seq),'signals':seq}
                case['case_id']=digest({k:case[k] for k in ('scene','candidate','rows_sha','signal_sha')})
                native.append({'case':case,'rows':r.tolist(),'fast_ledger':ledger,'fast_ledger_sha256':digest(ledger) if ledger is not None else None})
            except Exception as e:n.setdefault('native_preparation_holds',[]).append({'scene':name,'reason':type(e).__name__+':'+str(e)[:120]})
    need(len(nominees)<=2 and len(native)<=6,'NATIVE_BUDGET')
    scored_rows=sum(v['rows'] for r in results for v in r.get('dev',{}).values() if v['status']=='SCOPED_FAST_OK')
    return {'status':'SCOPED_SYNTHETIC_FAST_PREPARATION_NOT_NATIVE','scope':'SYNTHETIC_EXPLORATORY_ONLY','source_pins':PINS,
            'generation':gen,'outcomes':results,'outcome_counts':dict(Counter(r['status'] for r in results)),
            'cash_controls':cash,'champion':champion['id'] if champion else None,'audit_candidate':audit['id'] if audit else None,
            'nominee_ids':[r['id'] for r in nominees],'native_cases':native,'native_status':'NOT_RUN',
            'resource':{'elapsed_seconds':time.monotonic()-t,'peak_RSS_KiB':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'actual_scored_dev_rows':scored_rows,'cash_rows':240},
            'real_market_data':False,'real_orders':0,'esa_granted':False,'no_frozen_oos_read':True}
def main():
    p=argparse.ArgumentParser();p.add_argument('action',choices=('control','prepare'));p.add_argument('output',type=Path);p.add_argument('--control-pin');p.add_argument('--control-receipt',type=Path)
    a=p.parse_args()
    need(not a.output.exists(),'NO_OVERWRITE')
    F,G=fixed();scenes=make_scenes(F)
    if a.action=='control':out=controls(F,G,scenes)
    else:
        need(a.control_receipt is not None and isinstance(a.control_pin,str) and sha(a.control_receipt.read_bytes())==a.control_pin,'PRECONTROL_PIN')
        ctrl=json.loads(a.control_receipt.read_bytes());need(ctrl['status']=='PASS_FIXED_PRE_GENERATION_CONTROLS' and ctrl['source_pins']==PINS and
            all(ctrl['scenes'][n]['rows_sha256']==digest(r.tolist()) for n,r in scenes.items()),'PRECONTROL_SCOPE')
        try:out=prepare(F,G,scenes)
        except Exception as e:out={'status':'HOLD_SYNTHETIC_FAST_RUN','reason':type(e).__name__+':'+str(e)[:250],'source_pins':PINS,'native_status':'NOT_RUN','real_orders':0,'real_market_data':False}
    save(a.output,out)
    print(json.dumps({'status':out['status'],'sha256':sha(a.output.read_bytes()),'native_count':len(out.get('native_cases',[]))},sort_keys=True))
    return 0 if out['status'].startswith(('PASS_','SCOPED_')) else 2
if __name__=='__main__':raise SystemExit(main())
