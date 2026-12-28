"""Fixed DMO public historical aggregate custody only. No price output or strategy calculation."""
import argparse, collections, datetime as dt, hashlib, importlib.metadata, io, json, os, pathlib, re, sys
import urllib.request as req
import xlrd

PINS = [
  {
    "year": "2013",
    "url": "https://www.dmo.gov.uk/media/m1rbsksn/2013-gilt-reference-prices.xls",
    "size": 9341440,
    "last_modified": "Mon, 23 Jan 2023 12:45:17 GMT",
    "etag": "\"1d92f288b0d2680\""
  },
  {
    "year": "2014",
    "url": "https://www.dmo.gov.uk/media/z2wp0lap/2014-gilt-reference-prices.xls",
    "size": 9246208,
    "last_modified": "Mon, 23 Jan 2023 12:45:49 GMT",
    "etag": "\"1d92f289e1b6a80\""
  },
  {
    "year": "2015",
    "url": "https://www.dmo.gov.uk/media/3dmb2bao/2015-gilt-reference-prices.xls",
    "size": 8944128,
    "last_modified": "Mon, 23 Jan 2023 12:46:37 GMT",
    "etag": "\"1d92f28bbbace80\""
  },
  {
    "year": "2016",
    "url": "https://www.dmo.gov.uk/media/gehhtwrk/2016-gilt-reference-prices.xls",
    "size": 8709120,
    "last_modified": "Mon, 23 Jan 2023 12:47:08 GMT",
    "etag": "\"1d92f28cd280a00\""
  }
]
CTYPE = "application/vnd.ms-excel"
OLE = bytes.fromhex("d0cf11e0a1b11ae1")
class Hold(Exception):
    pass
