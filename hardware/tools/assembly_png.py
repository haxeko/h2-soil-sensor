#!/usr/bin/env python3
"""High-resolution colour assembly guide (PNG): board render with colour-coded parts + BOM table.

Usage: python3 assembly_png.py [prices.json]
  -> hardware/docs/assembly_map.png   (top view, every part labelled, colour = part type)
     hardware/docs/assembly_bom.png   (BOM grouped by type, same colours, polarity notes)
     hardware/docs/assembly_guide.png (both side by side)
"""
from __future__ import annotations

import json
import os
import re
import sys
import tempfile

import pcbnew
from PIL import Image, ImageDraw, ImageFont

import gen_pcb
import render

PX = 80                                     # pixels per mm (2x the normal render)
render.PX = PX
render.WPX, render.HPX = int((render.MX1 - render.MX0) * PX), int((render.MY1 - render.MY0) * PX)
DOCS = os.path.join(gen_pcb.HW, "docs")
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONTB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

# part type -> (Vietnamese name, colour)
TYPES = {
    "C": ("Tụ điện", (30, 136, 229)),
    "R": ("Điện trở", (67, 160, 71)),
    "L": ("Cuộn cảm", (142, 36, 170)),
    "D": ("Diode / LED", (229, 57, 53)),
    "Q": ("MOSFET", (251, 140, 0)),
    "U": ("IC / module", (0, 137, 123)),
    "SW": ("Nút nhấn", (109, 76, 65)),
    "J": ("Cổng / pad", (216, 27, 96)),
}
POLARITY = {
    "D2": "Có cực: vạch (K) ở pad PHẢI",
    "D3": "Có cực: vạch (K) ở pad DƯỚI",
    "U1": "Chấm chân 1 ở góc TRÊN-TRÁI",
    "U2": "Anten nhô ra mép trên",
    "Q1": "Chân đơn (3) quay sang TRÁI",
    "Q2": "Chân đơn (3) quay sang PHẢI",
    "Q3": "Chân đơn (3) quay sang PHẢI",
    "Q4": "Chân đơn (3) quay sang PHẢI",
    "J3": "Pad vuông = +, tròn = −",
    "J4": "Chân 1 = GND (bên phải)",
    "L1": "Không cực, đặt dọc",
}


def ptype(ref):
    return re.match(r"[A-Z]+", ref).group()


def nat(r):
    m = re.match(r"([A-Z]+)(\d+)", r)
    return (m.group(1), int(m.group(2)))


def label(d, xy, text, font, fill, stroke=(255, 255, 255), sw=4):
    d.text(xy, text, font=font, fill=fill, anchor="mm", stroke_width=sw, stroke_fill=stroke)


