"""DMO format-only continuation. Never requests 2013. No economic values or returns."""
import argparse, collections, datetime as dt, hashlib, importlib.util, json, os, pathlib, re, stat, sys
import xlrd
PIN2013 = "39d74ea51de60e1279fe47c30470b2e39dd9152d5e2cc1d4e7aa192e72f0eb58"
ORIG_SHA = "a018255c1c4ee4eeaa2b091e6e9ff998fb584a219457804557e8c860ecc996cb"
HEADER = ("Gilt Name","ISIN Code","Redemption Date","Close of Business Date","Clean Price (£)","Dirty Price (£)","Accrued Interest (£)","Yield (%)","Modified Duration")
class Hold(Exception): pass
def sha_file(path):
    with path.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def strict_original(path):
    if path.is_symlink() or sha_file(path)!=ORIG_SHA:raise Hold("ORIGINAL_RECEIVER_PIN")
    spec=importlib.util.spec_from_file_location("fixed_dmo_receiver",path)
    if spec is None or spec.loader is None:raise Hold("ORIGINAL_RECEIVER_LOAD")
    mod=importlib.util.module_from_spec(spec)
    # The retained exact source is imported only, not executed as __main__.
    sys.dont_write_bytecode=True
    spec.loader.exec_module(mod)
    if tuple(p["year"] for p in mod.PINS)!=("2013","2014","2015","2016"):raise Hold("ORIGINAL_PINS")
    return mod
def normalized_header(s):
    if not isinstance(s,str):return ""
    return " ".join(s.split())
def parse_date(cell,b):
    # Recognize exact typed XLS dates or unambiguous documented day-month/year text.
    if cell.ctype==xlrd.XL_CELL_DATE:
        return xlrd.xldate_as_datetime(cell.value,b.datemode).date()
    if cell.ctype==xlrd.XL_CELL_TEXT:
        text=cell.value.strip()
        for fmt in ("%Y-%m-%d","%d/%m/%Y","%d-%b-%Y","%d %b %Y"):
            try:return dt.datetime.strptime(text,fmt).date()
            except ValueError:pass
    return None
def blank(c):
    return c.ctype in (xlrd.XL_CELL_EMPTY,xlrd.XL_CELL_BLANK) or (c.ctype==xlrd.XL_CELL_TEXT and not c.value.strip())
def structure(path,year,orig):
    import io
    book=xlrd.open_workbook(str(path),logfile=io.StringIO(),on_demand=True,ignore_workbook_corruption=False)
    info={"status":"HOLD_STRUCTURE","sheets":[],"classification":"UNKNOWN_NO_EXPLICIT_TYPE_OR_COUPON","contract_entitlement":"NOT_VERIFIED","first_publication_vintage":"UNKNOWN","economic_returns":"HOLD","return_calculations":0}
    dates=set(); maturities=set(); ids=set(); pairs=set(); maturity_by_id=collections.defaultdict(set)
    c=collections.Counter()
    try:
        if book.nsheets!=1:
            info["sheet_count"]=book.nsheets;return info
        s=book.sheet_by_index(0)
        meta={"index":0,"rows":s.nrows,"columns":s.ncols,"sheet_name":s.name if re.fullmatch(r"(?i)sheet[ _-]?[0-9]+",s.name) else "REDACTED"}
        info["sheets"].append(meta)
        if s.ncols!=9 or s.nrows<=5:return info
        matches=[]
        for i in range(min(24,s.nrows)):
            if tuple(normalized_header(s.cell_value(i,j)) for j in range(9))==HEADER:matches.append(i)
        meta["recognized_header_candidates"]=len(matches)
        if matches!=[4]:return info
        meta["header_row_zero_based"]=4;meta["header_fields"]=list(HEADER)
        for i in range(5,s.nrows):
            # Only read identity, maturity, observation date, and cell types for blanks.
            identity=s.cell(i,1); mat=s.cell(i,2); obs=s.cell(i,3)
            if all(s.cell_type(i,j) in (xlrd.XL_CELL_EMPTY,xlrd.XL_CELL_BLANK) for j in range(9)):
                c["fully_blank_rows"]+=1;continue
            c["nonblank_rows"]+=1
            ident=orig.as_isin(identity); d=parse_date(obs,book)
            if not ident:c["invalid_isin_rows"]+=1
            if d is None:c["invalid_observation_date_rows"]+=1
            elif d.year!=year:c["out_of_year_rows"]+=1
            if not ident or d is None or d.year!=year:continue
            c["identity_date_valid_rows"]+=1;dates.add(d);ids.add(ident)
            k=(d,ident)
            if k in pairs:c["duplicate_date_isin_rows"]+=1
            pairs.add(k)
            if blank(mat):
                c["missing_redemption_rows"]+=1
                continue
            maturity=parse_date(mat,book)
            if maturity is None:
                c["unparsed_redemption_rows"]+=1
                continue
            maturities.add(maturity);maturity_by_id[ident].add(maturity)
            c["parsed_redemption_rows"]+=1
            if maturity<d:c["redemption_precedes_observation_rows"]+=1
        c["conflicting_parsed_redemption_isin"]=sum(len(vals)>1 for vals in maturity_by_id.values())
        c["unique_isin"]=len(ids);c["unique_observation_dates"]=len(dates)
        for key in ("fully_blank_rows","nonblank_rows","invalid_isin_rows","invalid_observation_date_rows","out_of_year_rows","identity_date_valid_rows","duplicate_date_isin_rows","missing_redemption_rows","unparsed_redemption_rows","parsed_redemption_rows","redemption_precedes_observation_rows","conflicting_parsed_redemption_isin"):c[key]+=0
        info["counts"]=dict(c)
        info["observation_date_min"]=min(dates).isoformat() if dates else None
        info["observation_date_max"]=max(dates).isoformat() if dates else None
        info["parsed_redemption_date_min"]=min(maturities).isoformat() if maturities else None
        info["parsed_redemption_date_max"]=max(maturities).isoformat() if maturities else None
        # Missing redemption is not a confirmed error; no maturity/contract assertion is made.
        bad=sum(c[k] for k in ("invalid_isin_rows","invalid_observation_date_rows","out_of_year_rows","duplicate_date_isin_rows","unparsed_redemption_rows","redemption_precedes_observation_rows","conflicting_parsed_redemption_isin"))
        if not bad and c["identity_date_valid_rows"]>0 and c["parsed_redemption_rows"]>0 and c["identity_date_valid_rows"]==c["nonblank_rows"] and c["parsed_redemption_rows"]+c["missing_redemption_rows"]==c["identity_date_valid_rows"]:info["status"]="IDENTITY_DATE_STRUCTURE_IDENTIFIED_CONTRACT_HOLD"
        return info
    finally:book.release_resources()
