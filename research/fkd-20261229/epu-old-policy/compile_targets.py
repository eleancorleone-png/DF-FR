"""EPU fixed historical target compiler; no data acquisition or return parsing/score."""
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
from fractions import Fraction as Q
import json,os,re,argparse
SCHEMA='FKD_EPU_OLD_COMPOSITE_NORMALIZED_V1'
SERIES='OLD_HEADLINE_COMPOSITE'
SLEEVES=['NODUR','HLTH','UTILS','DURBL','MANUF','SHOPS','CASH_ZERO']
NAMES=['HIGH_D_LOW_C','HIGH_C_LOW_D','STATIC_EW6','STATIC_D','STATIC_C','CASH_ZERO']
def canonical(x): return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()
def digest(x): return sha256(canonical(x)).hexdigest()
def need(x,why):
    if not x: raise ValueError(why)
def pin_hash(h): return type(h) is str and re.fullmatch('[0-9a-f]{64}',h) is not None
def months(first,last):
    y,m=divmod(first,100);out=[]
    while y*100+m<=last:
        out.append(y*100+m);m+=1
        if m==13:y+=1;m=1
    return out
DEV=months(199201,200112);OBS=months(200201,201112);INPUT=months(198611,201110)
def parse(o,raw_sha,review_sha):
    need(pin_hash(raw_sha) and pin_hash(review_sha),'PINS')
    need(type(o) is dict and set(o)=={'schema','raw_sha256','review_sha256','series','rows'},'FIELDS')
    need(o['schema']==SCHEMA and o['series']==SERIES and o['raw_sha256']==raw_sha and o['review_sha256']==review_sha,'SOURCE_ID')
    rs=o['rows'];need(type(rs) is list and len(rs)==len(INPUT),'COUNT')
    v=[]
    for row,m in zip(rs,INPUT):
        need(type(row)is list and len(row)==2 and type(row[0])is int and row[0]==m,'DATE')
        z=row[1];need(type(z)is str and re.fullmatch(r'(?:0|[1-9][0-9]{0,11})(?:\.[0-9]{1,16})?',z) is not None,'EXACT_VALUE')
        n=Q(Decimal(z));need(n>=0,'VALUE');v.append(n)
    return v
D=['1/3']*3+['0/1']*4
C=['0/1']*3+['1/3']*3+['0/1']
E=['1/6']*6+['0/1']
Z=['0/1']*6+['1/1']
def compact(rows):
    dd=[];ii=[]
    for w in rows:
        if w not in dd:dd.append(list(w))
        ii.append(dd.index(w))
    return {'dictionary':dd,'indices':ii}
def compile_fixed(o,raw_sha,review_sha):
    v=parse(o,raw_sha,review_sha);n=len(DEV)+len(OBS)
    need(len(v)==n+60,'WARMUP_COUNT')
    high=[]
    for idx in range(60,len(v)):
        prev=sorted(v[idx-60:idx]);median=(prev[29]+prev[30])/2
        high.append(v[idx]>median)
    schedules=[[D if a else C for a in high],[C if a else D for a in high],[E]*n,[D]*n,[C]*n,[Z]*n]
    cs=[{'name':name,'development_targets':compact(rows[:len(DEV)]),'observation_targets':compact(rows[len(DEV):])} for name,rows in zip(NAMES,schedules)]
    return {'schema':'FKD_EPU_FIXED_TARGETS_V1','raw_sha256':raw_sha,'review_sha256':review_sha,'normalized_sha256':digest(o),'development_months':DEV,'observation_months':OBS,'sleeves':SLEEVES,'policies':cs,'state_counts':{'development_high':sum(high[:len(DEV)]),'observation_high':sum(high[len(DEV):]),'development_low':len(DEV)-sum(high[:len(DEV)]),'observation_low':len(OBS)-sum(high[len(DEV):])},'status':'EXPOSED_HISTORICAL_RULE_ONLY'}
def build_development(ctx,panel,targets,expected_target_sha,protocol_sha,expected_context_sha):
    # Pure R5 profile adapter, no data conversion, no scoring. The host independently
    # reviews complete composite source/return panel/context binding before this call.
    from df_fr_runtime import monthly_declared as M
    need(pin_hash(protocol_sha) and M.digest(ctx)==expected_context_sha and digest(targets)==expected_target_sha,'LOCK_PIN')
    need(ctx['development_months']==DEV and ctx['observation_months']==OBS and ctx['source']['sleeves']==SLEEVES and ctx['source']['cash_sleeve']=='CASH_ZERO' and ctx['source']['data_mode']=='EXPOSED_HISTORICAL_REVIEWED','R5_CONTEXT')
    need(ctx['fee_bp']==[0,25] and ctx['primary_fee_bp']==25 and targets['schema']=='FKD_EPU_FIXED_TARGETS_V1' and targets['development_months']==DEV and targets['observation_months']==OBS and targets['sleeves']==SLEEVES and [v['name'] for v in targets['policies']]==NAMES,'TARGET_CONTRACT')
    cs=[]
    for row in targets['policies']:
        name=row['name'];body={'mechanism_sha256':M.digest({'protocol_sha256':protocol_sha,'target_lock_sha256':expected_target_sha,'policy':name}), 'role':'CASH_REFERENCE' if name=='CASH_ZERO' else 'BASELINE','parent_id':None,'development_targets':row['development_targets'],'observation_targets':row['observation_targets']}
        cs.append({'id':M.candidate_id(body,ctx),'body':body})
    ids=[x['id'] for x in cs]
    p={'family':M.FAMILY,'role':'development','research_id':'FKD_EPU_OLD','context':ctx,'panel':panel,'candidates':cs,'arms':[{'name':'FULL_LABEL_AUDIT','candidate_ids':ids}],'observation_policy':{'mode':'PREDECLARED_IDS_NOT_OUTCOME_SELECTION','ids':ids,'reference_ids':[]}}
    return M.validate_dev(p)
def main():
    p=argparse.ArgumentParser()
    p.add_argument('normalized',type=Path);p.add_argument('--normalized-sha',required=True);p.add_argument('--raw-sha',required=True);p.add_argument('--review-sha',required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();os.umask(0o077)
    need(a.normalized.is_file() and not a.normalized.is_symlink() and (a.normalized.stat().st_mode&0o777)==0o600 and a.normalized.stat().st_size<=131072,'PRIVATE_INPUT')
    b=a.normalized.read_bytes();need(pin_hash(a.normalized_sha) and sha256(b).hexdigest()==a.normalized_sha,'INPUT_HASH')
    o=json.loads(b);need(canonical(o)==b,'CANONICAL_INPUT')
    z=compile_fixed(o,a.raw_sha,a.review_sha);raw=canonical(z)
    fd=os.open(a.output,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,'wb')as f:f.write(raw);f.flush();os.fsync(f.fileno())
    need(a.output.read_bytes()==raw,'OUTPUT_READBACK')
    print(json.dumps({'status':'TARGET_RULE_LOCK_ONLY','sha256':sha256(raw).hexdigest(),'candidates':len(z['policies']),'months':len(DEV)+len(OBS),'no_return_read':True}))
if __name__=='__main__':main()