def board_image(board):
    with tempfile.TemporaryDirectory() as tmp:
        top = render.pcb_layers("top", tmp)
    render.draw_holes(top, render.holes(board))
    body, shadow = render.components_layer(board)
    top = Image.composite(Image.new("RGB", top.size, (0, 0, 0)), top, shadow.point(lambda v: int(v * 0.45)))
    top.paste(body, (0, 0), body)
    top = top.convert("RGBA")
    ov = Image.new("RGBA", top.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    big = ImageFont.truetype(FONTB, int(1.25 * PX))
    small = ImageFont.truetype(FONTB, int(0.62 * PX))
    labels = []
    for fp in sorted(board.GetFootprints(), key=lambda f: f.GetReference()):
        ref = fp.GetReference()
        if fp.HasProperty("DNP"):
            continue
        col = TYPES[ptype(ref)][1]
        box = render.fab_box(fp)
        if ref in ("J1", "J3") or box is None:       # bare pads: frame the pads
            xs, ys = [], []
            for _, x, y, w, h in render.pads_of(fp):
                xs += [x - w / 2, x + w / 2]
                ys += [y - h / 2, y + h / 2]
            box = (min(xs), min(ys), max(xs), max(ys))
        x1, y1, x2, y2 = box
        m = 0.25
        a, b = render.px(x1 - m, y1 - m)
        c, e = render.px(x2 + m, y2 + m)
        if ref != "U2":
            d.rounded_rectangle((a, b, c, e), radius=0.25 * PX, fill=col + (70,), outline=col + (255,),
                                width=max(3, int(0.09 * PX)))
        else:
            d.rounded_rectangle((a, b, c, e), radius=0.4 * PX, outline=col + (255,), width=int(0.15 * PX))
        labels.append((ref, (a + c) / 2, (b + e) / 2, col, (c - a), (e - b)))
    top = Image.alpha_composite(top, ov)
    d = ImageDraw.Draw(top)
    for ref, cx, cy, col, w, h in labels:
        f = big if ref in ("U1", "U2", "L1", "SW1", "J3", "J4") else small   # J1: small, between pad rows
        label(d, (cx, cy), ref, f, col, sw=max(3, int(0.08 * PX)))
    return top.convert("RGB")


def map_page(board):
    img = board_image(board)
    W, H = img.width + 160, img.height + 420
    page = Image.new("RGB", (W, H), (250, 250, 252))
    d = ImageDraw.Draw(page)
    t = ImageFont.truetype(FONTB, 74)
    s = ImageFont.truetype(FONT, 38)
    d.text((W / 2, 70), "H2 Soil Sensor v3 – Sơ đồ hàn linh kiện", font=t, fill=(20, 20, 30), anchor="mm")
    d.text((W / 2, 135), "Mặt trên • bo 26 × 45 mm • màu = loại linh kiện (xem bảng BOM)", font=s,
           fill=(90, 90, 100), anchor="mm")
    page.paste(img, (80, 180))
    # legend
    y = 180 + img.height + 50
    x = 80
    lf = ImageFont.truetype(FONTB, 36)
    for key, (name, col) in TYPES.items():
        tw = d.textlength(name, font=lf)
        if x + 60 + tw > W - 60:
            x, y = 80, y + 64
        d.rounded_rectangle((x, y, x + 44, y + 44), radius=8, fill=col)
        d.text((x + 58, y + 22), name, font=lf, fill=(30, 30, 40), anchor="lm")
        x += 58 + tw + 50
    d.text((W / 2, H - 45), "Design by Haxeko • Made in Vietnam", font=s, fill=(120, 120, 130), anchor="mm")
    return page


def bom_page(prices, height):
    comps, _ = gen_pcb.read_netlist()
    groups = {}
    for ref, c in comps.items():
        k = (c["value"], c["footprint"].split(":")[1], c["fields"].get("LCSC", ""), c["fields"].get("MPN", ""))
        groups.setdefault(k, []).append(ref)
    rows = []
    for k, refs in groups.items():
        refs = sorted(refs, key=nat)
        rows.append((list(TYPES).index(ptype(refs[0])), refs, k))
    rows.sort(key=lambda r: (r[0], nat(r[1][0])))

    def size_of(fpname):
        for key in ("0402", "0603", "0805", "1008", "SOT-23-6", "SOT-23", "SOD-523", "WSON-10", "TS-1187A",
                    "PH_B3B", "ProgPads", "SolderWire", "WROOM"):
            if key in fpname:
                return {"PH_B3B": "JST-PH 3P", "ProgPads": "8 pad tròn", "SolderWire": "2 pad dây",
                        "WROOM": "module", "TS-1187A": "5.1×5.1"}.get(key, key)
        return fpname[:12]

    W = 2100
    hf = ImageFont.truetype(FONTB, 34)
    rf = ImageFont.truetype(FONT, 32)
    rb = ImageFont.truetype(FONTB, 32)
    gf = ImageFont.truetype(FONTB, 38)
    cols = [(40, "Ký hiệu"), (470, "Giá trị"), (760, "Kích thước"), (1000, "Mã LCSC"), (1190, "SL"),
            (1260, "Ghi chú lắp ráp")]
    rh = 58
    n_groups = len({r[0] for r in rows})
    H = max(height, 300 + rh * (len(rows) + 2) + n_groups * 70 + 200)
    page = Image.new("RGB", (W, H), (250, 250, 252))
    d = ImageDraw.Draw(page)
    t = ImageFont.truetype(FONTB, 74)
    s = ImageFont.truetype(FONT, 38)
    d.text((W / 2, 70), "Danh sách linh kiện (BOM)", font=t, fill=(20, 20, 30), anchor="mm")
    d.text((W / 2, 135), "Giá LCSC tham khảo khi mua 10 bộ • module ESP32-H2 mua riêng", font=s,
           fill=(90, 90, 100), anchor="mm")
    y = 200
    d.rounded_rectangle((30, y, W - 30, y + rh), radius=10, fill=(38, 50, 72))
    for x, name in cols:
        d.text((x + 10, y + rh / 2), name, font=hf, fill="white", anchor="lm")
    y += rh + 10
    total, qty = 0.0, 0
    last = None
    for gi, refs, (val, fpn, lcsc, mpn) in rows:
        key = list(TYPES)[gi]
        name, col = TYPES[key]
        if gi != last:
            y += 12
            d.rounded_rectangle((30, y, W - 30, y + 56), radius=10, fill=col)
            d.text((50, y + 28), name, font=gf, fill="white", anchor="lm")
            y += 64
            last = gi
            stripe = 0
        light = tuple(int(c + (255 - c) * 0.88) for c in col)
        bg = light if stripe % 2 == 0 else (255, 255, 255)
        stripe += 1
        notes = [POLARITY[r] for r in refs if r in POLARITY]
        how = {"U2": "Hàn tay (mua riêng)", "J4": "Hàn tay (THT)", "J1": "Chỉ là pad", "J3": "Chỉ là pad"}
        extra = [how[r] for r in refs if r in how]
        note = " • ".join(dict.fromkeys(extra + notes))
        p = prices.get(lcsc, {}).get("p10")
        if p:
            total += p * len(refs)
        qty += len(refs)
        d.rectangle((30, y, W - 30, y + rh), fill=bg)
        d.rectangle((30, y, 42, y + rh), fill=col)
        reftxt = ", ".join(refs)
        f = rb if len(reftxt) < 22 else ImageFont.truetype(FONTB, 26)
        vals = [(reftxt, f), (val[:14], rf), (size_of(fpn), rf), (lcsc or "—", rf), (str(len(refs)), rb),
                (note, ImageFont.truetype(FONT, 28))]
        for (x, _), (v, ff) in zip(cols, vals):
            d.text((x + 10, y + rh / 2), v, font=ff, fill=(25, 25, 35), anchor="lm")
        y += rh
    y += 30
    d.line((30, y, W - 30, y), fill=(38, 50, 72), width=3)
    y += 45
    d.text((50, y), f"Tổng: {qty} linh kiện  •  linh kiện trên bo ≈ {total:.2f} USD/bộ (không gồm module, PCB)",
           font=ImageFont.truetype(FONTB, 36), fill=(25, 25, 35), anchor="lm")
    d.text((W / 2, H - 45), "Design by Haxeko • Made in Vietnam", font=s, fill=(120, 120, 130), anchor="mm")
    return page


def main():
    prices = json.load(open(sys.argv[1])) if len(sys.argv) > 1 else {}
    prices.setdefault("C61148", {"p10": 0.0372})
    board = pcbnew.LoadBoard(gen_pcb.PCB_PATH)
    mp = map_page(board)
    bp = bom_page(prices, mp.height)
    mp = mp if mp.height >= bp.height else mp.crop((0, 0, mp.width, bp.height))
    if mp.height < bp.height:
        canvas = Image.new("RGB", (mp.width, bp.height), (250, 250, 252))
        canvas.paste(mp, (0, 0))
        mp = canvas
    mp.save(os.path.join(DOCS, "assembly_map.png"), optimize=True)
    bp.save(os.path.join(DOCS, "assembly_bom.png"), optimize=True)
    both = Image.new("RGB", (mp.width + bp.width, max(mp.height, bp.height)), (250, 250, 252))
    both.paste(mp, (0, 0))
    both.paste(bp, (mp.width, 0))
    both.save(os.path.join(DOCS, "assembly_guide.png"), optimize=True)
    print(mp.size, bp.size, both.size)


if __name__ == "__main__":
    main()
