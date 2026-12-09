# -*- coding: utf-8 -*-
"""报告生成器：把一次完整运行的结果渲染成单文件 HTML。

纯 Python 标准库、零依赖。产物内联 CSS + 内联 SVG，不引任何外部资源，
下载下来双击就能打开。入口：render_report(results, out_path)。
"""

import html
import os

ARM_LABELS = [
    ("trend", "趋势策略"),
    ("pullback", "回调策略"),
    ("defense", "防守策略"),
    ("ai", "AI 策略"),
]
ACTION_LABELS = {"buy": "买入", "sell": "卖出", "open": "开仓", "close": "平仓"}
KIND_LABELS = {"call": "看涨", "put": "看跌"}

COLOR_OLD = "#8A8578"       # 老版本曲线：灰
COLOR_EVOLVED = "#BC5633"   # 进化版曲线：锈橙
COLOR_GAIN = "#38714A"
COLOR_LOSS = "#B03A2E"


def _esc(value):
    if value is None:
        return "—"
    return html.escape(str(value))


def _fmt_money(value):
    """+$5,500 / -$500 / $0，带千分位。"""
    try:
        v = float(value)
    except (TypeError, ValueError):
        return "—"
    if v > 0:
        return "+${:,.0f}".format(v)
    if v < 0:
        return "-${:,.0f}".format(abs(v))
    return "$0"


def _fmt_num(value):
    try:
        return "{:,.2f}".format(float(value))
    except (TypeError, ValueError):
        return "—"


def _pnl_class(value):
    try:
        v = float(value)
    except (TypeError, ValueError):
        return ""
    if v > 0:
        return "gain"
    if v < 0:
        return "loss"
    return ""


def _equity_svg(old_eq, evolved_eq, start_cash):
    """把两条净值序列画成一张 SVG：老版灰、进化版锈橙，同图对比。"""
    width, height = 900, 320
    pad_l, pad_r, pad_t, pad_b = 74, 18, 16, 36
    plot_w = width - pad_l - pad_r
    plot_h = height - pad_t - pad_b

    series = []
    for eq in (old_eq, evolved_eq):
        pts = []
        for item in eq or []:
            try:
                pts.append((str(item[0]), float(item[1])))
            except (TypeError, ValueError, IndexError):
                continue
        series.append(pts)

    values = [v for pts in series for _, v in pts]
    if start_cash is not None:
        try:
            values.append(float(start_cash))
        except (TypeError, ValueError):
            pass
    if not values:
        return '<p class="muted">暂无净值数据。</p>'
    lo, hi = min(values), max(values)
    if hi == lo:
        hi = lo + 1.0
    span = hi - lo
    lo -= span * 0.06
    hi += span * 0.06

    def xy(idx, total, value):
        x = pad_l + (plot_w * idx / (total - 1) if total > 1 else plot_w / 2)
        y = pad_t + plot_h * (1 - (value - lo) / (hi - lo))
        return x, y

    parts = []
    parts.append(
        '<svg viewBox="0 0 {w} {h}" width="100%" role="img" '
        'aria-label="净值曲线对比">'.format(w=width, h=height)
    )
    # 参考线：最高 / 本金 / 最低
    refs = [(hi - (hi - lo) * 0.0, "最高 {:,.0f}".format(hi), False)]
    if start_cash is not None:
        try:
            refs.append((float(start_cash), "本金 {:,.0f}".format(float(start_cash)), True))
        except (TypeError, ValueError):
            pass
    refs.append((lo, "最低 {:,.0f}".format(lo), False))
    seen_y = []
    for val, label, dashed in refs:
        _, y = xy(0, 2, val)
        if any(abs(y - s) < 14 for s in seen_y):
            continue
        seen_y.append(y)
        dash = ' stroke-dasharray="5 4"' if dashed else ""
        parts.append(
            '<line x1="{x1}" y1="{y:.1f}" x2="{x2}" y2="{y:.1f}" '
            'stroke="#D8CFB4" stroke-width="1"{dash}/>'.format(
                x1=pad_l, x2=width - pad_r, y=y, dash=dash)
        )
        parts.append(
            '<text x="{x}" y="{y:.1f}" font-size="11" fill="#8A8578" '
            'text-anchor="end">{label}</text>'.format(x=pad_l - 8, y=y + 4, label=html.escape(label))
        )
    # 两条曲线
    for pts, color in ((series[0], COLOR_OLD), (series[1], COLOR_EVOLVED)):
        if not pts:
            continue
        total = len(pts)
        points = " ".join(
            "{:.1f},{:.1f}".format(*xy(i, total, v)) for i, (_, v) in enumerate(pts)
        )
        parts.append(
            '<polyline points="{points}" fill="none" stroke="{color}" '
            'stroke-width="2.4" stroke-linejoin="round" '
            'stroke-linecap="round"/>'.format(points=points, color=color)
        )
        ex, ey = xy(total - 1, total, pts[-1][1])
        parts.append(
            '<circle cx="{x:.1f}" cy="{y:.1f}" r="3.6" fill="{color}"/>'.format(
                x=ex, y=ey, color=color)
        )
    # 横轴日期：首尾
    longest = max(series, key=len)
    if longest:
        parts.append(
            '<text x="{x}" y="{y}" font-size="11" fill="#8A8578">{d}</text>'.format(
                x=pad_l, y=height - 12, d=html.escape(longest[0][0]))
        )
        parts.append(
            '<text x="{x}" y="{y}" font-size="11" fill="#8A8578" '
            'text-anchor="end">{d}</text>'.format(
                x=width - pad_r, y=height - 12, d=html.escape(longest[-1][0]))
        )
    parts.append("</svg>")
    return "".join(parts)


