# -*- coding: utf-8 -*-
"""交易引擎：逐日驱动四个策略臂在真实期权链上模拟成交。

口径（定版，不许改）：
- 四个臂各自独立账户，每臂起始资金 25,000 美元；只买不卖开仓。
- 每日顺序：先出场（止盈/止损/到期结算），再入场（信号 → 选合约 → 硬检查 → 成交）。
- 出场：持仓当日有报价按 bid 盯市，涨幅 >= take_profit（默认 +50%）或
  跌幅 <= stop_loss（默认 -40%）按当日 bid 平仓；到到期日当天仍未平仓的，
  按当日 bid 平仓，当日无报价则按内在价值结算
  （call: max(0, spot-strike)，put: max(0, strike-spot)，spot 取到期日收盘）。
- 入场硬检查：同臂已有同一合约持仓 → 拦截记事件；选中合约 ask 缺失/<=0
  或当日 volume==0 → 记「零成交」事件跳过；每笔权利金预算 = 该臂当前现金
  的 budget_frac（默认 5%），张数 = int(预算 // (ask*100))，小于 1 张跳过。
- 买入价 = 当日 ask，每张手续费 fee_per_contract（默认 0.65 美元），买卖各收一次。
- 每日收盘权益 = 现金 + 持仓按 bid 盯市（无报价按最近一日 bid，再无按成本）。
- 每段结束用成交现金流重放，与引擎内现金逐臂对账，差额写进对账 notes。

run_segment 是纯函数式：同输入同输出，不改全局状态、不改入参，
影子验证靠重跑它来比对。纯标准库、零依赖、确定性（无随机、无当前时间）。
"""

from datetime import date

from paper_desk import strategies

ENGINE_DEFAULTS = {
    "take_profit": 0.50,        # 止盈线：涨幅 >= 此值平仓
    "stop_loss": -0.40,         # 止损线：跌幅 <= 此值平仓
    "fee_per_contract": 0.65,   # 每张手续费（美元），买卖各收一次
    "budget_frac": 0.05,        # 每笔权利金预算占该臂当前现金的比例
    "start_cash_per_arm": 25000.0,
    "multiplier": 100,          # 期权乘数
    "closes_window": 60,        # 喂给信号函数的收盘窗口长度
}

ARM_REASONS = {
    "trend": "趋势信号：收盘站上 50 日均线、近 20 日上涨",
    "pullback": "回调信号：近 5 日跌幅达标且大势未坏",
    "defense": "防守信号：当日急跌且中期弱势",
    "ai": "AI 判断",
}


def _effective_cfg(cfg):
    """合并默认参数：策略默认 ← 引擎默认 ← 调用方 cfg（不改入参）。"""
    merged = dict(strategies.DEFAULT_CONFIG)
    merged.update(ENGINE_DEFAULTS)
    if cfg:
        merged.update(cfg)
    return merged


def _reason_for(arm, day, decisions):
    """成交理由：AI 臂用回放判断自带的理由，其余臂用信号说明。"""
    if arm == "ai":
        rec = (decisions or {}).get(day) or {}
        if rec.get("reason"):
            return str(rec["reason"])
    return ARM_REASONS[arm]


def _close_position(state, pos, day, price, fee, mult):
    """按 price 平仓：现金入账（扣卖出手续费），回填成交记录。"""
    proceeds = price * pos["qty"] * mult - fee * pos["qty"]
    state["cash"] += proceeds
    state["flows"].append(proceeds)
    trade = pos["trade"]
    trade["close_date"] = day
    trade["close_price"] = round(price, 2)
    trade["pnl"] = round(proceeds - pos["cost"], 2)
    state["positions"].remove(pos)


