# Controls, all artificial symbols and bars
import ast, hashlib, statistics, resource, sys
def bind_parser(capture_source, parser_source):
    # Only reviewed local source functions; no arbitrary knowledge or wire execution.
    ns={'json':json,'Decimal':Decimal,'InvalidOperation':InvalidOperation}
    t=ast.parse(capture_source); keep=[]
    for node in t.body:
        if isinstance(node,ast.Assign) and any(isinstance(x,ast.Name) and x.id=='ERRORS' for x in node.targets):keep.append(node)
        if isinstance(node,(ast.FunctionDef,ast.ClassDef)) and node.name in ('ContractError','need','safe_json'):keep.append(node)
    exec(compile(ast.Module(body=keep,type_ignores=[]),'<pinned-safe-json>','exec'),ns)
    exec(compile(parser_source,'<pinned-parameterized-parser>','exec'),ns)
    return ns['validate'],ns['safe_json']
def test(source_capture,source_parser):
    parser,safe=bind_parser(source_capture,source_parser)
    base_t=1_700_000_040_000
    def item(j, product='SPOT', quote='TESTQ'):
        r={'symbol':f'FIX{j:04d}{quote}','baseAsset':f'FIX{j:04d}','quoteAsset':quote,'status':'TRADING','isSpotTradingAllowed':True,'marginAsset':quote,'contractType':'PERPETUAL',
           'filters':[{'filterType':'PRICE_FILTER','tickSize':'0.1'},{'filterType':'LOT_SIZE','stepSize':'0.01'}]}
        return r
    def wrapper(i,t=base_t,closed=True,st=1):
        z={'e':'kline','E':t+60000,'s':i.symbol,'k':{'s':i.symbol,'t':t,'T':t+59999,'i':'1m','x':closed,'o':'1','h':'2','l':'1','c':'2','v':'3','q':'4'}}
        if i.route[0]=='UM':z['st']=st
        return json.dumps({'stream':i.stream,'data':z})
    checks=0
    def ck(ok):
        nonlocal checks
        need(ok,'CONTROL');checks+=1
    s=item(1); um=item(1); cm={**item(1),'contractStatus':'TRADING','contractSize':100,'marginAsset':'FIX0001'}
    opt={**item(2),'status':'TRADING','expiryDate':base_t+60_000,'unit':1,'strikePrice':'100','side':'CALL','underlying':'FIX0001'}
    c=catalog('SPOT',[s],base_t)+catalog('UM',[um],base_t)+catalog('CM',[cm],base_t)+catalog('OPTION',[opt],base_t)+catalog('MARGIN',[s],base_t)
    ck(len(set(i.key for i in c))==5 and [i.eligible for i in c]==[True,True,False,False,False])
    ck(c[2].settlement=='FIX0001' and c[2].multiplier=='100' and c[3].strike=='100')
    ck(c[4].borrow=='UNKNOWN')
    ck(not catalog('SPOT',[{**s,'symbol':'测试','baseAsset':'测试'}],base_t)[0].eligible)
    ck(not catalog('SPOT',[{**s,'baseAsset':'BTC'}],base_t)[0].eligible)
    ck(not catalog('SPOT',[{**s,'filters':[]}],base_t)[0].eligible)
    ck(not catalog('UM',[{**um,'contractType':'CURRENT_QUARTER','deliveryDate':base_t}],base_t)[0].eligible)
    ck(catalog('UM',[{**um,'contractType':'CURRENT_QUARTER','deliveryDate':base_t+1}],base_t)[0].eligible)
    try:catalog('SPOT',[s,s],base_t)
    except ScaleError:ck(True)
    else:ck(False)
    cw=ControlWindow(('SPOT','MARKET_DATA_ONLY'))
    ck(all(cw.allow(1,'CONTROL') for _ in range(4)))
    ck(not cw.allow(1,'CONTROL') and cw.allow(1,'PONG') and not cw.allow(1,'PONG'))
    ck(cw.allow(1_000_000_001,'CONTROL'))
    aw=AttemptWindow(limit=3)
    ck(all(aw.reserve(1) for _ in range(3)) and not aw.reserve(1) and aw.reserve(300_000_000_001))
    shards,deferred=plan(c,1,1);ck(len(shards)==1 and len(deferred)==1)
    # Two separate sources may share symbol text. Cross-stream malformed message
    # holds only identified symbol, unknown envelope holds whole affected shard.
    i,j=catalog('SPOT',[item(1),item(2)],base_t)
    q=Demux(i.route,[i,j],parser,safe);q.begin(1,base_t*1000000,base_t*1000000-1);q.ack([i.stream,j.stream])
    w=wrapper(i);ck(q.accept(w,(base_t+60000)*1000000,2)=='SYNTHETIC_DISPATCHED')
    ck(q.accept(w,(base_t+60000)*1000000,3)=='DUPLICATE')
    ck(q.accept(wrapper(j),(base_t+60000)*1000000,4)=='SYNTHETIC_DISPATCHED')
    ck(q.accept(wrapper(j,closed=False),(base_t+60000)*1000000,5)=='UNCLOSED')
    ck(q.accept(wrapper(i,base_t+120000),(base_t+180000)*1000000,6)=='SYNTHETIC_DISPATCHED')
    ck(q.states[i.stream].gap==1 and q.states[i.stream].index==1 and q.states[j.stream].gap==0)
    q.begin(7,base_t*1000000,base_t*1000000-1);q.ack([i.stream,j.stream])
    ck(q.accept(wrapper(j,base_t+60000),(base_t+120000)*1000000,8)=='SYNTHETIC_DISPATCHED')
    ck(q.states[j.stream].segment_count==2 and q.states[j.stream].index==1)
    bad=json.loads(wrapper(i,base_t+180000));bad['data']['s']=j.symbol
    ck(q.accept(json.dumps(bad),(base_t+240000)*1000000,9)=='SYMBOL_HOLD_CONTRACT')
    ck(q.accept(wrapper(j,base_t+120000),(base_t+180000)*1000000,10)=='SYNTHETIC_DISPATCHED')
    ck(q.accept('{"stream":"alien","data":{}}',0,11)=='SHARD_HOLD_UNBOUND_OR_INVALID')
    u=catalog('UM',[item(3)],base_t)[0]; d=Demux(u.route,[u],parser,safe);d.begin(1,base_t*1000000,base_t*1000000-1);d.ack([u.stream])
    ck(d.accept(wrapper(u,st=2),(base_t+60000)*1000000,2)=='SYMBOL_HOLD_CONTRACT')
    metrics=[]
    for n in (30,100,300):
        rows=catalog('SPOT',[item(j,quote=('TESTQ' if j%2 else 'TESTB')) for j in range(n//2)],base_t)+catalog('UM',[item(j,quote='TESTX') for j in range(n-n//2)],base_t)
        plans,defer=plan(rows,64,n)
        ck(not defer and sum(len(ys) for _,ys in plans)==n and all(len(ys)<=64 for _,ys in plans))
        # Include message serialization and parsing in measurements, 6 bars/symbol.
        tracemalloc.start();wall=time.perf_counter_ns();cpu=time.process_time_ns();nframes=0;lat=[]
        instances=[]
        for route,ys in plans:
            d=Demux(route,ys,parser,safe);d.begin(1,base_t*1000000,base_t*1000000-1);d.ack([x.stream for x in ys]);instances.append((d,ys))
        mono=1
        for minute in range(6):
            for d,ys in instances:
                for x in ys:
                    mono+=1;start=time.perf_counter_ns()
                    a=d.accept(wrapper(x,base_t+minute*60000),(base_t+(minute+1)*60000)*1000000,mono)
                    need(a=='SYNTHETIC_DISPATCHED','LOAD');lat.append(time.perf_counter_ns()-start);nframes+=1
        ck(all(v.closed==6 and v.index==6 for d,_ in instances for v in d.states.values()))
        elapsed=time.perf_counter_ns()-wall; cpu=time.process_time_ns()-cpu;current,peak=tracemalloc.get_traced_memory();tracemalloc.stop()
        metrics.append(dict(symbols=n,shards=len(plans),frames=nframes,wall_ms=round(elapsed/1e6,3),cpu_ms=round(cpu/1e6,3),frames_per_sec=round(nframes/(elapsed/1e9),1),peak_python_traced_bytes=peak,p95_dispatch_us=round(sorted(lat)[int(.95*(len(lat)-1))]/1e3,1),process_peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))
    print(json.dumps({'scope':'SYNTHETIC_ONLY','checks':checks,'metrics':metrics,'capture_sha256':hashlib.sha256(source_capture.encode()).hexdigest(),'parser_sha256':hashlib.sha256(source_parser.encode()).hexdigest(),'actual_connections':0,'actual_subscriptions':0,'actual_market_data':0,'durable_witnesses':0,'actual_economic_evaluations':0,'real_orders':0,'disk_throughput':'NOT_RUN_READ_ONLY','continuity_scope':'IN_MEMORY_ONLY_LAST_LABEL_NOT_DURABLE_JOURNAL'},sort_keys=True))
