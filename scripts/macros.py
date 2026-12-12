"""Storyboard macros: high-level elements that expand into plain elements.

Each macro is an element with one of these types; build_deck.py expands it
before building, so Morph pairing, animations and links work as usual on the
generated names (listed per macro).

  photo_strips  one photo seen through N windows (bars, pills, slats, diamonds)
                names: NAME_1 .. NAME_n
  wheel         ring or pie split into segments, optionally photo-filled and
                labelled; change "rotate" between slides and Morph spins it
                names: NAME_1 .. NAME_n, NAME_label_1 ..
  orbit         labels placed around a circle (curved timeline, dial); change
                "start" between slides and Morph swings them around the centre
                names: NAME_1 .. NAME_n
  counter       odometer number; change "value" between slides and Morph rolls
                the digits.   names: NAME_1 .. NAME_k (one per character)
  particles     falling / floating sprites with looping drift and spin
                names: NAME_1 .. NAME_n (animations are added for you)
  polaroid      photo in a white frame with a caption, rotated as one piece
                names: NAME (frame), NAME_img, NAME_cap
  split         one image cut into two halves that open like doors
                names: NAME_a, NAME_b
  qr            QR code image for a link.   name: NAME
  spotlight     dark overlay far bigger than the slide with one hole; move "hole"
                between slides and Morph slides the focus.   name: NAME
  searchlight   giant pie with a narrow mouth: a light cone from "apex"; change
                "angle" between slides and Morph sweeps the beam
                names: NAME (cover), NAME_beam (optional tint)
  branches      hub circle with curved lines out to numbered badges and cards
                names: NAME_hub, NAME_line_i, NAME_badge_i, NAME_card_i
  tiles         grid of square tiles that build or clear in an order (pixel cover,
                photo mosaic, pixel cluster).   names: NAME_1 .. NAME_n
  reticle       target-lock ring with ticks and crosshair; move "center" between
                slides and Morph hops it.   names: NAME, NAME_tick_1..4, NAME_h, NAME_v
  glitch        text with red/cyan offset copies and slice bars that flicker away
                names: NAME, NAME_r, NAME_c, NAME_bar_1..n
  echo          nested, fading copies of a shape: radar rings, heartbeat hearts
                names: NAME_1 (innermost) .. NAME_n
  path presets  {"type": "path", "preset": "wave_top" | "wave_band" | "torn_right"
                | "blob" | "swoosh" | "ribbon"} becomes a path with generated points
"""
import hashlib
import math
import os
import random

from PIL import Image, ImageDraw, ImageFont

GW, GH = 1920, 1080
MACROS = {"photo_strips", "wheel", "orbit", "counter", "particles", "polaroid", "split", "qr",
          "spotlight", "searchlight", "branches"}


# --------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------
def _copy_style(src, dst, keys):
    for k in keys:
        if k in src:
            dst[k] = src[k]
    return dst


STYLE_KEYS = ("line", "line_width", "line_alpha", "shadow", "glow", "soft_edge", "opacity", "tilt3d", "link",
              "behind")


def _heights(spec, n):
    h = spec.get("heights", "even")
    if isinstance(h, list):
        return [float(h[i % len(h)]) for i in range(n)]
    ts = [i / max(1, n - 1) for i in range(n)]
    if h == "arch":
        return [0.55 + 0.45 * math.sin(math.pi * t) for t in ts]
    if h == "valley":
        return [1 - 0.45 * math.sin(math.pi * t) for t in ts]
    if h == "wave":
        return [0.68 + 0.32 * math.sin(2 * math.pi * t * 1.15 + 0.6) for t in ts]
    if h == "rise":
        return [0.45 + 0.55 * t for t in ts]
    if h == "equalizer":
        rnd = random.Random(spec.get("seed", 4))
        return [rnd.uniform(0.55, 1.0) for _ in ts]
    return [1.0] * n


# --------------------------------------------------------------------------
# macros
# --------------------------------------------------------------------------
def photo_strips(el, ctx):
    name, n = el["name"], int(el.get("count", 6))
    x, y, w, h = el["area"]
    gap = float(el.get("gap", 16))
    sw = (w - gap * (n - 1)) / n
    hs = _heights(el, n)
    align = el.get("align", "bottom")
    shape = el.get("shape", "round")
    off = el.get("offset", 0)    # px; number = alternate up/down, list = per strip (cycled)
    win = el.get("window", [x, y, w, h])
    out = []
    for i in range(n):
        hh = h * hs[i]
        yy = y + (h - hh if align == "bottom" else (h - hh) / 2 if align == "center" else 0)
        dy = float(off[i % len(off)]) if isinstance(off, list) else (float(off) if i % 2 == 0 else -float(off))
        ww = [0, 0, GW, GH] if win == "slide" else win
        e = {"type": "image", "name": "%s_%d" % (name, i + 1), "src": el["src"],
             "box": [x + i * (sw + gap), yy + dy, sw + (1.5 if gap < 1 and i < n - 1 else 0), hh],
             # the slice travels with its strip, so offset strips show displaced pieces of one photo
             "window": [ww[0], ww[1] + dy, ww[2], ww[3]] if dy else win}   # touching strips overlap 1.5 px
        if shape == "pointed":         # slat with pointed top and bottom (elongated hexagon)
            e["mask"], e["adj"] = "octagon", [int(min(0.5, el.get("point", 0.5)) * 100000)]
        elif shape == "pill":
            e["mask"], e["adj"] = "roundRect", [50000]
        elif shape == "round":
            e["mask"], e["adj"] = "roundRect", [int(el.get("radius", 0.18) * 100000)]
        elif shape == "parallelogram":
            e["mask"], e["adj"] = "parallelogram", [int(el.get("skew", 0.25) * 100000)]
        elif shape == "round_top":
            e["mask"], e["adj"] = "round2SameRect", [50000, 0]
        elif shape != "rect":
            e["mask"] = shape
        out.append(_copy_style(el, e, STYLE_KEYS))
    return out, []


