"""Build the slim demo extract from the full real options chains.

Source: Dubach options dataset preservation mirror (MIT),
github.com/anahatsingh-ui/options-dataset-hist — SPY daily EOD full chains.
Keeps, per trading day: contracts expiring in 20-50 days, strikes within
8% of spot, with a two-sided quote. Output: data/chain_2024.csv, chain_2025.csv
"""
import pandas as pd, os
BASE = os.path.join(os.path.dirname(__file__), "..", "data")
up = pd.read_parquet(os.path.join(BASE, "underlying_prices.parquet"))
spot = {str(r.date)[:10]: float(r.close) for r in up.itertuples() if r.symbol == "SPY"}
for year in (2024, 2025):
    df = pd.read_parquet(os.path.join(BASE, f"options_{year}.parquet"))
    df["date"] = df["date"].astype(str).str[:10]
    df["expiration"] = df["expiration"].astype(str).str[:10]
    df["spot"] = df["date"].map(spot)
    dte = (pd.to_datetime(df["expiration"]) - pd.to_datetime(df["date"])).dt.days
    m = (dte >= 20) & (dte <= 50) & ((df["strike"] / df["spot"] - 1).abs() <= 0.08) \
        & (df["bid"] > 0) & (df["ask"] > 0) & (df["ask"] >= df["bid"])
    out = df.loc[m, ["date", "contract_id", "expiration", "strike", "type",
                     "bid", "ask", "implied_volatility", "delta", "open_interest", "volume"]]
    out = out.sort_values(["date", "expiration", "strike", "type"])
    path = os.path.join(BASE, f"chain_{year}.csv")
    out.to_csv(path, index=False)
    print(year, "rows:", len(out), "days:", out["date"].nunique(),
          "size MB:", round(os.path.getsize(path) / 1e6, 1))
