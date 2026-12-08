"""Build AI decision-day snapshots for extra years, same spec as
data/ai_snapshots_说明.md: Mon/Thu trading days; point-in-time fields only.
Usage: python3 tools/build_snapshots.py 2022 2023  (merges into ai_snapshots.json)"""
import csv, json, os, sys
from datetime import date

BASE = os.path.join(os.path.dirname(__file__), "..")
DATA = os.path.join(BASE, "data")

def load_spot():
    rows = []
    with open(os.path.join(DATA, "spy.csv")) as f:
        for r in csv.DictReader(f):
            rows.append((r["date"], float(r["close"])))
    return rows

def load_chain_day(year, day):
    import gzip
    path = os.path.join(DATA, f"chain_{year}.csv")
    if not os.path.exists(path):
        path += ".gz"
    out = []
    with (gzip.open(path, "rt") if path.endswith(".gz") else open(path)) as f:
        for r in csv.DictReader(f):
            if r["date"] == day:
                out.append(r)
    return out

def main(years):
    spot_rows = load_spot()
    closes = [c for _, c in spot_rows]
    idx = {d: i for i, (d, _) in enumerate(spot_rows)}
    snaps_path = os.path.join(DATA, "ai_snapshots.json")
    snaps = json.load(open(snaps_path))
    for year in years:
        days = [d for d, _ in spot_rows if d.startswith(str(year))
                and date.fromisoformat(d).weekday() in (0, 3)]
        out = []
        for d in days:
            i = idx[d]
            spot = closes[i]
            def ret(n):
                if i - n < 0: return None
                return round((closes[i] / closes[i - n] - 1) * 100, 2)
            ma50 = sum(closes[i - 49:i + 1]) / 50 if i >= 49 else None
            daily5 = [round((closes[j] / closes[j - 1] - 1) * 100, 2)
                      for j in range(i - 4, i + 1)] if i >= 5 else None
            chain = load_chain_day(year, d)
            atm_iv, pcr = None, None
            if chain:
                calls = [r for r in chain if r["type"] == "call"]
                if calls:
                    best = min(calls, key=lambda r: abs(float(r["strike"]) - spot))
                    atm_iv = float(best["implied_volatility"]) if best["implied_volatility"] else None
                oi_c = sum(float(r["open_interest"] or 0) for r in chain if r["type"] == "call")
                oi_p = sum(float(r["open_interest"] or 0) for r in chain if r["type"] == "put")
                pcr = round(oi_p / oi_c, 2) if oi_c > 0 else None
            bm = {"flag": False}
            worst = None
            for j in range(max(1, i - 9), i + 1):
                r = (closes[j] / closes[j - 1] - 1) * 100
                if abs(r) > 2.5 and (worst is None or abs(r) > abs(worst[1])):
                    worst = (spot_rows[j][0], round(r, 2))
            if worst:
                bm = {"flag": True, "date": worst[0], "ret_pct": worst[1]}
            out.append({"date": d, "spot": spot, "ret_5d": ret(5), "ret_20d": ret(20),
                        "above_ma50": (spot > ma50) if ma50 is not None else None,
                        "daily_rets_5d": daily5, "atm_iv": atm_iv,
                        "put_call_oi_ratio": pcr, "big_move_10d": bm})
        snaps[str(year)] = out
        print(year, "snapshots:", len(out))
    json.dump(snaps, open(snaps_path, "w"), ensure_ascii=False, indent=1)
    print("merged into ai_snapshots.json, years:", sorted(snaps.keys()))

if __name__ == "__main__":
    main([int(x) for x in sys.argv[1:]])