def wheel(el, ctx):
    name, n = el["name"], int(el.get("segments", 4))
    cx, cy = el["center"]
    R = float(el["radius"])
    f = float(el.get("thickness", 0.42))          # fraction of the radius; 1 = pie
    gap = float(el.get("gap", 3))
    rot = float(el.get("rotate", 0))
    fills = el.get("fills", ["$accent"])
    images = el.get("images")
    box = [cx - R, cy - R, 2 * R, 2 * R]
    out = []
    for i in range(n):
        a0 = -90 + i * 360.0 / n + gap / 2
        a1 = a0 + 360.0 / n - gap
        a0n, a1n = a0 % 360, a1 % 360
        if f >= 1:
            geom, adj = "pie", [int(a0n * 60000), int(a1n * 60000)]
        else:
            geom, adj = "blockArc", [int(a0n * 60000), int(a1n * 60000), int(f * 50000)]
        if images:
            e = {"type": "image", "src": images[i % len(images)], "fit": "cover", "mask": geom, "adj": adj}
        else:
            e = {"type": "shape", "shape": "block_arc" if f < 1 else "pie", "adj": adj,
                 "fill": fills[i % len(fills)]}
        e.update({"name": "%s_%d" % (name, i + 1), "box": list(box), "rotation": rot})
        out.append(_copy_style(el, e, STYLE_KEYS + ("alpha", "gradient")))
    labels = el.get("labels") or []
    if labels:
        size = el.get("label_size", 20)
        lh = size * 2 * 1.3
        pad = max(4.0, R * min(f, 1) / 2 - lh / 2) if f < 1 else R * 0.18
        lw = el.get("label_width", R * 0.9)
        for i, lab in enumerate(labels[:n]):
            mid = i * 360.0 / n + 180.0 / n            # clockwise from the top
            e = {"type": "text", "name": "%s_label_%d" % (name, i + 1), "text": lab,
                 "box": [cx - lw / 2, cy - R + pad, lw, 2 * (R - pad)], "rotation": rot + mid,
                 "align": "center", "valign": "top", "font": el.get("label_font", "label"), "size": size,
                 "bold": el.get("label_bold", True), "color": el.get("label_color", "$on_accent"),
                 "inset": 0, "check_fit": False}
            out.append(e)
    return out, []


def orbit(el, ctx):
    name = el["name"]
    cx, cy = el["center"]
    R = float(el["radius"])
    start, step = float(el.get("start", 0)), float(el.get("step", 30))
    w = float(el.get("width", 360))
    size = el.get("size", 22)
    active = el.get("active")
    fade = el.get("fade_beyond")          # degrees from 12 o'clock past which labels turn transparent
    out = []
    for i, item in enumerate(el["items"]):
        is_act = active is not None and i == active
        ang = ((start + i * step + 180) % 360) - 180
        paras = [{"text": item, "size": el.get("active_size", size * 1.5) if is_act else size,
                  "bold": True if is_act else el.get("bold", False),
                  "color": el.get("active_color", "$accent") if is_act else el.get("color", "$text")}]
        dot = el.get("dot", "top")        # "top": dot on the rim, label inside it; "bottom"; False
        if dot:
            d = {"text": "\u25CF", "size": el.get("dot_size", 16),
                 "color": el.get("active_color", "$accent") if is_act else el.get("dot_color", "$muted")}
            paras = [d] + paras if dot == "top" else paras + [d]
        if fade is not None and abs(ang) > fade:
            for pp in paras:
                pp["alpha"] = 0.0
        out.append({"type": "text", "name": "%s_%d" % (name, i + 1), "paragraphs": paras,
                    "box": [cx - w / 2, cy - R, w, 2 * R], "rotation": start + i * step,
                    "align": "center", "valign": "top", "font": el.get("font", "heading"), "inset": 0,
                    "line_spacing": 0.95, "check_fit": False})
    return out, []