class NoRedirect(req.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise Hold("REDIRECT")
def now():
    return dt.datetime.now(dt.timezone.utc).isoformat()
def norm(x):
    return " ".join(re.sub(r"[^a-z0-9]+", " ", str(x).lower()).split())
ALIASES = {
    "date": {"date","price date","reference date","valuation date","business date","trade date","pricing date","as at date","as of date"},
    "isin": {"isin","isin code","isin number"},
    "name": {"gilt","gilt name","stock","stock name","security name","instrument name","description","bond name"},
    "clean": {"clean price","clean price per 100","clean price gbp","clean reference price"},
    "dirty": {"dirty price","dirty price per 100","dirty price gbp","dirty reference price"},
    "yield": {"yield","redemption yield","gross redemption yield","yield percent","yield to maturity","yield pct"},
    "type": {"type","gilt type","stock type","security type","instrument type","bond type","category"},
    "coupon": {"coupon","coupon rate","coupon percent"},
    "maturity": {"maturity","maturity date","redemption date"},
    "dividend": {"dividend date","coupon date","next coupon date"},
}
def label(x):
    t=norm(x)
    return next((k for k,v in ALIASES.items() if t in v), None)
def date_cell(c, book):
    try:
        if c.ctype == xlrd.XL_CELL_DATE:
            return xlrd.xldate_as_datetime(c.value,book.datemode).date()
        if c.ctype == xlrd.XL_CELL_TEXT:
            for fmt in ("%Y-%m-%d","%d/%m/%Y","%d-%b-%Y","%d %b %Y"):
                try: return dt.datetime.strptime(c.value.strip(),fmt).date()
                except ValueError: pass
    except (ValueError,OverflowError): pass
    return None
def as_isin(c):
    if c.ctype == xlrd.XL_CELL_TEXT:
        t=c.value.strip().upper()
        if re.fullmatch(r"GB[A-Z0-9]{9}[0-9]", t):
            expanded="".join(str(ord(x)-55) if x.isalpha() else x for x in t)
            digits=list(map(int,expanded[::-1]))
            if sum((d if i%2==0 else (d*2)//10+(d*2)%10) for i,d in enumerate(digits))%10==0: return t
    return None
def structure(path, year):
    # Only structural metadata. Unknown sheets/headers/types: do not infer from names or price values.
    log=io.StringIO()
    b=xlrd.open_workbook(str(path),logfile=log,on_demand=True,ignore_workbook_corruption=False)
    sets=[]; ids=set(); pairs=set(); dates=set(); duplicates=0; classes=collections.Counter()
    unknown=0; rows=0
    try:
        for n in range(b.nsheets):
            s=b.sheet_by_index(n)
            # Sheet names are metadata; permit only conventional year/month/number words.
            safe_name=s.name if re.fullmatch(r"(?i)(?:sheet[ _-]?[0-9]+|(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)(?:[ _-]?20[0-9]{2})?|20[0-9]{2}(?:[-_][0-9]{1,2})?|data|reference prices|gilt reference prices)",s.name) else "REDACTED"
            info={"sheet_index":n,"sheet_name":safe_name,"rows":s.nrows,"columns":s.ncols}
            candidates=[]
            for i in range(min(24,s.nrows)):
                cols={}
                for j in range(s.ncols):
                    f=label(s.cell_value(i,j))
                    if f:
                        if f in cols: cols[f]=None
                        else: cols[f]=j
                if {"date","isin","clean","dirty","yield"} <= cols.keys() and all(v is not None for v in cols.values()):
                    candidates.append((i,cols))
            if len(candidates)!=1:
                info["status"]="HOLD_HEADER"; info["recognized_header_candidates"]=len(candidates); sets.append(info); unknown+=1; continue
            i,cols=candidates[0]; info["recognized_fields"]=cols; info["header_row_zero_based"]=i
            bad=0; good=0; local=collections.Counter()
            for k in range(i+1,s.nrows):
                d=date_cell(s.cell(k,cols["date"]),b)
                ident=as_isin(s.cell(k,cols["isin"]))
                if not d and not ident and all(s.cell_type(k,j) in (xlrd.XL_CELL_EMPTY,xlrd.XL_CELL_BLANK) for j in range(s.ncols)):continue
                if not d or d.year!=year or not ident:
                    bad+=1;continue
                good+=1;rows+=1;ids.add(ident);dates.add(d)
                pair=(d,ident)
                if pair in pairs:duplicates+=1
                pairs.add(pair)
                t=norm(s.cell_value(k,cols["type"])) if "type" in cols else ""
                # Only explicit labels. "Conventional" alone does not prove plain fixed coupon/non-rump.
                classification=("EXPLICIT_FIXED" if t in {"fixed rate","fixed coupon","conventional fixed rate","conventional fixed coupon"} else
                    "CONVENTIONAL_UNRESOLVED" if t in {"conventional","conventional gilt"} else
                    "EXPLICIT_EXCLUDED" if t in {"strip","strips","index linked","index linked gilt","rump","double dated","floating rate","undated"} else "UNKNOWN")
                local[classification]+=1;classes[classification]+=1
            info.update(valid_identity_date_rows=good,invalid_or_unidentified_rows=bad,classification_counts=dict(local),status="HOLD_IDENTITY_DATE" if bad or not good else "STRUCTURE_IDENTIFIED")
            if bad or not good:unknown+=1
            sets.append(info)
            b.unload_sheet(n)
    finally:b.release_resources()
    # No individual identity or pricing values leave the function.
    complete=not unknown and not duplicates and rows>0 and classes.get("UNKNOWN",0)==0 and classes.get("CONVENTIONAL_UNRESOLVED",0)==0
    return {"status":"STRUCTURE_IDENTIFIED" if complete else "HOLD_SCHEMA_OR_CLASSIFICATION", "sheets":sets,"valid_identity_date_rows":rows,"unique_valid_isin":len(ids),"duplicate_date_isin":duplicates,"date_min":min(dates).isoformat() if dates else None,"date_max":max(dates).isoformat() if dates else None,"classification_counts":dict(classes),"coupon_and_contract_entitlement":"NOT_VERIFIED","original_publication_vintage":"UNKNOWN","returns":"NOT_RUN"}
def download(pin, directory):
    h=hashlib.sha256(); total=0
    path=directory/(pin["year"]+".xls")
    request=req.Request(pin["url"],method="GET",headers={"If-Match":pin["etag"],"Accept":CTYPE,"Accept-Encoding":"identity"})
    opener=req.build_opener(NoRedirect())
    started=now()
    with opener.open(request,timeout=60) as response:
        for key,expected in (("Content-Length",str(pin["size"])),("ETag",pin["etag"]),("Last-Modified",pin["last_modified"]),("Content-Type",CTYPE)):
            values=response.headers.get_all(key,[])
            if len(values)!=1 or values[0].strip()!=expected:raise Hold("HEADER_"+key.upper())
        if response.getcode()!=200 or response.geturl()!=pin["url"]:raise Hold("HTTP_OR_URL")
        if response.headers.get("Content-Encoding","identity").lower()!="identity":raise Hold("ENCODING")
        with open(path,"xb",opener=lambda p,f:os.open(p,f,0o600)) as out:
            while True:
                chunk=response.read(min(65536,pin["size"]-total+1))
                if not chunk:break
                if total+len(chunk)>pin["size"]:raise Hold("SIZE_OVERFLOW")
                if not total and not chunk.startswith(OLE):raise Hold("NOT_OLE")
                out.write(chunk);h.update(chunk);total+=len(chunk)
            out.flush();os.fsync(out.fileno())
    if total!=pin["size"]:raise Hold("SIZE_SHORT")
    return path,{"year":pin["year"],"size":total,"sha256":h.hexdigest(),"started_at":started,"finished_at":now(),"http":200,"etag":pin["etag"],"last_modified":pin["last_modified"]}
def main():
    p=argparse.ArgumentParser();p.add_argument("new_private_directory",type=pathlib.Path);a=p.parse_args()
    result={"scope":"PRIVATE_NONCOMMERCIAL_STRUCTURE_ONLY","raw_rows_output":0,"real_orders":0,"files":[],"status":"HOLD","returns":"NOT_RUN"}
    try:
        if xlrd.__version__!="2.0.1" or importlib.metadata.version("xlrd")!="2.0.1":raise Hold("READER_VERSION")
        os.umask(0o077)
        a.new_private_directory.mkdir(mode=0o700,exist_ok=False)
        for pin in PINS:
            result["active_year"]=pin["year"]
            path,receipt=download(pin,a.new_private_directory)
            result["files"].append(receipt)
            receipt["structure"]=structure(path,int(pin["year"]))
            if receipt["structure"]["status"]!="STRUCTURE_IDENTIFIED":raise Hold("SCHEMA_OR_CLASSIFICATION")
        result["status"]="STRUCTURE_IDENTIFIED_CONTRACT_STILL_HOLD"
    except Hold as ex: result["reason"]=str(ex)
    except Exception as ex: result["reason"]="EXCEPTION_"+type(ex).__name__
    print(json.dumps(result,sort_keys=True,indent=2))
    return 0 if result["status"].startswith("STRUCTURE_IDENTIFIED") else 2
if __name__=="__main__":sys.exit(main())