def main():
    p=argparse.ArgumentParser();p.add_argument("original_receiver",type=pathlib.Path);p.add_argument("existing_2013",type=pathlib.Path);p.add_argument("new_private_directory",type=pathlib.Path);a=p.parse_args()
    r={"scope":"FIXED_FOUR_YEARS_FORMAT_ONLY","status":"HOLD","files":[],"raw_rows_output":0,"real_orders":0,"returns":"NOT_RUN","2013_get":0,"remaining_get_attempts":0,"original_2013_preserved":False}
    admitted=False
    try:
        if xlrd.__version__!="2.0.1":raise Hold("XL_RD_VERSION")
        orig=strict_original(a.original_receiver)
        st=a.existing_2013.lstat()
        if not stat.S_ISREG(st.st_mode) or stat.S_IMODE(st.st_mode)!=0o600 or st.st_size!=orig.PINS[0]["size"] or sha_file(a.existing_2013)!=PIN2013:raise Hold("EXISTING_2013_PIN_OR_PERMISSION")
        admitted=True
        r["active_year"]="2013"
        prior={"year":"2013","size":st.st_size,"sha256":PIN2013,"acquisition":"RETAINED_BYTES_READ_ONLY"}
        r["files"].append(prior)
        prior["structure"]=structure(a.existing_2013,2013,orig)
        if prior["structure"]["status"]!="IDENTITY_DATE_STRUCTURE_IDENTIFIED_CONTRACT_HOLD":raise Hold("RETAINED_2013_STRUCTURE")
        # Recheck custody before any new request.
        if sha_file(a.existing_2013)!=PIN2013:raise Hold("RETAINED_2013_CHANGED")
        os.umask(0o077);a.new_private_directory.mkdir(mode=0o700,exist_ok=False)
        for pin in orig.PINS[1:]:
            r["active_year"]=pin["year"];r["remaining_get_attempts"]+=1
            path,actual=orig.download(pin,a.new_private_directory)
            r["files"].append(actual)
            actual["structure"]=structure(path,int(pin["year"]),orig)
            if actual["structure"]["status"]!="IDENTITY_DATE_STRUCTURE_IDENTIFIED_CONTRACT_HOLD":raise Hold("ANNUAL_STRUCTURE")
        r["status"]="FOUR_YEAR_STRUCTURE_IDENTIFIED_CONTRACT_HOLD"
    except (Hold,) as e:r["reason"]=str(e)
    except Exception as e:
        # No exception message from raw workbook or transport is logged.
        r["reason"]="EXCEPTION_"+type(e).__name__
    finally:
        if admitted:
            try:r["original_2013_preserved"]=sha_file(a.existing_2013)==PIN2013
            except Exception:pass
        if admitted and not r["original_2013_preserved"]:
            r["status"]="HOLD";r["reason"]="ORIGINAL_BYTES_CHANGED"
    print(json.dumps(r,sort_keys=True,indent=2))
    return 0 if r["status"]=="FOUR_YEAR_STRUCTURE_IDENTIFIED_CONTRACT_HOLD" else 2
if __name__=="__main__":sys.exit(main())