def _digit_strip(ctx, chars, family, bold, px, color):
    """Render a vertical strip of glyphs (one per cell) and return (path, cell_w, cell_h).
    Cells are as tall as the digits plus a margin, so every glyph shares one baseline."""
    path = ctx["font_path"](family, bold, False)
    sc = 2                                       # render at 2x for crisp edges
    font = ImageFont.truetype(path, int(round(px * sc))) if path else ImageFont.load_default()
    boxes = [font.getbbox(c) for c in "0123456789"]
    top, bottom = min(b[1] for b in boxes), max(b[3] for b in boxes)
    pad = int(0.14 * px * sc)
    ch2 = bottom - top + 2 * pad                  # cell height at 2x
    cw2 = int(math.ceil(max(font.getlength(c) for c in chars))) + int(0.06 * px * sc)
    key = hashlib.md5(("%s|%s|%s|%s|%s" % (chars, family, bold, px, color)).encode()).hexdigest()[:10]
    fn = os.path.join(ctx["tmpdir"], "strip_%s.png" % key)
    if not os.path.exists(fn):
        img = Image.new("RGBA", (cw2, ch2 * len(chars)), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        rgb = tuple(int(color[i:i + 2], 16) for i in (0, 2, 4))
        for k, c in enumerate(chars):
            tw = font.getlength(c)
            d.text(((cw2 - tw) / 2, k * ch2 + pad - top), c, font=font, fill=rgb + (255,))
        img.save(fn)
    return fn, cw2 / float(sc), ch2 / float(sc)


def counter(el, ctx):
    name, value = el["name"], str(el["value"])
    if el.get("pad"):                 # keep the digit count steady so Morph pairs every digit
        value = value.zfill(int(el["pad"]))
    x, y, w, h = el["box"]
    family = ctx["family"](el.get("font", "display"))
    bold = el.get("bold", True)
    px = el.get("size", 72) * 2.0
    color = ctx["color"](el.get("color", "$text"))
    digits = "0123456789"
    strip, cw, ch = _digit_strip(ctx, digits, family, bold, px, color)
    cells, total = [], 0.0
    for c in value:
        if c.isdigit():
            cells.append(("d", c, cw))
            total += cw
        else:
            s, sw, sh = _digit_strip(ctx, c, family, bold, px, color)
            cells.append(("s", s, sw))
            total += sw
    align = el.get("align", "left")
    cx = x + (w - total if align == "right" else (w - total) / 2 if align == "center" else 0)
    yy = y + (h - ch) / 2
    out = []
    for k, (kind, v, cwid) in enumerate(cells):
        e = {"type": "image", "name": "%s_%d" % (name, k + 1), "box": [cx, yy, cwid, ch]}
        if kind == "d":
            d = int(v)
            e.update(src=strip, crop=[0, d / 10.0, 0, (9 - d) / 10.0])
        else:
            e.update(src=v)
        out.append(_copy_style(el, e, ("glow", "shadow")))
        cx += cwid
    return out, []


def particles(el, ctx):
    name, n = el["name"], int(el.get("count", 14))
    x, y, w, h = el.get("area", [0, -80, GW, 200])
    rnd = random.Random(el.get("seed", 7))
    smin, smax = el.get("size", [20, 44])
    dx, dy = el.get("fall", [80, 900])
    dmin, dmax = el.get("duration", [6, 11])
    omin, omax = el.get("opacity", [0.6, 1.0])
    out, anims = [], []
    for i in range(n):
        s = rnd.uniform(smin, smax)
        bx, by = x + rnd.uniform(0, w), y + rnd.uniform(0, h)
        nm = "%s_%d" % (name, i + 1)
        if el.get("src"):
            e = {"type": "image", "src": el["src"], "box": [bx, by, s, s], "opacity": rnd.uniform(omin, omax),
                 "rotation": rnd.uniform(0, 360) if el.get("spin", True) else 0}
        else:
            e = {"type": "shape", "shape": el.get("shape", "circle"), "box": [bx, by, s, s],
                 "fill": el.get("color", "$accent"), "alpha": rnd.uniform(omin, omax)}
            if el.get("glow"):
                e["glow"] = el["glow"]
        e["name"] = nm
        out.append(e)
        dur = rnd.uniform(dmin, dmax)
        anims.append({"target": nm, "effect": "drift", "start": "with", "delay": rnd.uniform(0, dur * 0.8),
                      "dx": dx * rnd.uniform(0.6, 1.3), "dy": dy * rnd.uniform(0.8, 1.15), "duration": dur,
                      "loop": True, "ease": "none"})
        if el.get("spin", True):
            anims.append({"target": nm, "effect": "spin", "start": "with", "degrees": rnd.choice([-1, 1]) * 360,
                          "duration": rnd.uniform(4, 9), "loop": True, "ease": "none"})
    return out, anims


def _rot_about(px, py, cx, cy, deg):
    a = math.radians(deg)
    dx, dy = px - cx, py - cy
    return cx + dx * math.cos(a) - dy * math.sin(a), cy + dx * math.sin(a) + dy * math.cos(a)


def polaroid(el, ctx):
    name = el["name"]
    x, y, w, h = el["box"]
    rot = float(el.get("rotation", 0))
    b = float(el.get("border", 16))
    cap = el.get("caption")
    bottom = float(el.get("bottom", 70 if cap else b))
    fcx, fcy = x + w / 2, y + h / 2
    frame = {"type": "shape", "shape": "rect", "name": name, "box": [x, y, w, h], "rotation": rot,
             "fill": el.get("frame", "FFFFFF"), "shadow": el.get("shadow", {"blur": 30, "dist": 10, "alpha": 0.35})}
    iw, ih = w - 2 * b, h - b - bottom
    icx, icy = _rot_about(x + b + iw / 2, y + b + ih / 2, fcx, fcy, rot)
    img = {"type": "image", "name": name + "_img", "src": el["src"], "fit": "cover",
           "box": [icx - iw / 2, icy - ih / 2, iw, ih], "rotation": rot}
    out = [frame, img]
    if cap:
        ch = bottom - 8
        ccx, ccy = _rot_about(x + w / 2, y + h - bottom / 2, fcx, fcy, rot)
        out.append({"type": "text", "name": name + "_cap", "text": cap, "box": [ccx - iw / 2, ccy - ch / 2, iw, ch],
                    "rotation": rot, "align": "center", "valign": "middle", "font": el.get("caption_font", "label"),
                    "size": el.get("caption_size", 16), "color": el.get("caption_color", "333333"), "inset": 0})
    return out, []


def split(el, ctx):
    name = el["name"]
    x, y, w, h = el.get("box", [0, 0, GW, GH])
    o = float(el.get("open", 0))
    axis = el.get("axis", "h")
    margin = float(el.get("margin", 40))
    out = []
    if axis == "h":
        shift = o * (w / 2 + margin)
        a = {"box": [x - shift, y, w / 2, h]}
        b = {"box": [x + w / 2 + shift, y, w / 2, h]}
        if el.get("src"):
            a.update(src=el["src"], crop=[0, 0, 0.5, 0])
            b.update(src=el["src"], crop=[0.5, 0, 0, 0])
    else:
        shift = o * (h / 2 + margin)
        a = {"box": [x, y - shift, w, h / 2]}
        b = {"box": [x, y + h / 2 + shift, w, h / 2]}
        if el.get("src"):
            a.update(src=el["src"], crop=[0, 0, 0, 0.5])
            b.update(src=el["src"], crop=[0, 0.5, 0, 0])
    if not el.get("src"):
        a["src"], b["src"] = el["src_a"], el["src_b"]
    for part, sfx in ((a, "_a"), (b, "_b")):
        part.update(type="image", name=name + sfx)
        out.append(_copy_style(el, part, ("shadow", "glow", "opacity")))
    return out, []


def qr(el, ctx):
    try:
        import qrcode
    except ImportError:
        raise SystemExit("qr element needs the qrcode Python package")
    q = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=20,
                      border=int(el.get("border", 2)))
    q.add_data(el["data"])
    q.make(fit=True)
    m = q.get_matrix()
    px = 20
    fg = tuple(int(ctx["color"](el.get("color", "111111"))[i:i + 2], 16) for i in (0, 2, 4))
    bgc = el.get("bg", "FFFFFF")
    bg = (0, 0, 0, 0) if bgc == "none" else tuple(int(ctx["color"](bgc)[i:i + 2], 16) for i in (0, 2, 4)) + (255,)
    img = Image.new("RGBA", (len(m) * px, len(m) * px), bg)
    d = ImageDraw.Draw(img)
    for yy, row in enumerate(m):
        for xx, v in enumerate(row):
            if v:
                d.rectangle([xx * px, yy * px, xx * px + px - 1, yy * px + px - 1], fill=fg + (255,))
    key = hashlib.md5((el["data"] + str(fg) + str(bg)).encode()).hexdigest()[:10]
    fn = os.path.join(ctx["tmpdir"], "qr_%s.png" % key)
    img.save(fn)
    e = {"type": "image", "name": el.get("name"), "src": fn, "box": el["box"]}
    return [_copy_style(el, e, STYLE_KEYS)], []


