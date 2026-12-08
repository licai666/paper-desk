"""AI-arm decisions v2 via Codex (cloud, user ChatGPT quota). Same snapshots,
same schema as v1: data/ai_decisions_v2.json {"2024": {date: {action, reason}}}."""
import json, subprocess, os, re
BASE = os.path.join(os.path.dirname(__file__), "..", "data")
SNAP = os.path.join(BASE, "ai_snapshots.json")
OUT = os.path.join(BASE, "ai_decisions_v2.json")
LOG = os.path.join(BASE, "ai_decisions_2223.log")
CODEX = "/opt/hatch-image/bin/codex"
BATCH = 14
PROMPT = """你是一个美股期权交易员，只买期权不卖。下面是 SPY 若干个决策日的时点快照（只含当日及以前的数据）：
字段：date 日期，spot 收盘价，ret_5d/ret_20d 近5/20日涨跌幅(%)，above_ma50 是否在50日均线上，daily_rets_5d 近5日每日涨跌幅(%)，atm_iv 平值期权隐含波动率，put_call_oi_ratio 看跌/看涨未平仓比，big_move_10d 近10日有无单日大波动。

逐日给出判断：buy_call（买看涨）、buy_put（买看跌）或 skip（不买），并写一句不超过30个汉字的理由。趋势明确时要敢于出手：站在50日线之上、动能向上、波动率不贵，就是买看涨的典型机会，不要无故跳过；急跌后别追空、高位连涨别追多；真正没有方向或波动率太贵时才 skip。

只输出一个 JSON 数组，不要任何其他文字。每项格式：
{"date": "YYYY-MM-DD", "action": "buy_call|buy_put|skip", "reason": "一句话"}

快照数据：
"""
def log(msg):
    with open(LOG, "a") as f: f.write(msg + "\n")
    print(msg, flush=True)
def call(batch):
    prompt = PROMPT + json.dumps(batch, ensure_ascii=False)
    r = subprocess.run([CODEX, "exec", "--skip-git-repo-check", "--sandbox", "read-only", prompt],
                       capture_output=True, text=True, timeout=900, stdin=subprocess.DEVNULL,
                       cwd=os.path.join(BASE, ".."))
    txt = r.stdout
    i, j = txt.find("["), txt.rfind("]")
    if i < 0: raise ValueError("no json in output: " + (txt + r.stderr)[-300:])
    arr = json.loads(txt[i:j+1])
    want = {b["date"] for b in batch}
    got = {}
    for it in arr:
        if it.get("date") in want and it.get("action") in ("buy_call", "buy_put", "skip"):
            got[it["date"]] = {"action": it["action"], "reason": str(it.get("reason", ""))[:60]}
    if len(got) < len(want) * 0.8: raise ValueError(f"only {len(got)}/{len(want)} valid")
    for d in want - set(got): got[d] = {"action": "skip", "reason": "模型未返回，按不买处理"}
    return got
def main():
    snaps = json.load(open(SNAP))
    out = json.load(open(OUT)) if os.path.exists(OUT) else {"2022": {}, "2023": {}, "2024": {}, "2025": {}}
    for _y in ("2022", "2023", "2024", "2025"):
        out.setdefault(_y, {})
    for year in ("2022", "2023"):
        todo = [s for s in snaps[year] if s["date"] not in out[year]]
        log(f"{year}: {len(todo)} to decide")
        for k in range(0, len(todo), BATCH):
            batch = todo[k:k+BATCH]
            try: got = call(batch)
            except Exception as e:
                log(f"batch {batch[0]['date']} failed once: {e}")
                got = call(batch)
            out[year].update(got)
            json.dump(out, open(OUT, "w"), ensure_ascii=False, indent=1)
            log(f"{year} {batch[0]['date']}..{batch[-1]['date']}: ok, buys={sum(1 for v in got.values() if v['action']!='skip')}")
    log("ALL DONE")
if __name__ == "__main__":
    main()
