"""Verify pinned official River wheel prior to any isolated install/import."""
import base64,csv,email.parser,hashlib,io,json,pathlib,sys,zipfile
EXPECTED_SIZE=4135545
EXPECTED_SHA="95f523a0417949a2ab42e75094d649ade43083dd8f0b686cd4a7970e2bae5803"
DIST="river-0.24.2.dist-info/"
def need(ok,reason):
    if not ok:raise ValueError(reason)
def main(path):
    raw=pathlib.Path(path).read_bytes()
    need(len(raw)==EXPECTED_SIZE and hashlib.sha256(raw).hexdigest()==EXPECTED_SHA,"WHEEL_PIN")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        names=[i.filename for i in z.infolist() if not i.is_dir()]
        need(len(names)==len(set(names)) and all(not n.startswith(("/","\\")) and ".." not in n.replace("\\","/").split("/") for n in names),"WHEEL_PATHS")
        meta=email.parser.BytesParser().parsebytes(z.read(DIST+"METADATA"))
        need(meta["Name"].lower()=="river" and meta["Version"]=="0.24.2" and meta["Requires-Python"].replace(" ","")==">=3.11" and meta["License-Expression"]=="BSD-3-Clause","WHEEL_METADATA")
        reqs=set(v.replace(" ","") for v in meta.get_all("Requires-Dist",[]))
        need(reqs=={"scipy<2,>=1.16","pandas<3,>=2.2","numpy<3,>=2.3.4"},"WHEEL_DEPENDENCIES")
        wheel=email.parser.BytesParser().parsebytes(z.read(DIST+"WHEEL"));need("cp312-cp312-manylinux_2_28_x86_64" in wheel.get_all("Tag",[]),"WHEEL_TAG")
        licenses=[n for n in names if n.startswith(DIST) and n.rsplit("/",1)[-1].upper()=="LICENSE"];need(len(licenses)==1,"WHEEL_LICENSE")
        lic=z.read(licenses[0]);need(b"BSD 3-Clause License" in lic and b"Redistribution and use" in lic,"WHEEL_LICENSE_TEXT")
        record=DIST+"RECORD";rows=list(csv.reader(io.StringIO(z.read(record).decode("utf-8"))))
        seen=set();checks=0
        for r in rows:
            need(len(r)==3 and r[0] not in seen and r[0] in names,"RECORD_ROW");seen.add(r[0])
            n,digest,size=r
            if n==record:need(digest=="" and size=="","RECORD_SELF");continue
            need(digest.startswith("sha256=") and size.isdigit(),"RECORD_FIELDS")
            b=z.read(n);h=base64.urlsafe_b64encode(hashlib.sha256(b).digest()).decode().rstrip("=")
            need(digest=="sha256="+h and len(b)==int(size),"RECORD_HASH_SIZE");checks+=1
        need(seen==set(names),"RECORD_COVERAGE")
    print(json.dumps({"status":"PASS_PINNED_WHEEL","version":"0.24.2","sha256":EXPECTED_SHA,"bytes":EXPECTED_SIZE,"license":"BSD-3-Clause","license_sha256":hashlib.sha256(lic).hexdigest(),"record_checks":checks,"wheel_tag":"cp312-cp312-manylinux_2_28_x86_64","no_import":True},sort_keys=True))
if __name__=="__main__":
    try:main(sys.argv[1])
    except Exception as e:print(json.dumps({"status":"HOLD","exception_type":type(e).__name__}));sys.exit(2)
