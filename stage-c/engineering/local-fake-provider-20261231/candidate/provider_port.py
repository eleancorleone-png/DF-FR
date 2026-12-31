"""Injected local fake ACK-only provider. No endpoint, signer, credential, matcher, economic authority or external dispatch."""
import spot_offline as S
from df_fr_c.mock_contract import sha,need
def attempt(o,revision):
    return {'scope':'SYNTHETIC_LOCAL_PROVIDER_SEND_ATTEMPT_ONLY','intent_id':o['intent']['intent_id'],'descriptor_sha':sha(S.prepare(o)),
            'client_id':S.client(o),'control_revision':revision,'external_dispatch_allowed':False}
def receipt(o,a):
    # Exact deterministic documented-shape ACK fixture from vetted inert descriptor; no market or fill inference.
    expected=attempt(o,a['control_revision']);need(a==expected,'PROVIDER_ATTEMPT_BINDING')
    f=S.prepare(o)['fields'];tick=o['intent']['target']['tick']
    raw={'subscriptionId':S.SUB,'event':{'e':'executionReport','E':102,'s':f['symbol'],'c':a['client_id'],'S':f['side'],'o':f['type'],'f':f['timeInForce'],'q':f['quantity'],'p':f['price'],'P':'0','F':'0','g':-1,'C':'','x':'NEW','X':'NEW','r':'NONE','i':100+tick,'l':'0','z':'0','L':'0','n':'0','N':None,'T':101,'t':-1,'I':9000+tick,'w':False,'m':False,'M':False,'O':100,'Z':'0','Y':'0','Q':'0','V':'NONE'}}
    return {'scope':'INJECTED_LOCAL_FAKE_ACK_ONLY','attempt_sha':sha(a),'raw':raw,'real_orders':0,'external_dispatches':0}
