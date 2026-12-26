import pathlib,hashlib
p=pathlib.Path(__file__).parent
raw=(p/"parent.py").read_bytes()
assert hashlib.sha256(raw).hexdigest()=="1c4ff7bfc1e47266d4cb7fe69911c70273e1386ffa6dcdf615709d9d9a038a0b"
s=raw.decode()
patches=[
("def arm(sign):","def arm(sign,arm_name):"),
("self.orders=[];self.fills=[]","self.orders=[];self.order_indices=[];self.fills=[]"),
("self.observed.append({\"index\":i,\"target_size\":f[\"target_side_sizes\"][i]})","self.observed.append({\"index\":i,\"target_size\":f[\"target_side_sizes\"][i]})\n            if i not in f['arms'][arm_name]:return"),
("self.orders.append(o.client_order_id);self.submit_order(o)","self.orders.append(o.client_order_id);self.order_indices.append(i);self.submit_order(o)"),
("for i,oid in enumerate(s.orders):","for i,oid in zip(s.order_indices,s.orders):"),
('return {"side":sign,"rows":rows','return {"side":sign,"arm_name":arm_name,"rows":rows'),
('for sign in f["sides"]:\n        try:outputs.append(arm(sign))\n        except Exception as e:outputs.append({"side":sign,"status":"HOLD_NATIVE_ERROR","error_type":type(e).__name__,"error":str(e)[:150]})','for sign in f["sides"]:\n        for name in f["arms"]:\n            try:outputs.append(arm(sign,name))\n            except Exception as e:outputs.append({"side":sign,"arm_name":name,"status":"HOLD_NATIVE_ERROR","error_type":type(e).__name__,"error":str(e)[:150]})')
]
for a,b in patches:
 assert s.count(a)==1,(a,s.count(a));s=s.replace(a,b)
compile(s,"native.py","exec");(p/"native.py").write_text(s)
print(hashlib.sha256(s.encode()).hexdigest())