def _pick_contract(market, day, kind, cfg):
    """选合约：cfg 带 delta_target 时在到期区间内挑 delta 最接近目标的
    （比纯平值少付时间价值）；否则用 market.pick_atm 的平值口径。"""
    target = cfg.get("delta_target")
    if not target:
        return market.pick_atm(day, kind)
    best = None
    for c in market.chain(day):
        if c.get("type") != kind:
            continue
        try:
            dte = (date.fromisoformat(c["expiration"]) - date.fromisoformat(day)).days
        except Exception:
            continue
        if not (20 <= dte <= 50):
            continue
        if not c.get("ask") or not c.get("volume"):
            continue
        score = abs(abs(float(c.get("delta") or 0)) - float(target))
        if best is None or score < best[0]:
            best = (score, c)
    if best is not None:
        return best[1]
    return market.pick_atm(day, kind)


def run_segment(market, year, cfg, decisions):
    """跑一个年份段，返回该段的完整结果（内部结构，供 run_all 组装）。

    返回键：year / period / start_cash（四臂合计）/ pnl（四臂合计，
    = 期末总权益 - 起始资金）/ equity_curve（四臂合计逐日权益）/
    arms{臂: {pnl, trades, equity}} / events / reconciliation{ok, notes}。
    trades 每笔键与报告 fixture 完全一致：
    date/action/kind/strike/expiry/premium/close_date/close_price/pnl/reason；
    段末仍未平仓的，close_date 为 None、close_price 与 pnl 按期末盯市计。
    """
    cfg = _effective_cfg(cfg)
    decisions = decisions or {}
    fee = float(cfg["fee_per_contract"])
    mult = cfg["multiplier"]
    start = float(cfg["start_cash_per_arm"])
    days = market.days(year)

    arms = {
        name: {"cash": start, "positions": [], "trades": [], "flows": []}
        for name in strategies.ARM_NAMES
    }
    events = []
    equity_curve = []
    arm_equity = {name: [] for name in strategies.ARM_NAMES}
    peak_equity = start * len(strategies.ARM_NAMES)
    brake_until = -1
    brake_armed = False

    for day_idx, day in enumerate(days):
        spot = market.spot(day)

        # ---------- 1. 出场 ----------
        for name in strategies.ARM_NAMES:
            state = arms[name]
            for pos in list(state["positions"]):
                q = market.quote(pos["contract_id"], day)
                if q is not None:
                    pos["last_bid"] = q[0]
                if day >= pos["expiry"]:
                    # 到期结算：有报价按 bid，无报价按内在价值（到期日收盘）
                    if q is not None:
                        price = q[0]
                    else:
                        settle = market.closes(pos["expiry"], 1)
                        s = settle[-1] if settle else spot
                        if pos["kind"] == "call":
                            price = max(0.0, s - pos["strike"])
                        else:
                            price = max(0.0, pos["strike"] - s)
                    _close_position(state, pos, day, price, fee, mult)
                elif q is not None:
                    bid = q[0]
                    change = bid / pos["entry_price"] - 1
                    time_stop = cfg.get("time_stop_days")
                    held = day_idx - pos.get("entry_idx", day_idx)
                    pos["peak_bid"] = max(pos.get("peak_bid", pos["entry_price"]), bid)
                    exit_now = False
                    mdte = cfg.get("min_dte_exit")
                    if mdte is not None:
                        from datetime import date as _d
                        if (_d.fromisoformat(pos["expiry"]) - _d.fromisoformat(day)).days < int(mdte):
                            exit_now = True
                    sma = cfg.get("spot_stop_ma")
                    if not exit_now and sma:
                        cs = market.closes(day, int(sma))
                        if len(cs) >= int(sma):
                            ma = sum(cs[-int(sma):]) / int(sma)
                            if (pos["kind"] == "call" and spot < ma) or \
                               (pos["kind"] == "put" and spot > ma):
                                exit_now = True
                    tr = cfg.get("trailing_stop")
                    if (not exit_now and tr is not None
                            and pos["peak_bid"] > pos["entry_price"]
                            and bid <= pos["peak_bid"] * (1 - float(tr))):
                        exit_now = True
                    tp, sl = cfg.get("take_profit"), cfg.get("stop_loss")
                    if (not exit_now and ((tp is not None and change >= tp)
                            or (sl is not None and change <= sl)
                            or (time_stop and held >= int(time_stop)))):
                        exit_now = True
                    if exit_now:
                        _close_position(state, pos, day, bid, fee, mult)

        # ---------- 2. 入场 ----------
        closes = market.closes(day, int(cfg["closes_window"]))
        if day_idx <= brake_until:
            events.append({"date": day, "arm": "-", "type": "dd_brake",
                           "contract_id": None})
        exempt = set(cfg.get("brake_exempt_arms") or [])
        for name in strategies.ARM_NAMES:
            if day_idx <= brake_until and name not in exempt:
                continue
            state = arms[name]
            kind = strategies.signal_for(name, closes, day, decisions, cfg)
            if kind is None:
                continue
            iv_cap = cfg.get("iv_max_pct")
            if iv_cap is not None and hasattr(market, "iv_percentile"):
                pct = market.iv_percentile(day)
                if pct is not None and pct > float(iv_cap):
                    events.append({"date": day, "arm": name, "type": "iv_gate",
                                   "contract_id": None})
                    continue
            contract = _pick_contract(market, day, kind, cfg)
            if contract is None:
                events.append({"date": day, "arm": name, "type": "no_contract",
                               "contract_id": None})
                continue
            cid = contract["contract_id"]
            if any(p["contract_id"] == cid for p in state["positions"]):
                events.append({"date": day, "arm": name,
                               "type": "duplicate_blocked", "contract_id": cid})
                continue
            ask = contract.get("ask")
            volume = contract.get("volume")
            if ask is None or ask <= 0 or not volume:
                events.append({"date": day, "arm": name,
                               "type": "zero_fill", "contract_id": cid})
                continue
            budget = state["cash"] * float(cfg["budget_frac"])
            qty = int(budget // (ask * mult))
            if qty < 1:
                events.append({"date": day, "arm": name,
                               "type": "insufficient_budget", "contract_id": cid})
                continue
            cost = ask * qty * mult + fee * qty
            if cost > state["cash"]:
                events.append({"date": day, "arm": name,
                               "type": "cost_exceeds_cash", "contract_id": cid})
                continue
            state["cash"] -= cost
            state["flows"].append(-cost)
            trade = {
                "date": day,
                "action": "buy",
                "kind": kind,
                "qty": qty,
                "strike": float(contract["strike"]),
                "expiry": contract["expiration"],
                "premium": round(float(ask), 2),
                "close_date": None,
                "close_price": None,
                "pnl": None,
                "reason": _reason_for(name, day, decisions),
            }
            state["trades"].append(trade)
            bid = contract.get("bid")
            state["positions"].append({
                "contract_id": cid,
                "kind": kind,
                "strike": float(contract["strike"]),
                "expiry": contract["expiration"],
                "qty": qty,
                "entry_price": float(ask),
                "entry_idx": day_idx,
                "cost": cost,
                "last_bid": float(bid) if bid else None,
                "trade": trade,
            })

        # ---------- 3. 每日权益 ----------
        total = 0.0
        for name in strategies.ARM_NAMES:
            state = arms[name]
            eq = state["cash"]
            for pos in state["positions"]:
                q = market.quote(pos["contract_id"], day)
                if q is not None:
                    pos["last_bid"] = q[0]
                mark = pos["last_bid"]
                if mark is None:
                    mark = pos["entry_price"]
                eq += mark * pos["qty"] * mult
            arm_equity[name].append([day, round(eq, 2)])
            total += eq
        equity_curve.append([day, round(total, 2)])
        # 组合回撤刹车（带迟滞）：总权益自高点回落超过 dd_brake 才武装一次，
        # 暂停 dd_pause_days 天；权益回到阈值之上才解除武装状态，
        # 避免在阈值下方反复重触发、把大半年都刹停。
        peak_equity = max(peak_equity, total)
        dd = cfg.get("dd_brake")
        if dd:
            threshold = peak_equity * (1 - float(dd))
            if total > threshold:
                brake_armed = False
            elif not brake_armed and day_idx > brake_until:
                brake_until = day_idx + int(cfg.get("dd_pause_days", 10))
                brake_armed = True

    # ---------- 段末：未平仓按期末盯市计未实现盈亏 ----------
    arm_results = {}
    for name in strategies.ARM_NAMES:
        state = arms[name]
        for pos in state["positions"]:
            mark = pos["last_bid"]
            if mark is None:
                mark = pos["entry_price"]
            trade = pos["trade"]
            trade["close_price"] = round(mark, 2)
            trade["pnl"] = round(mark * pos["qty"] * mult - pos["cost"], 2)
        final_eq = arm_equity[name][-1][1] if arm_equity[name] else start
        arm_results[name] = {
            "pnl": round(final_eq - start, 2),
            "trades": state["trades"],
            "equity": arm_equity[name],
        }

    # ---------- 对账：成交现金流重放 vs 引擎现金 ----------
    notes = []
    zero_fills = sum(1 for e in events if e["type"] == "zero_fill")
    if zero_fills:
        notes.append("零成交 {} 笔已按规则关闭".format(zero_fills))
    reconcile_ok = True
    for name in strategies.ARM_NAMES:
        state = arms[name]
        replay = start + sum(state["flows"])
        diff = replay - state["cash"]
        if abs(diff) > 0.01:
            reconcile_ok = False
            notes.append("{} 臂现金对账差额 {:+.2f}".format(name, diff))

    total_pnl = round(sum(a["pnl"] for a in arm_results.values()), 2)
    return {
        "year": int(year),
        "period": "{}..{}".format(days[0], days[-1]) if days else "",
        "start_cash": start * len(strategies.ARM_NAMES),
        "pnl": total_pnl,
        "equity_curve": equity_curve,
        "arms": arm_results,
        "events": events,
        "reconciliation": {"ok": reconcile_ok, "notes": notes},
    }


def run_all(market, cfg, decisions_by_year):
    """跑学习段 2024 + 验证段 2025（均为老版 cfg），组装成报告用 results。

    结构与 tests/test_report.py 的 make_fixture() 完全一致：
    meta / learn{arms, reconcile_ok, notes} / evolution{proposals, summary}
    / valid{old{pnl, equity}, evolved{pnl, equity}}。
    进化版由外层后续注入，这里 evolved 只放本金水平占位。
    对账为整场口径：两段任一段对不上，reconcile_ok 即为 False，
    验证段的 notes 以「验证段：」前缀并入。
    """
    decisions_by_year = decisions_by_year or {}

    def _decisions(year):
        return (decisions_by_year.get(year)
                or decisions_by_year.get(str(year)) or {})

    learn = run_segment(market, 2024, cfg, _decisions(2024))
    valid = run_segment(market, 2025, cfg, _decisions(2025))

    notes = list(learn["reconciliation"]["notes"])
    for note in valid["reconciliation"]["notes"]:
        notes.append("验证段：" + note)
    reconcile_ok = (learn["reconciliation"]["ok"]
                    and valid["reconciliation"]["ok"])

    start_cash = learn["start_cash"]
    valid_curve = valid["equity_curve"]
    if valid_curve:
        evolved_equity = [
            [valid_curve[0][0], start_cash],
            [valid_curve[-1][0], start_cash],
        ]
    else:
        evolved_equity = []

    return {
        "meta": {
            "learn_period": learn["period"],
            "valid_period": valid["period"],
            "start_cash": start_cash,
        },
        "learn": {
            "arms": {
                name: {"pnl": learn["arms"][name]["pnl"],
                       "trades": learn["arms"][name]["trades"]}
                for name in strategies.ARM_NAMES
            },
            "reconcile_ok": reconcile_ok,
            "notes": notes,
        },
        "evolution": {"proposals": [], "summary": ""},
        "valid": {
            "old": {"pnl": valid["pnl"], "equity": valid_curve},
            "evolved": {"pnl": 0.0, "equity": evolved_equity},
        },
    }
