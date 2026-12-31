"""Mock official API with actual shared-directory and validation functions.
No source file, credentials, or network access; immutable synthetic local files only."""
import runtime as r, tempfile, types, json, os
from pathlib import Path
from decimal import Decimal
checks=0
def ok(x):
    global checks
    assert x;checks+=1
def rejected(f):
    try:f()
    except (ValueError,FileExistsError):ok(True)
    else:raise AssertionError("expected rejection")
with tempfile.TemporaryDirectory() as tp:
    root=Path(tp);r.R=root
    rows=[]
    for i in range(80):
        q=f'T{i:03}'
        rows.append({'symbol':q+'USDT','baseAsset':q,'quoteAsset':'USDT','status':'TRADING','isSpotTradingAllowed':True,'filters':[
            {'filterType':'PRICE_FILTER','tickSize':'0.01'},{'filterType':'LOT_SIZE','stepSize':'0.01','minQty':'1','maxQty':'10'},{'filterType':'MIN_NOTIONAL','minNotional':'1'}]})
    raw=json.dumps({'symbols':rows}).encode()
    # Reuse actual pinned pure catalog logic (no private reads or module side effect).
    import importlib.util,sys
    file=Path.home()/'df-fr-market-scale-native-20261230-synthetic/scale.py'
    ok(r.sha(file)=='0c11a43b8b7ab80118bae052a3b12e3a2425eab88c6e4fb88039eadb4f0dba35')
    sp=importlib.util.spec_from_file_location('mock_catalog_fixed',file);s=importlib.util.module_from_spec(sp);sys.modules[sp.name]=s;sp.loader.exec_module(s)
    p=types.SimpleNamespace(decval=Decimal)
    m=types.SimpleNamespace(safe_dir=lambda d:None,modules=lambda:(p,None,s,None,None,types.SimpleNamespace(parse=json.loads)),boot=lambda:'synthetic',remaining=lambda cfg:7100*10**9)
    m.private=lambda f:json.loads(f.read_bytes());m.private_bytes=lambda f:f.read_bytes()
    def save(f,obj):
        fd=os.open(f,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
        with os.fdopen(fd,'wb') as out:out.write(obj if type(obj)is bytes else json.dumps(obj).encode())
    m.save=save
    gets=[]
    def fetch(parser):gets.append(True);return raw
    m.fetch_once=fetch
    r.auth=lambda m,s:{'scope':s,'synthetic':True}
    r.physical_free=lambda:75*1024**3
    r.size_bound=lambda m:100
    current_exclusion={'T000','T031'}
    r.exclusion=lambda m,p:set(current_exclusion)
    m.save(root/'directory-authorized.json',r.auth(m,r.DIRECTORY_SCOPE))
    result=r.directory(m)
    ok(result['status']=='PASS_DUAL30_DIRECTORY_PRELOCK_ONLY' and result['selected']==60 and result['eligible_count']==78)
    ok(len(gets)==1)
    cfg=r.validate_shared(m,before_reservation=True)
    ok(len(cfg['shards'])==2)
    pair={q[:-4] for z in cfg['shards'] for q in z['symbols']}
    ok(len(pair)==60 and pair.isdisjoint(current_exclusion))
    rejected(lambda:r.directory(m));ok(len(gets)==1)
    current_exclusion.update(pair)
    ok(r.validate_shared(m,before_reservation=False)==cfg)
    rejected(lambda:r.validate_shared(m,before_reservation=True))
    current_exclusion.add('UNRELATED')
    rejected(lambda:r.validate_shared(m,before_reservation=False))
    current_exclusion.remove('UNRELATED')
    current_exclusion.remove(next(iter(pair)))
    rejected(lambda:r.validate_shared(m,before_reservation=False))
    current_exclusion.update(pair)
    m.remaining=lambda cfg:5419*10**9
    rejected(lambda:r.validate_shared(m,before_reservation=False))
    m.remaining=lambda cfg:5420*10**9
    ok(r.validate_shared(m,before_reservation=False)==cfg)
    (root/'directory-attempt.json').write_text(json.dumps({'requests_reserved':True,'scope':r.DIRECTORY_SCOPE}))
    rejected(lambda:r.validate_shared(m,before_reservation=False))
    (root/'directory-attempt.json').write_text(json.dumps({'requests_reserved':1,'scope':r.DIRECTORY_SCOPE}))
    (root/'metadata.private.json').write_bytes(raw+b' ')
    rejected(lambda:r.validate_shared(m,before_reservation=False))
    ok(len(gets)==1)
print({'status':'PASS_MOCKED_SINGLE_DIRECTORY_SHARED_PLAN','checks':checks,'mock_gets':1,'network_requests':0,'real_orders':0})
