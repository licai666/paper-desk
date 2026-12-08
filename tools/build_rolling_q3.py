"""Quarterly rolling evolution FROM THE NAIVE defaults (the A/B experiment).

A (no AI): three rule strategies, naive default rulebook, frozen 16 quarters.
B (with AI): same start + AI strategy arm + AI coach evolving the rulebook
quarter by quarter (wide lever menu; adoption = full-history re-run, total
improves, no past quarter worsens, anti-strike trade floor).
Output: data/rolling_q3.json (a_naive / b_rolling / b_ai maps, rounds)."""
import json, subprocess, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from paper_desk.market import MarketData
from paper_desk.engine import run_segment
from paper_desk.pipeline import HalfMarket, V3, merge

BASE = os.path.join(os.path.dirname(__file__), "..")
DATA = os.path.join(BASE, "data")
CODEX = "/opt/hatch-image/bin/codex"
QUARTERS = [(y, q) for y in (2022, 2023, 2024, 2025) for q in (1, 2, 3, 4)]
QB = {1: ("01-01", "03-31"), 2: ("04-01", "06-30"), 3: ("07-01", "09-30"), 4: ("10-01", "12-31")}

MENU = """- trend_ret20_min 趋势门槛 -0.02~0.06（当前值见上方手册，未列出的键为系统默认）
- pullback_ret5_max 回调门槛 -0.06~-0.01
- defense_day_drop 防守门槛 -0.04~-0.01
- pullback_ma_window 回调均线 20 或 50
- pullback_mode 回调打法："legacy" 或 "stabilize"（贴线企稳才买）
- take_profit 固定止盈 0.3~0.8，或 null 关掉
- stop_loss 止损线 -0.5~-0.2
- trailing_stop 移动止盈 0.25~0.45，或 null 关掉
- spot_stop_ma 标的价格止损均线：50 或 null 关掉
- time_stop_days 时间止损 5~20，或 null 关掉
- delta_target 选约 Delta 0.4~0.7
- dd_brake/dd_pause_days 回撤刹车 0.05~0.15 / 5~20
- budget_frac 单笔预算比例 0.03~0.08
- brake_exempt_arms 刹车豁免臂列表（trend/pullback/defense/ai）"""
NUM = {"trend_ret20_min": (-0.02, 0.06), "pullback_ret5_max": (-0.06, -0.01),
       "defense_day_drop": (-0.04, -0.01), "take_profit": (0.3, 0.8),
       "stop_loss": (-0.65, -0.2), "trailing_stop": (0.25, 0.45),
       "delta_target": (0.4, 0.7), "dd_brake": (0.05, 0.15),
       "dd_pause_days": (5, 20), "budget_frac": (0.03, 0.08),
       "time_stop_days": (5, 20)}
NULLABLE = {"take_profit", "trailing_stop", "spot_stop_ma", "time_stop_days"}

PROMPT = """你是一个美股期权交易系统的教练。系统有四个策略臂（趋势/回调/防守/AI），只买期权，共用一套执行手册。刚跑完 {label}，成绩单如下（美元）：
{stats}
当前手册（只列与默认不同处；这套手册是系统原始默认、从未优化过，空对象即全默认）：{cfg}
可改的旋钮（changes 只能用这些键；写 null 表示关掉该功能）：
{menu}

请提 3 条改进提案。每条：一句中文说明（text）、一句依据（basis，必须引用成绩单里的具体数字）、changes（键值对象）。
只输出一个 JSON 数组，不要任何其他文字。格式：
[{{"text": "...", "basis": "...", "changes": {{"键": 值}}}}]
"""

def log(m):
    print(m, flush=True)

def sanitize(changes):
    out = {}
    for k, v in (changes or {}).items():
        if v is None and k in NULLABLE:
            out[k] = None
        elif k == "pullback_ma_window":
            if v in (20, 50): out[k] = int(v)
        elif k == "pullback_mode":
            if v in ("legacy", "stabilize"): out[k] = v
        elif k == "spot_stop_ma":
            if v == 50: out[k] = 50
        elif k == "brake_exempt_arms":
            if isinstance(v, list):
                vv = [a for a in v if a in ("trend", "pullback", "defense", "ai")]
                if vv: out[k] = vv
        elif k in NUM:
            try: fv = float(v)
            except (TypeError, ValueError): continue
            lo, hi = NUM[k]
            if lo <= fv <= hi: out[k] = fv
    return out

def coach(label, stats, cfg):
    prompt = PROMPT.format(label=label, stats=json.dumps(stats, ensure_ascii=False),
                           cfg=json.dumps(cfg, ensure_ascii=False), menu=MENU)
    r = subprocess.run([CODEX, "exec", "--skip-git-repo-check", "--sandbox", "read-only", prompt],
                       capture_output=True, text=True, timeout=900, stdin=subprocess.DEVNULL, cwd=BASE)
    txt = r.stdout
    i, j = txt.find("["), txt.rfind("]")
    if i < 0: raise ValueError("no json: " + (txt + r.stderr)[-300:])
    props = []
    for it in json.loads(txt[i:j + 1])[:4]:
        ch = sanitize(it.get("changes"))
        if ch:
            props.append({"text": str(it.get("text", ""))[:120],
                          "basis": str(it.get("basis", ""))[:160], "changes": ch})
    return props

