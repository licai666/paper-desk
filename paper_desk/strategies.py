# -*- coding: utf-8 -*-
"""策略层：只回答「今天开不开仓、开哪边」，出场（止盈/止损/到期）由引擎统一管。

四个臂：
- trend    趋势臂：大势向上时顺势买看涨。
- pullback 回调臂：大势没坏、短线跌多了，买看涨抄回调。
- defense  防守臂：当日急跌且中期弱势确认，买看跌防守。
- ai       AI 臂：回放制作阶段真 AI 的逐日判断（运行时不调模型）。

全部参数从 cfg 读（DEFAULT_CONFIG 给默认值），进化就是改这份 config，
函数里不写死任何阈值。closes 为收盘价序列（旧→新，最后一根是当日）。
数据不足以判断时一律返回 None（不开仓），不猜。
"""

# 三个规则臂的默认参数；进化时改这里的值即可，函数签名不变。
DEFAULT_CONFIG = {
    "trend_ret20_min": 0.0,      # 趋势臂：近 20 日涨幅须大于此值
    "pullback_ret5_max": -0.03,  # 回调臂：近 5 日跌幅须小于等于此值（默认 -3%）
    "defense_day_drop": -0.015,  # 防守臂：当日跌幅须小于等于此值（默认 -1.5%）
}

ARM_NAMES = ["trend", "pullback", "defense", "ai"]


def _ma(closes, n):
    """最近 n 根收盘的均线；数据不足返回 None。"""
    if len(closes) < n:
        return None
    return sum(closes[-n:]) / n


def _ret(closes, n):
    """近 n 个交易日的涨跌幅（今收 / n 日前收 - 1）；数据不足返回 None。"""
    if len(closes) < n + 1:
        return None
    return closes[-1] / closes[-n - 1] - 1


def signal_trend(closes: list, cfg: dict):
    """趋势臂：收盘在 50 日均线之上，且近 20 日涨幅 > cfg['trend_ret20_min']
    → 'call'（顺势买看涨），否则 None。closes 不足 50 根返回 None。"""
    ma50 = _ma(closes, 50)
    if ma50 is None:
        return None
    ret20 = _ret(closes, 20)
    if ret20 is None:
        return None
    if closes[-1] > ma50 and ret20 > cfg.get("trend_ret20_min", 0.0):
        return "call"
    return None


def signal_pullback(closes: list, cfg: dict):
    """回调臂两种模式：
    - stabilize（cfg pullback_mode='stabilize'）：近 5 日跌幅达标、收盘贴住
      20 日线（不低于其 99%）、且当日收阳企稳 → 'call'。
    - 默认（旧版）：近 5 日跌幅 <= cfg['pullback_ret5_max']，
    且收盘仍在均线之上（大势没坏）→ 'call'，否则 None。"""
    if cfg.get("pullback_mode") == "stabilize":
        ma20 = _ma(closes, 20)
        if ma20 is None or len(closes) < 2:
            return None
        ret5 = _ret(closes, 5)
        if ret5 is None:
            return None
        if (ret5 <= cfg.get("pullback_ret5_max", -0.02)
                and closes[-1] >= ma20 * 0.99
                and closes[-1] > closes[-2]):
            return "call"
        return None
    ma_window = int(cfg.get("pullback_ma_window", 50))
    ma = _ma(closes, ma_window)
    if ma is None:
        return None
    ret5 = _ret(closes, 5)
    if ret5 is None:
        return None
    if ret5 <= cfg.get("pullback_ret5_max", -0.03) and closes[-1] > ma:
        return "call"
    return None


def signal_defense(closes: list, cfg: dict):
    """防守臂：当日跌幅 <= cfg['defense_day_drop']（急跌），
    且近 20 日涨幅为负（弱势确认，不接第一根飞刀）→ 'put'，否则 None。
    closes 不足 21 根返回 None。"""
    day = _ret(closes, 1)
    ret20 = _ret(closes, 20)
    if day is None or ret20 is None:
        return None
    if day <= cfg.get("defense_day_drop", -0.015) and ret20 < 0:
        return "put"
    return None


def signal_ai(date: str, decisions: dict):
    """AI 臂：查回放判断表 decisions[date]['action']：
    'buy_call' → 'call'，'buy_put' → 'put'，'skip' 或无记录 → None。"""
    rec = decisions.get(date)
    if not rec:
        return None
    action = rec.get("action")
    if action == "buy_call":
        return "call"
    if action == "buy_put":
        return "put"
    return None


def signal_for(arm, closes, date, decisions, cfg):
    """统一分发：按臂名调用对应信号函数。未知臂名抛 ValueError。"""
    if arm == "trend":
        return signal_trend(closes, cfg)
    if arm == "pullback":
        return signal_pullback(closes, cfg)
    if arm == "defense":
        return signal_defense(closes, cfg)
    if arm == "ai":
        return signal_ai(date, decisions)
    raise ValueError(f"unknown arm: {arm!r}")
