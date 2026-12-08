# -*- coding: utf-8 -*-
"""engine.py 的测试：用自建假 MarketData（同接口）验证引擎口径。

覆盖：止盈平仓、止损平仓、到期内在价值结算、到期有报价按 bid、
零成交事件、重复开仓拦截、手续费扣除、预算不足跳过、
现金重放对账一致、run_segment 确定性、run_all 与报告 fixture 同构。
不依赖真实数据文件。
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from paper_desk.engine import run_all, run_segment


def make_fixture():
    """run_all 输出的形状契约（与 test_report 的报告 fixture 已分家）。"""
    arm = {"pnl": 0, "trades": []}
    return {
        "meta": {"learn_period": "", "valid_period": "", "start_cash": 100000},
        "learn": {"arms": {n: dict(arm) for n in ("trend", "pullback", "defense", "ai")},
                  "reconcile_ok": True, "notes": []},
        "evolution": {"proposals": [], "summary": ""},
        "valid": {"old": {"pnl": 0, "equity": []}, "evolved": {"pnl": 0, "equity": []}},
    }


# ---------------- 假 MarketData（与 market.MarketData 同接口） ----------------

class StubMarket:
    """prices: {date: close}；chains: {date: [合约dict]}；
    quotes: {(date, contract_id): (bid, ask)}。
    pick_atm 为测试桩：不按 dte 过滤，只按行权价离现价最近选。"""

    def __init__(self, prices, chains, quotes):
        self._prices = dict(prices)
        self._chains = chains
        self._quotes = quotes

    def days(self, year):
        return sorted(d for d in self._chains if int(d[:4]) == int(year))

    def spot(self, date):
        return self._prices[date]

    def closes(self, upto_date, n):
        if n <= 0:
            return []
        ds = sorted(d for d in self._prices if d <= upto_date)
        return [self._prices[d] for d in ds[-n:]]

    def chain(self, date):
        return list(self._chains.get(date, []))

    def quote(self, contract_id, date):
        return self._quotes.get((date, contract_id))

    def pick_atm(self, date, kind, dte_min=20, dte_max=50):
        spot = self._prices.get(date)
        if spot is None:
            return None
        cands = [c for c in self._chains.get(date, []) if c["type"] == kind]
        if not cands:
            return None
        return min(cands, key=lambda c: (abs(c["strike"] - spot), c["expiration"]))


def _contract(cid, kind, strike, expiry, bid, ask, volume=100):
    return {
        "date": "", "contract_id": cid, "expiration": expiry, "type": kind,
        "strike": float(strike), "bid": float(bid), "ask": float(ask),
        "implied_volatility": 0.2, "delta": 0.5,
        "open_interest": 1000, "volume": float(volume),
    }


D1, D2, D3 = "2024-01-02", "2024-01-03", "2024-01-04"
AI_BUY_D1 = {D1: {"action": "buy_call", "reason": "测试判断"}}


def _market_a(day2_quote):
    """基础场景：D1 以 ask 2.00 买入 C1（6 张），D2 给定报价决定出场。"""
    c1 = _contract("C1", "call", 100, "2024-02-01", 1.90, 2.00)
    prices = {D1: 100.0, D2: 100.0}
    chains = {D1: [c1], D2: []}
    quotes = {(D1, "C1"): (1.90, 2.00), (D2, "C1"): day2_quote}
    return StubMarket(prices, chains, quotes)


# ---------------- 出场：止盈 / 止损 / 到期 ----------------

def test_take_profit_closes_at_bid():
    seg = run_segment(_market_a((3.10, 3.20)), 2024, None, AI_BUY_D1)
    trades = seg["arms"]["ai"]["trades"]
    assert len(trades) == 1
    t = trades[0]
    # 预算 1250 // 200 = 6 张；成本 6*200+6*0.65=1203.90
    # 平仓 6*310-6*0.65=1856.10；盈亏 652.20
    assert t["close_date"] == D2
    assert t["close_price"] == 3.10
    assert t["pnl"] == 652.20
    assert t["reason"] == "测试判断"
    assert seg["arms"]["ai"]["pnl"] == 652.20
    assert seg["pnl"] == 652.20
    assert seg["equity_curve"][-1] == [D2, 100652.20]


def test_stop_loss_closes_at_bid():
    seg = run_segment(_market_a((1.10, 1.20)), 2024, None, AI_BUY_D1)
    t = seg["arms"]["ai"]["trades"][0]
    # 跌幅 1.10/2.00-1 = -45% <= -40% → 止损；盈亏 656.10-1203.90 = -547.80
    assert t["close_date"] == D2
    assert t["close_price"] == 1.10
    assert t["pnl"] == -547.80


def _expiry_market(day3_quote):
    c2 = _contract("C2", "call", 100, D3, 1.90, 2.00)
    prices = {D1: 100.0, D2: 100.0, D3: 110.0}
    chains = {D1: [c2], D2: [], D3: []}
    quotes = {(D1, "C2"): (1.90, 2.00), (D2, "C2"): (2.00, 2.10)}
    if day3_quote is not None:
        quotes[(D3, "C2")] = day3_quote
    return StubMarket(prices, chains, quotes)


def test_expiry_settles_at_intrinsic_without_quote():
    seg = run_segment(_expiry_market(None), 2024, None, AI_BUY_D1)
    t = seg["arms"]["ai"]["trades"][0]
    # 到期日无报价 → 内在价值 max(0, 110-100) = 10.00 结算
    assert t["close_date"] == D3
    assert t["close_price"] == 10.00
    assert t["pnl"] == 4792.20  # 10*600-3.90-1203.90


def test_expiry_with_quote_uses_bid_not_intrinsic():
    seg = run_segment(_expiry_market((2.00, 2.10)), 2024, None, AI_BUY_D1)
    t = seg["arms"]["ai"]["trades"][0]
    # 到期日有报价 → 按 bid 2.00 平仓，哪怕内在价值是 10.00
    assert t["close_date"] == D3
    assert t["close_price"] == 2.00
    assert t["pnl"] == -7.80  # 2*600-3.90-1203.90


# ---------------- 入场硬检查 ----------------

def test_zero_fill_event_when_volume_zero():
    c1 = _contract("C1", "call", 100, "2024-02-01", 1.90, 2.00, volume=0)
    market = StubMarket({D1: 100.0}, {D1: [c1]}, {(D1, "C1"): (1.90, 2.00)})
    seg = run_segment(market, 2024, None, AI_BUY_D1)
    assert all(not a["trades"] for a in seg["arms"].values())
    assert seg["pnl"] == 0.0
    assert any(e["type"] == "zero_fill" for e in seg["events"])
    assert "零成交 1 笔已按规则关闭" in seg["reconciliation"]["notes"]
    assert seg["reconciliation"]["ok"] is True


def test_duplicate_position_blocked():
    c1 = _contract("C1", "call", 100, "2024-02-01", 1.90, 2.00)
    prices = {D1: 100.0, D2: 100.0}
    chains = {D1: [c1], D2: [c1]}
    quotes = {(D1, "C1"): (1.90, 2.00), (D2, "C1"): (2.00, 2.10)}
    decisions = {D1: {"action": "buy_call", "reason": "第一天"},
                 D2: {"action": "buy_call", "reason": "第二天"}}
    seg = run_segment(StubMarket(prices, chains, quotes), 2024, None, decisions)
    trades = seg["arms"]["ai"]["trades"]
    assert len(trades) == 1  # 第二天同合约被拦截，没有重复开仓
    assert any(e["type"] == "duplicate_blocked" and e["date"] == D2
               for e in seg["events"])
    assert trades[0]["close_date"] is None  # 段末仍持仓


def test_insufficient_budget_skips():
    c1 = _contract("C1", "call", 100, "2024-02-01", 12.90, 13.00)
    market = StubMarket({D1: 100.0}, {D1: [c1]}, {(D1, "C1"): (12.90, 13.00)})
    seg = run_segment(market, 2024, None, AI_BUY_D1)
    # 预算 1250 // 1300 = 0 张 → 跳过
    assert all(not a["trades"] for a in seg["arms"].values())
    assert any(e["type"] == "insufficient_budget" for e in seg["events"])


# ---------------- 手续费与张数 ----------------

def test_fees_deducted_on_both_sides():
    c3 = _contract("C3", "call", 100, "2024-02-01", 11.90, 12.00, volume=50)
    prices = {D1: 100.0, D2: 100.0}
    chains = {D1: [c3], D2: []}
    quotes = {(D1, "C3"): (11.90, 12.00), (D2, "C3"): (18.00, 18.10)}
    seg = run_segment(StubMarket(prices, chains, quotes), 2024, None, AI_BUY_D1)
    t = seg["arms"]["ai"]["trades"][0]
    # 预算 1250 // 1200 = 1 张；买入成本 1200+0.65，卖出到账 1800-0.65
    # 涨幅恰为 +50% → 触发止盈（>= 边界）；盈亏 1799.35-1200.65 = 598.70
    assert t["pnl"] == 598.70
    assert seg["arms"]["ai"]["equity"][-1] == [D2, 25598.70]


# ---------------- 对账与确定性 ----------------

def test_reconciliation_replay_matches():
    seg = run_segment(_market_a((3.10, 3.20)), 2024, None, AI_BUY_D1)
    rec = seg["reconciliation"]
    assert rec["ok"] is True
    assert not any("差额" in n for n in rec["notes"])


def test_run_segment_deterministic():
    market = _market_a((3.10, 3.20))
    first = run_segment(market, 2024, None, AI_BUY_D1)
    second = run_segment(market, 2024, None, AI_BUY_D1)
    assert first == second


# ---------------- run_all 与报告 fixture 同构 ----------------

def _shape(value):
    if isinstance(value, dict):
        return {k: _shape(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_shape(value[0])] if value else []
    if isinstance(value, bool):
        return "bool"
    if isinstance(value, (int, float)):
        return "num"
    if isinstance(value, str):
        return "str"
    if value is None:
        return "none"
    return type(value).__name__


def _assert_same_shape(actual, expected, path="results"):
    if isinstance(expected, dict):
        assert isinstance(actual, dict), path
        assert set(actual.keys()) == set(expected.keys()), (
            "{}: keys {} != {}".format(path, sorted(actual), sorted(expected)))
        for key in expected:
            _assert_same_shape(actual[key], expected[key], path + "." + key)
    elif isinstance(expected, list):
        assert isinstance(actual, list), path
        if expected and actual:
            _assert_same_shape(actual[0], expected[0], path + "[0]")
    else:
        assert _shape(actual) == _shape(expected), (
            "{}: {} != {}".format(path, _shape(actual), _shape(expected)))


def test_run_all_matches_fixture_shape():
    c1 = _contract("C1", "call", 100, "2024-02-01", 1.90, 2.00)
    prices = {D1: 100.0, D2: 100.0, "2025-01-02": 100.0}
    chains = {D1: [c1], D2: [], "2025-01-02": []}
    quotes = {(D1, "C1"): (1.90, 2.00), (D2, "C1"): (3.10, 3.20)}
    market = StubMarket(prices, chains, quotes)
    results = run_all(market, None, {2024: AI_BUY_D1, 2025: {}})
    _assert_same_shape(results, make_fixture())
    # 占位口径：进化版未注入前为本金水平，proposals 为空列表
    assert results["evolution"]["proposals"] == []
    assert results["valid"]["evolved"]["pnl"] == 0.0
    assert results["meta"]["start_cash"] == 100000
    assert results["learn"]["reconcile_ok"] is True