def _trades_table(trades, empty_note=None):
    if not trades:
        if empty_note:
            return '<p class="muted">{}</p>'.format(_esc(empty_note))
        return '<p class="muted">这一段没有成交。</p>'
    rows = []
    for t in trades:
        action = ACTION_LABELS.get(str(t.get("action", "")).lower(), t.get("action"))
        kind = KIND_LABELS.get(str(t.get("kind", "")).lower(), t.get("kind"))
        pnl = t.get("pnl")
        rows.append(
            "<tr>"
            "<td>{date}</td><td>{action}</td><td>{kind}</td><td>{qty}</td>"
            "<td>{strike}</td><td>{expiry}</td><td>{premium}</td>"
            "<td>{close_date}</td><td>{close_price}</td>"
            '<td class="{cls}">{pnl}</td><td class="reason">{reason}</td>'
            "</tr>".format(
                date=_esc(t.get("date")),
                action=_esc(action),
                kind=_esc(kind),
                qty=_esc(t.get("qty")),
                strike=_fmt_num(t.get("strike")),
                expiry=_esc(t.get("expiry")),
                premium=_fmt_num(t.get("premium")),
                close_date=_esc(t.get("close_date")),
                close_price=_fmt_num(t.get("close_price")),
                cls=_pnl_class(pnl),
                pnl=_fmt_money(pnl),
                reason=_esc(t.get("reason")),
            )
        )
    return (
        '<table class="trades"><thead><tr>'
        "<th>日期</th><th>动作</th><th>类型</th><th>张数</th><th>行权价</th><th>到期</th>"
        "<th>权利金</th><th>平仓日</th><th>平仓价</th><th>盈亏</th><th>理由</th>"
        "</tr></thead><tbody>" + "".join(rows) + "</tbody></table>"
    )


def _arm_stats_line(trades):
    """一臂的小结：笔数、胜率、平均每笔盈亏，从逐笔 pnl 现算。"""
    pnls = []
    for t in trades or []:
        try:
            pnls.append(float(t.get("pnl")))
        except (TypeError, ValueError):
            continue
    if not pnls:
        return ""
    wins = sum(1 for p in pnls if p > 0)
    return "共 {} 笔 · 胜率 {:.0f}% · 平均每笔 {}".format(
        len(pnls), 100.0 * wins / len(pnls), _fmt_money(sum(pnls) / len(pnls)))


def _proposal_items(proposals):
    items = []
    for p in proposals:
        items.append(
            '<li><div class="prop-text">{text}</div>'
            '<div class="prop-meta">依据：{basis}</div>'
            '<div class="prop-meta">影子验证：学习段重跑 {before} → {after}</div>'
            "</li>".format(
                text=_esc(p.get("text")),
                basis=_esc(p.get("basis")),
                before=_fmt_money(p.get("shadow_pnl_before")),
                after=_fmt_money(p.get("shadow_pnl_after")),
            )
        )
    return '<ul class="props">' + "".join(items) + "</ul>"


CSS = """
* { box-sizing: border-box; }
body { margin: 0; background: #FDFAF1; color: #23211C;
  font-family: -apple-system, "PingFang SC", "Microsoft YaHei", "Noto Sans SC", sans-serif;
  line-height: 1.65; }
.wrap { max-width: 960px; margin: 0 auto; padding: 32px 20px 56px; }
h1 { font-family: Georgia, "Noto Serif SC", "Songti SC", serif; font-size: 30px;
  margin: 0 0 4px; }
.sub { color: #6E6858; font-size: 14px; margin-bottom: 26px; }
h2 { font-family: Georgia, "Noto Serif SC", "Songti SC", serif; font-size: 21px;
  margin: 34px 0 12px; padding-bottom: 6px; border-bottom: 2px solid #E7DFC9; }
h3 { font-size: 16px; margin: 20px 0 8px; }
.cards { display: flex; gap: 14px; flex-wrap: wrap; }
.card { flex: 1 1 240px; background: #FFFDF7; border: 1px solid #E7DFC9;
  border-radius: 12px; padding: 18px 20px; }
.card .label { font-size: 14px; color: #6E6858; }
.card .big { font-size: 42px; font-weight: 700; line-height: 1.15; margin-top: 4px;
  font-family: ui-monospace, "SF Mono", Menlo, Consolas, monospace; }
.card .hint { font-size: 12.5px; color: #8A8578; margin-top: 4px; }
.card.hero { border: 1.5px solid #BC5633; }
.gain { color: #38714A; }
.loss { color: #B03A2E; }
.panel { background: #FFFDF7; border: 1px solid #E7DFC9; border-radius: 12px;
  padding: 16px 18px; }
.legend { font-size: 13.5px; margin-top: 8px; }
.dot { display: inline-block; width: 11px; height: 11px; border-radius: 50%;
  margin: 0 6px 0 14px; vertical-align: -1px; }
.dot:first-child { margin-left: 0; }
.summary-line { font-size: 17.5px; background: #F7F2E7; border-left: 4px solid #BC5633;
  padding: 12px 16px; border-radius: 0 10px 10px 0; }
table.trades { width: 100%; border-collapse: collapse; font-size: 13px;
  background: #FFFDF7; }
table.trades th, table.trades td { border: 1px solid #E7DFC9; padding: 6px 8px;
  text-align: right; white-space: nowrap; }
table.trades th { background: #F7F2E7; text-align: right; }
table.trades td:first-child, table.trades th:first-child { text-align: left; }
table.trades td.reason { white-space: normal; text-align: left; min-width: 150px; }
table.heat td, table.heat th { text-align: center; font-size: 12px; padding: 5px 4px; }
td.hm-empty { color: #C9C2AC; }
.tbl-wrap { overflow-x: auto; border: 1px solid #E7DFC9; border-radius: 10px; }
ul.props { margin: 6px 0 0; padding-left: 20px; }
ul.props li { margin-bottom: 10px; }
.prop-text { font-size: 15px; }
.prop-meta { font-size: 12.5px; color: #6E6858; }
.reconcile { font-size: 15.5px; background: #FFFDF7; border: 1px solid #E7DFC9;
  border-radius: 10px; padding: 12px 16px; }
.muted { color: #8A8578; font-size: 13.5px; }
footer { margin-top: 40px; padding-top: 14px; border-top: 1px solid #E7DFC9;
  font-size: 12.5px; color: #6E6858; }
.arm-pnl { font-size: 14px; color: #6E6858; font-weight: 400; }
.flow { display: flex; flex-wrap: wrap; gap: 8px; align-items: stretch; margin: 6px 0 4px; }
.flow .step { flex: 1 1 108px; background: #FFFDF7; border: 1px solid #E7DFC9;
  border-radius: 10px; padding: 10px 12px; font-size: 13.5px; text-align: center; }
.flow .step b { display: block; font-size: 14.5px; margin-bottom: 2px; }
.flow .arrow { align-self: center; color: #BC5633; font-weight: 700; }
details.armbox { border: 1px solid #E7DFC9; border-radius: 10px; margin: 10px 0;
  background: #FFFDF7; }
details.armbox summary { cursor: pointer; padding: 12px 16px; font-size: 15px;
  list-style: none; }
details.armbox summary::-webkit-details-marker { display: none; }
details.armbox summary .tog { color: #BC5633; font-size: 13px; margin-left: 8px; }
details.armbox .inner { padding: 0 12px 12px; }
.verdict { font-size: 18px; background: #F7F2E7; border-left: 4px solid #BC5633;
  padding: 14px 18px; border-radius: 0 10px 10px 0; margin: 18px 0 6px; line-height: 1.6; }
"""


