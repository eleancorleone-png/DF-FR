"""Read-only metadata index of one fixed pre-freeze Kraken capture; no book replay."""
from __future__ import annotations
import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import sys
import tempfile
import zipfile

ARCHIVE_PIN = "a86ea4b8998e46bbe73ffbeba21e8581d13170af09de9b25f83be26228d1f4fd"
MEMBER_PIN = "cc3affc41c6fdb956ba3d842af8103ab5368f7028a32836af34bf151206cd960"
MEMBER = "book-private.jsonl"
ASSETS = frozenset(("PF_XBTUSD", "PF_ETHUSD"))
FREEZE_NS = 1798333200000000000  # 2026-12-27T01:00:00Z
STAMP = re.compile(r"([0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2})(?:\.([0-9]{1,9}))?Z")
EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)
SCOPE = "recorded_local_receive_ns_not_verified_UTC_or_latency; venue timestamps descriptive only"
SCHEMA = """
CREATE TABLE metadata(key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE message(ordinal INTEGER PRIMARY KEY, receive_ns INTEGER NOT NULL,
  message_type TEXT NOT NULL, raw_sha256 TEXT NOT NULL);
CREATE TABLE book_record(ordinal INTEGER NOT NULL REFERENCES message(ordinal), item INTEGER NOT NULL,
  asset TEXT NOT NULL, record_type TEXT NOT NULL, venue_ns INTEGER NOT NULL,
  venue_order TEXT NOT NULL, PRIMARY KEY(ordinal,item));
CREATE INDEX message_asof ON message(receive_ns,ordinal);
CREATE INDEX asset_records ON book_record(asset,ordinal,item);
"""

def digest(file):
    file.seek(0)
    result = hashlib.file_digest(file, "sha256").hexdigest()
    file.seek(0)
    return result

def _unique(pairs):
    out = {}
    for k,v in pairs:
        if k in out: raise ValueError("duplicate JSON key")
        out[k]=v
    return out

def _invalid_constant(_):
    raise ValueError("nonfinite JSON constant")

def decode(text):
    return json.loads(text, object_pairs_hook=_unique, parse_constant=_invalid_constant)

