"""market.MarketData 单元测试：全部使用 tmp_path 下自建的小 fixture CSV。"""

import csv

import pytest

from paper_desk.market import MarketData

SPY_ROWS = [
    ("2024-01-02", 100.0),
    ("2024-01-03", 101.0),
    ("2024-01-04", 102.0),
    ("2024-01-05", 103.0),
]

# 2024-01-04 现价 102。到期天数自 2024-01-04 起算：
# C_FAR_ATM 71 天（区间外，行权价最贴现价）、C_NEAR 26 天、C_MID 37 天、
# C_TIE_NEAR 21 天与 C_TIE_FAR 47 天同为行权价距离 1（验并列取更近到期）。
CHAIN_ROWS = [
    # date, contract_id, expiration, strike, type, bid, ask
    ("2024-01-04", "C_FAR_ATM", "2024-03-15", 102.0, "call", 3.0, 3.2),
    ("2024-01-04", "C_NEAR", "2024-01-30", 105.0, "call", 1.0, 1.2),
    ("2024-01-04", "C_MID", "2024-02-10", 101.0, "call", 2.0, 2.2),
    ("2024-01-04", "C_TIE_FAR", "2024-02-20", 103.0, "call", 1.8, 2.0),
    ("2024-01-04", "C_TIE_NEAR", "2024-01-25", 103.0, "call", 1.5, 1.7),
    ("2024-01-04", "P_ATM", "2024-01-30", 102.0, "put", 0.9, 1.1),
    ("2024-01-02", "C_OLD", "2024-01-30", 100.0, "call", 1.1, 1.3),
]


def _write_csv(path, header, rows):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(header)
        writer.writerows(rows)


@pytest.fixture()
def market(tmp_path):
    _write_csv(
        tmp_path / "spy.csv",
        ["date", "open", "high", "low", "close", "volume"],
        [(d, c, c, c, c, 1000) for d, c in SPY_ROWS],
    )
    _write_csv(
        tmp_path / "chain_2024.csv",
        [
            "date", "contract_id", "expiration", "strike", "type", "bid",
            "ask", "implied_volatility", "delta", "open_interest", "volume",
        ],
        [r + (0.2, 0.5, 100, 10) for r in CHAIN_ROWS],
    )
    return MarketData(str(tmp_path))


def test_days_sorted_and_chain_only(market):
    assert market.days(2024) == ["2024-01-02", "2024-01-04"]
    assert market.days(2025) == []


def test_spot(market):
    assert market.spot("2024-01-03") == 101.0
    assert market.spot("2024-01-04") == 102.0


def test_closes_window(market):
    assert market.closes("2024-01-04", 2) == [101.0, 102.0]
    assert market.closes("2024-01-04", 1) == [102.0]


def test_closes_insufficient_history_returns_available(market):
    assert market.closes("2024-01-05", 10) == [100.0, 101.0, 102.0, 103.0]
    assert market.closes("2024-01-03", 5) == [100.0, 101.0]


def test_chain_numeric_types(market):
    rows = market.chain("2024-01-04")
    assert len(rows) == 6
    one = next(r for r in rows if r["contract_id"] == "C_MID")
    assert one["strike"] == 101.0 and isinstance(one["strike"], float)
    assert isinstance(one["bid"], float) and isinstance(one["delta"], float)
    assert market.chain("2024-01-03") == []


def test_quote_hit(market):
    assert market.quote("C_MID", "2024-01-04") == (2.0, 2.2)
    assert market.quote("C_OLD", "2024-01-02") == (1.1, 1.3)


def test_quote_miss(market):
    assert market.quote("NOPE", "2024-01-04") is None
    assert market.quote("C_MID", "2024-01-02") is None  # 合约在，但那天没报价


def test_pick_atm_nearest_strike_with_tiebreak(market):
    picked = market.pick_atm("2024-01-04", "call")
    # 距离 1 的有 C_MID(37 天) 与 C_TIE_NEAR(21 天)/C_TIE_FAR(47 天)，取到期最近
    assert picked["contract_id"] == "C_TIE_NEAR"
    put = market.pick_atm("2024-01-04", "put")
    assert put["contract_id"] == "P_ATM"


def test_pick_atm_dte_filter(market):
    # 默认区间 20-50 天：行权价完全贴现价的 C_FAR_ATM（71 天）必须被滤掉
    picked = market.pick_atm("2024-01-04", "call")
    assert picked["contract_id"] != "C_FAR_ATM"
    # 放宽区间后它就是最近的
    far = market.pick_atm("2024-01-04", "call", dte_min=60, dte_max=90)
    assert far["contract_id"] == "C_FAR_ATM"
    # 区间内无候选
    assert market.pick_atm("2024-01-04", "call", dte_min=55, dte_max=60) is None
