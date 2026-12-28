"""R20 fixed US three-sleeve annual return parser, no score/network.
Author: Aswath Damodaran NYU Stern, histretSP.html; private research,
attribution/no resale. Underlying source methods/vintage/rights UNKNOWN.
Gold* label has no resolved footnote. Price return proxy only; actual
storage, trading costs and bond construction unknown.
"""
from pathlib import Path
from html.parser import HTMLParser
from decimal import Decimal
import re
import hashlib

STOCK_HASH = "127c772f0fea8763391dbf2c1c7d3ecd3a07ca2b23f81ab47af58b529e2b5647"
STOCK_HEADER = (
 "Year", "S&P 500 (includes dividends)", "US Small cap (bottom decile)",
 "3-month T.Bill", "US T. Bond (10-year)", "Baa Corporate Bond", "Real Estate", "Gold*",
 "S&P 500 (includes dividends)3", "US Small cap (bottom decile) Cum Value",
 "3-month T.Bill4", "US T. Bond5", "Baa Corporate Bond2", "Real Estate2", "Gold2"
)
YEAR = re.compile(r"(?:18|19|20)\d{2}")
PERCENT = re.compile(r"[-+]?\d+(?:\.\d+)?%")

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
    # Read only selected annual numeric values, no other sleeves or cumulative indices.
    return {int(r[0]): (return_fraction(r[1]),return_fraction(r[4]),return_fraction(r[7])) for r in rows if 1975<=int(r[0])<=2025}
