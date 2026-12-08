# -*- coding: utf-8 -*-
"""report.py 的测试：用一个小 fixture 验证报告能生成、新结构的关键内容都在。

报告结构（2026-12-09 定版）：主对比＝没 AI vs 有 AI（2022–2025 逐季）；
AI 做了什么（AI 策略逐年 + AI 教练账本）；规矩对照；逐笔明细；对账与页脚。
不依赖引擎，fixture 在本文件内构造。
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from paper_desk.report import render_report


def _trade(date, pnl, kind="call", reason="站上 20 日线"):
    return {
        "date": date,
        "action": "buy",
        "qty": 2,
        "kind": kind,
        "strike": 450.0,
        "expiry": "2022-02-18",
        "premium": 6.20,
        "close_date": "2022-01-20",
        "close_price": 9.30,
        "pnl": pnl,
        "reason": reason,
    }


Q = ["2022Q1", "2022Q2", "2022Q3", "2022Q4"]
A_MAP = {"2022Q1": 1000, "2022Q2": 2000, "2022Q3": -500, "2022Q4": 3000}     # 合计 5,500
B_MAP = {"2022Q1": 1500, "2022Q2": 2600, "2022Q3": -300, "2022Q4": 4200}     # 合计 8,000
BAI_MAP = {"2022Q1": 500, "2022Q2": 600, "2022Q3": 200, "2022Q4": 1200}      # 合计 2,500


def make_fixture():
    return {
        "meta": {"start_cash": 100000},
        "ab": {
            "quarters": Q, "a": A_MAP, "b": B_MAP, "b_ai": BAI_MAP,
            "a_trades": 40, "b_trades": 55,
            "a_capital": 75000, "b_capital": 100000,
            "ai_years": {"2022": {"pnl": -100, "n": 2}, "2023": {"pnl": 2600, "n": 9}},
        },
        "rolling_q": {
            "quarters": Q, "frozen_v3": A_MAP, "rolling_q": B_MAP,
            "rounds": [{"after": "2022Q2", "cfg_after": {},
                        "proposals": [{"text": "采纳示例：止损收紧", "adopted": True,
                                       "changes": {"stop_loss": -0.4},
                                       "shadow_before": 1000, "shadow_after": 1500},
                                      {"text": "否决示例", "adopted": False,
                                       "changes": {}, "shadow_before": 1000, "shadow_after": 900}]}],
        },
        "rolling": {
            "years": [2022],
            "frozen_naive": {"2022": -100},
            "frozen_v3": {"2022": 900},
        },
        "learn": {
            "arms": {
                "trend": {"pnl": 1000, "trades": [_trade("2022-01-05", 310.0),
                                                  _trade("2022-03-11", 690.0)]},
                "pullback": {"pnl": -500, "trades": [_trade("2022-04-06", -500.0)]},
                "defense": {"pnl": 2000, "trades": [_trade("2022-06-15", 2000.0, kind="put",
                                                           reason="急跌买看跌")]},
                "ai": {"pnl": 3000, "trades": [_trade("2022-02-09", 3000.0,
                                                      reason="AI 判断：趋势确立")]},
            },
            "reconcile_ok": True,
            "notes": ["零成交 1 笔已按规则关闭"],
        },
        "valid": {
            "arms": {
                "trend": {"pnl": 500, "trades": [_trade("2023-01-05", 500.0)]},
                "pullback": {"pnl": 0, "trades": []},
                "defense": {"pnl": 0, "trades": []},
                "ai": {"pnl": 700, "trades": [_trade("2023-02-09", 700.0)]},
            },
            "reconcile_ok": True,
            "notes": [],
        },
    }


def _render(tmp_path):
    out = tmp_path / "report.html"
    render_report(make_fixture(), str(out))
    return out


def test_report_file_created(tmp_path):
    out = _render(tmp_path)
    assert out.exists()
    assert out.stat().st_size > 1000


def test_ab_headline(tmp_path):
    text = _render(tmp_path).read_text(encoding="utf-8")
    assert "没 AI 版" in text and "有 AI 版" in text
    assert "+$5,500" in text          # 没 AI 四年合计
    assert "+$8,000" in text          # 有 AI 四年合计
    assert "+$2,500" in text          # AI 策略自己的贡献
    assert "主对比：有 AI vs 没 AI" in text


def test_ai_sections(tmp_path):
    text = _render(tmp_path).read_text(encoding="utf-8")
    assert "AI 策略：自己判断买卖" in text
    assert "+$2,600" in text          # AI 策略 2023 年成绩
    assert "AI 教练：每季看成绩单改规矩" in text
    assert "采纳示例：止损收紧" in text


def test_rules_compare_and_details(tmp_path):
    text = _render(tmp_path).read_text(encoding="utf-8")
    assert "逐笔交易明细（2024 年）" in text
    assert "逐笔交易明细（2025 年）" in text
    assert "两路出信号" in text   # 无流程图文件时的人话兜底行


def test_reconcile_and_footer(tmp_path):
    text = _render(tmp_path).read_text(encoding="utf-8")
    assert "全部对上" in text
    assert "零成交 1 笔已按规则关闭" in text
    assert "Yahoo Finance" in text
    assert "真实买卖报价" in text
    assert "不代表真实收益" in text