FUNCS = {"photo_strips": photo_strips, "wheel": wheel, "orbit": orbit, "counter": counter,
         "particles": particles, "polaroid": polaroid, "split": split, "qr": qr}


# --------------------------------------------------------------------------
# focus macros: spotlight hole, searchlight cone, branch hub
# --------------------------------------------------------------------------
K = 0.5523  # cubic Bezier circle constant


def _rrect_cmds(x, y, w, h, rx, ry, reverse=False):
    """Rounded rectangle (rx = w/2, ry = h/2 gives an ellipse) as path commands."""
    rx, ry = min(rx, w / 2.0), min(ry, h / 2.0)
    if rx <= 0 or ry <= 0:
        pts = [(x, y), (x, y + h), (x + w, y + h), (x + w, y)] if reverse else \
              [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]
        return [["M", *pts[0]]] + [["L", *p] for p in pts[1:]] + [["Z"]]
    kx, ky = K * rx, K * ry
    if not reverse:   # clockwise on screen
        return [["M", x + rx, y], ["L", x + w - rx, y],
                ["C", x + w - rx + kx, y, x + w, y + ry - ky, x + w, y + ry], ["L", x + w, y + h - ry],
                ["C", x + w, y + h - ry + ky, x + w - rx + kx, y + h, x + w - rx, y + h], ["L", x + rx, y + h],
                ["C", x + rx - kx, y + h, x, y + h - ry + ky, x, y + h - ry], ["L", x, y + ry],
                ["C", x, y + ry - ky, x + rx - kx, y, x + rx, y], ["Z"]]
    return [["M", x + rx, y], ["C", x + rx - kx, y, x, y + ry - ky, x, y + ry], ["L", x, y + h - ry],
            ["C", x, y + h - ry + ky, x + rx - kx, y + h, x + rx, y + h], ["L", x + w - rx, y + h],
            ["C", x + w - rx + kx, y + h, x + w, y + h - ry + ky, x + w, y + h - ry], ["L", x + w, y + ry],
            ["C", x + w, y + ry - ky, x + w - rx + kx, y, x + w - rx, y], ["Z"]]


def spotlight(el, ctx):
    """One overlay with a hole. The overlay reaches `margin` px beyond the hole on
    every side, so it covers the slide wherever the hole sits; with the same hole
    size on both slides the geometry is identical and Morph only slides it."""
    name = el["name"]
    hx, hy, hw, hh = [float(v) for v in el["hole"]]
    mx, my = el.get("margin", [2100, 1300])
    kind = el.get("shape", "round")
    if kind in ("ellipse", "circle"):
        rx, ry = hw / 2, hh / 2
    elif kind == "pill":
        rx = ry = min(hw, hh) / 2
    elif kind == "rect":
        rx = ry = 0
    else:
        rx = ry = float(el.get("radius", 0.12)) * min(hw, hh)
    W, H = hw + 2 * mx, hh + 2 * my
    cmds = [["M", 0, 0], ["L", W, 0], ["L", W, H], ["L", 0, H], ["Z"]] + \
        _rrect_cmds(mx, my, hw, hh, rx, ry, reverse=True)
    e = {"type": "path", "name": name, "box": [hx - mx, hy - my, W, H], "commands": cmds,
         "fill": el.get("color", "000000"), "alpha": el.get("alpha", 0.62)}
    return [_copy_style(el, e, STYLE_KEYS + ("gradient",))], []


def searchlight(el, ctx):
    """A pie far bigger than the slide whose missing wedge is the beam. Its box is
    centred on the apex, so turning it (`angle`, clockwise from 3 o'clock; 180 =
    the beam points left) swings the cone around the apex."""
    name = el["name"]
    ax, ay = [float(v) for v in el["apex"]]
    R = float(el.get("radius", 2600))
    s = float(el.get("spread", 28))
    ang = float(el.get("angle", 180))
    box = [ax - R, ay - R, 2 * R, 2 * R]
    out = []
    if el.get("beam"):
        b = {"type": "shape", "shape": "pie", "name": name + "_beam", "box": list(box), "rotation": ang,
             "adj": [int((360 - s / 2) * 60000), int(s / 2 * 60000)],
             "fill": el["beam"], "alpha": el.get("beam_alpha", 0.14)}
        if el.get("beam_gradient"):
            b["gradient"] = el["beam_gradient"]
        out.append(b)
    e = {"type": "shape", "shape": "pie", "name": name, "box": list(box), "rotation": ang,
         "adj": [int(s / 2 * 60000), int((360 - s / 2) * 60000)],
         "fill": el.get("color", "000000"), "alpha": el.get("alpha", 1.0),
         "_beam": {"apex": [ax, ay], "angle": ang, "spread": s}}   # read by the builder's coverage check
    out.append(_copy_style(el, e, STYLE_KEYS + ("gradient",)))
    return out, []


