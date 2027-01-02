import window as W,json,copy
F=W.F; n=0
def ck(x):
 global n
 assert x;n+=1
def bad(fn):
 try:fn()
 except (ValueError,TypeError,KeyError):ck(True)
 else:raise AssertionError('unexpected pass')
def strict(raw):
 def pairs(p):
  d={}
  for k,v in p:
   if k in d:raise ValueError('duplicate')
   d[k]=v
  return d
 return json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda _: (_ for _ in ()).throw(ValueError('constant')))
t=1701234567890; symbol='SYNALTUSDT'; boot='fixture-boot'; clock='fixture-clock'; cid='fixture-contract'
def mark(e,nb,w,i):return {'scope':F.SCOPE,'symbol':symbol,'contract_id':cid,'boot':boot,'clock':clock,'segment':'fixture','event_ms':e,'next_boundary_ms':nb,'witness_ns':w,'fact_id':i}
p=F._history_plan(symbol,cid,boot,clock,mark(t-3000,t,1001,'before'),mark(t+18000,t+7200000,2002,'after'),'fresh-fixture','claim','source',symbol.lower()+'@markPrice')
z=W.plan(p,prior_scope='prior-fixture',prior_symbol='SYNOLDUSDT'); start=z['earliest_request_ns']; exp=z['expires_ns']
x={'symbol':symbol,'fundingTime':t,'fundingRate':'-0.00001','markPrice':'10.0','rateType':'Regular'}
def parse(raw=None,d=None,**kwargs):
 raw=raw if raw is not None else json.dumps([x] if d is None else d).encode()
 r={'scope':W.SCOPE,'plan_id':z['plan_id'],'boot':boot,'clock':clock,'requested_url':z['url'],'final_url':z['url'],'status':200,'complete':True,'request_start_ns':start,'receive_ns':start+W.MAX_RX,'witness_ns':start+W.MAX_RX+1,'raw_sha256':F.raw_digest(raw)};r.update(kwargs)
 return W.parse(p,z,r,raw,strict)
ck(parse()['actual_funding_payment']=='UNKNOWN');ck(parse(d=[dict(x,fundingRate='-0')])['net'] is None);ck(parse(request_start_ns=exp-2,receive_ns=exp-2,witness_ns=exp-1)['position_at_boundary']=='UNKNOWN')
bad(lambda:parse(request_start_ns=exp-2,receive_ns=exp-2,witness_ns=exp));bad(lambda:parse(receive_ns=start+W.MAX_RX+1,witness_ns=start+W.MAX_RX+2));bad(lambda:parse(witness_ns=start+W.MAX_RX));bad(lambda:parse(clock='other'));bad(lambda:parse(d=[dict(x,fundingTime=t-W.PAD_MS)]));bad(lambda:parse(d=[dict(x,fundingTime=t+W.PAD_MS)]));bad(lambda:parse(d=[dict(x,markPrice='1000000000001')]));bad(lambda:parse(d=[dict(x,fundingRate='-1')]));bad(lambda:parse(raw=json.dumps([x]).replace('"Regular"','"Regular", "rateType":"Regular"').encode()));bad(lambda:parse(d=[x],complete=1));bad(lambda:parse(d=[x],status=True));bad(lambda:W.validate(p,dict(z,boundary_ms=t+1)));bad(lambda:W.plan(p,prior_scope=p['source_scope_id'],prior_symbol='SYNOLDUSDT'));bad(lambda:W.plan(p,prior_scope='older',prior_symbol=symbol))
# Pure candidate cannot reserve a host attempt: repeated parsing is deterministic only.
ck(parse()==parse());ck(z['actual_admission']==W.HOLD and z['requests_reserved']==1 and z['retries']==0)
print('INDEPENDENT_WINDOWED_PASS',n,'NETWORK=0 ORDERS=0')