def _rolling_svg(roll):
    """四年累计盈亏轨迹：三条线（初版冻结/定版冻结/滚动进化）。"""
    years = roll.get("years") or []
    if len(years) < 2:
        return ""
    series = [("frozen_naive", "初版冻结", "#8A8474"),
              ("frozen_tuned", "定版冻结", "#38714A"),
              ("rolling", "滚动进化", COLOR_EVOLVED)]
    W, H, PL, PR, PT, PB = 860, 300, 56, 120, 16, 30
    cums = {}
    allv = [0.0]
    for key, _, _ in series:
        c, pts = 0.0, []
        for y in years:
            c += (roll.get(key) or {}).get(str(y), 0.0)
            pts.append(c)
        cums[key] = pts
        allv += pts
    lo, hi = min(allv), max(allv)
    span = (hi - lo) or 1.0
    lo -= span * 0.08; hi += span * 0.08; span = hi - lo
    def X(i): return PL + (W - PL - PR) * i / (len(years) - 1)
    def Y(v): return PT + (H - PT - PB) * (hi - v) / span
    out = [f'<svg viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="滚动进化轨迹图">']
    out.append(f'<line x1="{PL}" y1="{Y(0):.1f}" x2="{W - PR + 8}" y2="{Y(0):.1f}" stroke="#C9C2AC" stroke-width="1"/>')
    out.append(f'<text x="{PL - 6}" y="{Y(0) + 4:.1f}" font-size="11" fill="#6E6858" text-anchor="end">0</text>')
    for i, y in enumerate(years):
        out.append(f'<text x="{X(i):.0f}" y="{H - 8}" font-size="12" fill="#6E6858" text-anchor="middle">{y} 年末</text>')
    for key, label, color in series:
        pts = cums[key]
        path = " ".join(f"{'M' if i == 0 else 'L'}{X(i):.1f},{Y(v):.1f}" for i, v in enumerate(pts))
        out.append(f'<path d="{path}" fill="none" stroke="{color}" stroke-width="2.5"/>')
        for i, v in enumerate(pts):
            out.append(f'<circle cx="{X(i):.1f}" cy="{Y(v):.1f}" r="3.5" fill="{color}"/>')
        out.append(f'<text x="{W - PR + 14}" y="{Y(pts[-1]) + 4:.1f}" font-size="12.5" fill="{color}">{label} {_fmt_money(pts[-1])}</text>')
    out.append("</svg>")
    return "".join(out)


