"""Actual local HTTP route, HTML form-generated commands and actual worker acknowledgement."""
import importlib.util,json,threading,time,urllib.request,urllib.error,urllib.parse,hashlib
from html.parser import HTMLParser
from pathlib import Path
P=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location("console",P/"local-owner-console.py");M=importlib.util.module_from_spec(s);s.loader.exec_module(M)
p=P/"console-live-private.sqlite";assert not p.exists();app=M.App(p);server=M.server(app);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
base=f"http://127.0.0.1:{server.server_port}"
cookie="df_fr_test_session="+app.session
def req(path,form=None,auth=True,accept="application/json"):
 h={"Accept":accept}
 if auth:h["Cookie"]=cookie
 body=urllib.parse.urlencode(form).encode() if form is not None else None
 if body:h["Content-Type"]="application/x-www-form-urlencoded"
 try:
  with urllib.request.urlopen(urllib.request.Request(base+path,data=body,headers=h),timeout=5) as r:return r.status,r.read()
 except urllib.error.HTTPError as e:return e.code,e.read()
def status():
 code,b=req("/api/status");assert code==200;return json.loads(b)
def wait(j,s,minimum=0):
 end=time.monotonic()+10
 while time.monotonic()<end:
  r=status()[j]
  if r["status"]==s and r["committed"]>=minimum:return r
  time.sleep(.015)
 raise TimeoutError((j,s,status()[j]))
class Forms(HTMLParser):
 def __init__(self):super().__init__();self.forms=[];self.current=None;self.sections=0
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  if tag=="section":self.sections+=1
  if tag=="form":self.current={}
  if tag=="input" and self.current is not None and "name" in a:self.current[a["name"]]=a.get("value","")
 def handle_endtag(self,tag):
  if tag=="form" and self.current is not None:self.forms.append(self.current);self.current=None
def page():
 c,b=req("/",accept="text/html");assert c==200
 q=Forms();q.feed(b.decode());assert q.sections==7 and b"UNKNOWN" in b
 # Rendered form contains CSRF but not the synthetic session secret.
 assert app.session.encode() not in b
 return q,b
def getform(j,a):
 q,b=page();f=[x for x in q.forms if x["job"]==j and x["action"]==a];assert len(f)==1;return f[0]
try:
 assert req("/",auth=False)==(403,b'{"status":"DENIED_NO_DATA"}')
 assert req("/api/status",auth=False)==(403,b'{"status":"DENIED_NO_DATA"}')
 q,_=page();assert q.sections==7
 j="synthetic-pause";assert app.launch(j);r=wait(j,"RUNNING",3)
 f=getform(j,"PAUSE")
 wrong=f|{"csrf":"invalid"}
 assert req("/control",wrong)[0]==403
 assert req("/control",f,auth=False)[0]==403
 # Real HTTP receives request version from the actual HTML form.
 a,b=req("/control",f);assert a==200 and json.loads(b)["status"]=="REQUEST_ACCEPTED"
 r=wait(j,"PAUSED",3);app.procs[j].wait(timeout=5);before=r["committed"]
 time.sleep(.15);assert status()[j]==r
 # Actual browser-like form redirect returns the updated HTML; the worker resumes.
 f=getform(j,"RESUME");a,b=req("/control",f,accept="text/html");assert a==200 and b"synthetic-pause" in b
 q=Forms();q.feed(b.decode());assert q.sections==7
 final=wait(j,"COMPLETE",64);app.procs[j].wait(timeout=5)
 assert final["committed"]==64
 j="synthetic-stop";assert app.launch(j);wait(j,"RUNNING",3)
 f=getform(j,"TERMINATE");a,b=req("/control",f);assert a==200 and json.loads(b)["status"]=="REQUEST_ACCEPTED"
 final_stop=wait(j,"TERMINATED",3);app.procs[j].wait(timeout=5);time.sleep(.15);assert status()[j]==final_stop
 assert final_stop["committed"]<64
 q,b=page();assert not any(x["job"]==j for x in q.forms)
 (P/"console-final-render.html").write_bytes(b)
 result={"status":"L1_ACTUAL_LOCAL_HTTP_CONSOLE_CONTROL","actual_http_status_and_form":True,"rendered_sections":q.sections,"authenticated_synthetic_session_only":True,"unauthorized_no_data":True,"wrong_csrf_no_change":True,"actual_pause_checkpoint":before,"actual_resume_completed":64,"actual_terminate_checkpoint":final_stop["committed"],"actual_worker_processes_remaining":sum(x.poll() is None for x in app.procs.values()),"terminal_controls_absent":True,"responsive_css_present":b"@media(max-width:720px)" in b,"actual_visual_browser_render":"HOLD_NORMAL_SANDBOX_BROWSER_UNAVAILABLE","actual_owner_identity":"NOT_ESTABLISHED","fixed_status_sha256":M.FIXED_SHA,"final_render_sha256":hashlib.sha256(b).hexdigest(),"raw_rows_public":0,"real_orders":0,"scope":"Actual local loopback HTTP server, real bounded synthetic worker processes and server-rendered forms; fixed prior evidence and live local task status separated. No real Owner login, remote hosting, actual phone/desktop visual verification, or formal M11 pass."}
 (P/"local-console-http-summary.json").write_text(json.dumps(result,sort_keys=True,indent=2));print(json.dumps(result,sort_keys=True,indent=2))
finally:
 server.shutdown();server.server_close();thread.join(timeout=5);app.stop_for_test()
