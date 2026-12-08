# -*- coding: utf-8 -*-
"""Draw the system architecture diagram in three languages (vertical layout,
write-back loop routed outside on the left, no crossings)."""
from PIL import Image, ImageDraw, ImageFont
import os

S = 2
BG = (253, 250, 241); WHITE = (255, 255, 255); INK = (35, 33, 28)
SUB = (90, 86, 78); LINE = (60, 58, 54); CONT = (247, 242, 231); CHIP = (238, 233, 220)
CJK_R = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
CJK_B = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
LAT_R = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
LAT_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

def draw(labels, path, face_index, latin=False):
    W, H = 950, 960
    img = Image.new("RGB", (W*S, H*S), BG)
    d = ImageDraw.Draw(img)
    def F(sz, bold=False):
        if latin:
            return ImageFont.truetype(LAT_B if bold else LAT_R, sz*S)
        return ImageFont.truetype(CJK_B if bold else CJK_R, sz*S, index=face_index)
    def box(x, y, w, h, fill, outline=LINE, width=2):
        d.rounded_rectangle([x*S, y*S, (x+w)*S, (y+h)*S], radius=15*S, fill=fill, outline=outline, width=width*S)
    def lines(cx, y, items, gap=8):
        yy = y
        for txt, fnt, fill in items:
            bb = d.textbbox((0, 0), txt, font=fnt)
            d.text((cx*S - (bb[2]-bb[0])/2, yy*S), txt, font=fnt, fill=fill)
            yy += (bb[3]-bb[1])//S + gap
        return yy
    def arrow_down(x, y1, y2):
        d.line([x*S, y1*S, x*S, y2*S], fill=INK, width=3*S)
        d.polygon([(x*S, y2*S), ((x-8)*S, (y2-13)*S), ((x+8)*S, (y2-13)*S)], fill=INK)
    CX = 550
    # market data
    box(CX-180, 28, 360, 76, WHITE)
    lines(CX, 53, [(labels["market"], F(21, True), INK)])
    arrow_down(CX, 104, 138)
    # strategy container
    box(250, 138, 600, 256, CONT)
    bb = d.textbbox((0, 0), labels["layer"], font=F(15))
    d.text((268*S, 152*S), labels["layer"], font=F(15), fill=SUB)
    box(275, 196, 272, 152, WHITE)
    lines(411, 232, [(labels["a_title"], F(19, True), INK), (labels["a_sub"], F(15), SUB)])
    box(553, 196, 272, 152, WHITE)
    b_sub = labels["b_sub"] if isinstance(labels["b_sub"], list) else [labels["b_sub"]]
    lines(689, 224, [(labels["b_title"], F(19, True), INK)] + [(t, F(15), SUB) for t in b_sub])
    arrow_down(CX, 394, 428)
    # unified order entry
    box(280, 428, 540, 122, WHITE)
    o_sub = labels["order_sub"] if isinstance(labels["order_sub"], list) else [labels["order_sub"]]
    lines(CX, 452, [(labels["order"], F(19, True), INK)] + [(t, F(15), SUB) for t in o_sub], gap=7)
    arrow_down(CX, 550, 584)
    # position management
    box(280, 584, 540, 110, WHITE)
    lines(CX, 612, [(labels["pos"], F(19, True), INK), (labels["pos_sub"], F(15), SUB)])
    arrow_down(CX, 694, 728)
    # evolution
    box(250, 728, 600, 178, WHITE)
    e_sub = labels["evo_sub"]
    lines(CX, 752, [(labels["evo"], F(19, True), INK)] + [(t, F(15), SUB) for t in e_sub], gap=7)
    # write-back dashed loop on the left, outside everything
    lane = 128; ymid_evo = 817; ymid_layer = 272
    def dash_v(x, y1, y2):
        y = y1
        while y < y2:
            d.line([x*S, y*S, x*S, min(y+18, y2)*S], fill=SUB, width=3*S)
            y += 30
    def dash_h(y, x1, x2):
        x = x1
        while x < x2:
            d.line([x*S, y*S, min(x+18, x2)*S, y*S], fill=SUB, width=3*S)
            x += 30
    dash_h(ymid_evo, lane, 250)
    dash_v(lane, ymid_layer, ymid_evo)
    d.line([lane*S, ymid_layer*S, 236*S, ymid_layer*S], fill=SUB, width=3*S)
    d.polygon([(250*S, ymid_layer*S), (236*S, (ymid_layer-8)*S), (236*S, (ymid_layer+8)*S)], fill=SUB)
    # chip label
    box(6, 520, 108, 74, CHIP, outline=None)
    lines(60, 534, [(labels["chip1"], F(14, True), INK), (labels["chip2"], F(13), SUB)], gap=5)
    img.save(path)
    print(path, os.path.getsize(path))

CN = {
    "market": "行情数据接入", "layer": "策略层",
    "a_title": "A 规则策略", "a_sub": "条件触发开仓",
    "b_title": "B AI 策略", "b_sub": "基于行情与结构自主决策",
    "order": "统一下单", "order_sub": "同标的冲突先到优先 · 唯一路径写入 Paper",
    "pos": "持仓管理", "pos_sub": "止盈止损与规则平仓",
    "evo": "AI 滚动进化",
    "evo_sub": ["基于决策时点快照与结果（含未开仓）", "提出改进，先影子验证", "通过才回写生效"],
    "chip1": "策略回写", "chip2": "调优",
}
EN = {
    "market": "Market data feed", "layer": "Strategy layer",
    "a_title": "A · Rule strategy", "a_sub": "Opens when conditions fire",
    "b_title": "B · AI strategy", "b_sub": ["Decides from market data", "and structure"],
    "order": "Unified order entry",
    "order_sub": ["Same underlying: first come, first served", "The only path that writes Paper orders"],
    "pos": "Position management", "pos_sub": "Take-profit, stop-loss, rule-based exits",
    "evo": "AI rolling evolution",
    "evo_sub": ["Reviews decision-time snapshots and outcomes", "(including orders that never opened)", "Improvements are shadow-checked first;", "only validated changes are written back"],
    "chip1": "Strategy", "chip2": "write-back",
}
if __name__ == "__main__":
    draw(CN, "framework.png", 2)
    draw(EN, "framework.en.png", 2, latin=True)
    try:
        from opencc import OpenCC
        cc = OpenCC("s2tw")
        def conv(v):
            return [conv(x) for x in v] if isinstance(v, list) else cc.convert(v)
        TC = {k: conv(v) for k, v in CN.items()}
        draw(TC, "framework.zh-Hant.png", 3)
    except ImportError:
        print("opencc missing: run with the ssenv python for the TC version")
