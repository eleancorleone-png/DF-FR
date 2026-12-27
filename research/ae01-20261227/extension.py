"""Synthetic-only, fixed-design paired experiment. Python standard library.
Run from this directory. No web, market, account, or trading inputs.
"""
import csv, math, random, statistics as st
from collections import defaultdict
from itertools import product
from pathlib import Path
ROOT=Path(__file__).resolve().parent
SEEDS=range(30000,30128)
def write(name, fields, rows):
    with (ROOT/name).open('w',newline='') as f:
        w=csv.writer(f);w.writerow(fields);w.writerows(rows)
def forgetting():
    rows=[]
    for world,seed in product(['stable','recurring','permanent','gradual','outliers'],SEEDS):
        rng=random.Random(seed)
        eps=[rng.gauss(0,1.5) for _ in range(240)]
        mu=[1.5 if world in ('stable','outliers') else
            1.5*(-1)**(t//40) if world=='recurring' else
            1.5 if t<120 else -1.5
            for t in range(240)]
        if world=='gradual': mu=[1.5-3*min(1,max(0,(t-80)/80)) for t in range(240)]
        y=[m+e+(8 if t%37==13 else 0) if world=='outliers' else m+e for t,(m,e) in enumerate(zip(mu,eps))]
        for mode in ['slow','fast','adaptive']:
            score=0;prev=False;net=loss=0;alarms=switches=0;window=[]
            for t,x in enumerate(y):
                active=score>0.15
                switches+=active!=prev
                net+=active*x-.3*(active!=prev)
                loss+=(score-mu[t])**2
                prev=active
                # Every arm receives exactly the same one post-decision feedback point.
                window.append(x);window=window[-24:]
                if mode=='adaptive' and len(window)==24 and abs(st.mean(window[:12])-st.mean(window[12:]))>1.5:
                    score=st.mean(window[12:]);window=window[12:];alarms+=1
                else:
                    a=.30 if mode=='fast' else .05
                    score=(1-a)*score+a*x
            rows.append([world,seed,mode,round(net,8),round(loss/240,8),switches,alarms])
    write('forgetting.csv','world seed arm net mse switches alarms'.split(),rows)
def dormancy():
    rows=[]
    for world,seed in product(['return','permanent','weak_return','expensive_return'],SEEDS):
        r=random.Random(seed)
        old_pre=[2+r.gauss(0,1.5) for _ in range(20)]
        old_mu={'return':2,'permanent':-2,'weak_return':.3,'expensive_return':2}[world]
        new_mu=1
        # Common noise, equal five validation and forty subsequent observations.
        eps=[r.gauss(0,1.5) for _ in range(45)]
        old=[old_mu+x for x in eps];new=[new_mu+x for x in eps]
        c=.9 if world=='expensive_return' else .05
        for arm in ['delete_new','retain_reset','retain_prior']:
            retained=arm!='delete_new';x=old if retained else new
            prior=st.mean(old_pre) if arm=='retain_prior' else 0
            n=5 if arm=='retain_prior' else 0
            total=sum(x[:5])+n*prior;count=5+n
            # No capital gain during mandatory fresh validation.
            net=-40*c*retained-.1*5;prev=False;active=0;switches=0
            for t in range(5,45):
                use=total/count>0.2
                net+=use*x[t]-.3*(use!=prev)
                active+=use;switches+=use!=prev;prev=use
                total+=x[t];count+=1
            rows.append([world,seed,arm,round(net,8),active,switches,5,40*c*retained])
    write('dormancy.csv','world seed arm net active switches validation holding_cost'.split(),rows)
def summarize():
    out=[]
    for filename,base in [('forgetting.csv','slow'),('dormancy.csv','delete_new')]:
        with (ROOT/filename).open() as f: rows=list(csv.DictReader(f))
        groups=defaultdict(dict)
        for r in rows:groups[(r['world'],r['arm'])][int(r['seed'])]=float(r['net'])
        for (world,arm),vals in groups.items():
            b=groups[(world,base)];d=[v-b[k] for k,v in vals.items()]
            m=st.mean(d);se=st.stdev(d)/math.sqrt(len(d))
            out.append([filename,world,arm,len(d),round(st.mean(vals.values()),3),round(m,3),round(m-1.96*se,3),round(m+1.96*se,3)])
        if filename=='dormancy.csv':
            for world in sorted({w for w,a in groups}):
                a=groups[(world,'retain_prior')];b=groups[(world,'retain_reset')]
                d=[v-b[k] for k,v in a.items()];m=st.mean(d);se=st.stdev(d)/math.sqrt(len(d))
                out.append([filename,world,'prior_minus_reset',len(d),round(st.mean(a.values()),3),round(m,3),round(m-1.96*se,3),round(m+1.96*se,3)])
    write('extension_summary.csv','file world arm n mean_net paired_delta ci_low ci_high'.split(),out)
if __name__=='__main__':
    forgetting();dormancy();summarize()