def exact_utc_ns(s):
    if not isinstance(s,str) or not (m:=STAMP.fullmatch(s)):
        raise ValueError("unsupported source timestamp; no inferred precision")
    dt=datetime.strptime(m.group(1), "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc)
    d=dt-EPOCH
    return (d.days*86400+d.seconds)*10**9+int((m.group(2) or "0").ljust(9,"0"))

def parse_line(line, expected_ordinal, previous_receive):
    """Metadata only. Local receive clock may tie, but cannot decrease in this index."""
    outer=decode(line)
    if not isinstance(outer,dict) or set(outer)!={"receive_ns","ordinal","raw"}:
        raise ValueError("unexpected capture envelope")
    ordinal,t,raw=outer["ordinal"],outer["receive_ns"],outer["raw"]
    if type(ordinal) is not int or ordinal != expected_ordinal:
        raise ValueError("noncontiguous ordinal")
    if type(t) is not int or not 0<t<FREEZE_NS:
        raise ValueError("local receive timestamp missing/outside frozen scope")
    if previous_receive is not None and t<previous_receive:
        raise ValueError("local clock inversion; refuse causal index")
    if not isinstance(raw,str):
        raise ValueError("raw message must be text")
    inner=decode(raw)
    if not isinstance(inner,dict):
        raise ValueError("unexpected message envelope")
    rows=[]
    if inner.get("channel")=="book":
        typ=inner.get("type")
        if typ not in ("snapshot","update") or not isinstance(inner.get("data"),list) or not inner["data"]:
            raise ValueError("unexpected book message kind or data array")
        for i,item in enumerate(inner["data"]):
            a=item.get("symbol") if isinstance(item,dict) else None
            if a not in ASSETS: raise ValueError("asset outside fixed capture scope")
            venue=exact_utc_ns(item.get("timestamp"))
            if not 0<venue<FREEZE_NS: raise ValueError("source timestamp outside frozen scope")
            rows.append((i,a,typ,venue))
        msgtype="book_"+typ
    elif inner.get("channel")=="heartbeat":
        msgtype="heartbeat"
    elif inner.get("channel")=="status" and inner.get("type")=="update":
        msgtype="status_update"
    elif inner.get("method")=="subscribe":
        msgtype="subscribe_ack"
    else:
        raise ValueError("unknown message type")
    return ordinal,t,msgtype,hashlib.sha256(raw.encode("utf-8")).hexdigest(),rows

def build(archive, output):
    archive,output=Path(archive),Path(output)
    if output.exists() or output.is_symlink(): raise FileExistsError("refuse existing output")
    if archive.resolve()==output.resolve(): raise ValueError("refuse source overwrite")
    if not output.parent.is_dir(): raise FileNotFoundError("output parent missing")
    tmp=None; con=None
    try:
        with archive.open("rb") as source:
            if digest(source)!=ARCHIVE_PIN: raise ValueError("archive pin mismatch")
            with zipfile.ZipFile(source) as z:
                if z.namelist().count(MEMBER)!=1: raise ValueError("missing/duplicate member")
                fd,tmp=tempfile.mkstemp(prefix=".metadata-index-", suffix=".sqlite", dir=output.parent)
                os.close(fd)
                con=sqlite3.connect(tmp)
                con.execute("PRAGMA foreign_keys=ON")
                con.executescript(SCHEMA)
                con.execute("BEGIN")
                previous_receive=None; per_asset_last={}; stats=Counter(); by_asset={}; h=hashlib.sha256()
                with z.open(MEMBER) as raw_in:
                    for n,line in enumerate(raw_in):
                        h.update(line)
                        i,t,kind,raw_hash,rows=parse_line(line,n,previous_receive)
                        if t==previous_receive: stats["receive_ties"]+=1
                        previous_receive=t
                        con.execute("INSERT INTO message VALUES(?,?,?,?)",(i,t,kind,raw_hash))
                        stats["messages"]+=1; stats[kind]+=1
                        for item,a,typ,venue in rows:
                            order="first" if a not in per_asset_last else (
                                "equal" if venue==per_asset_last[a] else "backward" if venue<per_asset_last[a] else "forward")
                            per_asset_last[a]=venue
                            con.execute("INSERT INTO book_record VALUES(?,?,?,?,?,?)",(i,item,a,typ,venue,order))
                            ac=by_asset.setdefault(a,Counter()); ac[typ]+=1; ac[order]+=1
                            stats["book_records"]+=1
                if h.hexdigest()!=MEMBER_PIN: raise ValueError("member pin mismatch")
                if dict(stats).get("messages")!=25000 or stats["book_records"]!=24963 or set(by_asset)!=ASSETS:
                    raise ValueError("fixed capture count mismatch")
                manifest={"source_archive_sha256":ARCHIVE_PIN,"source_member_sha256":MEMBER_PIN,"scope":SCOPE,
                          "counts":dict(stats),"assets":{a:dict(c) for a,c in by_asset.items()},
                          "no_prices_or_payloads":True,"no_replay":True}
                con.execute("INSERT INTO metadata VALUES(?,?)",("manifest",json.dumps(manifest,sort_keys=True)))
                con.commit()
                if con.execute("PRAGMA integrity_check").fetchone()!=("ok",):
                    raise RuntimeError("index integrity check failed")
                con.close(); con=None
            if digest(source)!=ARCHIVE_PIN: raise ValueError("source changed during indexing")
        # Hard link is atomic no-overwrite publication on same filesystem; leave no partial output.
        os.chmod(tmp,0o600)
        os.link(tmp,output)
        return manifest
    finally:
        if con is not None: con.close()
        if tmp is not None: os.unlink(tmp)

def open_readonly(index):
    path=Path(index)
    if not path.is_file(): raise FileNotFoundError("index unavailable")
    con=sqlite3.connect(path.resolve().as_uri()+"?mode=ro",uri=True)
    con.execute("PRAGMA query_only=ON")
    return con

def _verify_index_pin(index, pin):
    if not isinstance(pin,str) or re.fullmatch(r"[0-9a-f]{64}",pin) is None:
        raise ValueError("index SHA256 pin required")
    with Path(index).open("rb") as file:
        if digest(file)!=pin: raise ValueError("index SHA256 pin mismatch")

def asof(index, cutoff_ns, pin):
    """Inclusive metadata-only as-of by recorded receive_ns; same-time ordinal retained."""
    if type(cutoff_ns) is not int or not 0<=cutoff_ns<FREEZE_NS:
        raise ValueError("query beyond authorized pre-freeze boundary")
    _verify_index_pin(index,pin)
    con=open_readonly(index)
    try:
        manifest=json.loads(con.execute("SELECT value FROM metadata WHERE key='manifest'").fetchone()[0])
        if manifest.get("source_archive_sha256")!=ARCHIVE_PIN or manifest.get("source_member_sha256")!=MEMBER_PIN:
            raise ValueError("index provenance mismatch")
        lo,hi=con.execute("SELECT min(receive_ns),max(receive_ns) FROM message").fetchone()
        messages=con.execute("SELECT count(*) FROM message WHERE receive_ns<=?",(cutoff_ns,)).fetchone()[0]
        records=dict(con.execute("""SELECT b.asset,count(*) FROM book_record b JOIN message m USING(ordinal)
              WHERE m.receive_ns<=? GROUP BY b.asset ORDER BY b.asset""",(cutoff_ns,)))
        result={"scope":SCOPE,"coverage":"BEFORE_CAPTURE" if cutoff_ns<lo else "AFTER_CAPTURE" if cutoff_ns>hi else "WITHIN_CAPTURE",
                "messages":messages,"book_records_by_asset":{a:records.get(a,0) for a in sorted(ASSETS)},
                "no_freshness_claim":True}
    finally: con.close()
    _verify_index_pin(index,pin)
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="op",required=True)
    x=sub.add_parser("build"); x.add_argument("archive"); x.add_argument("output")
    x=sub.add_parser("asof"); x.add_argument("index"); x.add_argument("cutoff_ns",type=int); x.add_argument("pin")
    args=p.parse_args()
    try:
        result=build(args.archive,args.output) if args.op=="build" else asof(args.index,args.cutoff_ns,args.pin)
    except Exception:
        # CLI never echoes original data, unexpected JSON fields, or path-bearing exception text.
        print("CAPTURE_INDEX_REJECTED",file=sys.stderr)
        raise SystemExit(2)
    print(json.dumps(result,sort_keys=True))
if __name__=="__main__": main()
