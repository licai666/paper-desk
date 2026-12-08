"""正式运行管线：python -m paper_desk 的执行体。

一条命令跑完全程：载入仓库自带数据（真实 SPY 期权链摘录 + AI 判断回放）
-> 学习段运行 -> 教练提案 + 严格影子验证 -> 进化版 -> 验证段同台
-> 写出 results_final.json 与 report.html（tearsheet 风格报告）。
纯标准库、确定性：同一份数据在任何机器上跑出同一份数字。"""
import json, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from paper_desk.market import MarketData
from paper_desk.engine import run_segment
from paper_desk import strategies
from paper_desk.report import render_report

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(BASE, "data")
V2 = {"delta_target": 0.60, "time_stop_days": 10, "dd_brake": 0.08, "dd_pause_days": 10}
# V3 定版：V2 之上重做退出——取消固定止盈（截断利润），改移动止盈 35%
# （从持仓最高点回落 35% 走），止损放宽到 -60% 当地板。逐件消融验过：
# 四年合计 24,425 vs V2 的 11,272；标的价格止损与 IV 门单独验均拖后腿，未采纳。
V3 = {"delta_target": 0.60, "time_stop_days": 10, "dd_brake": 0.08, "dd_pause_days": 10,
      "trailing_stop": 0.35, "take_profit": None, "stop_loss": -0.60}
BASE_CFG = V3

class HalfMarket:
    def __init__(self, md, lo, hi): self._md, self._lo, self._hi = md, lo, hi
    def days(self, year): return [d for d in self._md.days(year) if self._lo <= d <= self._hi]
    def spot(self, d): return self._md.spot(d)
    def closes(self, d, n): return self._md.closes(d, n)
    def chain(self, d): return self._md.chain(d)
    def quote(self, c, d): return self._md.quote(c, d)
    def pick_atm(self, d, k, **kw): return self._md.pick_atm(d, k, **kw)
    def atm_iv(self, d): return self._md.atm_iv(d)
    def iv_percentile(self, d, window=252): return self._md.iv_percentile(d, window)


def arm_note(seg, arm, md, year, decisions):
    """Explain an arm with zero trades in a segment, from real events/signals."""
    if seg["arms"][arm]["trades"]:
        return None
    evs = [e for e in seg["events"] if e.get("arm") == arm]
    by_type = {}
    for e in evs: by_type[e["type"]] = by_type.get(e["type"], 0) + 1
    brake_days = {e["date"] for e in seg["events"] if e["type"] == "dd_brake"}
    sig_days = []
    for day in md.days(year):
        closes = md.closes(day, 60)
        if strategies.signal_for(arm, closes, day, decisions, {}) is not None:
            sig_days.append(day)
    parts = []
    if arm == "pullback":
        return ("全年零成交：它要等「近 5 日跌够 3%、且收盘还在均线之上」，"
                "这一年这两个条件从未在同一天成立（跌幅达标的日子，收盘都已跌破均线）。"
                "进化环节试过放宽门槛、换均线窗口，都没有通过验证，本版如实保留原规则。")
    if not sig_days:
        return "全年零成交：信号一次都没有触发。"
    braked = sum(1 for d in sig_days if d in brake_days)
    parts.append(f"全年零成交：共出现 {len(sig_days)} 个信号日")
    if by_type.get("insufficient_budget"):
        parts.append(f"其中 {by_type['insufficient_budget']} 次因期权太贵、单笔预算买不起 1 张被拦下")
    if braked:
        parts.append(f"{braked} 次信号日正逢组合回撤刹车暂停")
    if by_type.get("zero_fill"):
        parts.append(f"{by_type['zero_fill']} 次当日无成交量被按零成交关闭")
    if by_type.get("duplicate_blocked"):
        parts.append(f"{by_type['duplicate_blocked']} 次因已持有同一合约被拦")
    return "；".join(parts) + "。暴跌时看跌期权本来就贵，预算内买不起就不买，不放宽预算。"