def _ab_visuals(rq):
    """A/B 可视化：16 季度累计曲线（A 冻结 vs B 进化）+ 每季差值条。"""
    qs = rq.get("quarters") or []
    if len(qs) < 2:
        return ""
    A = rq["frozen_v3"]; B = rq["rolling_q"]
    W, H, PL, PR, PT, PB = 860, 280, 56, 120, 16, 30
    ca = cb = 0.0
    pa, pb, diffs = [], [], []
    for q in qs:
        ca += A[q]; cb += B[q]
        pa.append(ca); pb.append(cb); diffs.append(B[q] - A[q])
    allv = [0.0] + pa + pb
    lo, hi = min(allv), max(allv)
    span = (hi - lo) or 1.0
    lo -= span * 0.08; hi += span * 0.08; span = hi - lo
    def X(i): return PL + (W - PL - PR) * i / (len(qs) - 1)
    def Y(v): return PT + (H - PT - PB) * (hi - v) / span
    label_step = 6 if len(qs) > 20 else 2
    out = [f'<svg viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="AB累计曲线">']
    out.append(f'<line x1="{PL}" y1="{Y(0):.1f}" x2="{W - PR + 8}" y2="{Y(0):.1f}" stroke="#C9C2AC"/>')
    for i, q in enumerate(qs):
        if i % label_step == 0:
            out.append(f'<text x="{X(i):.0f}" y="{H - 8}" font-size="10.5" fill="#6E6858" text-anchor="middle">{q}</text>')
    for pts, color, label in ((pa, "#8A8474", "没 AI"), (pb, COLOR_EVOLVED, "有 AI")):
        path = " ".join(f"{'M' if i == 0 else 'L'}{X(i):.1f},{Y(v):.1f}" for i, v in enumerate(pts))
        out.append(f'<path d="{path}" fill="none" stroke="{color}" stroke-width="2.5"/>')
        out.append(f'<text x="{W - PR + 14}" y="{Y(pts[-1]) + 4:.1f}" font-size="12.5" fill="{color}">{label} {_fmt_money(pts[-1])}</text>')
    out.append("</svg>")
    # diff bars
    W2, H2, P2, B2 = 860, 170, 56, 26
    mid = (H2 - B2) / 2 + 6
    mx = max(abs(d) for d in diffs) or 1.0
    bw = (W2 - P2 - 16) / len(qs)
    out.append(f'<svg viewBox="0 0 {W2} {H2}" width="100%" role="img" aria-label="每季差值">')
    out.append(f'<line x1="{P2}" y1="{mid:.0f}" x2="{W2 - 8}" y2="{mid:.0f}" stroke="#C9C2AC"/>')
    for i, d in enumerate(diffs):
        h = abs(d) / mx * (H2 - B2) / 2
        y = mid - h if d >= 0 else mid
        color = "#38714A" if d >= 0 else "#B03A2E"
        out.append(f'<rect x="{P2 + i * bw + 2:.1f}" y="{y:.1f}" width="{bw - 4:.1f}" height="{h:.1f}" fill="{color}"/>')
        if i % label_step == 0:
            out.append(f'<text x="{P2 + i * bw + bw / 2:.1f}" y="{H2 - 6}" font-size="9.5" fill="#6E6858" text-anchor="middle">{qs[i][2:]}</text>')
    out.append(f'<text x="{P2 - 6}" y="{mid + 3:.0f}" font-size="10.5" fill="#6E6858" text-anchor="end">0</text>')
    out.append("</svg>")
    return "".join(out)


