# -*- coding: utf-8 -*-
"""strategies.py 的测试：手工构造 closes 序列，精确命中/不命中每条规则的边界。"""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from paper_desk.strategies import (
    DEFAULT_CONFIG,
    signal_ai,
    signal_defense,
    signal_for,
    signal_pullback,
    signal_trend,
)

CFG = dict(DEFAULT_CONFIG)


# ---------- 趋势臂 ----------

def test_trend_hit():
    # 直线上涨 60 天：收盘 159，50 日均线 134.5，近 20 日涨幅约 +14.4%
    closes = [100.0 + i for i in range(60)]
    assert signal_trend(closes, CFG) == "call"


def test_trend_miss_below_ma():
    # 直线下跌：收盘 141，50 日均线 165.5，在均线之下
    closes = [200.0 - i for i in range(60)]
    assert signal_trend(closes, CFG) is None


def test_trend_miss_ret20_exactly_zero():
    # 收盘 100 在均线 88.4 之上，但 20 日前也是 100，涨幅恰为 0，不大于阈值 0
    closes = [80.0] * 29 + [100.0] * 21
    assert signal_trend(closes, CFG) is None


def test_trend_miss_close_equals_ma():
    # 完全走平：收盘恰等于 50 日均线，不算「在均线之上」
    closes = [100.0] * 60
    assert signal_trend(closes, CFG) is None


def test_trend_insufficient_data():
    assert signal_trend([100.0 + i for i in range(49)], CFG) is None


def test_trend_config_threshold_change():
    # 同一序列：默认阈值 0 命中；把 trend_ret20_min 抬到 0.20 后不再命中
    closes = [100.0 + i for i in range(60)]  # 近 20 日涨幅约 +14.4%
    assert signal_trend(closes, CFG) == "call"
    cfg2 = dict(CFG, trend_ret20_min=0.20)
    assert signal_trend(closes, cfg2) is None


# ---------- 回调臂 ----------

def test_pullback_hit():
    # 长期在 90 上方、近期冲到 100 后 5 日跌到 96（-4.0%），收盘仍在均线 91.12 之上
    closes = [90.0] * 45 + [100.0] * 5 + [96.0]
    assert signal_pullback(closes, CFG) == "call"


def test_pullback_miss_shallow_drop():
    # 只跌到 98（5 日 -2.0%），没跌够 -3%
    closes = [90.0] * 45 + [100.0] * 5 + [98.0]
    assert signal_pullback(closes, CFG) is None


def test_pullback_miss_below_ma():
    # 5 日跌 -10% 跌幅够，但收盘 90 已跌破均线 99.8，大势坏了不抄
    closes = [100.0] * 50 + [90.0]
    assert signal_pullback(closes, CFG) is None


def test_pullback_boundary_with_config():
    # 用二进制精确的阈值 -0.25 测临界：5 日恰跌 -25% 命中，再浅一点（-24%）不命中
    base = [60.0] * 45 + [100.0] * 5
    cfg = dict(CFG, pullback_ret5_max=-0.25)
    assert signal_pullback(base + [75.0], cfg) == "call"   # 75/100-1 = -0.25 整
    assert signal_pullback(base + [76.0], cfg) is None     # -0.24，差一点


def test_pullback_insufficient_data():
    assert signal_pullback([100.0] * 30, CFG) is None


# ---------- 防守臂 ----------

def test_defense_hit():
    # 缓跌趋势中当日再跌约 -3.5%，且 20 日涨幅为负（弱势确认）
    closes = [100.0 - 0.5 * i for i in range(29)] + [83.0]
    assert signal_defense(closes, CFG) == "put"


def test_defense_miss_when_ret20_positive():
    # 当日跌 -6.25% 够急，但 20 日涨幅为正（强势中的单日回调），不防守
    closes = [100.0 + i for i in range(29)] + [120.0]
    assert signal_defense(closes, CFG) is None


def test_defense_boundary_with_config():
    # 阈值设 -0.25：当日恰跌 -25% 命中；只跌 -24% 不命中
    base = [110.0] * 20 + [100.0]
    cfg = dict(CFG, defense_day_drop=-0.25)
    assert signal_defense(base + [75.0], cfg) == "put"
    assert signal_defense(base + [76.0], cfg) is None


def test_defense_insufficient_data():
    assert signal_defense([100.0] * 10, CFG) is None


# ---------- AI 臂 ----------

DECISIONS = {
    "2024-01-04": {"action": "buy_call", "reason": "趋势向上"},
    "2024-01-05": {"action": "buy_put", "reason": "急跌防守"},
    "2024-01-08": {"action": "skip", "reason": "看不清"},
}


def test_ai_buy_call():
    assert signal_ai("2024-01-04", DECISIONS) == "call"


def test_ai_buy_put():
    assert signal_ai("2024-01-05", DECISIONS) == "put"


def test_ai_skip_and_missing():
    assert signal_ai("2024-01-08", DECISIONS) is None
    assert signal_ai("2024-01-09", DECISIONS) is None


# ---------- 统一分发 ----------

def test_signal_for_dispatch():
    closes = [100.0 + i for i in range(60)]
    assert signal_for("trend", closes, "2024-01-04", DECISIONS, CFG) == "call"
    assert signal_for("ai", closes, "2024-01-05", DECISIONS, CFG) == "put"
    assert signal_for("defense", closes, "2024-01-04", DECISIONS, CFG) is None
    with pytest.raises(ValueError):
        signal_for("nope", closes, "2024-01-04", DECISIONS, CFG)
