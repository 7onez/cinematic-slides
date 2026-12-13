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
  tiles         grid of square (or triangle) tiles that build or clear in an order
                (pixel cover, photo mosaic, pixel cluster, triangle chevron), optionally
                only inside a `region`.   names: NAME_1 .. NAME_n
  reticle       target-lock ring with ticks and crosshair; move "center" between
                slides and Morph hops it.   names: NAME, NAME_tick_1..4, NAME_h, NAME_v
  glitch        text with red/cyan offset copies and slice bars that flicker away
                names: NAME, NAME_r, NAME_c, NAME_bar_1..n
  echo          nested, fading copies of a shape: radar rings, heartbeat hearts
                names: NAME_1 (innermost) .. NAME_n
  gears         meshed gear chain with hubs and labels; neighbours turn opposite
                ways (`rotate` + Morph, or `spin` loops)
                names: NAME_1 .. NAME_n, NAME_hub_1 .. NAME_hub_n
  tree          hierarchy chart from an indented outline, elbow links, built
                level by level.   names: NAME_node_i, NAME_link_i
  marquee       endless row of tags, logos or cards sliding sideways (seamless loop)
                names: NAME_1 .. NAME_k
  notebook      spiral notebook spread (board, two pages, coil rings)
                names: NAME_board, NAME_left, NAME_right, NAME_ring_i
  petals        petals, darts or leaves round a hub that turn about it with Morph
                names: NAME_1 .. NAME_n
  quarters      an icon split into four pieces with a badge between them
                names: NAME_1 .. NAME_4, NAME_t1 .. NAME_t4, NAME_badge
  chat          message bubbles that play one by one, typing pill first (9Slide)
  puzzle        jigsaw pieces with tabs that interlock; photo through them; cover game
  bento         bento grid of rounded cards; `active` grows into the hero spot (Morph)
  bars          bar chart of capsules/blocks growing from the baseline, value labels
  firework      bursts of rays (one path each) that grow and fade, staggered
  orbits        rings round a hub, each a spinning group carrying dots or icons
  decode        scrambled characters that resolve into the title
  glass         frosted glass card: blurred crop of the picture behind + translucent rim
  search        search-bar opener: pill, magnifier, typed query, pointer click
  mark          a line with a ring, reticle, underline or box pinned to marked characters
                ("goog[[1]]e.com"); stays on them in any font
  path presets  {"type": "path", "preset": "wave_top" | "wave_band" | "torn_right"
                | "blob" | "swoosh" | "ribbon" | "sunburst"} becomes a path with generated points
                (sunburst: `rays`, `ray_width` 0-1, `cx`/`cy`, `phase`)
  tile regions  `region` on tiles: "chevron", "arrow", "diamond", "triangle", "hexagon",
                "heart", "circle" or a list of [x, y] points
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


def _family_of(ctx, font):
    return ctx["family"](font) if font in ("display", "heading", "body", "label", "mono") else font


def _shrink(ctx, text, font, size, width, bold=False, words=False):
    """Largest size <= `size` at which every line (or, with words=True, every word) of `text`
    fits `width` design px. The builder measures the same way (1 pt = 2 px)."""
    path = ctx["font_path"](_family_of(ctx, font), bold, False)
    if not path or not text:
        return size
    parts = text.replace("\n", " ").split() if words else text.split("\n")
    f = ImageFont.truetype(path, 100)
    widest = max(f.getlength(p) for p in parts) / 100.0 * 2      # px per pt of size
    if widest * size <= width:
        return size
    return max(8, math.floor(width / widest * 2) / 2.0)


def _balance(ctx, text, font, size, width, bold=False, shrink=0.88):
    """(text, size) for a title that must not end on a one-word line. Moves a line break
    so that no line is a single word ("Việc nhẹ lương / cao" -> "Việc nhẹ / lương cao") while
    every line keeps at least two words; when that is impossible ("Mua bán / online"), shrinks
    the size (down to `shrink` x) if that puts the paragraph on one line, and otherwise leaves it
    for the builder's one-word-line warning (reword it). Lines are wrapped the
    way the builder measures them; text that already reads well comes back unchanged."""
    path = ctx["font_path"](_family_of(ctx, font), bold, False)
    if not path or not text:
        return text, size

    def wrap(para, sz):
        f = ImageFont.truetype(path, max(1, int(round(sz * 2))))
        lines = []
        for w in para.split():
            if lines and f.getlength(lines[-1] + " " + w) <= width:
                lines[-1] += " " + w
            else:
                lines.append(w)
        return lines, f

    out, best = [], size
    for para in text.split("\n"):
        lines, f = wrap(para, size)
        if len(para.split()) < 3 or len(lines) < 2 or len(lines[-1].split()) > 1:
            out.append(para)
            continue
        if len(lines[-2].split()) >= 3:
            head, moved = lines[-2].rsplit(" ", 1)
            if f.getlength(moved + " " + lines[-1]) <= width:
                lines[-2], lines[-1] = head, moved + " " + lines[-1]
                out.append("\n".join(lines))
                continue
        sz = size
        while sz > size * shrink and len(wrap(para, sz)[0]) > 1:
            sz -= 0.5
        if len(wrap(para, sz)[0]) == 1:
            best = min(best, sz)
        out.append(para)
    return "\n".join(out), best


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


REGIONS = {   # outlines in fractions of the area
    "chevron": [(0, 0), (0.58, 0), (1, 0.5), (0.58, 1), (0, 1), (0.36, 0.5)],
    "arrow": [(0, 0.28), (0.6, 0.28), (0.6, 0), (1, 0.5), (0.6, 1), (0.6, 0.72), (0, 0.72)],
    "diamond": [(0.5, 0), (1, 0.5), (0.5, 1), (0, 0.5)],
    "triangle": [(0.5, 0), (1, 1), (0, 1)],
    "hexagon": [(0.25, 0), (0.75, 0), (1, 0.5), (0.75, 1), (0.25, 1), (0, 0.5)],
}


def _heart_outline(n=60):
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        pts.append((16 * math.sin(t) ** 3, -(13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))))
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return [((px - min(xs)) / (max(xs) - min(xs)), (py - min(ys)) / (max(ys) - min(ys))) for px, py in pts]


REGIONS["heart"] = _heart_outline()


def _region(spec, x, y, w, h):
    """None, a name from REGIONS, "circle", or a list of [x, y] points in design px."""
    if not spec:
        return None
    if spec == "circle":
        return [(x + w / 2 + w / 2 * math.cos(2 * math.pi * i / 48), y + h / 2 + h / 2 * math.sin(2 * math.pi * i / 48))
                for i in range(48)]
    if isinstance(spec, str):
        return [(x + fx * w, y + fy * h) for fx, fy in REGIONS[spec]]
    return [(float(px), float(py)) for px, py in spec]