def seg_of(md, dec, y, q, cfg):
    lo, hi = QB[q]
    mkt = HalfMarket(md, f"{y}-{lo}", f"{y}-{hi}")
    return run_segment(mkt, y, cfg, dec[y])

def n_trades(seg):
    return sum(len(seg["arms"][a]["trades"]) for a in seg["arms"])

def main():
    md = MarketData(DATA)
    dec = {int(y): d for y, d in json.load(open(os.path.join(DATA, "ai_decisions_v2.json"))).items()}
    a_map, b_map, b_ai_map = {}, {}, {}
    a_trades = b_trades = 0
    cfg = {}
    rounds = []
    base_hist = {}
    for (y, q) in QUARTERS:
        label = f"{y}Q{q}"
        lo, hi = QB[q]
        mkt = HalfMarket(md, f"{y}-{lo}", f"{y}-{hi}")
        seg_a = run_segment(mkt, y, {"start_cash_per_arm": 100000.0 / 3}, {})
        a_map[label] = round(sum(seg_a["arms"][a]["pnl"] for a in ("trend", "pullback", "defense")), 2)
        a_trades += sum(len(seg_a["arms"][a]["trades"]) for a in ("trend", "pullback", "defense"))
        seg = run_segment(mkt, y, cfg, dec[y])
        b_map[label] = seg["pnl"]
        b_ai_map[label] = seg["arms"]["ai"]["pnl"]
        b_trades += n_trades(seg)
        base_hist[(y, q)] = seg["pnl"]
        log(f"{label}: A(naive,noAI) {a_map[label]:,.0f} | B(rolling) {seg['pnl']:,.0f} cfg_keys {len(cfg)}")
        if (y, q) == QUARTERS[-1]:
            break
        stats = {"total_pnl": seg["pnl"],
                 "arms": {a: {"pnl": seg["arms"][a]["pnl"], "trades": len(seg["arms"][a]["trades"]),
                              "wins": sum(1 for t in seg["arms"][a]["trades"] if t["pnl"] > 0)}
                          for a in seg["arms"]}}
        try:
            props = coach(label, stats, cfg)
        except Exception as e:
            log(f"coach {label} failed: {e}")
            props = []
        past_qs = [(yy, qq) for (yy, qq) in QUARTERS if (yy, qq) <= (y, q)]
        base_trades_total = 0
        for (py, pq) in past_qs:
            plo, phi = QB[pq]
            base_trades_total += n_trades(run_segment(HalfMarket(md, f"{py}-{plo}", f"{py}-{phi}"), py, cfg, dec[py]))
        recs = []
        for p in props:
            cand = merge(cfg, p["changes"])
            cand_hist, cand_trades = {}, 0
            for (py, pq) in past_qs:
                plo, phi = QB[pq]
                s = run_segment(HalfMarket(md, f"{py}-{plo}", f"{py}-{phi}"), py, cand, dec[py])
                cand_hist[(py, pq)] = s["pnl"]
                cand_trades += n_trades(s)
            tot_b = sum(base_hist.values()); tot_c = sum(cand_hist.values())
            trades_floor = max(10, 0.5 * base_trades_total)
            adopted = ((tot_c > tot_b) and all(cand_hist[k] >= base_hist[k] for k in base_hist)
                       and cand_trades >= trades_floor)
            log(f"  {label} prop {p['changes']} hist {tot_b:,.0f} -> {tot_c:,.0f} -> {'ADOPTED' if adopted else 'rejected'}")
            recs.append({"text": p["text"], "basis": p["basis"], "changes": p["changes"],
                         "shadow_before": tot_b, "shadow_after": tot_c, "adopted": adopted})
            if adopted:
                cfg = cand
                base_hist = cand_hist
                base_trades_total = cand_trades
        rounds.append({"after": label, "proposals": recs, "cfg_after": dict(cfg)})
    out = {"quarters": [f"{y}Q{q}" for (y, q) in QUARTERS],
           "a_naive": a_map, "b_rolling": b_map, "b_ai": b_ai_map,
           "a_trades": a_trades, "b_trades": b_trades, "rounds": rounds,
           "final_cfg": cfg}
    json.dump(out, open(os.path.join(DATA, "rolling_q3.json"), "w"), ensure_ascii=False, indent=1)
    log("WROTE data/rolling_q3.json")
    log(f"totals: A {sum(a_map.values()):,.0f} | B {sum(b_map.values()):,.0f} | B AI arm {sum(b_ai_map.values()):,.0f}")

if __name__ == "__main__":
    main()
