from pathlib import Path
import json,hashlib
p=Path('sync_contract.py')
s=p.read_text()
assert hashlib.sha256(s.encode()).hexdigest()=='088fab886b943dcd7ce8c5a83e9166a56b5ec7b73755b3820d690a51dc0cf410'
raw=Path('df-fr-w4-post3-readonly-20261228T000956Z.json').read_bytes()
assert hashlib.sha256(raw).hexdigest()=='94733acda6524a47496529e4b0cf75ba86b66a6f69b587f2a3df324380fd46a8'
r=json.loads(raw)
content={'profile':'FIXED_W4_POST3_COMPLETED_LOCAL_ONLY','scope':r['scope'],'domains':r['domains'],'sources':{k:{a:b for a,b in v.items() if a!='read_at'} for k,v in r['sources'].items()},'task_history':r['task_history']}
d=lambda x:hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()).hexdigest()
pin=hashlib.sha256((':'.join(['0.5.14.post3','021593d1299ec21009fcdfa8d8e2733721bd943b3c6b5f578c8fa91924ba165b','1dec1c6938e008b8e57adba661402f569741b65de53c41cc06eface6cc66efb8','115468a24d0b0a58a4cfdbcf91016b920f63a8b5','e59c66ef141233d5f340f63768993a9b7e5204c6cc605990974e0f4f03dc2df3',d(content)])).encode()).hexdigest()
lineage=hashlib.sha256(('df-fr-owner-w4-post3-completed:'+pin).encode()).hexdigest()
addition=f'''
# Separate exact completed W4 profile. Source consistency pin, not authentication.
VERSION_POST3_LOCAL='df-fr/owner-research-display-sync/v0.5'
POST3_RUNTIME='0.5.14.post3'
POST3_PROFILE='FIXED_W4_POST3_COMPLETED_LOCAL_ONLY'
POST3_SOURCE_PIN={pin!r}
POST3_LINEAGE={lineage!r}
POST3_CONTENT_SHA={d(content)!r}
POST3_KEYS={{'catalog','registry','scope','tasks','ura-reference','worker'}}
def validate_post3_content(c):
    require(exact(c,{{'profile','scope','domains','sources','task_history'}}) and c['profile']==POST3_PROFILE and digest(c)==POST3_CONTENT_SHA)
    return c
def check_post3_times(e):
    times=e['source_times']; require(exact(times,POST3_KEYS))
    t=stamp(e['source_read_at'])
    require(all(stamp(x)==t for k,x in times.items() if k!='ura-reference'))
    require(all(x==e['source_read_at'] for k,x in times.items() if k!='ura-reference'))
    require(0<=stamp(times['ura-reference'])-t<=5000)
    return max(stamp(x) for x in times.values())
def from_post3_projection(raw,lineage,epoch,revision):
    require(isinstance(raw,bytes) and len(raw)<=250000 and lineage==POST3_LINEAGE and epoch==1 and revision==1)
    def pairs(v):
        a={{}}
        for k,x in v:
            require(k not in a);a[k]=x
        return a
    p=json.loads(raw,object_pairs_hook=pairs)
    require(exact(p,{{'domains','next_cursor','read_at','runtime_version','scope','sources','task_history','version'}}) and p['runtime_version']==POST3_RUNTIME and p['version']==SOURCE_VERSION and p['next_cursor'] is None and exact(p['sources'],POST3_KEYS))
    times={{k:x['read_at'] for k,x in p['sources'].items()}}
    content=validate_post3_content({{'profile':POST3_PROFILE,'scope':p['scope'],'domains':p['domains'],'sources':{{k:{{a:b for a,b in v.items() if a!='read_at'}} for k,v in p['sources'].items()}},'task_history':p['task_history']}})
    e={{'contract':VERSION_POST3_LOCAL,'source_version':SOURCE_VERSION,'runtime_version':POST3_RUNTIME,'source_pin':POST3_SOURCE_PIN,'lineage':lineage,'epoch':epoch,'revision':revision,'source_read_at':p['read_at'],'source_times':times,'projection_sha256':sha(raw),'content_sha256':digest(content),'content':content}}
    _check_post3_local(e)
    return e
def _check_post3_local(e):
    require(exact(e,{{'contract','source_version','runtime_version','source_pin','lineage','epoch','revision','source_read_at','source_times','projection_sha256','content_sha256','content'}}))
    require(e['contract']==VERSION_POST3_LOCAL and e['runtime_version']==POST3_RUNTIME and e['source_version']==SOURCE_VERSION and e['source_pin']==POST3_SOURCE_PIN and e['lineage']==POST3_LINEAGE and e['epoch']==1 and type(e['revision']) is int and e['revision']==1 and hex64(e['projection_sha256']))
    require(e['content_sha256']==digest(validate_post3_content(e['content'])))
    check_post3_times(e)
    return POST3_RUNTIME
'''
s=s.replace('def _check_envelope(e):',addition+'\ndef _check_envelope(e):\n    if isinstance(e,dict) and e.get("contract")==VERSION_POST3_LOCAL:return _check_post3_local(e)',1)
s=s.replace("if e['contract']==VERSION_LOCAL:require(received_ms-source_ms<=TTL_MS)","if e['contract'] in (VERSION_LOCAL,VERSION_POST3_LOCAL):require(received_ms-source_ms<=TTL_MS)\n    if e['contract']==VERSION_POST3_LOCAL:require(check_post3_times(e)<=received_ms)",1)
s=s.replace("if e['contract']==VERSION_LOCAL:require(origin=='LOCAL_FIXTURE_ONLY')","if e['contract'] in (VERSION_LOCAL,VERSION_POST3_LOCAL):require(origin=='LOCAL_FIXTURE_ONLY')") # put and view
s=s.replace("if not integer(displayed_ms,0,10**14) or displayed_ms<received:","if e['contract']==VERSION_POST3_LOCAL:require(check_post3_times(e)<=received)\n        if not integer(displayed_ms,0,10**14) or displayed_ms<received:")
Path('sync_post3_candidate.py').write_text(s)
c=Path('local_receiver_cli.py').read_text().replace('import sync_contract as c','import sync_post3_candidate as c').replace('c.LOCAL_LINEAGE','c.POST3_LINEAGE').replace('c.VERSION_LOCAL','c.VERSION_POST3_LOCAL').replace('c.from_local_fixture_projection','c.from_post3_projection').replace("if not 0<=now()-c.stamp(e['source_read_at'])<=c.TTL_MS:","if c.check_post3_times(e)>now() or not 0<=now()-c.stamp(e['source_read_at'])<=c.TTL_MS:")
Path('post3_receiver_cli.py').write_text(c)
js=Path('local_fixture_view.mjs').read_text()
js=js.replace('b8d4cdc92e540c9ad462fe300bee1668866c17aa4dcc5bf24063dc5e8364673b',pin).replace('c1158073c779856ca732a96ff2a06b11510fc54ef7bd27f4e0f1e5c489315477',lineage).replace('FIXED_SYNTHETIC_ADMISSION_LOCAL_FIXTURE_ONLY','FIXED_W4_POST3_COMPLETED_LOCAL_ONLY').replace('df-fr/owner-research-display-sync/v0.4','df-fr/owner-research-display-sync/v0.5').replace('0.5.11.post1','0.5.14.post3').replace('s.revision>=1&&s.revision<=2','s.revision===1').replace('must(await sha(canonical(c))===s.content_sha256);',f"must(await sha(canonical(c))===s.content_sha256&&s.content_sha256==='{d(content)}');").replace('[k,{...x,read_at:s.source_read_at}]','[k,{...x,read_at:s.source_times[k]}]').replace("must(Object.keys(c.domains).length===7","must(Object.keys(s.source_times).sort().join(',')===Object.keys(c.sources).sort().join(',')&&Object.entries(s.source_times).every(([k,t])=>k==='ura-reference'?Date.parse(t)>=v.source_read_ms&&Date.parse(t)-v.source_read_ms<=5000&&Date.parse(t)<=v.received_ms:t===s.source_read_at));\n  must(Object.keys(c.domains).length===7").replace("receipt_status:'PENDING_NO_RECEIPT',result_sha256:null","receipt_status:'VERIFIED_LOCAL_RECEIPT',result_sha256:h.result_sha256").replace("source_id:'local_fixture'","source_id:'local_post3_fixture'").replace("source_pin:PIN,lineage:LINEAGE","source_pin:PIN,lineage:LINEAGE,source_times:s.source_times")
Path('post3_fixture_view.mjs').write_text(js)
print(json.dumps({'pin':pin,'lineage':lineage,'content_sha':d(content),'source_read_at':r['read_at']}))

