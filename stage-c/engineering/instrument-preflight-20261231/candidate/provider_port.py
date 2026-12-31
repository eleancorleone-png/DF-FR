"""Injected local fake ACK-only provider. No endpoint, signer, credential, matcher, economic authority or external dispatch."""
import spot_offline as S
from df_fr_c.mock_contract import sha,need
def attempt(o,revision,preflight_sha):
    return {'scope':'SYNTHETIC_LOCAL_PROVIDER_SEND_ATTEMPT_ONLY','intent_id':o['intent']['intent_id'],'descriptor_sha':sha(S.prepare(o)),
            'client_id':S.client(o),'preflight_sha':preflight_sha,'control_revision':revision,'external_dispatch_allowed':False}
def receipt(o,a):
    # Exact deterministic documented-shape ACK fixture from vetted inert descriptor; no market or fill inference.
    expected=attempt(o,a['control_revision'],a['preflight_sha']);need(a==expected,'PROVIDER_ATTEMPT_BINDING')
    f=S.prepare(o)['fields'];tick=o['intent']['target']['tick']
    raw={'subscriptionId':S.SUB,'event':{'e':'executionReport','E':102,'s':f['symbol'],'c':a['client_id'],'S':f['side'],'o':f['type'],'f':f['timeInForce'],'q':f['quantity'],'p':f['price'],'P':'0','F':'0','g':-1,'C':'','x':'NEW','X':'NEW','r':'NONE','i':100+tick,'l':'0','z':'0','L':'0','n':'0','N':None,'T':101,'t':-1,'I':9000+tick,'w':False,'m':False,'M':False,'O':100,'Z':'0','Y':'0','Q':'0','V':'NONE'}}
    return {'scope':'INJECTED_LOCAL_FAKE_ACK_ONLY','attempt_sha':sha(a),'raw':raw,'real_orders':0,'external_dispatches':0}

def cancel_descriptor(o):
    need(o['order_id'] is not None,'CANCEL_BOUND_ORDER_REQUIRED')
    return {'scope':'OFFLINE_SYNTHETIC_CANCEL_PARAMETER_PREPARATION_ONLY','dispatch_allowed':False,
            'fields':{'symbol':S.SYMBOL,'orderId':int(o['order_id'][1:]),'origClientOrderId':S.client(o),'newClientOrderId':S.cancel_client(o)}}
def cancel_attempt(o,revision):
    d=cancel_descriptor(o)
    return {'scope':'SYNTHETIC_LOCAL_PROVIDER_CANCEL_ATTEMPT_ONLY','intent_id':o['intent']['intent_id'],
            'cancel_attempt_id':sha({'intent_id':o['intent']['intent_id'],'descriptor':d}),
            'descriptor':d,'descriptor_sha':sha(d),'control_revision':revision,'risk_reduction_only':True,'external_dispatch_allowed':False}
def cancel_receipt(a):
    return {'scope':'INJECTED_LOCAL_FAKE_CANCEL_COMMAND_RECEIPT_ONLY','attempt_sha':sha(a),
            'cancel_attempt_id':a['cancel_attempt_id'],'descriptor_sha':a['descriptor_sha'],
            'definitive_order_status':'NOT_OBSERVED','economic_effect':'NONE','real_orders':0,'external_dispatches':0}
def bound_cancel(raw,a):
    d=a['descriptor']['fields'];e=raw['event']
    need(e['s']==d['symbol'] and e['i']==d['orderId'] and e['C']==d['origClientOrderId'] and e['c']==d['newClientOrderId'],'CANCEL_REPORT_COMMAND_BINDING_HOLD')