PALETTE_KEYS = ("accent", "cyan", "lime", "amber", "magenta", "teal", "blue", "rose", "orange", "green",
                "purple", "pink", "jade", "gold", "red", "seal", "danger")


def _palette(ctx):
    out = []
    for k in PALETTE_KEYS:
        try:
            v = ctx["color"]("$" + k)
        except (KeyError, TypeError):
            continue
        if v not in [ctx["color"](c) for c in out]:
            out.append("$" + k)
    return out or ["$accent"]


def _ink_on(ctx, col):
    """Dark or white text for a fill colour."""
    try:
        h = ctx["color"](col)
        r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    except Exception:  # noqa: BLE001
        return "FFFFFF"
    return "0B1220" if (0.2126 * r + 0.7152 * g + 0.0722 * b) > 150 else "FFFFFF"


def branches(el, ctx):
    """Hub circle on the left, a curved (or elbow) line from the hub to each
    numbered badge, a card beside each badge. `animate: true` adds a build:
    lines draw (wipe), badges pop, cards fly in, after the slide's own effects."""
    name = el["name"]
    cx, cy = [float(v) for v in el["hub"]]
    r = float(el.get("hub_radius", 150))
    items = el["items"]
    n = len(items)
    ax, ay, aw, ah = el.get("area", [cx + r + 360, 160, 1920 - (cx + r + 360) - 100, 760])
    colors = el.get("colors") or _palette(ctx)
    row = ah / max(1, n)
    bd = float(el.get("badge", 76))
    ch = float(el.get("card_height", min(row * 0.88, 160)))
    fan = math.radians(float(el.get("fan", 55)))
    lw = el.get("line_width", 4)
    out = [{"type": "shape", "shape": "circle", "name": name + "_hub", "box": [cx - r, cy - r, 2 * r, 2 * r],
            "fill": el.get("hub_fill", "$accent"), "shadow": el.get("hub_shadow", {"blur": 40, "dist": 10, "alpha": 0.25}),
            "text": el.get("title", ""), "font": el.get("hub_font", "display"), "size": el.get("hub_size", 30),
            "bold": True, "color": el.get("hub_color", _ink_on(ctx, el.get("hub_fill", "$accent"))),
            "line_spacing": 0.95, "inset": 16}]
    if el.get("ring", True):
        rr = r + float(el.get("ring_gap", 22))
        out.append({"type": "shape", "shape": "arc", "name": name + "_ring", "box": [cx - rr, cy - rr, 2 * rr, 2 * rr],
                    "adj": [int(270 * 60000), int(90 * 60000)], "fill": "none",
                    "line": el.get("ring_color", colors[0]), "line_width": 3})
    lines, badges, cards = [], [], []
    for i, it in enumerate(items):
        col = colors[i % len(colors)]
        yi = ay + row * (i + 0.5)
        th = -fan + 2 * fan * i / (n - 1) if n > 1 else 0.0
        sx, sy = cx + r * math.cos(th), cy + r * math.sin(th)
        ex, ey = ax, yi
        dx = ex - sx
        by = min(sy, ey) - 2
        bh = max(abs(ey - sy), 0) + 4
        s0, e0 = sy - by, ey - by
        if el.get("curve", "smooth") == "elbow":
            cm = [["M", 0, s0], ["L", dx * 0.45, s0], ["L", dx * 0.45, e0], ["L", dx, e0]]
        else:
            cm = [["M", 0, s0], ["C", dx * 0.55, s0, dx * 0.45, e0, dx, e0]]
        ln = {"type": "path", "name": "%s_line_%d" % (name, i + 1), "box": [sx, by, dx, bh], "commands": cm,
              "fill": "none", "line": col, "line_width": lw}
        if el.get("line_end"):
            ln["line_end"] = el["line_end"]
        out.append(ln)
        lines.append(ln["name"])
        b = {"type": "shape", "shape": "circle", "name": "%s_badge_%d" % (name, i + 1),
             "box": [ax, yi - bd / 2, bd, bd], "fill": col, "text": "%02d" % (i + 1), "font": "label",
             "size": el.get("badge_size", 18), "bold": True, "color": el.get("badge_color", _ink_on(ctx, col)), "inset": 0}
        out.append(b)
        badges.append(b["name"])
        if isinstance(it, str):
            it = {"title": it}
        paras = [{"text": it.get("title", ""), "size": el.get("title_size", 22), "bold": True,
                  "color": el.get("title_color", "$text")}]
        if it.get("text"):
            paras.append({"text": it["text"], "size": el.get("text_size", 16), "color": el.get("text_color", "$muted")})
        c = {"type": "shape", "shape": el.get("card_shape", "pill"), "name": "%s_card_%d" % (name, i + 1),
             "box": [ax + bd + 14, yi - ch / 2, aw - bd - 14, ch], "fill": el.get("card_fill", "$card"),
             "paragraphs": paras, "align": "left", "valign": "middle", "inset": el.get("card_inset", 26),
             "font": "body", "line_spacing": 1.0}
        if el.get("card_alpha") is not None:
            c["alpha"] = el["card_alpha"]
        if el.get("card_line", True):
            c["line"], c["line_width"] = col, 2
        if el.get("card_shadow"):
            c["shadow"] = el["card_shadow"]
        out.append(c)
        cards.append(c["name"])
    anims = []
    if el.get("animate"):
        anims = [{"targets": lines, "effect": "wipe", "direction": "left", "start": "after", "duration": 0.5,
                  "stagger": 0.12, "_append": True},
                 {"targets": badges, "effect": "zoom", "start": "after", "duration": 0.3, "stagger": 0.1,
                  "_append": True},
                 {"targets": cards, "effect": "fly_in", "direction": "right", "start": "after", "duration": 0.5,
                  "stagger": 0.12, "_append": True}]
    return out, anims