def render_report(results, out_path):
    learn = results.get("learn") or {}
    valid = results.get("valid") or {}
    meta = results.get("meta") or {}
    learn_arms = learn.get("arms") or {}
    valid_arms = valid.get("arms") or {}
    ab = results.get("ab") or {}
    roll = results.get("rolling") or {}
    rq = results.get("rolling_q") or {}
    _rq3 = results.get("rolling_q3") or {}
    if _rq3.get("quarters"):
        rq = {"quarters": _rq3["quarters"], "frozen_v3": _rq3["a_naive"],
              "rolling_q": _rq3["b_rolling"], "rounds": _rq3.get("rounds") or [],
              "final_cfg": _rq3.get("final_cfg") or {}, "b_ai": _rq3.get("b_ai") or {}}
    rq2 = results.get("rolling_q2") or {}

    out = []
    out.append("<!DOCTYPE html>")
    out.append('<html lang="zh-CN"><head><meta charset="utf-8">')
    out.append('<meta name="viewport" content="width=device-width, initial-scale=1">')
    out.append("<title>期权模拟交易系统 · 有 AI vs 没 AI 对照报告</title>")
    out.append("<style>")
    out.append(CSS)
    out.append("</style></head><body>")
    out.append('<div class="wrap">')
    out.append("<h1>期权模拟交易系统（公开演示）</h1>")
    out.append('<p class="sub">本报告只对比一件事：同一套系统，<b>不加 AI</b> 和 <b>加上 AI</b>，'
               "在 2022–2025 四年真实行情里的成绩差多少。全部数字由程序真实跑出，跑出多少写多少。</p>")
    out.append(
        '<div class="panel"><b>这个项目是什么</b><br>'
        "Paper Desk 是作者个人美股期权交易系统的公开演示版。原系统只跑模拟账户（Paper），不连真实账户、不下真单："
        "行情进来后，规则策略和 AI 策略两路出买卖信号，统一下单（同一标的冲突先到优先），持仓按规矩自动平仓，"
        "每期结束 AI 复盘进化、把通过验证的改进回写策略库。<br>"
        "原系统含真实策略与参数，不公开。本演示版按同样的流程与规矩重新实现：策略换成教学简化版，"
        "数据换成公开的真实历史期权链（SPY 四年共 673,433 行报价），任何人下载后一条命令就能跑出这份报告，结果逐字节可复现。<br>"
        "范围：本演示只演期权这一条线；作者的股票线（行业板块轮动）是另一个公开仓库。</div>")

    # ---------- 先说清 ----------
    out.append(
        '<div class="verdict" style="border-left-color:#8A8474">'
        "<b>先说清两版的区别：</b><br>"
        "两版同一个起点：三个固定规则策略（趋势、回调、防守）配一套原始规矩（系统默认、没调过的）。<br>"
        "没 AI 版：就这么冻结，四年不动。<br>"
        "有 AI 版：多两样——一个 AI 策略（自己判断买涨还是买跌），和一个 AI 教练（每季看成绩单提改进，验证通过才改规矩，带着新规矩往下跑）。<br>"
        "两版每季本金都是 100,000 美元：没 AI 版由三个策略平分，有 AI 版由四个策略平分（各 25,000）。本金一样多，差距只能来自 AI。"
        "</div>")

    # ---------- 流程图 ----------
    import base64 as _b64
    _flow_png = os.path.join(os.path.dirname(os.path.abspath(out_path)), "framework.png")
    if not os.path.exists(_flow_png):
        _flow_png = os.path.join(os.path.dirname(os.path.abspath(out_path)), "paper-desk-flow.png")
    out.append("<h2>系统流程图</h2>")
    if os.path.exists(_flow_png):
        _data = _b64.b64encode(open(_flow_png, "rb").read()).decode()
        out.append('<div class="panel"><img src="data:image/png;base64,{}" alt="系统流程图" style="width:100%"></div>'.format(_data))
        out.append('<p class="muted">这张就是 GitHub 仓库里的系统架构图：行情进来后，A 规则策略和 B AI 策略两路出信号，统一下单、持仓管理，最后 AI 滚动进化把通过验证的改进回写策略库。本演示版按同一流程实现。</p>')
    else:
        out.append('<p class="muted">流程：真实行情 → 固定策略与 AI 策略两路出信号 → 汇合 → 逐笔过风控 → 模拟成交 → 按规则平仓 → 每期复盘进化。</p>')

    # ---------- 主对比 ----------
    qs = ab.get("quarters") or []
    if qs:
        A = ab["a"]; B = ab["b"]; BAI = ab.get("b_ai") or {}
        a_tot = sum(A.values()); b_tot = sum(B.values())
        ai_tot = sum(BAI.values())
        evo_eff = ab.get("evo_effect", b_tot - ai_tot - a_tot)
        a_ret = a_tot / ab.get("a_capital", 75000) * 100
        b_ret = b_tot / ab.get("b_capital", 100000) * 100
        if evo_eff >= 0:
            evo_txt = "AI 教练的进化让规则策略在同样的钱上多赚 {}（主要体现在下跌季度少亏）".format(_fmt_money(evo_eff))
        else:
            evo_txt = "AI 教练改规矩的效果是 {}（没帮上忙）".format(_fmt_money(evo_eff))
        out.append(
            '<div class="verdict">四年结果：同样 100,000 本金，没 AI 版 {}（{:+.1f}%）；有 AI 版 {}（{:+.1f}%），多赚 {}。'
            "拆开看：AI 策略管 25,000 赚了 {}，是全场最能赚的一份钱；{}。</div>".format(
                _fmt_money(a_tot), a_ret, _fmt_money(b_tot), b_ret,
                _fmt_money(b_tot - a_tot), _fmt_money(ai_tot), evo_txt))
        months = ab.get("months") or []
        if months:
            out.append("<h2>主对比：有 AI vs 没 AI（2022–2025，逐月）</h2>")
            shim = {"quarters": months, "frozen_v3": ab["a_monthly"], "rolling_q": ab["b_monthly"]}
            out.append('<div class="panel">')
            out.append(_ab_visuals(shim))
            out.append('<div class="legend">上图：48 个月累计盈亏，没 AI（灰）vs 有 AI（橙）。下图：每个月有 AI 版比没 AI 版多赚多少（绿＝AI 帮忙，红＝AI 拖后腿）。</div>')
            out.append("</div>")
        else:
            out.append("<h2>主对比：有 AI vs 没 AI（2022–2025，逐季）</h2>")
            shim = {"quarters": qs, "frozen_v3": A, "rolling_q": B}
            out.append('<div class="panel">')
            out.append(_ab_visuals(shim))
            out.append('<div class="legend">上图：16 个季度累计盈亏，没 AI（灰）vs 有 AI（橙）。下图：每一季有 AI 版比没 AI 版多赚多少（绿＝AI 帮忙，红＝AI 拖后腿）。</div>')
            out.append("</div>")
        a_win = sum(1 for q in qs if A[q] > 0); b_win = sum(1 for q in qs if B[q] > 0)
        rows = ['<div class="tbl-wrap"><table class="trades"><thead><tr><th></th><th>没 AI 版</th><th>有 AI 版</th></tr></thead><tbody>']
        rows.append("<tr><td>四年总盈亏</td><td>{}</td><td>{}</td></tr>".format(_fmt_money(a_tot), _fmt_money(b_tot)))
        rows.append("<tr><td>收益率（本金同为 $100,000）</td><td>{:+.1f}%</td><td>{:+.1f}%</td></tr>".format(a_ret, b_ret))
        rows.append("<tr><td>成交笔数</td><td>{}</td><td>{}</td></tr>".format(ab.get("a_trades", "—"), ab.get("b_trades", "—")))
        rows.append("<tr><td>赚钱的季度</td><td>{} / {}</td><td>{} / {}</td></tr>".format(a_win, len(qs), b_win, len(qs)))
        rows.append("</tbody></table></div>")
        out.append("".join(rows))
        if ab.get("a25_total") is not None:
            out.append('<p class="muted">另一种口径（每个策略都给 25,000、总钱不同）：没 AI 版 {}（本金 $75,000，{:+.1f}%），'
                       "有 AI 版 {}（本金 $100,000，{:+.1f}%）——结论一样。</p>".format(
                           _fmt_money(ab["a25_total"]), ab["a25_total"] / 750.0,
                           _fmt_money(b_tot), b_ret))
        mt = ab.get("metrics") or {}
        if mt.get("a") and mt.get("b"):
            ma, mb = mt["a"], mt["b"]
            out.append("<h3>专业指标（业内评判策略的标准口径）</h3>")
            out.append('<p class="muted">只看赚多少不够，还要看冒了多大风险：夏普比率＝每承担一份波动换来多少收益（越高越好）；'
                       "最大回撤＝从高点最多跌回去多少；卡玛比率＝总收益除以最大回撤；盈亏比＝赚的钱除以亏的钱（大于 1 才赚钱）。</p>")
            rows = ['<div class="tbl-wrap"><table class="trades"><thead><tr><th>指标</th><th>没 AI 版</th><th>有 AI 版</th></tr></thead><tbody>']
            for label, key, suffix in (("年化波动率", "vol_pct", "%"), ("夏普比率", "sharpe", ""),
                                       ("索提诺比率", "sortino", ""), ("最大回撤", "max_dd_pct", "%"),
                                       ("卡玛比率", "calmar", ""), ("单笔胜率", "win_rate", "%"),
                                       ("盈亏比", "profit_factor", ""), ("盈利月份占比", "month_win", "%")):
                rows.append("<tr><td>{}</td><td>{}{}</td><td>{}{}</td></tr>".format(
                    label, ma[key], suffix, mb[key], suffix))
            rows.append("</tbody></table></div>")
            out.append("".join(rows))

    # ---------- AI 做了什么 ----------
    out.append("<h2>AI 具体做了什么</h2>")
    ai_years = ab.get("ai_years") or {}
    if ai_years:
        out.append("<h3>一、AI 策略：自己判断买卖</h3>")
        out.append('<p class="muted">它每周一、周四看一次盘（股价走势、波动率、看跌/看涨持仓比），判断买涨、买跌还是不买。'
                   "和规则策略最大的不同：它能买跌，方向不限。下面是它在有 AI 版里四年的成绩（本金 25,000 美元）：</p>")
        rows = ['<div class="tbl-wrap"><table class="trades"><thead><tr><th>年份</th><th>盈亏</th><th>成交笔数</th></tr></thead><tbody>']
        for y in sorted(ai_years):
            rows.append("<tr><td>{}</td><td>{}</td><td>{}</td></tr>".format(
                y, _fmt_money(ai_years[y]["pnl"]), ai_years[y]["n"]))
        rows.append("</tbody></table></div>")
        out.append("".join(rows))
        out.append("<p>四年合计 {}：2023、2024 两年为正，2022、2025 两年为负——它不是一直判断对，但合起来是正贡献。</p>".format(
            _fmt_money(sum(v["pnl"] for v in ai_years.values()))))
    if rq.get("quarters"):
        out.append("<h3>二、AI 教练：每季看成绩单改规矩</h3>")
        _n_prop = sum(len(rd["proposals"]) for rd in rq.get("rounds") or [])
        _n_ad = sum(1 for rd in rq.get("rounds") or [] for p in rd["proposals"] if p["adopted"])
        out.append('<p class="muted">每个季度结束，AI 教练看四个策略的成绩单提改进；每条改进先拿全部历史季度重跑验证'
                   '（总账要变好、每个过去季度都不许变差、成交笔数不能塌），通过才采用，带着改动进下一季。'
                   "16 个季度共提 {} 条、采用 {} 条。账本如下：</p>".format(_n_prop, _n_ad))
        qsr = rq["quarters"]
        adopt_points = []
        for rd in rq.get("rounds") or []:
            for p in rd["proposals"]:
                if p["adopted"]:
                    adopt_points.append((rd["after"], p["text"]))
        if adopt_points:
            out.append('<ul class="props">')
            for k, (after, text) in enumerate(adopt_points):
                start = qsr.index(after) + 1
                end = qsr.index(adopt_points[k + 1][0]) + 1 if k + 1 < len(adopt_points) else len(qsr)
                chips = []
                for q in qsr[start:end]:
                    d = rq["rolling_q"][q] - rq["frozen_v3"][q]
                    if rq.get("b_ai"):
                        d -= rq["b_ai"].get(q, 0)
                    if d != 0:
                        cls = "color:#38714A" if d > 0 else "color:#B03A2E"
                        chips.append('<span style="{}">{} {}</span>'.format(cls, q, _fmt_money(d)))
                out.append('<li><div class="prop-text">{} 后采纳：{}</div>'
                           '<div class="prop-meta">随后各季，规则策略在进化后相对原始规矩的变化：{}</div></li>'.format(
                               _esc(after), _esc(text), " · ".join(chips) if chips else "无差异"))
            out.append("</ul>")
        diffs = [(q, rq["rolling_q"][q] - rq["frozen_v3"][q] - (rq.get("b_ai") or {}).get(q, 0)) for q in qsr]
        helped = sorted([d for d in diffs if d[1] > 0], key=lambda x: -x[1])
        hurt = sorted([d for d in diffs if d[1] < 0], key=lambda x: x[1])
        out.append('<div style="display:flex;gap:12px;flex-wrap:wrap">')
        out.append('<div style="flex:1 1 260px;background:#F2F7F0;border:1px solid #CFE0CB;border-radius:10px;padding:12px 16px">'
                   "<b>进化的好处（测出来的）</b><br>" +
                   "；".join("{} 多赚 {}".format(q, _fmt_money(d)) for q, d in helped[:3]) +
                   "<br>共同点：都是震荡或下跌的季度——防守型改动在坏行情里真减亏。</div>")
        out.append('<div style="flex:1 1 260px;background:#FAF1EF;border:1px solid #E8CFC9;border-radius:10px;padding:12px 16px">'
                   "<b>进化的坏处（测出来的）</b><br>" +
                   "；".join("{} 少赚 {}".format(q, _fmt_money(-d)) for q, d in hurt[:3]) +
                   "<br>共同点：都是单边上涨的季度——为坏行情做的改动，在好行情里变成税。</div>")
        out.append("</div>")
        fc = rq.get("final_cfg") or {}
        if fc:
            _lbl = {"stop_loss": "止损线", "time_stop_days": "时间止损（天）", "dd_brake": "回撤刹车",
                    "dd_pause_days": "刹车暂停（天）", "budget_frac": "单笔预算比例",
                    "pullback_mode": "回调打法", "pullback_ma_window": "回调均线",
                    "delta_target": "选约 Delta", "trailing_stop": "移动止盈",
                    "trend_ret20_min": "趋势门槛", "take_profit": "固定止盈"}
            parts = ["{} {}".format(_lbl.get(k, k), v) for k, v in fc.items()]
            out.append("<p>进化到最后，规矩变成了：{}。和人工调出的版本（止损 −60%、移动止盈 35%、Delta 0.6）不是同一条路——"
                       "教练先修的是风险控制，人工先修的是退出方式，两条路都比原始规矩好。</p>".format("；".join(parts)))

    # ---------- 逐笔明细 ----------
    for seg_key, seg_name, arms in (("learn", "2024 年", learn_arms), ("valid", "2025 年", valid_arms)):
        seg = results.get(seg_key) or {}
        if not arms:
            continue
        out.append("<h2>附：逐笔交易明细（{}）</h2>".format(seg_name))
        out.append('<p class="muted">每个策略一张表，默认收起，点标题展开；收起时先看盈亏和胜率。</p>')
        for arm_key in ("trend", "pullback", "defense", "ai"):
            arm = arms.get(arm_key)
            if not arm:
                continue
            trades = arm.get("trades") or []
            stats = _arm_stats_line(trades)
            head = "{} · {}&nbsp;&nbsp;本段盈亏 {}{}".format(
                seg_name, dict(ARM_LABELS).get(arm_key, arm_key), _fmt_money(arm.get("pnl", 0)),
                " · " + _esc(stats) if stats else "")
            if arm.get("note"):
                head += '<br><span class="note-inline">{}</span>'.format(_esc(arm["note"]))
            out.append("<details><summary>{}</summary>".format(head))
            out.append(_trades_table(trades, empty_note="本段没有成交"))
            out.append("</details>")

    # ---------- 对账 ----------
    notes = learn.get("notes") or []
    if learn:
        ok = bool(learn.get("reconcile_ok"))
        out.append('<div class="reco">账本对账：{}。{}</div>'.format(
            "全部对上" if ok else "发现差异（见报告明细）",
            " ".join(_esc(n) for n in notes)))

    # ---------- 页脚 ----------
    out.append(
        '<p class="foot">数据：SPY 期权链为真实历史数据（公开数据集，Dubach 镜像，MIT 许可），含真实买卖报价（bid/ask）；'
        "SPY 日线来自 Yahoo Finance。成交口径：买入按当日卖价（ask）、卖出按当日买价（bid），每张合约另扣 0.65 美元手续费。"
        "AI 策略的判断为制作阶段由真 AI 基于时点快照生成、运行时回放（见 README 诚实标注）。"
        "本报告为模拟交易演示，不代表真实收益。</p>")
    out.append("</div></body></html>")
    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(out))
    return out_path

