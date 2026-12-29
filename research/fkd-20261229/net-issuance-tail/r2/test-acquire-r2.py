import importlib.util,io,zipfile,json
from pathlib import Path
s=importlib.util.spec_from_file_location("ni",Path(__file__).with_name("acquire-r2.py"));m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
def archive(title,date=False):
 p=io.BytesIO()
 with zipfile.ZipFile(p,"w") as z:
  z.writestr("synthetic.csv","mock preamble\n"+title+"\n"+("199307,DO_NOT_PARSE\n" if date else ",negative,zero,other\n")+"199307,DO_NOT_PARSE\n")
 return p.getvalue()
checks=0
for t in m.TITLES:
 r=m.parse_prefix(archive(t));assert r["section_title"]==t and r["return_value_conversions"]==0;checks+=1
for t,d in [("Equal Weighted Returns -- Monthly",False),(m.TITLES[0],True)]:
 try:m.parse_prefix(archive(t,d))
 except m.Gate:checks+=1
 else:raise AssertionError("not refused")
print(json.dumps({"title_alias_controls":checks,"GETs":0,"return_value_conversions":0}))