FUNCS.update({"spotlight": spotlight, "searchlight": searchlight, "branches": branches})


# --------------------------------------------------------------------------
# reveal and signal macros: pixel tiles, target reticle, glitch text, echo rings
# --------------------------------------------------------------------------
_TILE_EXIT = {"zoom": "zoom_out", "fade": "fade_out", "appear": "fade_out", "grow_turn": "shrink_turn",
              "swivel": "swivel_out", "wipe": "wipe_out"}


def _order_key(order, c, r, cols, rows, rnd):
    cx, cy = (cols - 1) / 2.0, (rows - 1) / 2.0
    span = float(max(1, cols + rows - 2))
    if order == "random":
        return rnd.random()
    if order == "anti":                      # top-right corner first
        return ((cols - 1 - c) + r) / span
    if order == "center":
        return math.hypot(c - cx, r - cy) / max(1e-6, math.hypot(cx, cy))
    if order == "edges":
        return 1 - math.hypot(c - cx, r - cy) / max(1e-6, math.hypot(cx, cy))
    if order == "left":
        return c / float(max(1, cols - 1))
    if order == "right":
        return (cols - 1 - c) / float(max(1, cols - 1))
    if order == "top":
        return r / float(max(1, rows - 1))
    if order == "bottom":
        return (rows - 1 - r) / float(max(1, rows - 1))
    return (c + r) / span                    # diagonal from the top-left corner


def tiles(el, ctx):
    """A grid of square tiles over `area` that build (and/or clear) in an order:
    a pixel cover between two looks, a photo assembling tile by tile over the old
    one (`src`), or a scattered pixel cluster (`keep` < 1). Tiles are numbered in
    the order they play.  names: NAME_1 .. NAME_n"""
    name = el["name"]
    x, y, w, h = [float(v) for v in el.get("area", [0, 0, GW, GH])]
    cols = max(1, int(el.get("cols", 8)))
    size = w / cols
    rows = max(1, int(el.get("rows", math.ceil(h / size - 1e-6))))
    gap = float(el.get("gap", 0))
    rnd = random.Random(el.get("seed", 3))
    jit = float(el.get("jitter", 0.06))
    keep = float(el.get("keep", 1.0))
    colors = el.get("colors") or [el.get("color", "$accent")]
    pick = el.get("pick", "cycle")
    src = el.get("src")
    cells = []
    for r in range(rows):
        for c in range(cols):
            if keep < 1 and rnd.random() > keep:
                continue
            k = _order_key(el.get("order", "diagonal"), c, r, cols, rows, rnd) + rnd.uniform(-jit, jit)
            cells.append((k, r, c))
    cells.sort()
    out, names = [], []
    for i, (k, r, c) in enumerate(cells):
        bx, by, s = x + c * size + gap / 2, y + r * size + gap / 2, size - gap
        if gap == 0:               # touching tiles overlap a hair, so no seam shows between them
            bl = float(el.get("bleed", 1.5))
            bx, by, s = bx - bl, by - bl, s + 2 * bl
        nm = "%s_%d" % (name, i + 1)
        if src:
            e = {"type": "image", "src": src, "box": [bx, by, s, s], "window": el.get("window", [x, y, w, h])}
            if el.get("radius"):
                e["mask"], e["adj"] = "round", [int(float(el["radius"]) * 100000)]
        else:
            col = rnd.choice(colors) if pick == "random" else colors[(r * cols + c) % len(colors)]
            e = {"type": "shape", "shape": "round" if el.get("radius") else "rect", "box": [bx, by, s, s],
                 "fill": col, "alpha": el.get("alpha", 1.0)}
            if el.get("radius"):
                e["radius"] = el["radius"]
            if el.get("tile_line"):
                e["line"], e["line_width"] = el["tile_line"], el.get("tile_line_width", 2)
        e["name"] = nm
        out.append(_copy_style(el, e, ("glow", "shadow", "soft_edge", "behind")))
        names.append((nm, max(0.0, k)))
    mode = el.get("mode", "in")
    if mode == "none" or not names:
        return out, []
    spread = float(el.get("spread", 0.9))
    dur = float(el.get("duration", 0.3))
    hold = float(el.get("hold", 0.25))
    eff = el.get("effect", "zoom")
    out_eff = el.get("exit", _TILE_EXIT.get(eff, "fade_out"))
    kmax = max(k for _, k in names) or 1.0
    last = bool(el.get("last", False))   # play after the slide's own effects instead of first
    anims = []
    t_in = []
    for i, (nm, k) in enumerate(names):
        d = spread * k / kmax
        if mode in ("in", "inout"):
            a = {"target": nm, "effect": eff, "duration": dur, "delay": round(d, 3),
                 "start": el.get("start", "after") if i == 0 else "with", "_append": last}
            if i == 0:
                a["delay"] = el.get("delay", 0) + a["delay"]
            t_in.append(a)
    t_out = []
    base = (spread + dur + hold) if mode == "inout" else 0
    for i, (nm, k) in enumerate(names):
        if mode in ("out", "inout"):
            d = base + spread * k / kmax
            a = {"target": nm, "effect": out_eff, "duration": dur if out_eff != "fade_out" or eff != "appear" else 0.12,
                 "delay": round(d, 3), "start": "with", "_append": last}
            if mode == "out" and i == 0:
                a["start"], a["delay"] = el.get("start", "after"), el.get("delay", 0) + round(d, 3)
            t_out.append(a)
    if mode == "inout":
        for a in t_out:
            a["delay"] = round(a["delay"] + el.get("delay", 0), 3)
    anims = t_in + t_out
    return out, anims