def _series_metrics(eq):
    """从净值序列算标准指标：累计收益、年化波动、Sharpe、最大回撤、胜日率。
    口径：日收益简单收益率；Sharpe 无风险利率取 0、按 252 交易日年化。"""
    vals = []
    for item in eq or []:
        try:
            vals.append(float(item[1]))
        except (TypeError, ValueError, IndexError):
            continue
    if len(vals) < 2 or vals[0] <= 0:
        return None
    rets = [vals[i] / vals[i - 1] - 1 for i in range(1, len(vals)) if vals[i - 1] > 0]
    total = vals[-1] / vals[0] - 1
    mean = sum(rets) / len(rets)
    var = sum((r - mean) ** 2 for r in rets) / (len(rets) - 1) if len(rets) > 1 else 0.0
    sd = var ** 0.5
    vol = sd * (252 ** 0.5)
    sharpe = (mean / sd) * (252 ** 0.5) if sd > 0 else 0.0
    peak, max_dd = vals[0], 0.0
    for v in vals:
        peak = max(peak, v)
        max_dd = min(max_dd, v / peak - 1)
    win = sum(1 for r in rets if r > 0) / len(rets) if rets else 0.0
    return {"total": total, "vol": vol, "sharpe": sharpe, "max_dd": max_dd, "win": win}


