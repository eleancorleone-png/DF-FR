"""Additive C5-R1 source/projection identity and observed fault chronology readback.
Args: new run root, fixed candidate bundle JSON. No candidate import or DB execution.
"""
import pathlib,sys,json,hashlib
def main():
    root=pathlib.Path(sys.argv[1]);bundle=pathlib.Path(sys.argv[2]).read_bytes();n=0
    def ck(x):
        nonlocal n
        assert x;n+=1
    def sha(b):return hashlib.sha256(b).hexdigest()
    def h(v):return sha(json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False).encode('ascii'))
    ck(sha(bundle)=='aca591c5c7cd810bd2e28f399aab51fd9bae6013b5d8a34501c1e919f1809579')
    b=json.loads(bundle);ck(len(b['files'])==12)
    maps={'pool':{},'unknown':{}}
    for k,v in b['files'].items():
        p=root/'source'/k;raw=p.read_bytes()
        ck(not p.is_symlink() and raw==v['content'].encode('utf-8') and len(raw)==v['bytes'] and sha(raw)==v['sha256'])
        maps[k.split('/')[0]][p.name]=v['sha256']
    refs={'pool':'fa7588426406115500df9a1231461ee2faac6b91','unknown':'dcb84cf889bffda877127a62825a36e154de008d'}
    for label in ('pool-final','unknown-waiting','unknown-postcommit','unknown-final'):
        kind=label.split('-')[0]
        for suf in ('','-restored'):
            env=json.loads((root/'feedback'/(label+suf+'.json')).read_bytes());e=env['evidence']
            ck(e['partition']==kind and e['run_id']=='DF-FR-C5-R1-20261228' and e['source_package_sha256']==h(maps[kind]) and e['source_profile_ref']==refs[kind])
    a=json.loads((root/'actual.json').read_bytes());calls=a['calls'];fault_idx=next(i for i,r in enumerate(calls) if r['exit']==71)
    ck(calls[fault_idx-1]['result']['phase']=='UNKNOWN_CANCEL')
    ck(calls[fault_idx+1]['result']['phase']=='PARTIAL_UNKNOWN_REMAINDER')
    ck(calls[fault_idx+2]['result']['status']=='REPLAY_NO_NEW_EFFECT')
    ck(calls[fault_idx+3]['exit']==2)
    ck(calls[fault_idx+4]['result']['status']=='REFUSED_NEW_RISK_UNKNOWN')
    ck(calls[fault_idx+5]['result']['status']=='CONFIRMED_CANCEL_NO_EFFECT')
    ck(calls[fault_idx+6]['result']['phase']=='CONFIRMED_CANCELLED_REMAINDER')
    ck(all(x['finished_utc']<=y['started_utc'] for x,y in zip(calls,calls[1:])))
    print(json.dumps({'status':'PASS_SCOPED_SOURCE_AND_CHRONOLOGY_READBACK','checks':n,'source_files':12,'feedback_source_pins':8,'fault_index_zero_based':fault_idx,'real_orders':0,'no_lifecycle_rerun':True},sort_keys=True))
if __name__=='__main__':
    try:main()
    except Exception as e:
        print(json.dumps({'status':'HOLD','exception_type':type(e).__name__,'line':__import__('traceback').extract_tb(e.__traceback__)[-1].lineno}));sys.exit(2)
