"""行情数据模块：SPY 日线 + 真实期权链摘录的只读访问层。

数据源（只读，位于 data_dir）：
- spy.csv：列 date,open,high,low,close,volume
- chain_<year>.csv：列 date,contract_id,expiration,strike,type,bid,ask,
  implied_volatility,delta,open_interest,volume（type 为 call/put）

纯标准库实现。加载时建三层索引：
- (date, contract_id) -> (bid, ask)，quote() 为 O(1) 查表
- date -> 当日合约列表，chain()/pick_atm() 直接取
- year -> 有链数据的交易日列表，days() 直接取
"""

from __future__ import annotations

import csv
import gzip
import glob
import os
from datetime import date as _date

_NUMERIC_FIELDS = (
    "strike",
    "bid",
    "ask",
    "implied_volatility",
    "delta",
    "open_interest",
    "volume",
)


def _parse_day(text: str) -> _date:
    return _date.fromisoformat(text)


class MarketData:
    """一次加载全部行情并建索引，之后所有查询走内存字典。"""

    def __init__(self, data_dir: str) -> None:
        self._close: dict[str, float] = {}
        self._spot_days: list[str] = []  # spy.csv 全部交易日，升序
        self._chain_days: dict[int, list[str]] = {}
        self._by_day: dict[str, list[dict]] = {}
        self._quote: dict[tuple[str, str], tuple[float, float]] = {}
        self._atm_iv: dict[str, float] = {}
        self._load_spot(os.path.join(data_dir, "spy.csv"))
        chain_paths = sorted(glob.glob(os.path.join(data_dir, "chain_*.csv"))
                             + glob.glob(os.path.join(data_dir, "chain_*.csv.gz")))
        for path in chain_paths:
            self._load_chain(path)

    def _build_atm_iv(self):
        """Per-day ATM call IV (same definition as the AI snapshots):
        call expiring in 20-50 days whose strike is closest to spot."""
        for day, rows in self._by_day.items():
            spot = self._close.get(day)
            if spot is None:
                continue
            calls = [r for r in rows if r["type"] == "call" and r.get("implied_volatility")]
            if not calls:
                continue
            best = min(calls, key=lambda r: abs(r["strike"] - spot))
            self._atm_iv[day] = float(best["implied_volatility"])
        self._atm_days = sorted(self._atm_iv)

    def atm_iv(self, day):
        return self._atm_iv.get(day)

    def iv_percentile(self, day, window=252):
        """Fraction of the trailing `window` chain days (before today) whose
        ATM IV was below today's; None when not enough history."""
        if day not in self._atm_iv:
            return None
        days = self._atm_days
        i = days.index(day)
        hist = [self._atm_iv[d] for d in days[max(0, i - window):i]]
        if len(hist) < 60:
            return None
        today = self._atm_iv[day]
        return sum(1 for v in hist if v < today) / len(hist)

    # ---------- 加载 ----------

    def _load_spot(self, path: str) -> None:
        with open(path, newline="", encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                self._close[row["date"]] = float(row["close"])
        self._spot_days = sorted(self._close)

    def _load_chain(self, path: str) -> None:
        days: set[str] = set()
        opener = gzip.open if path.endswith(".gz") else open
        with opener(path, "rt", newline="", encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                day = row["date"]
                contract = {
                    "date": day,
                    "contract_id": row["contract_id"],
                    "expiration": row["expiration"],
                    "type": row["type"],
                }
                for field in _NUMERIC_FIELDS:
                    contract[field] = float(row[field])
                self._by_day.setdefault(day, []).append(contract)
                self._quote[(day, contract["contract_id"])] = (
                    contract["bid"],
                    contract["ask"],
                )
                days.add(day)
        for day in days:
            self._chain_days.setdefault(int(day[:4]), []).append(day)
        for year in self._chain_days:
            self._chain_days[year] = sorted(set(self._chain_days[year]))
        self._build_atm_iv()

    # ---------- 查询接口 ----------

    def days(self, year) -> list[str]:
        """该年有链数据的交易日，升序。"""
        return list(self._chain_days.get(int(year), []))

    def spot(self, date: str) -> float:
        """SPY 当日收盘价。"""
        return self._close[date]

    def closes(self, upto_date: str, n: int) -> list[float]:
        """含 upto_date 在内、往前 n 个交易日的收盘价（时间升序）。

        upto_date 不是交易日时取不晚于它的最近交易日；数据不足时返回已有的。
        """
        if n <= 0:
            return []
        idx = self._last_index_on_or_before(upto_date)
        if idx < 0:
            return []
        start = max(0, idx - n + 1)
        return [self._close[d] for d in self._spot_days[start : idx + 1]]

    def chain(self, date: str) -> list[dict]:
        """当日全部合约；数值字段已转 float。无数据返回空列表。"""
        return list(self._by_day.get(date, []))

    def quote(self, contract_id: str, date: str) -> tuple[float, float] | None:
        """当日该合约的 (bid, ask)；无此合约或无报价返回 None。O(1)。"""
        return self._quote.get((date, contract_id))

    def pick_atm(
        self, date: str, kind: str, dte_min: int = 20, dte_max: int = 50
    ) -> dict | None:
        """当日链里到期在 [dte_min, dte_max] 天内、行权价最接近现价的合约。

        kind 为 "call" 或 "put"；距离并列时取到期更近的。无候选返回 None。
        """
        spot = self._close.get(date)
        if spot is None:
            return None
        base = _parse_day(date)
        best: dict | None = None
        best_key: tuple[float, int] | None = None
        for contract in self._by_day.get(date, []):
            if contract["type"] != kind:
                continue
            dte = (_parse_day(contract["expiration"]) - base).days
            if dte < dte_min or dte > dte_max:
                continue
            key = (abs(contract["strike"] - spot), dte)
            if best_key is None or key < best_key:
                best_key = key
                best = contract
        return best

    # ---------- 内部 ----------

    def _last_index_on_or_before(self, date: str) -> int:
        """_spot_days 中最后一个 <= date 的下标；不存在返回 -1。"""
        lo, hi = 0, len(self._spot_days) - 1
        ans = -1
        while lo <= hi:
            mid = (lo + hi) // 2
            if self._spot_days[mid] <= date:
                ans = mid
                lo = mid + 1
            else:
                hi = mid - 1
        return ans