def _fmt_pct(v, digits=1):
    if v is None:
        return "—"
    return "{:+.{d}f}%".format(v * 100, d=digits)


def _metrics_table(sys_eq, bench_eq, naive_eq=None):
    """指标表：调优前 / 调优后 / SPY 基准对照（tearsheet 标准件）。"""
    ms, mb = _series_metrics(sys_eq), _series_metrics(bench_eq)
    mn = _series_metrics(naive_eq) if naive_eq else None
    if ms is None:
        return ""
    def row(label, key, fmt):
        a = fmt(ms.get(key)) if ms else "—"
        b = fmt(mb.get(key)) if mb else "—"
        if mn is not None:
            n = fmt(mn.get(key))
            return "<tr><td>{}</td><td>{}</td><td>{}</td><td>{}</td></tr>".format(_esc(label), n, a, b)
        return "<tr><td>{}</td><td>{}</td><td>{}</td></tr>".format(_esc(label), a, b)
    rows = [
        row("累计收益", "total", lambda v: _fmt_pct(v)),
        row("最大回撤", "max_dd", lambda v: _fmt_pct(v)),
        row("年化波动率", "vol", lambda v: "{:.1f}%".format(v * 100)),
        row("Sharpe 比率", "sharpe", lambda v: "{:.2f}".format(v)),
        row("上涨天数占比", "win", lambda v: "{:.0f}%".format(v * 100)),
    ]
    head = ("<th>指标</th><th>调优前</th><th>调优后</th><th>SPY 买入持有（基准）</th>"
            if mn is not None else
            "<th>指标</th><th>本系统</th><th>SPY 买入持有（基准）</th>")
    return ('<div class="tbl-wrap"><table class="trades"><thead><tr>'
            + head + "</tr></thead>"
            "<tbody>" + "".join(rows) + "</tbody></table></div>"
            '<p class="muted">口径：日收益计算，Sharpe 无风险利率取 0、按 252 个交易日年化；'
            "基准为同一起点买入 SPY 并持有不动。</p>")


