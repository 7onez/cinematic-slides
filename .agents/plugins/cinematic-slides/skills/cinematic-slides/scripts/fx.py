#!/usr/bin/env python3
"""Overlays, textures and small art helpers learned from the 9Slide reels (Dec 2026).
Run through art.py (`python art.py fx ...`) or directly (`python fx.py fx ...`).

Animated overlays (transparent looping GIFs: they play in Normal view and in the slideshow,
cost one object, and replace dozens of particle shapes):
    python art.py fx --kind snow --out art/snow.gif            # also rain, leaves, petals, confetti,
                                                               # hearts, sparkle, coins, fireworks,
                                                               # lightning, bubbles
    [--size 960x540 --frames 48 --fps 16 --density 1.0 --colors FFFFFF,CFE8FF --seed 7]
Seamless patterns and textures for `texture` / `text_texture` / `text_image`:
    python art.py pattern --kind memphis --out art/memphis.png [--colors F25C54,F7B267,4D96FF,1B1B1E --bg FFF4E0]
        kinds: dots, grid, stripes, checker, waves, zigzag, plus, memphis, halftone
    python art.py texture --kind gold --out art/gold.jpg      # gold, silver, rose_gold, marble, paper,
                                                               # kraft, linen, grain (transparent)
Frames to a looping GIF (pose-to-pose flipbook, a talking mouth, a logo sting):
    python art.py gif frame1.png frame2.png ... --out talk.gif [--fps 8] [--pingpong]
Double exposure (a cut-out portrait filled with a landscape, 9Slide #244):
    python art.py double portrait_cutout.png forest.jpg --out double.png [--amount 0.85] [--bg FFFFFF]
Ornament ring to spin slowly behind a title (9Slide #212):
    python art.py mandala --out art/mandala.png [--color C8922E --petals 16 --rings 3 --size 1400]
"""
import argparse
import glob
import math
import os
import random

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps


def _hex(c):
    c = str(c).lstrip("#")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


# --------------------------------------------------------------------------
# animated overlays
# --------------------------------------------------------------------------
FX_COLORS = {
    "snow": ["FFFFFF", "EAF4FF"], "rain": ["CFE3F5", "AFC9E2"], "leaves": ["E0A12B", "C8571E", "A33A1B", "E7C14A"],
    "petals": ["F7B6C8", "F49AB5", "FFD3DF"], "confetti": ["FF4D6D", "FFC300", "2EC4B6", "3A86FF", "8338EC"],
    "hearts": ["FF4D6D", "FF8FA3", "E5383B"], "sparkle": ["FFF3B0", "FFFFFF", "FFD166"],
    "coins": ["F4C430", "D9A21B", "FFE27A"], "fireworks": ["FFD166", "FF4D6D", "4CC9F0", "F72585", "B9FBC0"],
    "lightning": ["FFFFFF", "D6E9FF"], "bubbles": ["FFFFFF", "BDE0FE"],
}


def _leaf(d, cx, cy, s, ang, col):
    pts = []
    for k in range(24):
        t = 2 * math.pi * k / 24
        x, y = math.cos(t) * s, math.sin(t) * s * 0.45 * (1 - 0.35 * math.cos(t))
        ca, sa = math.cos(ang), math.sin(ang)
        pts.append((cx + x * ca - y * sa, cy + x * sa + y * ca))
    d.polygon(pts, fill=col)


def _heart(d, cx, cy, s, col):
    pts = []
    for k in range(40):
        t = 2 * math.pi * k / 40
        x = 16 * math.sin(t) ** 3
        y = -(13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))
        pts.append((cx + x * s / 17.0, cy + y * s / 17.0))
    d.polygon(pts, fill=col)


def _star4(d, cx, cy, s, col):
    pts = []
    for k in range(8):
        r = s if k % 2 == 0 else s * 0.28
        t = math.pi / 2 * (k / 2.0)
        pts.append((cx + r * math.cos(t), cy - r * math.sin(t)))
    d.polygon(pts, fill=col)


def _bolt(rnd, x0, w, h):
    pts, x, y = [(x0, -10)], x0, -10
    while y < h * rnd.uniform(0.6, 0.95):
        y += rnd.uniform(30, 70)
        x += rnd.uniform(-60, 60)
        pts.append((x, y))
    return pts


