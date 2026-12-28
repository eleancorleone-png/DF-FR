"""R17 US dual-source, fixed inert parser. No scorer or network.
Source attribution: Aswath Damodaran NYU Stern histretSP.html (private research,
attribution/no resale); CPIAUCNS BLS via FRED, Public Domain: Citation Requested.
Historical release clock and underlying author-table original source rights UNKNOWN.
"""
from pathlib import Path
from html.parser import HTMLParser
from decimal import Decimal
from fractions import Fraction
import csv
import io
import re
import hashlib

STOCK_HASH = "127c772f0fea8763391dbf2c1c7d3ecd3a07ca2b23f81ab47af58b529e2b5647"
CPI_HASH = "7dcdcd53d05d3b24f6a1fb348480969bff29dcca7d24cf0823785ee33be1e925"
STOCK_HEADER = (
 "Year", "S&P 500 (includes dividends)", "US Small cap (bottom decile)",
 "3-month T.Bill", "US T. Bond (10-year)", "Baa Corporate Bond", "Real Estate", "Gold*",
 "S&P 500 (includes dividends)3", "US Small cap (bottom decile) Cum Value",
 "3-month T.Bill4", "US T. Bond5", "Baa Corporate Bond2", "Real Estate2", "Gold2"
)
YEAR = re.compile(r"(?:18|19|20)\d{2}")
PERCENT = re.compile(r"[-+]?\d+(?:\.\d+)?%")
INDEX = re.compile(r"\d+(?:\.\d+)?")

def exact_source(path, sha256, size):
    b = Path(path).read_bytes()
    if len(b) != size or hashlib.sha256(b).hexdigest() != sha256:
        raise ValueError("SOURCE_PIN_MISMATCH")
    return b

class TableReader(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.rows, self.row, self.cell = [], None, None
    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            if self.row is not None: raise ValueError("NESTED_ROW")
            self.row = []
        elif tag in ("th","td") and self.row is not None:
            if self.cell is not None: raise ValueError("NESTED_CELL")
            self.cell = []
    def handle_data(self, data):
        if self.cell is not None: self.cell.append(data)
    def handle_endtag(self, tag):
        if tag in ("th","td") and self.cell is not None:
            self.row.append(" ".join("".join(self.cell).split()))
            self.cell = None
        elif tag == "tr" and self.row is not None:
            if self.cell is not None: raise ValueError("UNCLOSED_CELL")
            self.rows.append(tuple(self.row))
            self.row = None

def return_fraction(text):
    if not PERCENT.fullmatch(text):
        raise ValueError("RETURN_NOT_EXACT_PERCENT")
    v = Decimal(text[:-1]) / Decimal(100)
    if not v.is_finite() or v < -1:
        raise ValueError("RETURN_OUTSIDE_DOMAIN")
    return v

def returns(path):
    b=exact_source(path,STOCK_HASH,656121)
    parser=TableReader()
    parser.feed(b.decode("utf-8"))
    parser.close()
    if parser.row is not None or parser.cell is not None:
        raise ValueError("UNCLOSED_TABLE")
    headers=[r for r in parser.rows if r and r[0].strip().lower()=="year"]
    if headers != [STOCK_HEADER]: raise ValueError("ASSET_HEADER_MISMATCH")
    rows=[r for r in parser.rows if r and YEAR.fullmatch(r[0])]
    if any(len(r)!=len(STOCK_HEADER) for r in rows) or [int(r[0]) for r in rows]!=list(range(1928,2026)):
        raise ValueError("ASSET_YEAR_CLOCK_MISMATCH")
    # Read only selected annual numeric values, no cumulative indices or cash.
    return {int(r[0]): (return_fraction(r[1]),return_fraction(r[4])) for r in rows if 1971<=int(r[0])<=2020}

def monthly_cpi(path):
    b=exact_source(path,CPI_HASH,11683)
    rows=list(csv.reader(io.StringIO(b.decode("utf-8-sig"))))
    if not rows or rows[0]!=["observation_date","CPIAUCNS"]:
        raise ValueError("CPI_HEADER_MISMATCH")
    expected=[f"{y:04d}-{m:02d}-01" for y in range(1967,2019) for m in range(1,13)]
    if any(len(r)!=2 for r in rows[1:]) or [r[0] for r in rows[1:]]!=expected:
        raise ValueError("CPI_MONTH_CLOCK_MISMATCH")
    out={}
    for dt,value in rows[1:]:
        if not INDEX.fullmatch(value):
            raise ValueError("CPI_MISSING_OR_INVALID")
        v=Decimal(value)
        if not v.is_finite() or v<=0: raise ValueError("CPI_NONPOSITIVE")
        out[(int(dt[:4]),int(dt[5:7]))]=v
    return out

def annual_cpi(path):
    rows=monthly_cpi(path)
    # All twelve months required; no missing-value imputation.
    return {y:sum(Fraction(rows[(y,m)]) for m in range(1,13))/12 for y in range(1967,2019)}