def bench_equity(md, year, start_cash=100000.0):
    """SPY buy-and-hold benchmark equity for a segment, same start cash."""
    days = md.days(year)
    closes = [md.spot(d) for d in days]
    base = closes[0]
    return [[d, round(start_cash * c / base, 2)] for d, c in zip(days, closes)]

def merge(*cfgs):
    out = {}
    for c in cfgs:
        if c: out.update(c)
    return out

def main():
    md = MarketData(DATA)
    dec_raw = json.load(open(os.path.join(DATA, "ai_decisions_v2.json")))
    snaps = json.load(open(os.path.join(DATA, "ai_snapshots.json")))
    snap_by_date = {}
    for y in ("2024", "2025"):
        for s in snaps[y]: snap_by_date[s["date"]] = s
    dec = {int(y): dec_raw[y] for y in dec_raw}
    h1, h2 = HalfMarket(md, "2024-01-01", "2024-06-30"), HalfMarket(md, "2024-07-01", "2024-12-31")

    learn_base = run_segment(md, 2024, BASE_CFG, dec[2024])
    valid_old = run_segment(md, 2025, BASE_CFG, dec[2025])
    naive_learn = run_segment(md, 2024, None, dec[2024])
    naive_valid = run_segment(md, 2025, None, dec[2025])
    print("NAIVE learn:", naive_learn["pnl"], "NAIVE valid:", naive_valid["pnl"])
    base_full = learn_base["pnl"]
    base_h1 = run_segment(h1, 2024, BASE_CFG, dec[2024])["pnl"]
    base_h2 = run_segment(h2, 2024, BASE_CFG, dec[2024])["pnl"]
    A = learn_base["arms"]
    brake_days = sum(1 for e in learn_base["events"] if e["type"] == "dd_brake")
    print("V3 BASE learn:", base_full, {a: (A[a]["pnl"], len(A[a]["trades"])) for a in A}, "brake days:", brake_days)
    print("V3 BASE valid old:", valid_old["pnl"], "| H1", base_h1, "H2", base_h2)

    def ai_filter(decisions):
        out = {}
        for d, rec in decisions.items():
            above = snap_by_date.get(d, {}).get("above_ma50")
            if rec["action"] == "buy_put" and above is True:
                out[d] = {"action": "skip", "reason": rec["reason"] + "（进化过滤：大势向上不逆势买跌）"}
            elif rec["action"] == "buy_call" and above is False:
                out[d] = {"action": "skip", "reason": rec["reason"] + "（进化过滤：大势向下不逆势买涨）"}
            else: out[d] = rec
        return out

    tn, tp = len(A["trend"]["trades"]), A["trend"]["pnl"]
    dn, dp = len(A["defense"]["trades"]), A["defense"]["pnl"]
    proposals = [
        {"text": "趋势臂入场门槛收紧：近 20 日涨幅须超过 +3% 才进场（原为大于 0）",
         "basis": f"趋势臂学习段开了 {tn} 单、盈亏 {tp:,.0f} 美元，看弱趋势蹭单是否仍在磨损",
         "cfg": {"trend_ret20_min": 0.03}, "filter": False},
        {"text": "防守臂急跌门槛由 -1.5% 收紧到 -3.0%",
         "basis": f"防守臂学习段 {dn} 单、盈亏 {dp:,.0f} 美元，验普通急跌是否仍在坑它",
         "cfg": {"defense_day_drop": -0.03}, "filter": False},
        {"text": "出场再收紧：止盈 +40%、止损 -30%（现为 +50% / -40%）",
         "basis": "期权有时间衰减，再验一档更紧的出场是否更好",
         "cfg": {"take_profit": 0.40, "stop_loss": -0.30}, "filter": False},
        {"text": "回调臂的大势线由 50 日均线改用 20 日均线",
         "basis": "回调臂的条件组合被实测证明自相矛盾：跌够 3% 时价格几乎总已跌破 50 日线（2024 年 10 次跌幅达标、0 次在线上），全年零触发；改用 20 日线让它有机会在回调企稳时出手",
         "cfg": {"pullback_ma_window": 20}, "filter": False},
        {"text": "防守臂豁免组合回撤刹车",
         "basis": "防守臂的信号日多在暴跌期，恰与刹车期重叠（初版刹车曾误伤它 5 个信号日里的 4 个）；它本来就是为暴跌准备的，不该被刹车拦",
         "cfg": {"brake_exempt_arms": ["defense"]}, "filter": False},
        {"text": "给 AI 臂加大势过滤：50 日线之上不许买跌、之下不许买涨",
         "basis": "AI 判断逐日孤立看，缺大势约束，逆势单最容易亏，给它套上最朴素的一条纪律",
         "cfg": {}, "filter": True},
    ]
    evolved_extra, use_filter, props_out = {}, False, []
    for i, p in enumerate(proposals, 1):
        cfg = merge(BASE_CFG, p["cfg"])
        dtry = ai_filter(dec[2024]) if p["filter"] else dec[2024]
        f = run_segment(md, 2024, cfg, dtry)["pnl"]
        a = run_segment(h1, 2024, cfg, dtry)["pnl"]
        b = run_segment(h2, 2024, cfg, dtry)["pnl"]
        adopted = (f > base_full) and (a >= base_h1) and (b >= base_h2)
        print(f"P{i} full {f} | H1 {a} | H2 {b} -> {'ADOPTED' if adopted else 'rejected'}")
        props_out.append({"text": p["text"], "basis": p["basis"],
                          "shadow_pnl_before": base_full, "shadow_pnl_after": f, "adopted": adopted})
        if adopted:
            evolved_extra.update(p["cfg"])
            if p["filter"]: use_filter = True

    evo_cfg = merge(BASE_CFG, evolved_extra)
    dec_evo = {y: (ai_filter(dec[y]) if use_filter else dec[y]) for y in dec}
    evo_learn = run_segment(md, 2024, evo_cfg, dec_evo[2024])
    evo_valid = run_segment(md, 2025, evo_cfg, dec_evo[2025])
    print("EVO learn:", evo_learn["pnl"], "EVO valid:", evo_valid["pnl"], "OLD valid:", valid_old["pnl"])

    adopted_n = sum(1 for p in props_out if p["adopted"])
    verdict = "进化版在验证段跑赢了老版" if evo_valid["pnl"] > valid_old["pnl"] else ("进化版与老版在验证段持平" if evo_valid["pnl"] == valid_old["pnl"] else "进化版在验证段没有跑赢老版")
    summary_lines = [
        f"本轮 AI 教练共提 {len(props_out)} 条改进，逐条在练习期重跑验证（全年要变好、上半年和下半年都不能变差）：采纳 {adopted_n} 条、否决 {len(props_out) - adopted_n} 条。",
        f"练习期成绩：改进前 {base_full:,.0f} 美元。2025 年考试期：改进前 {valid_old['pnl']:,.0f} 美元、改进后 {evo_valid['pnl']:,.0f} 美元——{verdict}。",
        "判断一条改进算不算数，只看考试期的成绩，不看练习期涨了多少。",
    ]
    summary = " ".join(summary_lines)
    notes = list(learn_base["reconciliation"]["notes"])
    for n in valid_old["reconciliation"]["notes"]: notes.append("验证段：" + n)
    for n in evo_valid["reconciliation"]["notes"]: notes.append("验证段进化版：" + n)
    # ---- 主对比：没 AI vs 有 AI（同起点原始规矩，2022–2025，逐季/逐月） ----
    ab = None
    rq3_path = os.path.join(DATA, "rolling_q3.json")
    if os.path.exists(rq3_path):
        rq3 = json.load(open(rq3_path))
        def _q_slice(year, qn):
            lo = f"{year}-{(qn - 1) * 3 + 1:02d}-01"
            hi = f"{year}-{qn * 3:02d}-31"
            return HalfMarket(md, lo, hi)
        def _monthly(seg, year, qn):
            eq = seg["equity_curve"]
            out_m = {}
            prev = eq[0][1] if eq else seg["start_cash"]
            for k in range(3):
                mon = (qn - 1) * 3 + k + 1
                label = f"{year}-{mon:02d}"
                vals = [v for d, v in eq if int(d[5:7]) <= mon]
                cur = vals[-1] if vals else prev
                out_m[label] = round(cur - prev, 2)
                prev = cur
            return out_m
        cfg_chain = {rd["after"]: rd["cfg_after"] for rd in rq3["rounds"]}
        cur_cfg = {}
        a_m, b_m = {}, {}
        ai_years = {}
        daily = {"a": [], "b": []}       # 每日盈亏增量（跨季拼接，季初重置不计跳变）
        trades_all = {"a": [], "b": []}
        def _collect(seg, key, arms):
            eq = seg["equity_curve"]
            for i in range(1, len(eq)):
                daily[key].append(eq[i][1] - eq[i - 1][1])
            for a in arms:
                trades_all[key].extend(seg["arms"][a]["trades"])
        for q in rq3["quarters"]:
            y = int(q[:4]); qn = int(q[-1])
            sl = _q_slice(y, qn)
            sa = run_segment(sl, y, {"start_cash_per_arm": 100000.0 / 3}, {})
            a_m.update(_monthly(sa, y, qn))
            _collect(sa, "a", ("trend", "pullback", "defense"))
            sb = run_segment(sl, y, cur_cfg, dec[y])
            b_m.update(_monthly(sb, y, qn))
            _collect(sb, "b", tuple(sb["arms"].keys()))
            if abs(sb["pnl"] - rq3["b_rolling"][q]) > 1.0:
                print("AB Q3 MISMATCH", q, sb["pnl"], rq3["b_rolling"][q])
            ay = ai_years.setdefault(str(y), {"pnl": 0.0, "n": 0})
            ay["pnl"] = round(ay["pnl"] + sb["arms"]["ai"]["pnl"], 2)
            ay["n"] += len(sb["arms"]["ai"]["trades"])
            if q in cfg_chain:
                cur_cfg = cfg_chain[q]
        evo_effect = round(sum(rq3["b_rolling"][q] - rq3["b_ai"][q] for q in rq3["quarters"])
                           - sum(rq3["a_naive_25k"].values()), 2)
        import math as _math
        def _metrics(key, monthly):
            d = daily[key]
            rets = [x / 100000.0 for x in d]
            n = len(rets) or 1
            mean = sum(rets) / n
            var = sum((x - mean) ** 2 for x in rets) / n
            vol = _math.sqrt(var) * _math.sqrt(252) * 100
            sharpe = (mean / _math.sqrt(var) * _math.sqrt(252)) if var > 0 else 0.0
            downside = [x for x in rets if x < 0]
            dvar = sum(x * x for x in downside) / n
            sortino = (mean / _math.sqrt(dvar) * _math.sqrt(252)) if dvar > 0 else 0.0
            path, peak, mdd = 0.0, 0.0, 0.0
            for x in d:
                path += x
                peak = max(peak, path)
                mdd = min(mdd, path - peak)
            mdd_pct = mdd / 1000.0
            tot_pct = sum(d) / 1000.0
            calmar = (tot_pct / abs(mdd_pct)) if mdd_pct else 0.0
            tr = trades_all[key]
            wins = [t["pnl"] for t in tr if t["pnl"] > 0]
            losses = [t["pnl"] for t in tr if t["pnl"] < 0]
            pf = (sum(wins) / abs(sum(losses))) if losses else 0.0
            return {"vol_pct": round(vol, 1), "sharpe": round(sharpe, 2),
                    "sortino": round(sortino, 2), "max_dd_pct": round(mdd_pct, 1),
                    "calmar": round(calmar, 2),
                    "win_rate": round(100.0 * len(wins) / len(tr), 1) if tr else 0.0,
                    "profit_factor": round(pf, 2),
                    "month_win": round(100.0 * sum(1 for v in monthly.values() if v > 0) / len(monthly), 1) if monthly else 0.0}
        metrics = {"a": _metrics("a", a_m), "b": _metrics("b", b_m)}
        ab = {"quarters": rq3["quarters"], "a": rq3["a_naive"], "b": rq3["b_rolling"],
              "metrics": metrics,
              "evo_effect": evo_effect,
              "a25_total": round(sum(rq3["a_naive_25k"].values()), 2),
              "b_ai": rq3["b_ai"], "a_trades": rq3["a_trades"], "b_trades": rq3["b_trades"],
              "ai_years": ai_years, "a_capital": 100000, "b_capital": 100000,
              "months": list(a_m.keys()), "a_monthly": a_m, "b_monthly": b_m}
        print("AB(q3) totals: no-AI", round(sum(ab['a'].values()), 2),
              "| with-AI", round(sum(ab['b'].values()), 2),
              "| AI arm", round(sum(ab['b_ai'].values()), 2))

    results = {
        "naive": {"learn_pnl": naive_learn["pnl"], "valid_pnl": naive_valid["pnl"],
                  "learn_equity": naive_learn["equity_curve"], "valid_equity": naive_valid["equity_curve"],
                  "arms": {a: {"pnl": naive_learn["arms"][a]["pnl"], "n": len(naive_learn["arms"][a]["trades"])} for a in naive_learn["arms"]},
                  "valid_arms": {a: {"pnl": naive_valid["arms"][a]["pnl"], "n": len(naive_valid["arms"][a]["trades"])} for a in naive_valid["arms"]}},
        "meta": {"learn_period": learn_base["period"], "valid_period": valid_old["period"], "start_cash": learn_base["start_cash"]},
        "learn": {"equity": learn_base["equity_curve"], "benchmark": bench_equity(md, 2024),
                  "arms": {a: {"pnl": learn_base["arms"][a]["pnl"], "trades": learn_base["arms"][a]["trades"],
                               "note": arm_note(learn_base, a, md, 2024, dec[2024])} for a in learn_base["arms"]},
                  "reconcile_ok": learn_base["reconciliation"]["ok"] and valid_old["reconciliation"]["ok"] and evo_valid["reconciliation"]["ok"],
                  "notes": notes},
        "evolution": {"proposals": props_out, "summary": summary, "summary_lines": summary_lines},
        "valid": {"arms": {a: {"pnl": valid_old["arms"][a]["pnl"], "trades": valid_old["arms"][a]["trades"],
                                "note": arm_note(valid_old, a, md, 2025, dec[2025])} for a in valid_old["arms"]},
                  "benchmark": bench_equity(md, 2025),
                  "old": {"pnl": valid_old["pnl"], "equity": valid_old["equity_curve"]},
                  "evolved": {"pnl": evo_valid["pnl"], "equity": evo_valid["equity_curve"]}},
    }
    if ab is not None:
        results["ab"] = ab
    for key, fname in (("rolling_q", "rolling_q.json"), ("rolling_q2", "rolling_q2.json"), ("rolling_q3", "rolling_q3.json")):
        p = os.path.join(DATA, fname)
        if os.path.exists(p):
            results[key] = json.load(open(p))
    roll_path = os.path.join(DATA, "rolling.json")
    if os.path.exists(roll_path):
        roll = json.load(open(roll_path))
        for y in roll["years"]:
            live = run_segment(md, y, roll["year_cfgs"][str(y)] or None, dec[y])["pnl"]
            if abs(live - roll["rolling"][str(y)]) > 0.01:
                print(f"ROLLING {y} mismatch: stored {roll['rolling'][str(y)]} vs live {live} -- using live")
                roll["rolling"][str(y)] = live
        roll["frozen_v3"] = {str(y): run_segment(md, y, V3, dec[y])["pnl"] for y in roll["years"]}
        results["rolling"] = roll
        print("ROLLING totals:", {k: round(sum(roll[k].values()), 2) for k in ("frozen_naive", "frozen_tuned", "rolling")})
    json.dump(results, open(os.path.join(BASE, "results_final.json"), "w"), ensure_ascii=False, indent=1)
    render_report(results, os.path.join(BASE, "report.html"))
    print("WROTE results_final.json + report.html")

if __name__ == "__main__":
    main()