def _inside(px, py, poly):
    n, ins = len(poly), False
    j = n - 1
    for i in range(n):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if (yi > py) != (yj > py) and px < (xj - xi) * (py - yi) / ((yj - yi) or 1e-9) + xi:
            ins = not ins
        j = i
    return ins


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
    tri = el.get("shape") == "triangle"
    th = size * math.sqrt(3) / 2 if tri else size        # triangle rows are equilateral
    if tri:
        rows = max(1, int(el.get("rows", math.ceil(h / th - 1e-6))))
    # a chevron of triangles follows the grid lines exactly: each row's band of
    # `band` triangles starts one half-triangle further right (top half) or left
    band = None
    if tri and el.get("region") == "chevron":
        rows += rows % 2
        band = int(el.get("band", 6))
        band += band % 2
    poly = None if band else _region(el.get("region"), x, y, w, h)
    # `flip` swaps which triangles point up; a hexagon of six triangles needs the swap
    flip = int(el.get("flip", 1 if el.get("region") == "hexagon" else 0))
    cells = []
    for r in range(rows):
        for c in range(cols * 2 + 1 if tri else cols):
            if tri:
                bx0, by0 = x + (c - 1) * size / 2, y + r * th
                up = (c + r + flip) % 2 == 0
                ccx, ccy = bx0 + size / 2, by0 + th * (2 / 3.0 if up else 1 / 3.0)
            else:
                ccx, ccy = x + (c + 0.5) * size, y + (r + 0.5) * size
            if poly and not _inside(ccx, ccy, poly):
                continue
            if band:
                st = (r + 1 if r < rows // 2 else rows - r) + int(el.get("shift", 0))
                if not st <= c < st + band:
                    continue
            if keep < 1 and rnd.random() > keep:
                continue
            k = _order_key(el.get("order", "diagonal"), c / 2.0 if tri else c, r,
                           cols if not tri else cols + 0.5, rows, rnd) + rnd.uniform(-jit, jit)
            cells.append((k, r, c))
    cells.sort()
    out, names = [], []
    for i, (k, r, c) in enumerate(cells):
        nm = "%s_%d" % (name, i + 1)
        if tri:
            up = (c + r + flip) % 2 == 0
            g = gap * 0.85
            bx, by, bw, bh = x + (c - 1) * size / 2 + g, y + r * th + g * 0.6, size - 2 * g, th - 1.4 * g
            if gap == 0:
                bl = float(el.get("bleed", 1.0))
                bx, by, bw, bh = bx - bl, by - bl, bw + 2 * bl, bh + 2 * bl
            geom = "triangle" if up else "triangle_down"
            if src:
                e = {"type": "image", "src": src, "box": [bx, by, bw, bh], "window": el.get("window", [x, y, w, h]),
                     "mask": geom}
            else:
                col = rnd.choice(colors) if pick == "random" else colors[(r * cols + c) % len(colors)]
                e = {"type": "shape", "shape": geom, "box": [bx, by, bw, bh], "fill": col,
                     "alpha": el.get("alpha", 1.0)}
            e["name"] = nm
            out.append(_copy_style(el, e, ("glow", "shadow", "soft_edge", "behind", "grayscale", "blur")))
            names.append((nm, max(0.0, k)))
            continue
        bx, by, s = x + c * size + gap / 2, y + r * size + gap / 2, size - gap
        if gap == 0:               # touching tiles overlap a hair, so no seam shows between them
            bl = float(el.get("bleed", 1.5))
            bx, by, s = bx - bl, by - bl, s + 2 * bl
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
    if mode == "out" and el.get("per_click"):
        # a guessing game: the slide arrives covered, each click clears `per_click` tiles
        # (in play order: set order "random" for a scatter), the presenter stops when someone guesses
        per = max(1, int(el["per_click"]))
        t_out = []
        for i, (nm, k) in enumerate(names):
            t_out.append({"target": nm, "effect": out_eff, "duration": dur, "_append": True,
                          "start": "click" if i % per == 0 else "with", "delay": 0})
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
# macros learned from the John Rey Bastida reels (Dec 2026)
# --------------------------------------------------------------------------
def gears(el, ctx):
    """A chain of meshed gears (PowerPoint's own gear shape) with a hub and an
    optional label in each. `spin` (seconds per turn) adds looping Spin effects
    in alternating directions so the teeth seem to drive each other (click-advanced
    slides only); change `rotate` between slides and Morph turns the chain, each
    gear the opposite way to its neighbour.
    names: NAME_1 .. NAME_n (gears), NAME_hub_1 .. NAME_hub_n"""
    name = el["name"]
    radii = [float(r) for r in el.get("radii", [150, 110, 90])]
    n = len(radii)
    teeth = 6 if int(el.get("teeth", 9)) == 6 else 9
    geom = "gear6" if teeth == 6 else "gear9"
    mesh = float(el.get("mesh", 0.94))               # centre distance as a share of r1 + r2
    centers = el.get("centers")
    if not centers:
        cx, cy = [float(v) for v in el["center"]]
        angles = el.get("angles", [-25, 25])
        centers = [(cx, cy)]
        for i in range(1, n):
            a = math.radians(float(angles[(i - 1) % len(angles)]))
            d = (radii[i - 1] + radii[i]) * mesh
            px, py = centers[-1]
            centers.append((px + d * math.cos(a), py + d * math.sin(a)))
    fills = el.get("fills") or ["$accent"]
    labels = el.get("labels") or []
    rot = float(el.get("rotate", 0))
    hub_k = float(el.get("hub", 0.5))
    out, anims = [], []
    for i, ((x, y), r) in enumerate(zip(centers, radii)):
        sign = 1 if i % 2 == 0 else -1
        phase = 0 if i % 2 == 0 else 180.0 / teeth      # tooth between teeth
        e = {"type": "shape", "shape": "prst:" + geom, "name": "%s_%d" % (name, i + 1),
             "box": [x - r, y - r, 2 * r, 2 * r], "fill": fills[i % len(fills)],
             "rotation": (sign * rot + phase) % 360}
        out.append(_copy_style(el, e, ("line", "line_width", "shadow", "glow", "gradient", "tilt3d", "behind")))
        if hub_k > 0:
            h = r * hub_k
            hub = {"type": "shape", "shape": "circle", "name": "%s_hub_%d" % (name, i + 1),
                   "box": [x - h, y - h, 2 * h, 2 * h], "fill": el.get("hub_fill", "$bg")}
            if i < len(labels) and labels[i]:
                hub.update({"text": labels[i], "size": el.get("label_size", max(10, round(h / 3.2))),
                            "font": el.get("label_font", "label"), "bold": el.get("label_bold", True),
                            "color": el.get("label_color", "$text"), "align": "center", "valign": "middle",
                            "inset": 4, "check_fit": False})
            out.append(hub)
        if el.get("spin"):
            per_turn = float(el["spin"])
            if el.get("speed_by_size"):                 # bigger gear, slower turn
                per_turn *= r / radii[0]
            anims.append({"target": "%s_%d" % (name, i + 1), "effect": "spin", "degrees": 360 * sign,
                          "duration": round(per_turn, 2), "loop": True, "ease": "none", "start": "with"})
    return out, anims


def _parse_outline(el):
    """Nested items from `items` ([{"text", "children"}] or strings) or an indented
    `outline` string; returns a flat list of (level, text, parent_index)."""
    flat = []
    if el.get("items"):
        def walk(items, level, parent):
            for it in items:
                txt = it if isinstance(it, str) else it.get("text", "")
                flat.append((level, txt, parent))
                if not isinstance(it, str) and it.get("children"):
                    walk(it["children"], level + 1, len(flat) - 1)
        walk(el["items"], 0, -1)
        return flat
    lines = [ln for ln in el["outline"].split("\n") if ln.strip()]
    indents = sorted({len(ln.expandtabs(2)) - len(ln.expandtabs(2).lstrip()) for ln in lines})
    stack = []
    for ln in lines:
        ind = len(ln.expandtabs(2)) - len(ln.expandtabs(2).lstrip())
        level = indents.index(ind)
        while stack and stack[-1][0] >= level:
            stack.pop()
        parent = stack[-1][1] if stack else -1
        flat.append((level, ln.strip().lstrip("-•* ").strip(), parent))
        stack.append((level, len(flat) - 1))
    return flat


def tree(el, ctx):
    """Hierarchy chart from an indented outline (what SmartArt's hierarchy does):
    an org chart, an attack tree, the structure of a fraud ring. Elbow connectors
    run from each parent to its children; `reveal: "levels"` draws it level by
    level. orient "down" (top to bottom) or "right" (left to right).
    names: NAME_node_1 .. (outline order), NAME_link_i (into node i)"""
    name = el["name"]
    x, y, w, h = [float(v) for v in el.get("area", [128, 200, 1664, 760])]
    flat = _parse_outline(el)
    n = len(flat)
    kids = {i: [] for i in range(-1, n)}
    for i, (lv, _, par) in enumerate(flat):
        kids[par].append(i)
    depth = max(lv for lv, _, _ in flat) + 1
    # leaves get slots in reading order; a parent sits over the middle of its children
    pos, slot = {}, [0]

    def place(i):
        if not kids[i]:
            pos[i] = slot[0] + 0.5
            slot[0] += 1
        else:
            for c in kids[i]:
                place(c)
            pos[i] = (pos[kids[i][0]] + pos[kids[i][-1]]) / 2.0
    for r in kids[-1]:
        place(r)
    leaves = max(1, slot[0])
    down = el.get("orient", "down") != "right"
    along, across = (w, h) if down else (h, w)        # leaves spread along, levels step across
    step = across / depth
    nw, nh = el.get("node_size", [None, None])
    if down:
        nw = float(nw or 360)                  # widest a node may get
        nh = float(nh or min(110, step * 0.52))
    else:
        nw = float(nw or min(360, step * 0.62))
        nh = float(nh or min(100, along / leaves * 0.78))
    # a node is as wide as the room to its neighbours on the same level allows,
    # so the root and the upper levels get wide boxes and the leaves share the row
    room = {}
    for lv in range(depth):
        row = sorted((pos[i], i) for i, (l2, _, _) in enumerate(flat) if l2 == lv)
        for j, (pv, i) in enumerate(row):
            gaps = [abs(pv - row[j - 1][0])] if j else []
            gaps += [abs(row[j + 1][0] - pv)] if j + 1 < len(row) else []
            room[i] = (min(gaps) / leaves * along) if gaps else along
    fills = el.get("fills") or ["$accent", "$card"]
    colors = el.get("colors") or ["$on_accent", "$text"]
    out, links, boxes = [], [], {}
    for i, (lv, txt, par) in enumerate(flat):
        if down:
            cx, cy = x + pos[i] / leaves * w, y + step * lv + step / 2
        else:
            cx, cy = x + step * lv + step / 2, y + pos[i] / leaves * h
        if down:
            bw, bh = min(nw, room[i] * 0.9), nh
        else:
            bw, bh = nw, min(nh, room[i] * 0.85)
        boxes[i] = [cx - bw / 2, cy - bh / 2, bw, bh]
        e = {"type": "shape", "shape": el.get("shape", "round"), "radius": el.get("radius", 0.22),
             "name": "%s_node_%d" % (name, i + 1), "box": boxes[i],
             "fill": fills[min(lv, len(fills) - 1)], "text": txt,
             "size": el.get("size", 18) if lv else el.get("root_size", el.get("size", 18) + 4),
             "font": el.get("font", "label" if lv else "heading"), "bold": lv == 0 or el.get("bold", False),
             "color": colors[min(lv, len(colors) - 1)], "align": "center", "valign": "middle", "inset": 10}
        out.append(_copy_style(el, e, ("shadow", "glow", "line", "line_width")))
    lc, lw = el.get("link_color", "$line"), float(el.get("link_width", 3))
    for i, (lv, txt, par) in enumerate(flat):
        if par < 0:
            continue
        pb, cb = boxes[par], boxes[i]
        if down:
            x0, y0 = pb[0] + pb[2] / 2, pb[1] + pb[3]
            x1, y1 = cb[0] + cb[2] / 2, cb[1]
            ym = (y0 + y1) / 2
            pts = [(x0, y0), (x0, ym), (x1, ym), (x1, y1)]
        else:
            x0, y0 = pb[0] + pb[2], pb[1] + pb[3] / 2
            x1, y1 = cb[0], cb[1] + cb[3] / 2
            xm = (x0 + x1) / 2
            pts = [(x0, y0), (xm, y0), (xm, y1), (x1, y1)]
        bx, by = min(p[0] for p in pts) - 2, min(p[1] for p in pts) - 2
        bw = max(4.0, max(p[0] for p in pts) - bx + 2)
        bh = max(4.0, max(p[1] for p in pts) - by + 2)
        cmds = [["M", pts[0][0] - bx, pts[0][1] - by]] + [["L", px - bx, py - by] for px, py in pts[1:]]
        links.append({"type": "path", "name": "%s_link_%d" % (name, i + 1), "box": [bx, by, bw, bh],
                      "commands": cmds, "fill": "none", "line": lc, "line_width": lw,
                      "_level": lv})
    anims = []
    if el.get("reveal", "levels") == "levels":
        stag = float(el.get("stagger", 0.45))
        first = True
        for lv in range(depth):
            t0 = lv * stag
            if lv:
                for L in links:
                    if L["_level"] == lv:
                        anims.append({"target": L["name"], "effect": "wipe",
                                      "direction": "up" if down else "left", "duration": 0.35,
                                      "delay": round(t0, 2), "start": "with"})
            for i, (l2, _, _) in enumerate(flat):
                if l2 == lv:
                    a = {"target": "%s_node_%d" % (name, i + 1), "effect": "zoom" if lv == 0 else "rise",
                         "duration": 0.45, "delay": round(t0 + (0.25 if lv else 0), 2), "start": "with"}
                    if first:
                        a["start"], first = el.get("start", "after"), False
                    anims.append(a)
        if anims:      # the first effect starts the sequence; the rest count from it
            d0 = anims[0]["delay"]
            for a in anims:
                a["delay"] = round(max(0.0, a["delay"] - d0), 2)
            anims.sort(key=lambda a: a["delay"])
            anims[0]["start"] = el.get("start", "after")
            for a in anims[1:]:
                a["start"] = "with"
    for L in links:
        L.pop("_level", None)
    return links + out, anims


def marquee(el, ctx):
    """An endless row (logos, tags, cards) that slides sideways without a seam:
    the set is repeated until it covers the slide plus one set, every piece
    drifts exactly one set width, linear, and the loop restarts invisibly.
    Loops play on click-advanced slides only.
    names: NAME_1 .. NAME_k (pieces in order, repeated sets continue the count)"""
    name = el["name"]
    y = float(el.get("y", 860))
    ht = float(el.get("height", 90))
    gap = float(el.get("gap", 28))
    items = [it if isinstance(it, dict) else {"text": it} for it in el["items"]]
    size = el.get("size", 22)
    widths = []
    for it in items:
        if it.get("width"):
            widths.append(float(it["width"]))
        elif it.get("src"):
            widths.append(float(el.get("item_width", ht * 1.6)))
        else:
            widths.append(float(el.get("item_width", len(it.get("text", "")) * size * 1.1 + 64)))
    S = sum(widths) + gap * len(items)
    copies = int(math.ceil((GW + S) / S))
    left = el.get("direction", "left") == "left"
    x = float(el.get("x", 0)) - (0 if left else S)
    speed = float(el.get("speed", 70))
    dur = round(S / speed, 2)
    out, anims, k = [], [], 0
    for c in range(copies):
        for it, wd in zip(items, widths):
            k += 1
            nm = "%s_%d" % (name, k)
            if it.get("src"):
                e = {"type": "image", "src": it["src"], "box": [x, y, wd, ht], "fit": it.get("fit", "cover")}
                if el.get("mask"):
                    e["mask"] = el["mask"]
            else:
                e = {"type": "shape", "shape": el.get("shape", "pill"), "box": [x, y, wd, ht],
                     "fill": it.get("fill", el.get("fill", "$card")), "text": it.get("text", ""),
                     "size": size, "font": el.get("font", "label"), "bold": el.get("bold", True),
                     "color": it.get("color", el.get("color", "$text")), "align": "center",
                     "valign": "middle", "inset": 8, "check_fit": False}
                if el.get("line"):
                    e["line"], e["line_width"] = el["line"], el.get("line_width", 2)
            e["name"] = nm
            out.append(_copy_style(el, e, ("shadow", "glow", "opacity", "alpha", "grayscale")))
            anims.append({"target": nm, "effect": "drift", "dx": -S if left else S, "dy": 0,
                          "duration": dur, "loop": True, "ease": "none", "start": "with"})
            x += wd + gap
    return out, anims


def notebook(el, ctx):
    """A spiral-bound notebook spread: a dark board, two rounded pages and coil
    rings down the middle. Put the content on top; give the next spread the same
    names and a "page_curl" transition for a page turn.
    names: NAME_board, NAME_left, NAME_right, NAME_ring_1 .."""
    name = el["name"]
    x, y, w, h = [float(v) for v in el["box"]]
    gap = float(el.get("gap", 40))
    pad = float(el.get("pad", 14))
    rad = el.get("radius", 0.06)
    out = [{"type": "shape", "shape": "round", "radius": rad, "name": name + "_board",
            "box": [x - pad, y - pad, w + 2 * pad, h + 2 * pad], "fill": el.get("board", "#111111")}]
    pw = (w - gap) / 2
    for side, px in (("left", x), ("right", x + pw + gap)):
        e = {"type": "shape", "shape": "round", "radius": rad, "name": "%s_%s" % (name, side),
             "box": [px, y, pw, h], "fill": el.get("page", "$card")}
        out.append(_copy_style(el, e, ("shadow", "gradient", "line", "line_width")))
    nr = int(el.get("rings", 9))
    rw, rh = gap * 2.2, float(el.get("ring_height", 16))
    for i in range(nr):
        cy = y + h * (i + 0.5) / nr
        out.append({"type": "shape", "shape": "pill", "name": "%s_ring_%d" % (name, i + 1),
                    "box": [x + pw + gap / 2 - rw / 2, cy - rh / 2, rw, rh], "fill": "none",
                    "line": el.get("ring_color", "$accent"), "line_width": el.get("ring_width", 6)})
    return out, []


def _petal_cmds(kind, R, r0, wk):
    """Petal pointing up from the centre of a 2R x 2R box (local coordinates)."""
    L = R - r0
    W = wk * L
    cx, top, base = R, 0.0, R - r0
    k = 0.5523
    if kind == "dart":                     # paper dart: tip out, notch at the base
        return [["M", cx, top], ["L", cx + W / 2, base], ["L", cx, base - L * 0.28],
                ["L", cx - W / 2, base], ["Z"]]
    if kind == "leaf":                     # pointed at both ends
        return [["M", cx, base], ["C", cx + W * 0.75, base - L * 0.25, cx + W * 0.75, top + L * 0.25, cx, top],
                ["C", cx - W * 0.75, top + L * 0.25, cx - W * 0.75, base - L * 0.25, cx, base], ["Z"]]
    # teardrop: point at the centre, round end outside
    rr = W / 2
    oy = top + rr                           # centre of the round end
    return [["M", cx, base],
            ["C", cx + rr * 0.35, base - L * 0.35, cx + rr, oy + rr * 1.1, cx + rr, oy],
            ["C", cx + rr, oy - rr * k, cx + rr * k, top, cx, top],
            ["C", cx - rr * k, top, cx - rr, oy - rr * k, cx - rr, oy],
            ["C", cx - rr, oy + rr * 1.1, cx - rr * 0.35, base - L * 0.35, cx, base], ["Z"]]


def petals(el, ctx):
    """N petals, darts or leaves around a hub, each drawn in a box centred on the
    hub so it turns about the hub: change `rotate` (or `active`) between slides
    and Morph turns the flower like a wheel. `active` (0-based) gets `active_fill`.
    names: NAME_1 .. NAME_n"""
    name = el["name"]
    cx, cy = [float(v) for v in el["center"]]
    R = float(el["radius"])
    r0 = float(el.get("inner", 0.25)) * R
    n = int(el.get("count", 4))
    kind = el.get("shape", "teardrop")
    wk = float(el.get("width", 0.62 if kind == "teardrop" else 0.5))
    rot = float(el.get("rotate", 0))
    fills = el.get("fills") or ["$accent"]
    act = el.get("active")
    out = []
    cmds = _petal_cmds(kind, R, r0, wk)
    for i in range(n):
        e = {"type": "path", "name": "%s_%d" % (name, i + 1), "box": [cx - R, cy - R, 2 * R, 2 * R],
             "commands": cmds, "rotation": (rot + i * 360.0 / n) % 360,
             "fill": el.get("active_fill", "$accent") if act is not None and i == int(act) else fills[i % len(fills)]}
        out.append(_copy_style(el, e, ("line", "line_width", "shadow", "glow", "gradient", "alpha", "behind")))
    if act is not None:                    # the active petal sits on top of its neighbours
        out.append(out.pop(int(act) % n))
    return out, []


def _corner_piece(s, rr, corner):
    """Square s x s with one rounded corner (tl, tr, br, bl), as path commands."""
    k = 0.5523
    pts = {"tl": [["M", 0, rr], ["C", 0, rr - k * rr, rr - k * rr, 0, rr, 0], ["L", s, 0], ["L", s, s],
                  ["L", 0, s], ["Z"]],
           "tr": [["M", 0, 0], ["L", s - rr, 0], ["C", s - rr + k * rr, 0, s, rr - k * rr, s, rr],
                  ["L", s, s], ["L", 0, s], ["Z"]],
           "br": [["M", 0, 0], ["L", s, 0], ["L", s, s - rr], ["C", s, s - rr + k * rr, s - rr + k * rr, s, s - rr, s],
                  ["L", 0, s], ["Z"]],
           "bl": [["M", 0, 0], ["L", s, 0], ["L", s, s], ["L", rr, s], ["C", rr - k * rr, s, 0, s - rr + k * rr, 0, s - rr],
                  ["Z"]]}
    return pts[corner]


def quarters(el, ctx):
    """An icon split into four pieces with a badge in the gap (a first-aid kit, a
    shield, a toolbox): each piece flies in from its own side, then its number
    or label fades up, then the badge pops. Put the explanations beside it.
    names: NAME_1 .. NAME_4 (tl, tr, bl, br: reading order), NAME_t1 .. NAME_t4, NAME_badge"""
    name = el["name"]
    cx, cy = [float(v) for v in el["center"]]
    S = float(el.get("size", 520))
    gap = float(el.get("gap", 18))
    s = (S - gap) / 2
    rr = float(el.get("radius", 0.32)) * s
    fills = el.get("fills") or ["$accent"]
    texts = el.get("texts") or []
    spots = [("tl", cx - S / 2, cy - S / 2, "left"), ("tr", cx + gap / 2, cy - S / 2, "up"),
             ("bl", cx - S / 2, cy + gap / 2, "down"), ("br", cx + gap / 2, cy + gap / 2, "right")]
    out, anims = [], []
    for i, (corner, px, py, frm) in enumerate(spots):
        nm = "%s_%d" % (name, i + 1)
        e = {"type": "path", "name": nm, "box": [px, py, s, s], "commands": _corner_piece(s, rr, corner),
             "fill": fills[i % len(fills)]}
        out.append(_copy_style(el, e, ("shadow", "glow", "gradient", "line", "line_width")))
        if el.get("animate", True):
            anims.append({"target": nm, "effect": "fly_in", "direction": frm, "duration": 0.6,
                          "delay": round(i * 0.15, 2), "start": el.get("start", "after") if i == 0 else "with"})
    for i, (corner, px, py, frm) in enumerate(spots):
        if i < len(texts) and texts[i]:
            nm = "%s_t%d" % (name, i + 1)
            out.append({"type": "text", "name": nm, "text": texts[i], "box": [px, py, s, s],
                        "size": el.get("text_size", round(s / 5)), "font": el.get("font", "display"),
                        "bold": True, "color": el.get("text_color", "$on_accent"), "align": "center",
                        "valign": "middle", "inset": 0, "check_fit": False})
            if el.get("animate", True):
                anims.append({"target": nm, "effect": "fade", "duration": 0.4,
                              "delay": round(0.75 + i * 0.12, 2), "start": "with"})
    if el.get("badge", "+") is not None:
        b = float(el.get("badge_size", 0.3)) * S
        out.append({"type": "shape", "shape": el.get("badge_shape", "circle"), "name": name + "_badge",
                    "box": [cx - b / 2, cy - b / 2, b, b], "fill": el.get("badge_fill", "$bg"),
                    "text": el.get("badge", "+"), "size": el.get("badge_text_size", round(b / 2.6)),
                    "font": "display", "bold": True, "color": el.get("badge_color", "$accent"),
                    "align": "center", "valign": "middle", "inset": 0, "check_fit": False,
                    "line": el.get("badge_line", el.get("badge_fill", "$bg")), "line_width": gap})
        if el.get("animate", True):
            anims.append({"target": name + "_badge", "effect": "zoom", "duration": 0.45,
                          "delay": round(0.75 + 0.12 * len(texts) + 0.1, 2), "start": "with"})
    return out, anims


FUNCS.update({"gears": gears, "tree": tree, "marquee": marquee, "notebook": notebook, "petals": petals,
              "quarters": quarters})
MACROS |= {"gears", "tree", "marquee", "notebook", "petals", "quarters"}



# --------------------------------------------------------------------------
# macros learned from the 9Slide reels (Dec 2026)
# --------------------------------------------------------------------------
TEXT_KEYS = ("text", "paragraphs", "font", "size", "bold", "italic", "color", "align", "valign", "inset",
             "line_spacing", "tracking", "caps", "text_gradient", "text_shadow", "glow", "text_glow",
             "text_outline", "accent_color", "check_fit", "orphans")


def _est_lines(text, size_pt, width_px):
    """Rough line count for a bubble or a card (Vietnamese averages ~1.1 x size pt px per char)."""
    lines = 0
    for para in str(text).split("\n"):
        lines += max(1, int(math.ceil(len(para) * 1.1 * size_pt / max(40.0, width_px))))
    return lines


def chat(el, ctx):
    """A chat conversation that plays message by message (an AI assistant, a scam chat on a
    messaging app, a customer support thread): their bubbles on the left with an avatar dot, yours
    on the right in the accent colour, a typing pill before each of theirs.
    messages: [{"from": "them"|"me", "text": "..."}]
    names: NAME_1 .. NAME_n (bubbles), NAME_t1 .. (typing pills), NAME_av (avatar), NAME_head (header)"""
    name = el["name"]
    x0, y0, aw, ah = [float(v) for v in el.get("area", [560, 140, 800, 820])]
    size = float(el.get("size", 22))
    gap = float(el.get("gap", 22))
    pad = float(el.get("pad", 22))
    maxw = float(el.get("bubble_width", 0.72)) * aw
    av = float(el.get("avatar_size", 64)) if el.get("avatar", True) else 0
    step = float(el.get("step", 0.9))
    out, anims = [], []
    y = y0
    head = el.get("header")
    if head:
        hh = 96
        out.append({"type": "shape", "shape": "round", "radius": 0.25, "name": name + "_head",
                    "box": [x0, y, aw, hh], "fill": el.get("header_fill", "$card"),
                    "text": head if isinstance(head, str) else head.get("title", ""), "size": size + 2,
                    "bold": True, "font": el.get("font", "body"), "color": el.get("them_color", "$text"),
                    "align": "left", "valign": "middle", "inset": 28 + av, "check_fit": False})
        if av:
            out.append({"type": "shape", "shape": "circle", "name": name + "_av",
                        "box": [x0 + 18, y + (hh - av) / 2, av, av], "fill": el.get("avatar_fill", "$accent"),
                        "text": el.get("avatar_text", "?"), "size": av / 2.6, "bold": True,
                        "color": el.get("avatar_color", "$on_accent"), "align": "center", "valign": "middle",
                        "inset": 0, "check_fit": False})
        y += hh + gap
    first = True
    for i, msg in enumerate(el["messages"]):
        me = msg.get("from", "them") == "me"
        txt = msg.get("text", "")
        tw = min(maxw, len(max(txt.split("\n"), key=len)) * 1.1 * size + 2 * pad + 4)
        tw = max(tw, 120)
        lines = _est_lines(txt, size, tw - 2 * pad)
        bh = lines * size * 2.4 + 2 * pad - size * 0.4
        bx = x0 + aw - tw if me else x0
        nm = "%s_%d" % (name, i + 1)
        tail = el.get("tail", True)
        e = {"type": "shape", "shape": "callout" if tail else "round", "name": nm, "box": [bx, y, tw, bh],
             "fill": msg.get("fill", el.get("me_fill" if me else "them_fill", "$accent" if me else "$card")),
             "text": txt, "size": size, "font": el.get("font", "body"),
             "color": msg.get("color", el.get("me_color" if me else "them_color",
                                               "$on_accent" if me else "$text")),
             "align": "left", "valign": "middle", "inset": pad, "check_fit": False}
        if tail:
            e["adj"] = [(38000 if me else -38000), 62000, 30000]
        else:
            e["radius"] = 0.3
        out.append(_copy_style(el, e, ("shadow", "line", "line_width")))
        if el.get("animate", True):
            if not me and el.get("typing", True):
                tn = "%s_t%d" % (name, i + 1)
                out.append({"type": "shape", "shape": "pill", "name": tn, "box": [x0, y, 120, 64],
                            "fill": el.get("them_fill", "$card"), "text": "• • •", "size": size,
                            "bold": True, "color": "$muted", "align": "center", "valign": "middle",
                            "inset": 0, "check_fit": False})
                anims.append({"target": tn, "effect": "zoom", "duration": 0.25,
                              "start": el.get("start", "after") if first else "after",
                              "delay": 0 if first else round(step * 0.4, 2)})
                anims.append({"target": tn, "effect": "blink", "duration": 0.5, "start": "after", "repeat": 2})
                anims.append({"target": tn, "effect": "fade_out", "duration": 0.15, "start": "after"})
                anims.append({"target": nm, "effect": "zoom", "duration": 0.3, "start": "with"})
            else:
                anims.append({"target": nm, "effect": "zoom", "duration": 0.3,
                              "start": el.get("start", "after") if first else "after",
                              "delay": 0 if first else round(step * 0.6, 2)})
            first = False
        y += bh + gap
    if y > y0 + ah + 1:
        print("  note: chat %s runs %d px below its area; fewer or shorter messages" % (name, y - y0 - ah))
    for a in anims:
        a["_append"] = True
    return out, anims


def _knob(p0, p1, nrm, sg, tab, s):
    """Jigsaw edge from p0 to p1: flat when sg == 0, else a knob of height tab*s out (+1) or in (-1)."""
    if not sg:
        return [["L", p1[0], p1[1]]]
    def P(u, v):
        return (p0[0] + (p1[0] - p0[0]) * u + nrm[0] * v * s * sg * tab,
                p0[1] + (p1[1] - p0[1]) * u + nrm[1] * v * s * sg * tab)
    a, b1, b2, c, d1, d2, e = P(0.37, 0), P(0.40, 0.25), P(0.28, 1.0), P(0.5, 1.0), P(0.72, 1.0), P(0.60, 0.25), P(0.63, 0)
    return [["L", a[0], a[1]], ["C", b1[0], b1[1], b2[0], b2[1], c[0], c[1]],
            ["C", d1[0], d1[1], d2[0], d2[1], e[0], e[1]], ["L", p1[0], p1[1]]]


def puzzle(el, ctx):
    """Jigsaw pieces with tabs and blanks that interlock: a timeline or process row (rows 1), a grid
    for a photo that assembles, or a cover over a hidden photo for a picture-guessing game
    (`mode: "cover"`: each click removes `per_click` random pieces).
    names: NAME_1 .. NAME_n (reading order)"""
    name = el["name"]
    x0, y0, aw, ah = [float(v) for v in el.get("area", [260, 340, 1400, 400])]
    cols = int(el.get("cols", 4))
    rows = int(el.get("rows", 1))
    s = min(aw / cols, ah / rows)
    ox, oy = x0 + (aw - s * cols) / 2, y0 + (ah - s * rows) / 2
    tab = float(el.get("tab", 0.22))
    gap = float(el.get("gap", 0))
    rnd = random.Random(el.get("seed", 7))
    hs = [[rnd.choice((1, -1)) for _ in range(cols)] for _ in range(rows - 1)]      # below row r
    vs = [[rnd.choice((1, -1)) for _ in range(cols - 1)] for _ in range(rows)]      # right of col c
    fills = el.get("fills") or _palette(ctx)
    texts = el.get("texts") or []
    t = tab * s
    out, anims, names, labelled = [], [], [], []
    mode = el.get("mode", "build")
    k = 0
    for r in range(rows):
        for c in range(cols):
            k += 1
            top = 0 if r == 0 else -hs[r - 1][c]
            bottom = 0 if r == rows - 1 else hs[r][c]
            left = 0 if c == 0 else -vs[r][c - 1]
            right = 0 if c == cols - 1 else vs[r][c]
            g = gap / 2.0
            TL, TR, BR, BL = (t + g, t + g), (t + s - g, t + g), (t + s - g, t + s - g), (t + g, t + s - g)
            cmds = [["M", TL[0], TL[1]]]
            cmds += _knob(TL, TR, (0, -1), top, tab, s)
            cmds += _knob(TR, BR, (1, 0), right, tab, s)
            cmds += _knob(BR, BL, (0, 1), bottom, tab, s)
            cmds += _knob(BL, TL, (-1, 0), left, tab, s)
            cmds.append(["Z"])
            nm = "%s_%d" % (name, k)
            box = [ox + c * s - t, oy + r * s - t, s + 2 * t, s + 2 * t]
            e = {"type": "path", "name": nm, "box": box, "commands": cmds}
            if el.get("src"):
                e["photo"] = {"src": el["src"], "window": el.get("window", [ox, oy, s * cols, s * rows])}
            else:
                e["fill"] = fills[(k - 1) % len(fills)]
            if k - 1 < len(texts) and texts[k - 1]:
                # Text keeps clear of the knobs: the box is the body plus `t` on every side (room
                # for this piece's own knobs), and where a neighbour's knob reaches in (a blank,
                # sign -1) it takes another `t` out of the body, right at the height where centred
                # text sits. Each side's inset clears both; a fallback font that is wider than
                # the deck font still stays inside, since words are fitted to 88% of the room.
                pad = max(10.0, 0.05 * s)
                il, it_, ir, ib = [t + (t if sg == -1 else 0) + pad for sg in (left, top, right, bottom)]
                fnt = el.get("font", "display")
                txt = texts[k - 1]
                room = s + 2 * t - il - ir
                ts = _shrink(ctx, txt, fnt, el.get("text_size", round(s / 7)), room * 0.88, True, words=True)
                labelled.append((e, txt, fnt, room, ts))
                e.update({"font": fnt, "bold": True,
                          "color": el.get("text_color", _ink_on(ctx, e.get("fill", "$accent"))),
                          "align": "center", "valign": "middle", "inset": [il, it_, ir, ib]})
            out.append(_copy_style(el, e, ("line", "line_width", "shadow", "glow", "sketch", "texture")))
            names.append(nm)
    # one text size for the whole set (the smallest that fits every piece), lines balanced
    if labelled:
        size = min(ts for *_, ts in labelled)
        for e, txt, fnt, room, _ in labelled:
            e["text"] = "\n".join(_balance(ctx, line, fnt, size, room, True)[0] for line in txt.split("\n"))
            e["size"] = size
    if mode == "build" and el.get("animate", True):
        sides = ("down", "up", "left", "right")
        for i, nm in enumerate(names):
            anims.append({"target": nm, "effect": "fly_in", "direction": sides[i % 4] if rows > 1 else "down",
                          "duration": 0.55, "start": el.get("start", "after") if i == 0 else "with",
                          "delay": round(i * float(el.get("stagger", 0.22)), 2), "_append": True})
    elif mode == "cover":
        order = names[:]
        rnd.shuffle(order)
        per = max(1, int(el.get("per_click", 2)))
        for i, nm in enumerate(order):
            anims.append({"target": nm, "effect": el.get("exit", "zoom_out"), "duration": 0.35,
                          "start": "click" if i % per == 0 else "with", "_append": True})
    return out, anims


BENTO_LAYOUTS = ("hero_left", "hero_right", "hero_top", "grid")


def _bento_spans(n, cols, rows, layout, active):
    grid = [[None] * cols for _ in range(rows)]
    spans = [None] * n
    order = list(range(n))
    if layout != "grid" and n:
        a = active % n
        hw, hh = (2, 2) if rows >= 2 else (2, 1)
        if layout == "hero_top":
            hw, hh = min(cols, 2 if cols < 4 else cols // 2 + 1), 1 if rows < 3 else 2
        hc = 0 if layout in ("hero_left", "hero_top") else cols - hw
        spans[a] = [hc, 0, hw, hh]
        for rr in range(hh):
            for cc in range(hw):
                grid[rr][hc + cc] = a
        order.remove(a)
    free = [(r, c) for r in range(rows) for c in range(cols) if grid[r][c] is None]
    left_items = len(order)
    i = 0
    while order and i < len(free):
        r, c = free[i]
        if grid[r][c] is not None:
            i += 1
            continue
        it = order.pop(0)
        w = 1
        remaining_cells = sum(1 for (rr, cc) in free[i:] if grid[rr][cc] is None)
        if remaining_cells - 1 > len(order) and c + 1 < cols and grid[r][c + 1] is None:
            w = 2
        for cc in range(w):
            grid[r][c + cc] = it
        spans[it] = [c, r, w, 1]
        i += 1
    for k in range(n):
        if spans[k] is None:
            spans[k] = [0, 0, 1, 1]
    return spans


def bento(el, ctx):
    """Bento grid: rounded cards of different sizes in one tidy grid (Apple-style overview, a team,
    product features, a sports recap). Keep `name` and change `active` (or `layout`) on the next
    slide: Morph reflows the grid and the active card grows into the hero spot.
    items: [{"title", "text", "fill", "src", "color"}]   names: NAME_1 .. NAME_n"""
    name = el["name"]
    x0, y0, aw, ah = [float(v) for v in el.get("area", [128, 160, 1664, 800])]
    cols, rows = int(el.get("cols", 4)), int(el.get("rows", 3))
    gap = float(el.get("gap", 24))
    items = el["items"]
    spans = el.get("spans") or _bento_spans(len(items), cols, rows, el.get("layout", "hero_left"),
                                            int(el.get("active", 0)))
    cw, ch = (aw - gap * (cols - 1)) / cols, (ah - gap * (rows - 1)) / rows
    fills = el.get("fills") or ["$card"]
    out = []
    for i, (it, sp) in enumerate(zip(items, spans)):
        c, r, w, h = sp
        box = [x0 + c * (cw + gap), y0 + r * (ch + gap), w * cw + (w - 1) * gap, h * ch + (h - 1) * gap]
        nm = "%s_%d" % (name, i + 1)
        rad = float(el.get("radius", 0.1))
        if it.get("src"):
            e = {"type": "image", "src": it["src"], "box": box, "fit": "cover", "mask": "round",
                 "adj": [int(rad * 100000)]}
        else:
            hero = w * h >= 4 or (w >= 2 and h >= 2)
            tw = box[2] - 2 * (28 + min(box[2], box[3]) * rad * 0.29289)    # the builder's text width
            paras = []
            if it.get("title"):
                ts = it.get("title_size", 40 if hero else 26)
                tf = el.get("title_font", "heading")
                tt, ts = _balance(ctx, it["title"], tf, ts, tw, True)
                paras.append({"text": tt, "size": ts,
                              "bold": True, "font": tf})
            if it.get("text"):
                xs = it.get("text_size", 22 if hero else 17)
                xt, xs = _balance(ctx, it["text"], el.get("font", "body"), xs, tw)
                paras.append({"text": xt, "size": xs})
            e = {"type": "shape", "shape": "round", "radius": rad, "box": box,
                 "fill": it.get("fill", fills[i % len(fills)]), "paragraphs": paras or [{"text": ""}],
                 "color": it.get("color", el.get("color", _ink_on(ctx, it.get("fill", fills[i % len(fills)])))),
                 "align": el.get("align", "left"), "valign": it.get("valign", "bottom"), "inset": 28,
                 "font": el.get("font", "body")}
        e["name"] = nm
        out.append(_copy_style(el, e, ("shadow", "line", "line_width", "glow", "sketch")))
    return out, []


def bars(el, ctx):
    """Bar chart made of shapes (rounded capsules or blocks) that grow from the baseline one after
    another, with value labels; change `values` on the next slide and Morph grows the bars.
    Only real, sourced numbers. names: NAME_1 .. NAME_n, NAME_v1 .., NAME_l1 .., NAME_base"""
    name = el["name"]
    x0, y0, aw, ah = [float(v) for v in el.get("area", [260, 260, 1400, 600])]
    vals = [float(v) for v in el["values"]]
    n = len(vals)
    vmax = float(el.get("max", max(vals) if vals else 1)) or 1
    labels = el.get("labels") or []
    horiz = el.get("orient", "v") == "h"
    lab_h = 0 if not labels else float(el.get("label_height", 56))
    val_h = 0 if el.get("value_labels", True) is False else float(el.get("value_height", 52))
    gapf = float(el.get("gap", 0.38))
    fills = el.get("fills") or [el.get("fill", "$accent")]
    fmt = el.get("format", "{:g}")
    shape = el.get("shape", "pill")
    out, anims = [], []
    for i, v in enumerate(vals):
        nm = "%s_%d" % (name, i + 1)
        if not horiz:
            slot = aw / n
            bw = slot * (1 - gapf)
            usable = ah - lab_h - val_h
            bh = max(bw if shape == "pill" else 4, usable * v / vmax)
            bx = x0 + i * slot + (slot - bw) / 2
            by = y0 + val_h + usable - bh
            box = [bx, by, bw, bh]
            vbox = [x0 + i * slot, by - val_h, slot, val_h]
            lbox = [x0 + i * slot, y0 + ah - lab_h + 8, slot, lab_h]
            wdir = "down"
        else:
            slot = ah / n
            bh = slot * (1 - gapf)
            lw = 0 if not labels else float(el.get("label_width", 260))
            usable = aw - lw - float(el.get("value_width", 140))
            bw = max(bh if shape == "pill" else 4, usable * v / vmax)
            by = y0 + i * slot + (slot - bh) / 2
            box = [x0 + lw, by, bw, bh]
            vbox = [x0 + lw + bw + 12, y0 + i * slot, 160, slot]
            lbox = [x0, y0 + i * slot, lw - 16, slot]
            wdir = "left"
        e = {"type": "shape", "shape": shape, "name": nm, "box": box, "fill": fills[i % len(fills)]}
        if el.get("gradient"):
            g = el["gradient"]
            e["gradient"] = [g[0], g[1], 90 if not horiz else 0]
        out.append(_copy_style(el, e, ("shadow", "glow", "line", "line_width", "alpha")))
        if el.get("value_labels", True) is not False:
            out.append({"type": "text", "name": "%s_v%d" % (name, i + 1), "box": vbox,
                        "text": fmt.format(v), "size": el.get("value_size", 24), "bold": True,
                        "font": el.get("font", "heading"), "color": el.get("value_color", "$text"),
                        "align": "center" if not horiz else "left", "valign": "bottom" if not horiz else "middle",
                        "inset": 0, "check_fit": False})
        if i < len(labels):
            out.append({"type": "text", "name": "%s_l%d" % (name, i + 1), "box": lbox, "text": labels[i],
                        "size": el.get("label_size", 18), "font": el.get("font", "body"),
                        "color": el.get("label_color", "$muted"),
                        "align": "center" if not horiz else "right", "valign": "top" if not horiz else "middle",
                        "inset": 0, "check_fit": False})
        if el.get("animate", True):
            anims.append({"target": nm, "effect": "wipe", "direction": wdir, "duration": 0.6,
                          "start": el.get("start", "after") if i == 0 else "with",
                          "delay": round(i * float(el.get("stagger", 0.15)), 2), "_append": True})
            if el.get("value_labels", True) is not False:
                anims.append({"target": "%s_v%d" % (name, i + 1), "effect": "fade", "duration": 0.3,
                              "start": "with", "delay": round(i * float(el.get("stagger", 0.15)) + 0.45, 2),
                              "_append": True})
    if el.get("baseline", True) and not horiz:
        out.append({"type": "shape", "shape": "line", "name": name + "_base",
                    "box": [x0, y0 + ah - lab_h, aw, 0], "line": el.get("baseline_color", "$muted"),
                    "line_width": 2})
    return out, anims


def firework(el, ctx):
    """Firework bursts for a celebration (Tết, a launch, a thank-you): each burst is ONE shape, a
    ring of rays drawn as a single path, that grows from its centre and fades, staggered.
    For a firework that never stops, place `art.py fx --kind fireworks` (an animated GIF) instead.
    bursts: [{"center": [x, y], "radius": 180, "color": "$gold", "delay": 0}] or `count` + `area`
    names: NAME_1 .. NAME_n"""
    name = el["name"]
    rnd = random.Random(el.get("seed", 3))
    bursts = el.get("bursts")
    pal = el.get("colors") or _palette(ctx)
    if not bursts:
        ax, ay, aw, ah = [float(v) for v in el.get("area", [200, 120, 1520, 560])]
        bursts = [{"center": [ax + rnd.random() * aw, ay + rnd.random() * ah],
                   "radius": rnd.uniform(*el.get("radius_range", [110, 220])),
                   "color": pal[i % len(pal)], "delay": round(i * float(el.get("stagger", 0.45)), 2)}
                  for i in range(int(el.get("count", 5)))]
    rays = int(el.get("rays", 16))
    inner = float(el.get("inner", 0.35))
    out, anims = [], []
    for i, b in enumerate(bursts):
        R = float(b.get("radius", 180))
        cx, cy = [float(v) for v in b["center"]]
        cmds = []
        nr = int(b.get("rays", rays))
        for j in range(nr):
            a = 2 * math.pi * j / nr + (0.5 / nr * 2 * math.pi if i % 2 else 0)
            r1 = R * (1 if j % 2 == 0 else 0.78)
            cmds += [["M", R + inner * R * math.cos(a), R + inner * R * math.sin(a)],
                     ["L", R + r1 * math.cos(a), R + r1 * math.sin(a)]]
        nm = "%s_%d" % (name, i + 1)
        out.append({"type": "path", "name": nm, "box": [cx - R, cy - R, 2 * R, 2 * R], "commands": cmds,
                    "fill": "none", "line": b.get("color", pal[i % len(pal)]),
                    "line_width": b.get("width", el.get("width", 7)), "glow": el.get("glow")})
        st = el.get("start", "after") if i == 0 else "with"
        d = float(b.get("delay", i * 0.45))
        anims.append({"target": nm, "effect": "zoom", "duration": 0.55, "start": st, "delay": d, "_append": True})
        anims.append({"target": nm, "effect": "fade_out", "duration": 0.7, "start": "with",
                      "delay": round(d + 0.75, 2), "_append": True})
    return out, anims


def orbits(el, ctx):
    """Concentric orbits: rings round a hub, each carrying dots or small icons, each ring turning
    at its own speed (atom, solar system, an ecosystem of partners). Every ring is a group that
    spins about the hub (click-advanced slides only; static elsewhere).
    names: NAME_hub, NAME_ring_1 .. (groups), inside them NAME_ring_i_line, NAME_ring_i_dot_j"""
    name = el["name"]
    cx, cy = [float(v) for v in el["center"]]
    radii = [float(r) for r in el.get("radii", [170, 270, 370])]
    flat = float(el.get("flatten", 1.0))
    dots = el.get("dots", [1, 2, 3])
    items = el.get("items") or []
    spins = el.get("spin", [14, 22, 32])
    tilts = el.get("tilt", [0] * len(radii))
    pal = el.get("colors") or _palette(ctx)
    dot = float(el.get("dot", 30))
    out, anims = [], []
    for i, R in enumerate(radii):
        rx, ry = R, R * flat
        kids = [{"type": "shape", "shape": "rect", "name": "%s_ring_%d_box" % (name, i + 1),
                 "box": [cx - R - dot, cy - R - dot, 2 * R + 2 * dot, 2 * R + 2 * dot], "fill": "none"},
                {"type": "shape", "shape": "ellipse", "name": "%s_ring_%d_line" % (name, i + 1),
                 "box": [cx - rx, cy - ry, 2 * rx, 2 * ry], "fill": "none",
                 "line": el.get("ring_color", "$muted"), "line_width": el.get("ring_width", 2),
                 "dash": el.get("dash"), "line_alpha": el.get("ring_alpha", 0.6)}]
        nd = dots[i] if i < len(dots) else 1
        ring_items = items[i] if i < len(items) else []
        for j in range(max(nd, len(ring_items))):
            a = 2 * math.pi * j / max(1, max(nd, len(ring_items))) + i * 0.7
            px, py = cx + rx * math.cos(a), cy + ry * math.sin(a)
            it = ring_items[j] if j < len(ring_items) else {}
            sz = float(it.get("size", dot))
            if it.get("src"):
                k = {"type": "image", "src": it["src"], "box": [px - sz / 2, py - sz / 2, sz, sz]}
            else:
                k = {"type": "shape", "shape": "circle", "box": [px - sz / 2, py - sz / 2, sz, sz],
                     "fill": it.get("fill", pal[(i + j) % len(pal)]), "glow": el.get("dot_glow")}
                if it.get("text"):
                    k.update({"text": it["text"], "size": it.get("text_size", sz / 3), "bold": True,
                              "color": _ink_on(ctx, k["fill"]), "inset": 0, "check_fit": False})
            k["name"] = "%s_ring_%d_dot_%d" % (name, i + 1, j + 1)
            kids.append(k)
        g = {"type": "group", "name": "%s_ring_%d" % (name, i + 1), "elements": kids}
        if tilts[i % len(tilts)]:
            g["rotation"] = tilts[i % len(tilts)]
        out.append(g)
        if spins and spins[i % len(spins)]:
            anims.append({"target": g["name"], "effect": "spin", "degrees": 360 * (1 if i % 2 == 0 else -1),
                          "duration": float(spins[i % len(spins)]), "loop": True, "ease": "none", "start": "with"})
    hub = el.get("hub")
    if hub is not False:
        hub = hub if isinstance(hub, dict) else {}
        hs = float(hub.get("size", radii[0] * 0.9))
        h = {"type": "shape", "shape": "circle", "name": name + "_hub", "box": [cx - hs / 2, cy - hs / 2, hs, hs],
             "fill": hub.get("fill", "$accent"), "glow": hub.get("glow", el.get("hub_glow"))}
        if hub.get("text"):
            ts = _shrink(ctx, hub["text"], "display", hub.get("text_size", hs / 6), hs * 0.6, True, words=True)
            h.update({"text": hub["text"], "size": ts, "bold": True,
                      "font": "display", "color": hub.get("color", _ink_on(ctx, h["fill"])), "inset": 6,
                      "check_fit": False})
        out.append(h)
    return out, anims


SCRAMBLE = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789#%&@$?!<>/"


def decode(el, ctx):
    """Scrambled characters that resolve into the real title, like a code being cracked (cyber
    decks, a password, a reveal): `frames` text boxes flash one after another, each with more of
    the right letters, then the real text stays.  names: NAME (final), NAME_s1 .. NAME_sk"""
    name = el["name"]
    final = el.get("text", "")
    n = int(el.get("frames", 5))
    step = float(el.get("step", 0.09))
    rnd = random.Random(el.get("seed", 11))
    charset = el.get("charset", SCRAMBLE)
    pos = [i for i, ch in enumerate(final) if ch not in " \n"]
    rnd.shuffle(pos)
    out, anims = [], []
    base = {k: el[k] for k in TEXT_KEYS + ("box", "rotation") if k in el and k != "text"}
    for f in range(n):
        keep = set(pos[:int(len(pos) * f / float(n))])
        s = "".join(ch if (i in keep or ch in " \n") else rnd.choice(charset) for i, ch in enumerate(final))
        nm = "%s_s%d" % (name, f + 1)
        e = dict(base, type="text", name=nm, text=s, check_fit=False)
        if el.get("scramble_color"):
            e["color"] = el["scramble_color"]
        out.append(e)
        st = el.get("start", "after") if f == 0 else "with"
        anims.append({"target": nm, "effect": "appear", "start": st, "delay": round(f * step, 3), "_append": True})
        anims.append({"target": nm, "effect": "fade_out", "duration": 0.02, "start": "with",
                      "delay": round((f + 1) * step, 3), "_append": True})
    out.append(dict(base, type="text", name=name, text=final))
    anims.append({"target": name, "effect": "appear", "start": "with", "delay": round(n * step, 3), "_append": True})
    return out, anims


def glass(el, ctx):
    """Frosted glass card ("Liquid Glass"): a blurred crop of the picture behind it, a pale
    translucent fill, a light rim that fades round the edge and a soft shadow. Text keys go on
    the card. `src` is the picture under it (laid out with `window`, default the whole slide).
    names: NAME_frost (blurred picture), NAME (card)"""
    name = el["name"]
    box = el["box"]
    rad = float(el.get("radius", 0.14))
    out = []
    if el.get("src"):
        out.append({"type": "image", "name": name + "_frost", "src": el["src"], "box": box,
                    "window": el.get("window", "slide"), "mask": "round", "adj": [int(rad * 100000)],
                    "blur": el.get("blur", 36), "brightness": el.get("brightness", 8)})
    card = {"type": "shape", "shape": "round", "radius": rad, "name": name, "box": box,
            "fill": el.get("tint", "FFFFFF"), "alpha": el.get("alpha", 0.16),
            "line": "FFFFFF", "line_width": el.get("rim_width", 2),
            "line_gradient": el.get("rim", ["FFFFFF", "8A93A6", 45]),
            "shadow": el.get("shadow", {"blur": 40, "dist": 14, "angle": 90, "color": "000000", "alpha": 0.25})}
    for k in TEXT_KEYS:
        if k in el:
            card[k] = el[k]
    card.setdefault("color", "$text")
    out.append(card)
    return out, []


def _magnifier(s):
    """Lens ring + handle in an s x s box, as open path commands."""
    r = s * 0.34
    cx = cy = s * 0.4
    k = 0.5523 * r
    return [["M", cx + r, cy], ["C", cx + r, cy + k, cx + k, cy + r, cx, cy + r],
            ["C", cx - k, cy + r, cx - r, cy + k, cx - r, cy], ["C", cx - r, cy - k, cx - k, cy - r, cx, cy - r],
            ["C", cx + k, cy - r, cx + r, cy - k, cx + r, cy], ["M", cx + r * 0.72, cy + r * 0.72], ["L", s, s]]


def search(el, ctx):
    """Search-bar opener (the reels' favourite intro): a pill search box, a magnifier, the query
    typing itself, a pointer that moves to the button and clicks. Follow it with a lens that grows
    into the result (recipe 61).  names: NAME (bar), NAME_icon, NAME_q, NAME_btn, NAME_cursor"""
    name = el["name"]
    cx, cy = [float(v) for v in el.get("center", [960, 540])]
    w, h = float(el.get("width", 1000)), float(el.get("height", 116))
    x, y = cx - w / 2, cy - h / 2
    bw = float(el.get("button_width", 220)) if el.get("button", "Tìm kiếm") else 0
    out = [{"type": "shape", "shape": "pill", "name": name, "box": [x, y, w, h], "fill": el.get("fill", "FFFFFF"),
            "shadow": el.get("shadow", {"blur": 30, "dist": 8, "angle": 90, "color": "000000", "alpha": 0.2}),
            "line": el.get("line"), "line_width": el.get("line_width", 2)},
           {"type": "path", "name": name + "_icon", "box": [x + h * 0.32, y + h * 0.27, h * 0.46, h * 0.46],
            "commands": _magnifier(h * 0.46), "fill": "none", "line": el.get("icon_color", "$muted"),
            "line_width": max(3, h * 0.045)},
           {"type": "text", "name": name + "_q", "box": [x + h + 10, y, w - h - bw - 30, h], "text": el["query"],
            "size": _shrink(ctx, el["query"], el.get("font", "body"), el.get("size", 28), w - h - bw - 40),
            "font": el.get("font", "body"), "color": el.get("color", "0B1220"),
            "valign": "middle", "inset": 0, "wrap": False, "check_fit": False}]
    if bw:
        lab = el.get("button", "Tìm kiếm")
        out.append({"type": "shape", "shape": "pill", "name": name + "_btn",
                    "box": [x + w - bw - 14, y + 14, bw, h - 28], "fill": el.get("button_fill", "$accent"),
                    "text": lab, "size": _shrink(ctx, lab, "body", el.get("size", 28) * 0.8, bw - 36, True),
                    "bold": True, "color": el.get("button_color", "$on_accent"), "inset": 0, "wrap": False,
                    "check_fit": False})
    bx, by = (x + w - bw / 2 - 14, y + h / 2) if bw else (x + w - 60, y + h / 2)
    cur = [["M", 0, 0], ["L", 0, 62], ["L", 16, 48], ["L", 28, 74], ["L", 40, 68], ["L", 28, 44],
           ["L", 50, 42], ["Z"]]
    out.append({"type": "path", "name": name + "_cursor", "box": [bx + 40, by + 120, 50, 74], "commands": cur,
                "fill": "FFFFFF", "line": "0B1220", "line_width": 3})
    anims = []
    if el.get("animate", True):
        anims = [{"target": name, "effect": "zoom", "duration": 0.5, "start": el.get("start", "after"), "_append": True},
                 {"target": name + "_icon", "effect": "fade", "duration": 0.3, "start": "with", "delay": 0.3,
                  "_append": True},
                 {"target": name + "_q", "effect": "typewriter", "duration": 0.3, "start": "after",
                  "step": el.get("step", 0.07), "_append": True},
                 {"target": name + "_cursor", "effect": "fly_in", "direction": "down", "duration": 0.6,
                  "start": "after", "delay": 0.3, "_append": True},
                 {"target": name + "_cursor", "effect": "path", "points": [[-40, -120]], "duration": 0.5,
                  "start": "after", "_append": True}]
        if bw:
            anims.append({"target": name + "_btn", "effect": "pulse", "scale": 0.92, "duration": 0.25,
                          "start": "after", "_append": True})
    return out, anims


def _mark_parts(text):
    """'https://accounts.goog[[1]]e.com' -> ('https://accounts.goog', '1', 'e.com')"""
    a = text.find("[[")
    b = text.find("]]", a + 2)
    if a < 0 or b < 0 or "\n" in text:
        raise SystemExit("mark: `text` needs one line with exactly one [[marked part]]: %r" % text)
    return text[:a], text[a + 2:b], text[b + 2:]


def mark(el, ctx):
    """A line of text with a ring, reticle, underline or box pinned to some of its characters (the
    "1" in goog1e, a swapped letter in a scam domain, a wrong digit in an account number).
    A ring placed by measuring a single text box lands on the right character only if PowerPoint
    has the deck font: a fallback font (Calibri when the fonts are not installed) is narrower or
    wider, the letters move and the ring circles the wrong ones. `mark` splits the line at the
    marked part instead: the text before it is right-aligned to end exactly where the mark starts,
    the marked part is centred on its own spot and the rest starts after it, so the marked
    characters stay under the ring in any font. The mark starts at x + width(before) measured with
    the deck font (left-aligned lines): aim scan bars and pointers at that point.
    text: "https://accounts.goog[[1]]e.com"; `join_after: true` puts a short mark and the rest in one box
    names: NAME (before), NAME_m (marked part), NAME_after, NAME_ring (+ NAME_ring_tick_1..4 ... for a reticle)"""
    name = el["name"]
    x, y, w, h = [float(v) for v in el["box"]]
    before, marked, after = _mark_parts(el["text"])
    font = el.get("font", "body")
    size = float(el.get("size", 28))
    bold = bool(el.get("bold", False))
    trk = float(el.get("tracking", 0)) * 2.0
    path = ctx["font_path"](_family_of(ctx, font), bold, False)
    if path:
        f = ImageFont.truetype(path, max(1, int(round(size * 2))))
        tw = lambda t: f.getlength(t) + trk * len(t)
    else:
        tw = lambda t: len(t) * size * 2 * 0.55 + trk * len(t)
    wb, wm, wa = tw(before), tw(marked), tw(after)
    pad = float(el.get("pad", 0))
    align = el.get("align", "left")
    if align == "center":
        x0 = x + (w - wb - wm - wa) / 2
    elif align == "right":
        x0 = x + w - pad - wb - wm - wa
    else:
        x0 = x + pad
    ml, mr = x0 + wb, x0 + wb + wm                 # the marked part, in deck-font metrics
    base = {k: el[k] for k in ("font", "size", "bold", "italic", "color", "tracking", "glow", "text_shadow")
            if k in el}
    base.update({"type": "text", "valign": el.get("valign", "middle"), "inset": 0, "wrap": False,
                 "check_fit": False})
    slack = size * 2                                # room for a wider fallback glyph, centred
    out, behind = [], []
    style = el.get("ring", "ring")
    style = style if isinstance(style, str) else style.get("style", "ring")
    rc = el.get("ring_color", el.get("mark_color", "$accent"))
    cx, cy = (ml + mr) / 2, y + h / 2
    r = max(wm, size * 1.6) / 2 + float(el.get("ring_pad", size * 0.5))
    if style == "highlight":
        behind.append({"type": "shape", "shape": "round", "radius": 0.3, "name": name + "_ring",
                       "box": [ml - size * 0.3, cy - size * 1.05, wm + size * 0.6, size * 2.1],
                       "fill": rc, "alpha": el.get("ring_alpha", 0.35)})
    if before:
        out.append(dict(base, name=name, text=before, box=[x, y, ml - x, h], align="right"))
    mcol = el.get("mark_color", el.get("color", "$accent"))
    if el.get("join_after"):
        # one or two marked characters: they share a box with the rest, starting at the mark
        # (a fallback glyph of another width moves the ring's centre by a pixel or two)
        out.append(dict(base, name=name + "_m", text="==%s==%s" % (marked, after), accent_color=mcol,
                        box=[ml, y, max(10.0, x + w - ml), h], align="left"))
    else:
        out.append(dict(base, name=name + "_m", text=marked, box=[ml - slack, y, wm + 2 * slack, h],
                        align="center", color=mcol, bold=el.get("mark_bold", bold)))
        if after:
            out.append(dict(base, name=name + "_after", text=after, box=[mr, y, max(10.0, x + w - mr), h],
                            align="left"))
    if style == "ring":
        out.append({"type": "shape", "shape": "ellipse", "name": name + "_ring", "box": [cx - r, cy - r, 2 * r, 2 * r],
                    "fill": "none", "line": rc, "line_width": el.get("ring_width", 4), "glow": el.get("ring_glow")})
    elif style == "underline":
        out.append({"type": "shape", "shape": "pill", "name": name + "_ring",
                    "box": [ml, cy + size * 0.72, wm, max(4.0, size * 0.14)], "fill": rc})
    elif style == "box":
        out.append({"type": "shape", "shape": "round", "radius": 0.25, "name": name + "_ring",
                    "box": [ml - size * 0.3, cy - size * 1.05, wm + size * 0.6, size * 2.1], "fill": "none",
                    "line": rc, "line_width": el.get("ring_width", 3)})
    elif style == "reticle":
        sub = {"name": name + "_ring", "center": [cx, cy], "radius": el.get("radius", r), "color": rc}
        for k in ("rotate", "width", "ticks", "tick", "cross", "cross_size", "inner", "lock", "alpha"):
            if k in el:
                sub[k] = el[k]
        sub.setdefault("cross", False)
        ro, ra = reticle(sub, ctx)
        return behind + out + ro, ra
    return behind + out, []


FUNCS.update({"chat": chat, "puzzle": puzzle, "bento": bento, "bars": bars, "firework": firework,
              "orbits": orbits, "decode": decode, "glass": glass, "search": search, "mark": mark})
MACROS |= {"chat", "puzzle", "bento", "bars", "firework", "orbits", "decode", "glass", "search", "mark"}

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
    if kind == "sunburst":
        # rays from the centre past the box edge (the box is the visible area; rays reach its corners)
        n = int(el.get("rays", 16))
        cx, cy = w * el.get("cx", 0.5), h * el.get("cy", 0.5)
        R = math.hypot(max(cx, w - cx), max(cy, h - cy)) * 1.02
        half = math.pi / n * float(el.get("ray_width", 0.5))      # ray_width: share of each sector filled
        cmds = []
        for i in range(n):
            a = 2 * math.pi * i / n + math.radians(el.get("phase", 0))
            cmds += [["M", cx, cy], ["L", cx + R * math.cos(a - half), cy + R * math.sin(a - half)],
                     ["L", cx + R * math.cos(a + half), cy + R * math.sin(a + half)], ["Z"]]
        return cmds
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