def weather_gif(kind, out, size=(960, 540), frames=48, fps=16, density=1.0, colors=None, seed=7):
    """Transparent looping overlay. Every particle travels a whole number of screen heights (or
    widths) per loop, so the last frame flows into the first without a jump."""
    W, H = size
    rnd = random.Random(seed)
    cols = [_hex(c) for c in (colors or FX_COLORS.get(kind, ["FFFFFF"]))]
    n = {"snow": 140, "rain": 120, "leaves": 26, "petals": 34, "confetti": 70, "hearts": 22, "sparkle": 36,
         "coins": 26, "fireworks": 4, "lightning": 1, "bubbles": 30}.get(kind, 60)
    n = max(1, int(n * density))
    parts = []
    for i in range(n):
        parts.append({"x": rnd.uniform(0, W), "y": rnd.uniform(0, H), "s": rnd.uniform(0.5, 1.0),
                      "k": rnd.choice([1, 1, 2]), "ph": rnd.uniform(0, 2 * math.pi), "c": rnd.choice(cols),
                      "spin": rnd.choice([-1, 1]) * rnd.uniform(0.5, 1.5)})
    imgs = []
    for f in range(frames):
        u = f / float(frames)
        im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        for p in parts:
            if kind in ("snow", "leaves", "petals", "confetti", "coins"):
                span = H + 80
                y = (p["y"] + p["k"] * span * u) % span - 40
                x = p["x"] + math.sin(2 * math.pi * u * p["k"] + p["ph"]) * (18 if kind == "snow" else 40)
                if kind == "snow":
                    r = 1.5 + 3.5 * p["s"]
                    d.ellipse([x - r, y - r, x + r, y + r], fill=p["c"] + (255,))
                elif kind in ("leaves", "petals"):
                    ang = p["ph"] + 2 * math.pi * u * p["spin"] * p["k"]
                    _leaf(d, x, y, (16 if kind == "leaves" else 11) * (0.7 + p["s"]), ang, p["c"] + (255,))
                elif kind == "confetti":
                    w = 9 * abs(math.cos(p["ph"] + 2 * math.pi * u * 2 * p["k"])) + 1
                    ang = p["ph"] + 2 * math.pi * u * p["spin"]
                    hw, hh = w / 2, 5
                    ca, sa = math.cos(ang), math.sin(ang)
                    pts = [(x + a * ca - b * sa, y + a * sa + b * ca) for a, b in ((-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh))]
                    d.polygon(pts, fill=p["c"] + (255,))
                else:  # coins
                    r = 13 * (0.8 + 0.4 * p["s"])
                    w = r * abs(math.cos(p["ph"] + 2 * math.pi * u * 2 * p["k"])) + 1.5
                    d.ellipse([x - w, y - r, x + w, y + r], fill=p["c"] + (255,))
                    if w > 5:
                        d.ellipse([x - w * 0.6, y - r * 0.6, x + w * 0.6, y + r * 0.6], outline=(255, 236, 150, 255), width=2)
            elif kind == "rain":
                span = H + 120
                y = (p["y"] + p["k"] * 3 * span * u) % span - 60
                x = (p["x"] - 0.25 * (y + 60)) % (W + 40)
                L = 22 + 26 * p["s"]
                d.line([x, y, x - L * 0.25, y + L], fill=p["c"] + (255,), width=2)
            elif kind in ("hearts", "bubbles"):
                span = H + 100
                y = H + 50 - (p["y"] + p["k"] * span * u) % span
                x = p["x"] + math.sin(2 * math.pi * u * 2 + p["ph"]) * 26
                life = (y + 50) / float(span)            # shrink near the top, instead of a fade
                s = (14 + 14 * p["s"]) * min(1.0, life * 1.6)
                if kind == "hearts":
                    _heart(d, x, y, s, p["c"] + (255,))
                else:
                    d.ellipse([x - s, y - s, x + s, y + s], outline=p["c"] + (255,), width=3)
            elif kind == "sparkle":
                t = (u * p["k"] + p["ph"] / (2 * math.pi)) % 1.0
                s = (6 + 14 * p["s"]) * max(0.0, math.sin(math.pi * t)) ** 2
                if s > 1:
                    _star4(d, p["x"], p["y"], s, p["c"] + (255,))
            elif kind == "fireworks":
                t = (u + p["ph"] / (2 * math.pi)) % 1.0
                if t < 0.75:
                    k = t / 0.75
                    R = 40 + 150 * p["s"] * (1 - (1 - k) ** 2)
                    dot = max(1.0, 5 * (1 - k))
                    for j in range(18):
                        a = 2 * math.pi * j / 18 + p["ph"]
                        for q in (1.0, 0.82):
                            x = p["x"] + math.cos(a) * R * q
                            y = p["y"] + math.sin(a) * R * q + 30 * k * k
                            d.ellipse([x - dot, y - dot, x + dot, y + dot], fill=p["c"] + (255,))
            elif kind == "lightning":
                if f in (int(frames * 0.30), int(frames * 0.32), int(frames * 0.70)):
                    r2 = random.Random(seed + f // 10)
                    for _ in range(2):
                        pts = _bolt(r2, r2.uniform(W * 0.2, W * 0.8), W, H)
                        d.line(pts, fill=cols[0] + (255,), width=5, joint="curve")
                        d.line(pts, fill=(255, 255, 255, 255), width=2, joint="curve")
        imgs.append(im)
    _save_gif(imgs, out, fps)
    return out


def _save_gif(rgba_frames, out, fps, alpha_cut=96):
    """RGBA frames -> GIF with a transparent index (GIF has 1-bit transparency)."""
    pal_frames = []
    for im in rgba_frames:
        a = im.getchannel("A")
        rgb = im.convert("RGB")
        p = rgb.quantize(colors=255, method=Image.Quantize.FASTOCTREE)
        idx = np.array(p, dtype=np.uint8) + 1
        idx[np.array(a) < alpha_cut] = 0
        pal = [0, 0, 0] + p.getpalette()[:255 * 3]
        q = Image.fromarray(idx, mode="P")
        q.putpalette(pal + [0] * (768 - len(pal)))
        q.info["transparency"] = 0
        pal_frames.append(q)
    pal_frames[0].save(out, save_all=True, append_images=pal_frames[1:], loop=0,
                       duration=int(round(1000.0 / fps)), disposal=2, transparency=0, optimize=False)


def gif_from_frames(paths, out, fps=8, pingpong=False, size=None):
    frames = [Image.open(p).convert("RGBA") for p in paths]
    if size:
        frames = [f.resize(size, Image.LANCZOS) for f in frames]
    if pingpong and len(frames) > 2:
        frames = frames + frames[-2:0:-1]
    _save_gif(frames, out, fps)
    return out


# --------------------------------------------------------------------------
# seamless patterns and textures
# --------------------------------------------------------------------------
def pattern(kind, out, size=512, colors=None, bg=None, seed=5):
    cols = [_hex(c) for c in (colors or ["F25C54", "F7B267", "4D96FF", "1B1B1E"])]
    S = size * 2
    im = Image.new("RGBA", (S, S), _hex(bg) + (255,) if bg else (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    rnd = random.Random(seed)

    def wrap(fn):          # draw at the 9 wrap positions so the tile is seamless
        for ox in (-S, 0, S):
            for oy in (-S, 0, S):
                fn(ox, oy)
    if kind in ("dots", "halftone"):
        n = 8
        for i in range(n):
            for j in range(n):
                x, y = (i + 0.5 * (j % 2)) * S / n, (j + 0.5) * S / n
                r = S / n * (0.18 if kind == "dots" else 0.08 + 0.3 * (i / float(n)))
                wrap(lambda ox, oy, x=x, y=y, r=r: d.ellipse([x + ox - r, y + oy - r, x + ox + r, y + oy + r],
                                                            fill=cols[0] + (255,)))
    elif kind == "grid":
        n = 8
        for i in range(n + 1):
            d.line([i * S / n, 0, i * S / n, S], fill=cols[0] + (255,), width=3)
            d.line([0, i * S / n, S, i * S / n], fill=cols[0] + (255,), width=3)
    elif kind == "stripes":
        n = 8
        for i in range(-n, 2 * n):
            x = i * S / n
            d.polygon([(x, 0), (x + S / n / 2, 0), (x + S / n / 2 + S, S), (x + S, S)], fill=cols[i % len(cols)] + (255,))
    elif kind == "checker":
        n = 8
        for i in range(n):
            for j in range(n):
                if (i + j) % 2 == 0:
                    d.rectangle([i * S / n, j * S / n, (i + 1) * S / n, (j + 1) * S / n], fill=cols[0] + (255,))
    elif kind in ("waves", "zigzag"):
        n = 6
        for j in range(n):
            y0 = (j + 0.5) * S / n
            pts = []
            for k in range(0, 97):
                x = k * S / 96.0
                ph = x / S * 2 * math.pi * 4
                yy = (math.sin(ph) if kind == "waves" else (2 / math.pi) * math.asin(math.sin(ph))) * S / n * 0.22
                pts.append((x, y0 + yy))
            d.line(pts, fill=cols[j % len(cols)] + (255,), width=max(4, S // 90))
    elif kind == "plus":
        n = 6
        for i in range(n):
            for j in range(n):
                x, y, r = (i + 0.5) * S / n, (j + 0.5) * S / n, S / n * 0.18
                d.rectangle([x - r, y - r / 3.5, x + r, y + r / 3.5], fill=cols[(i + j) % len(cols)] + (255,))
                d.rectangle([x - r / 3.5, y - r, x + r / 3.5, y + r], fill=cols[(i + j) % len(cols)] + (255,))
    elif kind == "memphis":
        for k in range(26):
            x, y = rnd.uniform(0, S), rnd.uniform(0, S)
            c = cols[k % len(cols)] + (255,)
            sz = rnd.uniform(S * 0.03, S * 0.06)
            shape = k % 4
            ang = rnd.uniform(0, math.pi)

            def draw(ox, oy, x=x, y=y, c=c, sz=sz, shape=shape, ang=ang):
                X, Y = x + ox, y + oy
                if shape == 0:
                    d.ellipse([X - sz, Y - sz, X + sz, Y + sz], outline=c, width=max(4, int(sz / 4)))
                elif shape == 1:
                    pts = [(X + sz * math.cos(ang + a), Y + sz * math.sin(ang + a)) for a in (0, 2.094, 4.189)]
                    d.polygon(pts, fill=c)
                elif shape == 2:
                    pts = [(X - 2 * sz + t * 4 * sz / 12.0, Y + math.sin(t / 12.0 * 4 * math.pi) * sz * 0.5)
                           for t in range(13)]
                    d.line(pts, fill=c, width=max(4, int(sz / 3.5)), joint="curve")
                else:
                    r = sz * 0.35
                    d.ellipse([X - r, Y - r, X + r, Y + r], fill=c)
            wrap(draw)
    else:
        raise SystemExit("pattern: unknown kind %r" % kind)
    im = im.resize((size, size), Image.LANCZOS)
    im.save(out)
    return out


def _noise(w, h, octaves, rnd_state, base=8):
    acc = np.zeros((h, w), np.float32)
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        gw, gh = base * 2 ** o, max(2, int(base * 2 ** o * h / float(w)))
        g = rnd_state.rand(gh, gw).astype(np.float32)
        g3 = np.tile(g, (3, 3))                 # wrap round, so the texture tiles without seams
        up = np.array(Image.fromarray((g3 * 255).astype(np.uint8)).resize((3 * w, 3 * h), Image.BICUBIC),
                      np.float32)[h:2 * h, w:2 * w] / 255
        acc += amp * up
        tot += amp
        amp *= 0.5
    return acc / tot


def texture(kind, out, size=(1600, 900), seed=3):
    w, h = size
    rs = np.random.RandomState(seed)
    if kind in ("gold", "silver", "rose_gold"):
        stops = {"gold": ["8A5A14", "C9952E", "F2CF6B", "FFF3C4", "D9AE4A", "9C6B1E"],
                 "silver": ["3A3D42", "8D939B", "E6E9ED", "FFFFFF", "A3A9B1", "4A4E54"],
                 "rose_gold": ["5A2A23", "B06D5E", "F3C2B3", "FFE6DC", "C98877", "6B3328"]}[kind]
        n = _noise(w, h, 5, rs, base=5)
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        tau = 2 * math.pi                         # periodic terms only: the tile repeats seamlessly
        v = (n * 1.6 + 0.25 * np.sin(tau * xx / w) + 0.15 * np.sin(tau * yy / h)) % 1.0
        v = np.clip(v + 0.08 * np.sin(tau * 3 * xx / w + n * 6), 0, 1)
        cs = np.array([_hex(c) for c in stops], np.float32)
        pos = np.linspace(0, 1, len(cs))
        rgb = np.stack([np.interp(v, pos, cs[:, k]) for k in range(3)], -1)
        grain = (rs.rand(h, w, 1).astype(np.float32) - 0.5) * 14
        Image.fromarray(np.clip(rgb + grain, 0, 255).astype(np.uint8)).save(out, quality=92)
    elif kind == "marble":
        n = _noise(w, h, 6, rs, base=4)
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        veins = np.abs(np.sin((xx / w * 6 + yy / h * 3 + n * 7) * math.pi))
        v = 1 - (1 - veins) ** 10 * 0.55
        rgb = np.stack([v * 245, v * 244, v * 240], -1)
        Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).save(out, quality=92)
    elif kind in ("paper", "kraft", "linen"):
        base = {"paper": (244, 236, 220), "kraft": (191, 150, 104), "linen": (236, 230, 218)}[kind]
        n = _noise(w, h, 6, rs, base=10)
        g = rs.rand(h, w).astype(np.float32)
        v = (n - 0.5) * 26 + (g - 0.5) * 18
        if kind == "linen":
            yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
            kx, ky = round(1.7 * w / (2 * math.pi)), round(1.7 * h / (2 * math.pi))
            v += (np.sin(2 * math.pi * kx * xx / w) + np.sin(2 * math.pi * ky * yy / h)) * 4
        rgb = np.stack([base[0] + v, base[1] + v, base[2] + v * 0.9], -1)
        Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).save(out, quality=92)
    elif kind == "grain":
        g = (rs.rand(h, w) * 255).astype(np.uint8)
        a = (np.abs(rs.rand(h, w) - 0.5) * 90).astype(np.uint8)
        Image.merge("RGBA", [Image.fromarray(g)] * 3 + [Image.fromarray(a)]).save(out)
    else:
        raise SystemExit("texture: unknown kind %r" % kind)
    return out


# --------------------------------------------------------------------------
# double exposure and ornament
# --------------------------------------------------------------------------
def double_exposure(subject, fill, out, amount=0.85, bg=None):
    sub = Image.open(subject).convert("RGBA")
    a = sub.getchannel("A")
    box = a.getbbox() or (0, 0, sub.width, sub.height)
    w, h = box[2] - box[0], box[3] - box[1]
    land = ImageOps.fit(Image.open(fill).convert("RGB"), (w, h), Image.LANCZOS)
    canvas = Image.new("RGB", sub.size, (255, 255, 255))
    canvas.paste(land, box[:2])
    gray = ImageOps.autocontrast(sub.convert("L"))
    gray = Image.merge("RGB", [gray] * 3)
    scr = ImageChops.screen(canvas, gray.point(lambda v: int(v * amount)))
    res = scr.convert("RGBA")
    res.putalpha(a)
    if bg:
        flat = Image.new("RGBA", res.size, _hex(bg) + (255,))
        flat.alpha_composite(res)
        res = flat.convert("RGB")
    res.save(out)
    return out


def mandala(out, size=1400, color="C8922E", petals=16, rings=3, seed=2):
    S = size * 2
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = _hex(color) + (255,)
    cx = cy = S / 2
    lw = max(3, S // 260)
    last = rings - 1                              # scale the rings so the outer dots stay on the canvas
    reach = S * (0.18 + 0.27) + S * 0.06 * (1 + 0.3 * last) * 1.25 + lw * 1.6
    fit = min(1.0, (S * 0.5 - lw * 2) / reach)
    for k in range(rings):
        R = S * (0.18 + 0.27 * (k + 1) / rings) * fit
        n = petals * (k + 1) // 2 * 2 or petals
        pl = S * 0.06 * (1 + 0.3 * k) * fit
        for i in range(n):
            a = 2 * math.pi * i / n + (math.pi / n if k % 2 else 0)
            pts = []
            for t in range(25):
                u = t / 24.0
                r = R + pl * u
                wv = math.sin(math.pi * u) * (math.pi / n) * 0.8
                pts.append((cx + r * math.cos(a + wv), cy + r * math.sin(a + wv)))
            for t in range(24, -1, -1):
                u = t / 24.0
                r = R + pl * u
                wv = -math.sin(math.pi * u) * (math.pi / n) * 0.8
                pts.append((cx + r * math.cos(a + wv), cy + r * math.sin(a + wv)))
            d.line(pts + [pts[0]], fill=c, width=lw, joint="curve")
            dx, dy = cx + (R + pl * 1.25) * math.cos(a), cy + (R + pl * 1.25) * math.sin(a)
            rr = lw * 1.6
            d.ellipse([dx - rr, dy - rr, dx + rr, dy + rr], fill=c)
        d.ellipse([cx - R, cy - R, cx + R, cy + R], outline=c, width=lw)
    r0 = S * 0.12 * fit
    d.ellipse([cx - r0, cy - r0, cx + r0, cy + r0], outline=c, width=lw * 2)
    im.resize((size, size), Image.LANCZOS).save(out)
    return out


PATTERN_KINDS = ("dots", "halftone", "grid", "stripes", "checker", "waves", "zigzag", "plus", "memphis")
TEXTURE_KINDS = ("gold", "silver", "rose_gold", "marble", "paper", "kraft", "linen", "grain")


def add_cli(sub):
    f = sub.add_parser("fx", help="transparent looping GIF overlay")
    f.add_argument("--kind", required=True, choices=sorted(FX_COLORS))
    f.add_argument("--out", required=True)
    f.add_argument("--size", default="960x540")
    f.add_argument("--frames", type=int, default=48)
    f.add_argument("--fps", type=int, default=16)
    f.add_argument("--density", type=float, default=1.0)
    f.add_argument("--colors")
    f.add_argument("--seed", type=int, default=7)
    p = sub.add_parser("pattern", help="seamless pattern tile")
    p.add_argument("--kind", required=True, choices=PATTERN_KINDS)
    p.add_argument("--out", required=True)
    p.add_argument("--size", type=int, default=512)
    p.add_argument("--colors")
    p.add_argument("--bg")
    p.add_argument("--seed", type=int, default=5)
    t = sub.add_parser("texture", help="gold foil, marble, paper ...")
    t.add_argument("--kind", required=True, choices=TEXTURE_KINDS)
    t.add_argument("--out", required=True)
    t.add_argument("--size", default="1600x900")
    t.add_argument("--seed", type=int, default=3)
    g = sub.add_parser("gif", help="frames to a looping GIF")
    g.add_argument("frames", nargs="+")
    g.add_argument("--out", required=True)
    g.add_argument("--fps", type=float, default=8)
    g.add_argument("--pingpong", action="store_true")
    de = sub.add_parser("double", help="double exposure")
    de.add_argument("subject")
    de.add_argument("fill")
    de.add_argument("--out", required=True)
    de.add_argument("--amount", type=float, default=0.85)
    de.add_argument("--bg")
    md = sub.add_parser("mandala", help="ornament ring")
    md.add_argument("--out", required=True)
    md.add_argument("--color", default="C8922E")
    md.add_argument("--petals", type=int, default=16)
    md.add_argument("--rings", type=int, default=3)
    md.add_argument("--size", type=int, default=1400)


def run_cli(a):
    """Handle the subcommands added by add_cli; return True when one ran."""
    if a.cmd in ("fx", "pattern", "texture", "gif", "double", "mandala") and getattr(a, "out", None):
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    def wh(s):
        w, h = s.lower().split("x")
        return int(w), int(h)
    if a.cmd == "fx":
        print("fx ->", weather_gif(a.kind, a.out, wh(a.size), a.frames, a.fps, a.density,
                                    a.colors.split(",") if a.colors else None, a.seed))
    elif a.cmd == "pattern":
        print("pattern ->", pattern(a.kind, a.out, a.size, a.colors.split(",") if a.colors else None, a.bg, a.seed))
    elif a.cmd == "texture":
        print("texture ->", texture(a.kind, a.out, wh(a.size), a.seed))
    elif a.cmd == "gif":
        paths = []
        for f in a.frames:
            paths.extend(sorted(glob.glob(f)) or [f])
        print("gif ->", gif_from_frames(paths, a.out, a.fps, a.pingpong))
    elif a.cmd == "double":
        print("double exposure ->", double_exposure(a.subject, a.fill, a.out, a.amount, a.bg))
    elif a.cmd == "mandala":
        print("mandala ->", mandala(a.out, a.size, a.color.lstrip("#"), a.petals, a.rings))
    else:
        return False
    return True


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    add_cli(ap.add_subparsers(dest="cmd", required=True))
    run_cli(ap.parse_args())