def reticle(el, ctx):
    """Target-lock reticle: a ring with four inward ticks and a crosshair. Move
    `center` (or change `radius`, `rotate`) on the next slide and Morph slides it
    to the next target.  names: NAME (ring), NAME_tick_1..4, NAME_h, NAME_v,
    NAME_inner (optional), NAME_label (optional)"""
    name = el["name"]
    cx, cy = [float(v) for v in el["center"]]
    R = float(el.get("radius", 110))
    col = el.get("color", "$accent")
    lw = float(el.get("width", 6))
    out = [{"type": "shape", "shape": "ellipse", "name": name, "box": [cx - R, cy - R, 2 * R, 2 * R],
            "fill": "none", "line": col, "line_width": lw, "line_alpha": el.get("alpha", 1.0)}]
    if el.get("inner"):
        r2 = R * float(el.get("inner_scale", 0.62))
        out.append({"type": "shape", "shape": "ellipse", "name": name + "_inner",
                    "box": [cx - r2, cy - r2, 2 * r2, 2 * r2], "fill": "none", "line": col,
                    "line_width": max(1.5, lw * 0.4), "line_alpha": 0.55, "dash": el.get("inner_dash", "sysDot")})
    if el.get("ticks", True):
        t = float(el.get("tick", R * 0.3))
        rot = float(el.get("rotate", 0))
        for i in range(4):
            a = math.radians(rot + 90 * i)
            px, py = cx + R * math.sin(a), cy - R * math.cos(a)
            out.append({"type": "shape", "shape": "triangle", "name": "%s_tick_%d" % (name, i + 1),
                        "box": [px - t / 2, py - t * 0.45, t, t * 0.9], "rotation": (rot + 90 * i + 180) % 360,
                        "fill": col})
    if el.get("cross", True):
        c = float(el.get("cross_size", R * 0.42))
        th = max(3.0, lw * 0.8)
        out.append({"type": "shape", "shape": "rect", "name": name + "_h", "box": [cx - c / 2, cy - th / 2, c, th],
                    "fill": col})
        out.append({"type": "shape", "shape": "rect", "name": name + "_v", "box": [cx - th / 2, cy - c / 2, th, c],
                    "fill": col})
    if el.get("label"):
        lb = {"type": "text", "name": name + "_label", "text": el["label"],
              "box": el.get("label_box", [cx + R + 24, cy - 28, 520, 56]), "font": el.get("label_font", "label"),
              "size": el.get("label_size", 20), "bold": True, "color": el.get("label_color", col),
              "tracking": el.get("label_tracking", 2), "valign": "middle", "align": el.get("label_align", "left")}
        out.append(lb)
    for e in out:
        _copy_style(el, e, ("glow", "behind"))
    anims = []
    if el.get("lock"):
        anims.append({"target": name, "effect": "pulse", "scale": 1.15, "duration": 0.25, "repeat": 2,
                      "start": "after", "_append": True})
        if el.get("label"):
            anims.append({"target": name + "_label", "effect": "typewriter", "duration": 0.6, "start": "after",
                          "_append": True})
    return out, anims


GLITCH_ONLY = ("type", "offset", "colors", "bars", "seed", "animate", "bar_height", "copy_alpha")
COPY_DROP = ("name", "text_gradient", "glow", "text_shadow", "text_outline", "accent_color", "color", "link")


def glitch(el, ctx):
    """Glitch text: the title plus a red and a cyan copy pushed sideways and a few
    slice bars. `animate: true` plays it on arrival (copies and bars flicker away,
    the clean title stays); without it the glitched look is static.
    names: NAME (title), NAME_r, NAME_c, NAME_bar_1..n"""
    name = el["name"]
    x, y, w, h = [float(v) for v in el["box"]]
    off = float(el.get("offset", 10))
    cr, cc = (el.get("colors") or ["FF2D55", "00E5FF"])[:2]
    base = {k: v for k, v in el.items() if k not in GLITCH_ONLY}
    base["type"] = "text"
    copy = {k: v for k, v in base.items() if k not in COPY_DROP}
    ca = el.get("copy_alpha", 0.25)
    red = dict(copy, name=name + "_r", box=[x - off, y + off * 0.25, w, h], color=cr, text_alpha=ca, check_fit=False)
    cyan = dict(copy, name=name + "_c", box=[x + off, y - off * 0.25, w, h], color=cc, text_alpha=ca, check_fit=False)
    red.pop("orphans", None)
    cyan.pop("orphans", None)
    out = [red, cyan, base]
    rnd = random.Random(el.get("seed", 5))
    bars = []
    bh = el.get("bar_height", [4, 14])
    for i in range(int(el.get("bars", 5))):
        bw = w * rnd.uniform(0.18, 0.55)
        bx = x + rnd.uniform(-0.1, 0.9) * (w - bw * 0.5)
        by = y + rnd.uniform(0.1, 0.9) * h
        b = {"type": "shape", "shape": "rect", "name": "%s_bar_%d" % (name, i + 1),
             "box": [bx, by, bw, rnd.uniform(bh[0], bh[1])], "fill": rnd.choice([cr, cc, "FFFFFF"]),
             "alpha": rnd.uniform(0.55, 0.9)}
        bars.append(b)
    out += bars
    anims = []
    if el.get("animate"):
        first = True
        for nm in [b["name"] for b in bars]:
            anims.append({"target": nm, "effect": "fade_out", "duration": 0.08,
                          "delay": round(rnd.uniform(0.05, 0.35), 2), "start": "after" if first else "with",
                          "_append": bool(el.get("last", False))})
            first = False
        for nm, d in ((name + "_r", 0.32), (name + "_c", 0.38)):
            anims.append({"target": nm, "effect": "fade_out", "duration": 0.12, "delay": d,
                          "start": "after" if first else "with", "_append": bool(el.get("last", False))})
            first = False
    return out, anims