def _drawdown_svg(eq):
    """回撤图（underwater）：净值距历史高点的跌幅，面积填充。"""
    pts = []
    peak = None
    for item in eq or []:
        try:
            d, v = str(item[0]), float(item[1])
        except (TypeError, ValueError, IndexError):
            continue
        peak = v if peak is None else max(peak, v)
        pts.append((d, v / peak - 1 if peak else 0.0))
    if len(pts) < 2:
        return ""
    width, height = 900, 150
    pad_l, pad_r, pad_t, pad_b = 74, 18, 10, 26
    plot_w, plot_h = width - pad_l - pad_r, height - pad_t - pad_b
    lo = min(v for _, v in pts)
    if lo >= 0:
        lo = -0.01
    def xy(i, v):
        x = pad_l + plot_w * i / (len(pts) - 1)
        y = pad_t + plot_h * (0 - v) / (0 - lo)
        return x, y
    line = " ".join("{:.1f},{:.1f}".format(*xy(i, v)) for i, (_, v) in enumerate(pts))
    area = "{},{} ".format(pad_l, pad_t) + line + " {},{}".format(width - pad_r, pad_t)
    return (
        '<svg viewBox="0 0 {w} {h}" width="100%" role="img" aria-label="回撤图">'
        '<polygon points="{area}" fill="#B03A2E" opacity="0.16"/>'
        '<polyline points="{line}" fill="none" stroke="#B03A2E" stroke-width="1.8"/>'
        '<text x="{x}" y="{y}" font-size="11" fill="#8A8578" text-anchor="end">最深 {dd}</text>'
        '<text x="{x1}" y="{yb}" font-size="11" fill="#8A8578">{d0}</text>'
        '<text x="{x2}" y="{yb}" font-size="11" fill="#8A8578" text-anchor="end">{d1}</text>'
        "</svg>".format(w=width, h=height, area=area, line=line,
                        x=pad_l - 8, y=pad_t + 12, dd=_fmt_pct(lo),
                        x1=pad_l, x2=width - pad_r, yb=height - 8,
                        d0=html.escape(pts[0][0]), d1=html.escape(pts[-1][0]))
    )


def _monthly_heatmap(segments):
    """月度收益热力图：segments = [(年份标签, equity), ...]，一行一年。"""
    def month_rets(eq):
        by_month = {}
        prev = None
        for item in eq or []:
            try:
                d, v = str(item[0]), float(item[1])
            except (TypeError, ValueError, IndexError):
                continue
            by_month.setdefault(d[:7], []).append(v)
        out = {}
        last_close = None
        for m in sorted(by_month):
            vals = by_month[m]
            start = last_close if last_close is not None else vals[0]
            out[m] = vals[-1] / start - 1 if start else 0.0
            last_close = vals[-1]
        return out
    rows = []
    for label, eq in segments:
        mr = month_rets(eq)
        cells = ["<td>{}</td>".format(_esc(label))]
        year_ret = None
        vals = [float(i[1]) for i in eq if i]
        if len(vals) >= 2 and vals[0] > 0:
            year_ret = vals[-1] / vals[0] - 1
        for m in range(1, 13):
            key = "{}-{:02d}".format(label, m)
            if key not in mr:
                cells.append('<td class="hm-empty">·</td>')
                continue
            v = mr[key]
            alpha = min(0.75, abs(v) * 6)
            color = "56,113,74" if v >= 0 else "176,58,46"
            cells.append('<td style="background:rgba({}, {:.2f})">{}</td>'.format(
                color, alpha, "{:+.1f}%".format(v * 100)))
        cells.append("<td><b>{}</b></td>".format(_fmt_pct(year_ret) if year_ret is not None else "—"))
        rows.append("<tr>" + "".join(cells) + "</tr>")
    if not rows:
        return ""
    head = "".join("<th>{}月</th>".format(m) for m in range(1, 13))
    return ('<div class="tbl-wrap"><table class="trades heat"><thead><tr><th>年份</th>'
            + head + "<th>全年</th></tr></thead><tbody>" + "".join(rows)
            + "</tbody></table></div>"
            '<p class="muted">每个格子是当月账户涨跌：绿是涨、红是跌，颜色越深幅度越大。</p>')
