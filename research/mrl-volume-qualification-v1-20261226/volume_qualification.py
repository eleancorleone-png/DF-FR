"""DF-FR: local, non-commercial market-research field quality audit.
Source: Coin Metrics asset CSV snapshots (CC BY-NC 4.0).
Prints only aggregate completeness metadata; no individual observations.
"""
import argparse, csv, hashlib, json
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
from pathlib import Path

FIELD = "volume_reported_spot_usd_1d"
START, END = date(2017, 1, 1), date(2026, 4, 30)
EXPECTED = {START + timedelta(days=i) for i in range((END-START).days+1)}
PIN = {
    "BTC": "06495ff8e643432e6948b7b4686ce44fc106217287dabdc1b38351d9ddec46c3",
    "ETH": "46b18f3df967405374b1f6ee8a3d11ee1b7a5b176ac9fb4342caf6bf8648f2cc",
}
def audit(asset, path):
    p = Path(path)
    if hashlib.sha256(p.read_bytes()).hexdigest() != PIN[asset]:
        raise ValueError("snapshot digest mismatch")
    counts = dict(positive=0, zero=0, blank=0, invalid=0, negative=0)
    seen = set()
    duplicates = 0
    with p.open(newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        if not {"time", FIELD}.issubset(reader.fieldnames or []):
            raise ValueError("required field absent")
        for row in reader:
            day = date.fromisoformat(row["time"])
            if day not in EXPECTED:
                continue
            duplicates += day in seen
            seen.add(day)
            s = row[FIELD]
            try:
                n = Decimal(s) if s else None
                category = ("blank" if n is None else "invalid" if not n.is_finite()
                            else "positive" if n > 0 else "negative" if n < 0 else "zero")
            except InvalidOperation:
                category = "invalid"
            counts[category] += 1
    missing = len(EXPECTED-seen)
    return {"asset":asset,"sha256":PIN[asset],"expected_days":len(EXPECTED),
            "distinct_days":len(seen),"missing_days":missing,"duplicate_days":duplicates,
            **counts,"coverage_pass":missing==duplicates==0 and counts["positive"]==len(EXPECTED)}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("btc")
    p.add_argument("eth")
    a=p.parse_args()
    result={"field":FIELD,"start":str(START),"end":str(END),
      "inputs":[audit("BTC",a.btc),audit("ETH",a.eth)],
      "source":"Coin Metrics asset-level daily reported spot USD volume",
      "qualification":"HISTORICAL_FIELD_COVERAGE_ONLY",
      "point_in_time_availability":"UNKNOWN",
      "execution_capacity":"NOT_ESTABLISHED",
      "venue_specific":"NOT_ESTABLISHED",
      "raw_observations_in_output":0}
    print(json.dumps(result,indent=2,sort_keys=True))
if __name__=="__main__":
    main()