def echo(el, ctx):
    """Nested copies of one shape (or picture), each bigger and fainter: radar
    rings, a heartbeat of hearts, a ripple behind an icon. `pulse: true` makes
    them beat one after another (click-advanced slides only).
    names: NAME_1 (innermost) .. NAME_n"""
    name = el["name"]
    cx, cy = [float(v) for v in el["center"]]
    sw, sh = [float(v) for v in el.get("size", [240, 240])]
    n = int(el.get("count", 4))
    sc = float(el.get("scale", 1.35))
    a0, a1 = el.get("alpha", [1.0, 0.12])
    fills = el.get("fills") or [el.get("fill", "$accent")]
    out = []
    for i in range(n - 1, -1, -1):          # outermost first, so the inner ones sit on top
        k = sc ** i
        w, h = sw * k, sh * k
        al = a0 + (a1 - a0) * (i / float(max(1, n - 1)))
        nm = "%s_%d" % (name, i + 1)
        if el.get("src"):
            e = {"type": "image", "src": el["src"], "box": [cx - w / 2, cy - h / 2, w, h], "opacity": al}
        else:
            e = {"type": "shape", "shape": el.get("shape", "circle"), "box": [cx - w / 2, cy - h / 2, w, h],
                 "fill": fills[i % len(fills)], "alpha": al}
            if el.get("line"):
                e["line"], e["line_width"], e["line_alpha"] = el["line"], el.get("line_width", 3), al
                if el.get("fill") == "none":
                    e["fill"] = "none"
        if i == 0:
            for k2 in ("text", "paragraphs", "font", "size", "bold", "color", "align", "valign", "inset",
                       "line_spacing", "glow", "text_glow"):
                if k2 in el:
                    e[k2] = el[k2]
        e["name"] = nm
        out.append(_copy_style(el, e, ("shadow", "soft_edge", "behind", "rotation")))
    anims = []
    if el.get("pulse"):
        for i in range(n):
            anims.append({"target": "%s_%d" % (name, i + 1), "effect": "heartbeat", "scale": el.get("beat", 1.06),
                          "duration": el.get("beat_duration", 0.7), "delay": round(i * 0.12, 2), "start": "with"})
    return out, anims


FUNCS.update({"tiles": tiles, "reticle": reticle, "glitch": glitch, "echo": echo})
MACROS |= {"tiles", "reticle", "glitch", "echo"}


# --------------------------------------------------------------------------
# path presets (all coordinates relative to the element box)
# --------------------------------------------------------------------------
def path_preset(el):
    kind = el["preset"]
    w, h = el["box"][2], el["box"][3]
    rnd = random.Random(el.get("seed", 3))
    amp = float(el.get("amp", 0.12)) * h
    waves = float(el.get("waves", 1.5))
    if kind in ("wave_top", "wave_band"):
        N = 48
        top = [(w * i / N, amp + amp * math.sin(2 * math.pi * waves * i / N + el.get("phase", 0))) for i in range(N + 1)]
        cmds = [["M", 0, top[0][1]]] + [["L", px, py] for px, py in top[1:]]
        if kind == "wave_band":
            bot = [(w * i / N, h - amp - amp * math.sin(2 * math.pi * waves * i / N + el.get("phase", 0) + 1.3))
                   for i in range(N, -1, -1)]
            cmds += [["L", px, py] for px, py in bot]
        else:
            cmds += [["L", w, h], ["L", 0, h]]
        return cmds + [["Z"]]
    if kind == "torn_right":
        N = 60
        cmds = [["M", 0, 0], ["L", w - 30, 0]]
        xx = w - 30
        for i in range(1, N + 1):
            xx = max(w - 70, min(w, xx + rnd.uniform(-14, 14)))
            cmds.append(["L", xx, h * i / N])
        return cmds + [["L", 0, h], ["Z"]]
    if kind == "blob":
        N = 9
        pts = []
        for i in range(N):
            a = 2 * math.pi * i / N
            r = 0.5 * (1 - el.get("wobble", 0.18) * rnd.random())
            pts.append((w / 2 + math.cos(a) * w * r, h / 2 + math.sin(a) * h * r))
        return _smooth_closed(pts)
    if kind == "swoosh":
        return [["M", 0, h], ["C", w * 0.35, h * 0.15, w * 0.65, h * 0.05, w, 0],
                ["L", w, h * 0.22], ["C", w * 0.62, h * 0.3, w * 0.38, h * 0.55, 0, h], ["Z"]]
    if kind == "ribbon":
        k = int(el.get("folds", 4))
        seg = w / k
        cmds = [["M", 0, h * 0.2]]
        for i in range(k):
            up = i % 2 == 0
            cmds.append(["L", seg * (i + 1), h * (0.0 if up else 0.2)])
        for i in range(k, 0, -1):
            up = (i - 1) % 2 == 0
            cmds.append(["L", seg * i, h * (0.8 if up else 1.0)])
        return cmds + [["L", 0, h], ["Z"]]
    raise SystemExit("unknown path preset %r" % kind)


def _smooth_closed(pts):
    """Catmull-Rom through closed points -> cubic Bezier commands."""
    n = len(pts)
    cmds = [["M", pts[0][0], pts[0][1]]]
    for i in range(n):
        p0, p1, p2, p3 = pts[i - 1], pts[i], pts[(i + 1) % n], pts[(i + 2) % n]
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        cmds.append(["C", c1[0], c1[1], c2[0], c2[1], p2[0], p2[1]])
    return cmds + [["Z"]]


def expand(slide, ctx):
    """Expand macros in one slide in place; returns the number expanded."""
    els, extra_anims, count = [], [], 0
    for el in slide.get("elements", []):
        t = el.get("type", "text")
        if t in FUNCS:
            new, anims = FUNCS[t](el, ctx)
            els.extend(new)
            extra_anims.extend(anims)
            count += 1
        else:
            if t == "path" and el.get("preset") and not el.get("commands"):
                el = dict(el, commands=path_preset(el))
            els.append(el)
    slide["elements"] = els
    if extra_anims:        # ambient loops first, so they start with the slide; builds after the slide's own
        first = [a for a in extra_anims if not a.get("_append")]
        last = [{k: v for k, v in a.items() if k != "_append"} for a in extra_anims if a.get("_append")]
        slide["animations"] = first + list(slide.get("animations", [])) + last
    return count
