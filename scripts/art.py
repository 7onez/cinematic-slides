#!/usr/bin/env python3
"""Layered artwork for cinematic decks.

Procedural kits (no image API needed):
    python art.py kit --preset ink   --out art/ink   [--seed 7]
    python art.py kit --preset cyber --out art/cyber
    python art.py kit --preset edu   --out art/edu
    python art.py kit --preset heritage  --out art/heritage   # red silk, gold dust, drum rings
    python art.py kit --preset editorial --out art/editorial  # light, clean, dot grid
    python art.py kit --preset cyber --out art/brand --accent 22B36C --hot FF5A4E --bg 0B2E33,010A0E
Prop pack (doors, wipes, film strip, hazard tape, particle sprites, demo photo):
    python art.py props --out art/props [--accent 27E1F5 --lacquer 8E1218 --gold D4A24C]
Each kit writes transparent PNG layers (opaque ones as JPG) sized with overscan
for camera moves, plus kit.json: the layer boxes on the 1920x1080 grid and a
depth per layer (0 = far, 1 = screen plane, >1 = foreground).

Preview a camera position before writing the storyboard:
    python art.py preview art/ink/kit.json --zoom 1.9 --y 560 -o cam.png

Cut-outs for AI-generated or supplied images:
    python art.py cutout in.png out.png --mode flood   # flat background (any colour)
    python art.py cutout in.png out.png --mode ink     # ink/brush art on white paper
    python art.py cutout in.png out.png --mode glow    # light/neon art on black
    python art.py cutout in.png out.png --mode chroma --key 00ff00
    add --trim to crop to the visible pixels, --max 2400 to cap the long side.

9Slide additions (fx.py): animated GIF overlays, patterns, textures, frames -> GIF,
double exposure, ornament rings:
    python art.py fx --kind snow --out art/snow.gif      # rain leaves petals confetti hearts sparkle
                                                         # coins fireworks lightning bubbles
    python art.py pattern --kind memphis --out art/memphis.png
    python art.py texture --kind gold --out art/gold.jpg
    python art.py gif f1.png f2.png f3.png --out flip.gif --fps 8 [--pingpong]
    python art.py double cutout.png forest.jpg --out double.png
    python art.py mandala --out art/mandala.png --color C8922E

Tone and silhouettes:
    python art.py tone in.jpg out.png --mode gray|sepia|duotone|keep
        [--dark 1A1206 --light F2D24B] [--keep-hue 0 --hue-width 22] [--contrast 1.2 --grain 0.04]
        (keep = black and white except one colour: a red banner, a gold star)
    python art.py silhouette figure.png figure_white.png --color FFFFFF [--glow 24]
"""
import argparse
import json
import math
import os
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

try:
    from scipy import ndimage  # optional, speeds up flood cut-outs
except Exception:  # noqa: BLE001
    ndimage = None


# --------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------
def hexrgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def smooth_noise(w, h, cell, rng, stretch=(1, 1)):
    """Value noise in [0,1]; cell = feature size in px; stretch elongates features."""
    sw = max(2, int(w / (cell * stretch[0])) + 2)
    sh = max(2, int(h / (cell * stretch[1])) + 2)
    small = Image.fromarray((rng.random((sh, sw)) * 255).astype(np.uint8), "L")
    big = small.resize((w, h), Image.BICUBIC)
    return np.asarray(big, dtype=np.float32) / 255.0


def fractal(w, h, rng, cells=(400, 120, 40, 12), weights=(0.5, 0.25, 0.15, 0.1), stretch=(1, 1)):
    acc = np.zeros((h, w), np.float32)
    for c, wt in zip(cells, weights):
        acc += smooth_noise(w, h, c, rng, stretch) * wt
    return acc / sum(weights)


def rgba_from(color, alpha):
    h, w = alpha.shape
    out = np.zeros((h, w, 4), np.uint8)
    out[..., 0], out[..., 1], out[..., 2] = color
    out[..., 3] = np.clip(alpha * 255, 0, 255).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


def save(img, path):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    if path.lower().endswith(".jpg"):
        img.convert("RGB").save(path, quality=88, optimize=True, progressive=True)
    else:
        img.save(path, optimize=True)
    return path


def layer(kit, lid, src, box, depth, **extra):
    d = {"id": lid, "src": src, "box": [int(round(v)) for v in box], "depth": depth}
    d.update(extra)
    kit["layers"].append(d)


# --------------------------------------------------------------------------
# INK (thuy mac) kit
# --------------------------------------------------------------------------
def ridge_profile(w, rng, base, peaks, height, detail=0.08):
    x = np.arange(w, dtype=np.float32)
    y = np.zeros(w, np.float32)
    for _ in range(peaks):
        c = rng.uniform(-0.05, 1.05) * w
        sl = rng.uniform(0.05, 0.16) * w   # left slope width
        sr = rng.uniform(0.05, 0.16) * w
        a = rng.uniform(0.45, 1.0) * height
        s = np.where(x < c, sl, sr)
        y = np.maximum(y, a * np.exp(-np.abs((x - c) / s) ** 1.25))
    # craggy detail
    det = np.zeros(w, np.float32)
    for o in range(5):
        n = 6 * 2 ** o
        pts = rng.uniform(-1, 1, n + 2)
        det += np.interp(x, np.linspace(0, w, n + 2), pts) * (0.55 ** o)
    y += det * height * detail
    return base - y   # y coordinate of the ridge (smaller = higher)


def ink_mountain(w, h, rng, color, alpha_max, base, peaks, height, fade, rim=0.35, trees=0):
    r = ridge_profile(w, rng, base, peaks, height)
    yy = np.arange(h, dtype=np.float32)[:, None]
    dist = yy - r[None, :]
    inside = np.clip(dist + 1.0, 0, 1)
    body = np.exp(-np.clip(dist, 0, None) / fade)
    edge = rim * np.exp(-np.clip(dist, 0, None) / 7.0)
    tex = 0.72 + 0.28 * fractal(w, h, rng, cells=(160, 50, 14, 5), stretch=(0.5, 2.5))
    streak = 1 - 0.15 * smooth_noise(w, h, 18, rng, stretch=(10, 0.4))
    alpha = np.clip((0.18 + 0.82 * body) * alpha_max + edge, 0, 1) * inside * tex * streak
    img = rgba_from(color, alpha)
    if trees:
        img = add_pines(img, r, rng, color, trees, alpha_max)
    return img


def add_pines(img, ridge, rng, color, count, alpha_max):
    w, h = img.size
    over = Image.new("RGBA", (w * 2, h * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(over)
    a = int(255 * min(1, alpha_max + 0.05))
    for _ in range(count):
        x = int(rng.uniform(0.02, 0.98) * w)
        y0 = ridge[x] + rng.uniform(2, 10)
        th = rng.uniform(18, 46)
        X, Y = x * 2, y0 * 2
        d.line([(X, Y), (X, Y - th * 2)], fill=color + (a,), width=3)
        for k in range(5):
            yy = Y - th * 2 * (0.25 + 0.15 * k)
            ww = (5 - k) * rng.uniform(2.2, 3.2) * 2
            d.ellipse([X - ww, yy - 5, X + ww, yy + 5], fill=color + (a,))
    over = over.resize((w, h), Image.LANCZOS)
    return Image.alpha_composite(img, over)


def ink_paper(w, h, rng, base="F3EAD7"):
    c = np.array(hexrgb(base), np.float32)
    n = fractal(w, h, rng, cells=(500, 120, 30, 6)) - 0.5
    fib = smooth_noise(w, h, 3, rng, stretch=(14, 0.3)) - 0.5
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    vig = ((xx / w - 0.5) ** 2 + (yy / h - 0.5) ** 2)
    shade = 1 - 0.22 * vig - 0.03 * n - 0.015 * fib
    rgb = np.clip(c[None, None, :] * shade[..., None], 0, 255).astype(np.uint8)
    return Image.fromarray(rgb, "RGB")


def soft_blobs(w, h, rng, n, rmin, rmax, blur, color=(255, 255, 255), alpha=0.9, ybias=0.5):
    m = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(m)
    for _ in range(n):
        r = rng.uniform(rmin, rmax)
        cx = rng.uniform(r, w - r)
        cy = h * ybias + rng.uniform(-0.18, 0.18) * h
        d.ellipse([cx - r * 1.6, cy - r * 0.8, cx + r * 1.6, cy + r * 0.8], fill=255)
    m = m.filter(ImageFilter.GaussianBlur(blur))
    a = np.asarray(m, np.float32) / 255.0 * alpha
    return rgba_from(color, a)


def mist_band(w, h, rng, alpha=0.85):
    yy = np.arange(h, dtype=np.float32)[:, None] / h
    band = np.exp(-((yy - 0.5) / 0.22) ** 2)
    n = 0.45 + 0.55 * fractal(w, h, rng, cells=(380, 140, 50), stretch=(4, 1))
    return rgba_from((255, 255, 255), np.clip(band * n * alpha, 0, 1))


def disc(size, color, alpha=0.92, soft=3):
    m = Image.new("L", (size, size), 0)
    ImageDraw.Draw(m).ellipse([soft * 2, soft * 2, size - soft * 2, size - soft * 2], fill=int(255 * alpha))
    m = m.filter(ImageFilter.GaussianBlur(soft))
    return rgba_from(hexrgb(color), np.asarray(m, np.float32) / 255.0)


def plum_branch(w, h, rng, ink="2B2522", petals=("D9505F", "EC8E98", "F4B6BC")):
    S = 2
    img = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    tips = []
    col = hexrgb(ink) + (245,)

    def grow(x, y, ang, length, width, depth):
        if depth == 0 or length < 12:
            tips.append((x, y))
            return
        segs = 4
        for _ in range(segs):
            ang += rng.uniform(-0.35, 0.35)
            nx = x + math.cos(ang) * length / segs
            ny = y + math.sin(ang) * length / segs
            d.line([(x, y), (nx, ny)], fill=col, width=max(2, int(width)))
            d.ellipse([nx - width / 2, ny - width / 2, nx + width / 2, ny + width / 2], fill=col)
            x, y = nx, ny
            width *= 0.86
            if rng.random() < 0.3:
                tips.append((x, y))
        for k in range(rng.integers(2, 4)):
            grow(x, y, ang + rng.uniform(-0.9, 0.9), length * rng.uniform(0.55, 0.75),
                 width * 0.8, depth - 1)

    # enters from the top-right corner, reaching down-left
    grow(w * S * 1.02, -10, math.radians(155), w * S * 0.45, 26, 4)
    for (x, y) in tips:
        if rng.random() < 0.85:
            r = rng.uniform(9, 17) * S / 2
            c = hexrgb(petals[rng.integers(0, len(petals))])
            for k in range(5):
                a = k * 2 * math.pi / 5 + rng.uniform(0, 0.4)
                px, py = x + math.cos(a) * r * 0.9, y + math.sin(a) * r * 0.9
                d.ellipse([px - r * 0.75, py - r * 0.75, px + r * 0.75, py + r * 0.75], fill=c + (235,))
            d.ellipse([x - r * 0.35, y - r * 0.35, x + r * 0.35, y + r * 0.35], fill=(250, 220, 120, 255))
    return img.resize((w, h), Image.LANCZOS)


def scroll_paper(w, h, rng):
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    base = np.array(hexrgb("F7EEDC"), np.float32)
    edge = np.minimum(xx, w - 1 - xx) / w
    shade = 1 - 0.10 * np.exp(-edge / 0.04) - 0.04 * (fractal(w, h, rng, cells=(200, 60, 15)) - 0.5)
    rgb = np.clip(base[None, None] * shade[..., None], 0, 255).astype(np.uint8)
    img = Image.fromarray(rgb, "RGB").convert("RGBA")
    d = ImageDraw.Draw(img)
    red, gold = hexrgb("B23A2E"), hexrgb("B8893C")
    for m, col, wd in ((26, red, 4), (38, gold, 2)):
        d.rectangle([m, m, w - 1 - m, h - 1 - m], outline=col + (255,), width=wd)
    return img


def scroll_rod(w, h):
    xx = np.linspace(-1, 1, w, dtype=np.float32)
    light = 0.55 + 0.45 * np.cos(xx * math.pi / 2) ** 2
    wood = np.array(hexrgb("6A3F25"), np.float32)
    col = np.clip(wood[None, :] * light[:, None] * 1.25, 0, 255)
    rgb = np.repeat(col[None, :, :], h, axis=0).astype(np.uint8)
    img = Image.fromarray(rgb, "RGB").convert("RGBA")
    d = ImageDraw.Draw(img)
    cap = hexrgb("C9A050")
    ch = int(w * 0.9)
    for y0 in (0, h - ch):
        d.rounded_rectangle([0, y0, w - 1, y0 + ch], radius=w // 3, fill=cap + (255,))
        d.line([(w * 0.3, y0 + 4), (w * 0.3, y0 + ch - 4)], fill=(255, 236, 170, 200), width=max(2, w // 10))
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, w - 1, h - 1], radius=w // 3, fill=255)
    img.putalpha(mask)
    return img


def kit_ink(out, seed):
    rng = np.random.default_rng(seed)
    kit = {"preset": "ink", "layers": [], "props": {}}
    save(ink_paper(2400, 1350, rng), os.path.join(out, "paper.jpg"))
    layer(kit, "paper", "paper.jpg", (-240, -135, 2400, 1350), 0.05)
    save(disc(360, "B23A2E"), os.path.join(out, "sun.png"))
    layer(kit, "sun", "sun.png", (1290, 150, 230, 230), 0.12)
    save(ink_mountain(2600, 760, rng, hexrgb("6F8088"), 0.45, 470, 9, 400, 150, rim=0.2),
         os.path.join(out, "far.png"))
    layer(kit, "far", "far.png", (-340, 250, 2600, 760), 0.25)
    save(soft_blobs(1000, 320, rng, 7, 40, 90, 22, alpha=0.95), os.path.join(out, "cloud_a.png"))
    layer(kit, "cloud_a", "cloud_a.png", (80, 300, 760, 243), 0.35)
    save(mist_band(2600, 520, rng), os.path.join(out, "mist.png"))
    layer(kit, "mist", "mist.png", (-340, 520, 2600, 520), 0.45)
    save(ink_mountain(2600, 700, rng, hexrgb("3B4A50"), 0.75, 420, 7, 360, 120, rim=0.32),
         os.path.join(out, "mid.png"))
    layer(kit, "mid", "mid.png", (-340, 440, 2600, 700), 0.6)
    save(soft_blobs(900, 300, rng, 6, 35, 80, 20, alpha=0.9), os.path.join(out, "cloud_b.png"))
    layer(kit, "cloud_b", "cloud_b.png", (1180, 560, 620, 207), 0.7)
    save(ink_mountain(2800, 560, rng, hexrgb("1F2A2E"), 0.92, 330, 6, 220, 90, rim=0.4, trees=55),
         os.path.join(out, "near.png"))
    layer(kit, "near", "near.png", (-440, 700, 2800, 560), 1.0)
    save(plum_branch(1100, 900, rng), os.path.join(out, "branch.png"))
    layer(kit, "branch", "branch.png", (1300, -40, 700, 573), 1.35)
    save(scroll_paper(1500, 720, rng), os.path.join(out, "scroll_paper.png"))
    save(scroll_rod(64, 800), os.path.join(out, "scroll_rod.png"))
    kit["props"] = {"scroll_paper": {"src": "scroll_paper.png", "size": [1500, 720]},
                    "scroll_rod": {"src": "scroll_rod.png", "size": [64, 800]},
                    "branch": {"src": "branch.png", "size": [1100, 900]},
                    "sun": {"src": "sun.png", "size": [360, 360]}}
    return kit


# --------------------------------------------------------------------------
# CYBER kit
# --------------------------------------------------------------------------
def radial_bg(w, h, rng, inner, outer, cx=0.5, cy=0.35):
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    r = np.sqrt(((xx / w - cx) * 1.4) ** 2 + (yy / h - cy) ** 2)
    t = np.clip(r / 0.85, 0, 1)[..., None]
    a, b = np.array(hexrgb(inner), np.float32), np.array(hexrgb(outer), np.float32)
    rgb = a * (1 - t) + b * t
    rgb += (fractal(w, h, rng, cells=(300, 60, 8))[..., None] - 0.5) * 10
    return Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), "RGB")


def glow(img, radius, strength=1.0):
    """Add a blurred copy under img for a neon glow."""
    blur = img.filter(ImageFilter.GaussianBlur(radius))
    if strength != 1.0:
        a = np.asarray(blur, np.float32)
        a[..., 3] = np.clip(a[..., 3] * strength, 0, 255)
        blur = Image.fromarray(a.astype(np.uint8), "RGBA")
    return Image.alpha_composite(blur, img)


def perspective_grid(w, h, color, lines_v=34, lines_h=16):
    S = 2
    img = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c = hexrgb(color)
    vx, vy = w * S / 2, 0
    for i in range(lines_v + 1):
        bx = (i / lines_v - 0.5) * w * S * 3 + w * S / 2
        d.line([(vx, vy), (bx, h * S)], fill=c + (210,), width=3 * S)
    for k in range(1, lines_h + 1):
        t = (k / lines_h) ** 2.2
        y = t * h * S
        d.line([(0, y), (w * S, y)], fill=c + (int(90 + 165 * t),), width=3 * S)
    img = img.resize((w, h), Image.LANCZOS)
    a = np.asarray(img, np.float32)
    fade = np.clip((np.arange(h, dtype=np.float32) / h)[:, None] * 1.6, 0, 1) ** 0.6
    a[..., 3] *= fade
    return glow(Image.fromarray(a.astype(np.uint8), "RGBA"), 6, 1.4)


def network(w, h, rng, color, accent, n=110):
    S = 2
    img = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    pts = np.column_stack([rng.uniform(0, w * S, n), rng.uniform(0, h * S, n)])
    c, ac = hexrgb(color), hexrgb(accent)
    for i, p in enumerate(pts):
        dist = np.hypot(*(pts - p).T)
        for j in np.argsort(dist)[1:4]:
            if dist[j] < w * S * 0.16:
                d.line([tuple(p), tuple(pts[j])], fill=c + (130,), width=2 * S)
    for i, p in enumerate(pts):
        r = rng.uniform(2, 6) * S
        col = ac if rng.random() < 0.12 else c
        d.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=col + (230,))
    img = img.resize((w, h), Image.LANCZOS)
    return glow(img, 5, 1.6)


def particles(w, h, rng, colors, n=420):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for _ in range(n):
        x, y = rng.uniform(0, w), rng.uniform(0, h)
        r = rng.choice([1, 1, 1.5, 2, 2.5])
        c = hexrgb(colors[rng.integers(0, len(colors))])
        d.ellipse([x - r, y - r, x + r, y + r], fill=c + (int(rng.uniform(80, 230)),))
    bok = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    db = ImageDraw.Draw(bok)
    for _ in range(26):
        x, y, r = rng.uniform(0, w), rng.uniform(0, h), rng.uniform(12, 40)
        c = hexrgb(colors[rng.integers(0, len(colors))])
        db.ellipse([x - r, y - r, x + r, y + r], fill=c + (34,))
    bok = bok.filter(ImageFilter.GaussianBlur(4))
    return Image.alpha_composite(bok, glow(img, 3, 1.2))


def hud_ring(size, color, accent):
    S = 2
    W = size * S
    img = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c, ac = hexrgb(color), hexrgb(accent)
    cx = W / 2
    for r, wd, a, dash in ((0.47, 3, 200, None), (0.42, 10, 120, (14, 6)), (0.36, 2, 160, None),
                           (0.31, 6, 200, (40, 25)), (0.22, 2, 120, (4, 4))):
        R = r * W
        if dash is None:
            d.ellipse([cx - R, cx - R, cx + R, cx + R], outline=c + (a,), width=wd * S)
        else:
            on, off = dash
            ang = 0
            while ang < 360:
                d.arc([cx - R, cx - R, cx + R, cx + R], ang, ang + on, fill=c + (a,), width=wd * S)
                ang += on + off
    for k in range(72):
        a = math.radians(k * 5)
        r1, r2 = 0.47 * W, (0.5 if k % 6 == 0 else 0.485) * W
        d.line([(cx + math.cos(a) * r1, cx + math.sin(a) * r1),
                (cx + math.cos(a) * r2, cx + math.sin(a) * r2)], fill=c + (170,), width=2 * S)
    d.arc([cx - 0.42 * W, cx - 0.42 * W, cx + 0.42 * W, cx + 0.42 * W], 200, 250, fill=ac + (255,), width=12 * S)
    img = img.resize((size, size), Image.LANCZOS)
    return glow(img, 6, 1.5)


CYBER_DEFAULT = {"bg": ("0B1F3A", "04070F"), "accent": "27E1F5", "hot": "FF3D8B", "spark": "9DFF5C"}


def kit_cyber(out, seed, pal=None):
    """Dark network scene. pal overrides colours for a brand: bg (inner, outer),
    accent (lines, grid, ring), hot (orb + accent nodes), spark (extra particles)."""
    P = dict(CYBER_DEFAULT, **(pal or {}))
    acc, hot, spark = P["accent"], P["hot"], P["spark"]
    rng = np.random.default_rng(seed)
    kit = {"preset": "cyber", "layers": [], "props": {}}
    save(radial_bg(2400, 1350, rng, P["bg"][0], P["bg"][1]), os.path.join(out, "bg.jpg"))
    layer(kit, "bg", "bg.jpg", (-240, -135, 2400, 1350), 0.05)
    save(disc(1200, hot, alpha=0.55, soft=90), os.path.join(out, "orb_magenta.png"))
    layer(kit, "orb_magenta", "orb_magenta.png", (-300, -380, 1100, 1100), 0.15)
    save(disc(1200, acc, alpha=0.40, soft=90), os.path.join(out, "orb_cyan.png"))
    layer(kit, "orb_cyan", "orb_cyan.png", (1150, 250, 1100, 1100), 0.2)
    save(network(2400, 1350, rng, acc, hot), os.path.join(out, "network.png"))
    layer(kit, "network", "network.png", (-240, -135, 2400, 1350), 0.4)
    save(perspective_grid(2600, 620, acc), os.path.join(out, "grid.png"))
    layer(kit, "grid", "grid.png", (-340, 640, 2600, 620), 0.9)
    save(particles(2400, 1350, rng, [acc, spark, "FFFFFF", hot]), os.path.join(out, "particles.png"))
    layer(kit, "particles", "particles.png", (-240, -135, 2400, 1350), 1.2)
    save(hud_ring(1000, acc, hot), os.path.join(out, "hud_ring.png"))
    kit["props"] = {"hud_ring": {"src": "hud_ring.png", "size": [1000, 1000]}}
    return kit


# --------------------------------------------------------------------------
# EDU kit
# --------------------------------------------------------------------------
def vgrad(w, h, top, bottom):
    t = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
    a, b = np.array(hexrgb(top), np.float32), np.array(hexrgb(bottom), np.float32)
    rgb = np.broadcast_to(a * (1 - t) + b * t, (h, w, 3))
    return Image.fromarray(rgb.astype(np.uint8), "RGB")


def hills(w, h, rng, color, rim, base, amp, waves=3):
    x = np.linspace(0, 1, w, dtype=np.float32)
    y = np.full(w, base, np.float32)
    for k in range(waves):
        y -= amp * rng.uniform(0.4, 1.0) * np.sin(x * math.pi * rng.uniform(1.5, 4.5) + rng.uniform(0, 6))
    yy = np.arange(h, dtype=np.float32)[:, None]
    dist = yy - y[None, :]
    alpha = np.clip(dist + 1, 0, 1)
    col = np.array(hexrgb(color), np.float32)
    rimc = np.array(hexrgb(rim), np.float32)
    t = np.clip(np.exp(-np.clip(dist, 0, None) / 10.0), 0, 1)[..., None] * 0.6
    rgb = col * (1 - t) + rimc * t
    out = np.dstack([np.clip(rgb, 0, 255), alpha[..., None] * 255]).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


def cartoon_cloud(w, h, rng):
    S = 2
    img = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    shadow = (208, 228, 245, 255)
    base_y = h * S * 0.72
    circles = [(w * S * x, base_y - h * S * yv, h * S * r) for x, yv, r in
               ((0.22, 0.12, 0.26), (0.42, 0.30, 0.36), (0.62, 0.24, 0.32), (0.78, 0.10, 0.22))]
    for (cx, cy, r) in circles:
        d.ellipse([cx - r, cy - r + 10 * S, cx + r, cy + r + 10 * S], fill=shadow)
    d.rounded_rectangle([w * S * 0.1, base_y - h * S * 0.18, w * S * 0.92, base_y + 10 * S], radius=int(h * S * 0.18), fill=shadow)
    for (cx, cy, r) in circles:
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 255, 255, 255))
    d.rounded_rectangle([w * S * 0.1, base_y - h * S * 0.22, w * S * 0.92, base_y], radius=int(h * S * 0.18), fill=(255, 255, 255, 255))
    return img.resize((w, h), Image.LANCZOS)


def sunburst(size, color="FFD43B", ray="FFB703"):
    S = 2
    W = size * S
    img = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx = W / 2
    for k in range(12):
        a = math.radians(k * 30)
        r1, r2, hw = W * 0.30, W * 0.47, W * 0.035
        pts = []
        for rr, s in ((r1, -1), (r2, -1), (r2, 1), (r1, 1)):
            pa = a + s * hw / rr
            pts.append((cx + math.cos(pa) * rr, cx + math.sin(pa) * rr))
        d.polygon(pts, fill=hexrgb(ray) + (255,))
    R = W * 0.26
    d.ellipse([cx - R, cx - R, cx + R, cx + R], fill=hexrgb(color) + (255,))
    return img.resize((size, size), Image.LANCZOS)


def confetti(w, h, rng, colors, n=70):
    S = 2
    img = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for _ in range(n):
        x, y = rng.uniform(0, w * S), rng.uniform(0, h * S)
        if 0.3 * w * S < x < 0.7 * w * S and 0.25 * h * S < y < 0.75 * h * S:
            continue  # keep the middle clear for content
        c = hexrgb(colors[rng.integers(0, len(colors))]) + (230,)
        s = rng.uniform(6, 14) * S
        k = rng.integers(0, 3)
        if k == 0:
            d.ellipse([x - s, y - s, x + s, y + s], fill=c)
        elif k == 1:
            d.rounded_rectangle([x - s * 1.4, y - s * 0.5, x + s * 1.4, y + s * 0.5], radius=int(s * 0.5), fill=c)
        else:
            d.polygon([(x, y - s * 1.2), (x + s, y + s * 0.8), (x - s, y + s * 0.8)], fill=c)
    return img.resize((w, h), Image.LANCZOS)


def kit_edu(out, seed):
    rng = np.random.default_rng(seed)
    kit = {"preset": "edu", "layers": [], "props": {}}
    save(vgrad(2400, 1350, "BFE6FF", "FFF8EC"), os.path.join(out, "bg.jpg"))
    layer(kit, "bg", "bg.jpg", (-240, -135, 2400, 1350), 0.05)
    save(sunburst(600), os.path.join(out, "sun.png"))
    layer(kit, "sun", "sun.png", (1440, 60, 330, 330), 0.15)
    save(cartoon_cloud(700, 300, rng), os.path.join(out, "cloud_a.png"))
    layer(kit, "cloud_a", "cloud_a.png", (160, 120, 420, 180), 0.3)
    save(cartoon_cloud(600, 260, rng), os.path.join(out, "cloud_b.png"))
    layer(kit, "cloud_b", "cloud_b.png", (1080, 250, 300, 130), 0.35)
    save(hills(2600, 600, rng, "A8DDA9", "8FCB91", 260, 70), os.path.join(out, "hills_far.png"))
    layer(kit, "hills_far", "hills_far.png", (-340, 600, 2600, 600), 0.5)
    save(hills(2800, 500, rng, "7CC47F", "4E9A55", 240, 60), os.path.join(out, "hills_near.png"))
    layer(kit, "hills_near", "hills_near.png", (-440, 760, 2800, 500), 1.0)
    save(confetti(2000, 1125, rng, ["FF9F43", "2E86DE", "FF6B9A", "FFD43B", "8E6CF0", "2FB36B"]),
         os.path.join(out, "confetti.png"))
    layer(kit, "confetti", "confetti.png", (-40, -22, 2000, 1125), 1.25)
    kit["props"] = {"sun": {"src": "sun.png", "size": [600, 600]},
                    "cloud_a": {"src": "cloud_a.png", "size": [700, 300]}}
    return kit



# --------------------------------------------------------------------------
# HERITAGE kit (red silk, gold dust, drum rings: history, culture, ceremonies)
# --------------------------------------------------------------------------
def silk_ribbons(w, h, rng, colors=("B71C1C", "8E1218", "D83A34"), n=3, amp=0.12):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    xs = np.linspace(0, w, 400)
    for k in range(n):
        c = hexrgb(colors[k % len(colors)])
        ph, fr = rng.uniform(0, 6.28), rng.uniform(1.1, 1.8)
        base = h * (0.55 + 0.12 * k)
        top = base + np.sin(xs / w * 6.28 * fr + ph) * h * amp
        thick = h * (0.20 + 0.05 * k) * (0.75 + 0.25 * np.sin(xs / w * 6.28 * 0.7 + ph * 2))
        poly = list(zip(xs, top)) + list(zip(xs[::-1], (top + thick)[::-1]))
        m = Image.new("L", (w, h), 0)
        ImageDraw.Draw(m).polygon(poly, fill=255)
        m = m.filter(ImageFilter.GaussianBlur(2))
        # sheen: brighter along the top edge of each ribbon
        yy = np.arange(h, dtype=np.float32)[:, None]
        sheen = np.clip(1 - np.abs(yy - np.interp(np.arange(w), xs, top)[None, :] - thick.mean() * 0.25)
                        / (thick.mean() * 0.6), 0, 1)
        rgb = np.array(c, np.float32)[None, None, :] * (0.75 + 0.45 * sheen[..., None])
        a = np.asarray(m, np.float32) / 255.0 * 0.92
        lay = np.dstack([np.clip(rgb, 0, 255), a[..., None] * 255]).astype(np.uint8)
        img = Image.alpha_composite(img, Image.fromarray(lay, "RGBA"))
    return img


def drum_rings(size, color="D4A24C"):
    """Concentric bronze-drum style rings with a sun star (generic motif)."""
    S = 2
    W = size * S
    img = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c = hexrgb(color)
    cx = W / 2
    for r, wd, a in ((0.49, 6, 230), (0.45, 2, 160), (0.40, 10, 120), (0.33, 2, 170), (0.27, 6, 140),
                     (0.20, 2, 170), (0.14, 3, 200)):
        R = r * W
        d.ellipse([cx - R, cx - R, cx + R, cx + R], outline=c + (a,), width=wd * S)
    for k in range(48):                      # tick band
        ang = math.radians(k * 7.5)
        r1, r2 = 0.41 * W, 0.445 * W
        d.line([(cx + math.cos(ang) * r1, cx + math.sin(ang) * r1),
                (cx + math.cos(ang) * r2, cx + math.sin(ang) * r2)], fill=c + (150,), width=2 * S)
    pts = []
    for k in range(28):                      # star
        ang = math.radians(k * 360 / 28 - 90)
        r = (0.13 if k % 2 == 0 else 0.05) * W
        pts.append((cx + math.cos(ang) * r, cx + math.sin(ang) * r))
    d.polygon(pts, fill=c + (230,))
    img = img.resize((size, size), Image.LANCZOS)
    return glow(img, 4, 0.8)


def gold_dust(w, h, rng, n=500, color="F1CF84"):
    return particles(w, h, rng, [color, "FFFFFF", "D4A24C"], n=n)


def kit_heritage(out, seed):
    rng = np.random.default_rng(seed)
    kit = {"preset": "heritage", "layers": [], "props": {}}
    save(ink_paper(2400, 1350, rng, base="F4E8CF"), os.path.join(out, "bg.jpg"))
    layer(kit, "bg", "bg.jpg", (-240, -135, 2400, 1350), 0.05)
    save(drum_rings(1400), os.path.join(out, "drum.png"))
    layer(kit, "drum", "drum.png", (1180, -260, 1100, 1100), 0.15, opacity=0.35)
    save(soft_blobs(2400, 900, rng, 9, 110, 230, 40, color=(255, 255, 255), alpha=0.7),
         os.path.join(out, "mist.png"))
    layer(kit, "mist", "mist.png", (-240, 160, 2400, 900), 0.45)
    save(silk_ribbons(2800, 900, rng), os.path.join(out, "silk.png"))
    layer(kit, "silk", "silk.png", (-440, 500, 2800, 900), 1.0)
    save(gold_dust(2400, 1350, rng), os.path.join(out, "dust.png"))
    layer(kit, "dust", "dust.png", (-240, -135, 2400, 1350), 1.2)
    kit["props"] = {"drum": {"src": "drum.png", "size": [1400, 1400]}}
    return kit


# --------------------------------------------------------------------------
# EDITORIAL kit (clean, light: business, thesis, reports)
# --------------------------------------------------------------------------
def dot_grid(w, h, color="13294B", step=48, r=2.6, alpha=0.28):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c = hexrgb(color) + (int(255 * alpha),)
    for y in range(step // 2, h, step):
        for x in range(step // 2, w, step):
            d.ellipse([x - r, y - r, x + r, y + r], fill=c)
    return img


def kit_editorial(out, seed):
    kit = {"preset": "editorial", "layers": [], "props": {}}
    save(vgrad(2400, 1350, "F7F8FB", "E9EEF7"), os.path.join(out, "bg.jpg"))
    layer(kit, "bg", "bg.jpg", (-240, -135, 2400, 1350), 0.05)
    save(disc(1200, "2563EB", alpha=0.30, soft=110), os.path.join(out, "blob_a.png"))
    layer(kit, "blob_a", "blob_a.png", (1250, -420, 1100, 1100), 0.15)
    save(disc(1200, "14B8A6", alpha=0.26, soft=110), os.path.join(out, "blob_b.png"))
    layer(kit, "blob_b", "blob_b.png", (-420, 520, 1100, 1100), 0.2)
    save(dot_grid(2400, 1350), os.path.join(out, "dots.png"))
    layer(kit, "dots", "dots.png", (-240, -135, 2400, 1350), 0.6)
    return kit


# --------------------------------------------------------------------------
# PROPS pack: doors, wipes, film strip, hazard tape, particles, demo photo
# --------------------------------------------------------------------------
def door_lacquer(w=960, h=1080, side="l", base="8E1218", gold="D4A24C"):
    """One leaf of an ornate lacquer double door (generic pattern)."""
    img = Image.new("RGBA", (w, h), hexrgb(base) + (255,))
    a = np.asarray(img, np.float32)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    shade = 0.82 + 0.18 * np.sin(xx / w * math.pi)
    a[..., :3] *= shade[..., None]
    img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")
    d = ImageDraw.Draw(img)
    g = hexrgb(gold)
    m = 46
    d.rectangle([m, m, w - m, h - m], outline=g + (255,), width=10)
    d.rectangle([m + 26, m + 26, w - m - 26, h - m - 26], outline=g + (170,), width=3)
    for k in range(3):                                   # panels
        y0 = m + 60 + k * (h - 2 * m - 120) / 3
        y1 = y0 + (h - 2 * m - 120) / 3 - 30
        d.rounded_rectangle([m + 70, y0, w - m - 70, y1], radius=26, outline=g + (220,), width=5)
        cx, cy = w / 2, (y0 + y1) / 2
        for r in (70, 48, 26):
            d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=g + (200,), width=4)
    edge = w - 18 if side == "l" else 0                  # meeting edge with a gold seam
    d.rectangle([edge, 0, edge + 18, h], fill=g + (255,))
    ring_x = w - 90 if side == "l" else 90               # door ring
    d.ellipse([ring_x - 44, h / 2 - 44, ring_x + 44, h / 2 + 44], outline=g + (255,), width=10)
    return img


def door_tech(w=960, h=1080, side="l", base="0D1A30", accent="27E1F5"):
    """One leaf of a sci-fi blast door with a glowing seam."""
    a = np.zeros((h, w, 4), np.float32)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    c = np.array(hexrgb(base), np.float32)
    shade = 0.85 + 0.25 * (yy / h) * 0.5 + 0.1 * np.sin(yy / 22.0)
    a[..., :3] = c[None, None, :] * shade[..., None]
    a[..., 3] = 255
    img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")
    d = ImageDraw.Draw(img)
    ac = hexrgb(accent)
    for k in range(6):                                   # panel lines + chevrons
        y = 120 + k * 150
        d.line([(60, y), (w - 60, y)], fill=(255, 255, 255, 30), width=3)
    for k in range(5):
        y = 220 + k * 150
        x0 = w - 260 if side == "l" else 60
        d.polygon([(x0, y), (x0 + 200, y), (x0 + 140, y + 60), (x0 - 60, y + 60)],
                  fill=(255, 180, 32, 140))
    edge = w - 10 if side == "l" else 0
    seam = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(seam).rectangle([edge, 0, edge + 10, h], fill=ac + (255,))
    img = Image.alpha_composite(img, glow(seam, 18, 2.0))
    return img


def brush_wipe(w=2600, h=1500, color="111111", rng=None):
    """Big dry-brush blob that covers the slide when centred (for ink wipes)."""
    rng = rng or np.random.default_rng(3)
    m = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(m)
    for k in range(70):
        y = rng.uniform(0.05, 0.95) * h
        x0, x1 = rng.uniform(-0.1, 0.25) * w, rng.uniform(0.75, 1.1) * w
        t = rng.uniform(40, 140)
        d.line([(x0, y), (x1, y + rng.uniform(-60, 60))], fill=255, width=int(t))
    m = m.filter(ImageFilter.GaussianBlur(3))
    n = fractal(w, h, rng, cells=(60, 20, 6), stretch=(8, 1))
    a = np.asarray(m, np.float32) / 255.0 * np.clip(0.75 + 0.5 * n, 0, 1)
    return rgba_from(hexrgb(color), np.clip(a * 1.15, 0, 1))


def cloud_wipe(w=2600, h=1500, color=(255, 255, 255), rng=None):
    rng = rng or np.random.default_rng(5)
    img = soft_blobs(w, h, rng, 26, 200, 420, 60, color=color, alpha=1.0, ybias=0.5)
    a = np.asarray(img, np.float32)
    a[..., 3] = np.clip(a[..., 3] * 1.6, 0, 255)
    return Image.fromarray(a.astype(np.uint8), "RGBA")


def torn_sheet(w=1920, h=1080, base="F3EAD7", rng=None):
    """Full-slide paper sheet whose right edge is torn (slide it away to reveal)."""
    rng = rng or np.random.default_rng(9)
    paper = ink_paper(w, h, rng, base=base).convert("RGBA")
    edge = w - 60 + np.cumsum(rng.normal(0, 3.2, h)).clip(-40, 40)
    xx = np.arange(w, dtype=np.float32)[None, :]
    a = (xx < edge[:, None]).astype(np.float32)
    rim = ((xx >= edge[:, None] - 10) & (xx < edge[:, None])).astype(np.float32)
    arr = np.asarray(paper, np.float32)
    arr[..., :3] = arr[..., :3] * (1 - 0.06 * rim[..., None]) + 255 * 0.06 * rim[..., None]
    arr[..., 3] = a * 255
    return Image.fromarray(arr.astype(np.uint8), "RGBA")


def film_strip(w=2600, h=300, frames=8):
    """Black film strip with sprocket holes and transparent frame windows."""
    img = Image.new("RGBA", (w, h), (12, 12, 14, 255))
    d = ImageDraw.Draw(img)
    for x in range(14, w, 44):
        d.rounded_rectangle([x, 14, x + 24, 40], radius=5, fill=(0, 0, 0, 0))
        d.rounded_rectangle([x, h - 40, x + 24, h - 14], radius=5, fill=(0, 0, 0, 0))
    fw = w / frames
    for k in range(frames):
        d.rectangle([k * fw + 14, 58, (k + 1) * fw - 14, h - 58], fill=(0, 0, 0, 0))
    return img


def hazard_tape(w=2400, h=120, a="FFC400", b="111111"):
    img = Image.new("RGBA", (w, h), hexrgb(a) + (255,))
    d = ImageDraw.Draw(img)
    for x in range(-h, w + h, 90):
        d.polygon([(x, 0), (x + 45, 0), (x + 45 - h, h), (x - h, h)], fill=hexrgb(b) + (255,))
    return img


def petal(size=160, color="F4B6BC", edge="D9505F"):
    S = 4
    W = size * S
    m = Image.new("L", (W, W), 0)
    d = ImageDraw.Draw(m)
    d.ellipse([W * 0.2, W * 0.06, W * 0.8, W * 0.94], fill=255)
    d.polygon([(W * 0.5, W * 0.22), (W * 0.38, W * 0.0), (W * 0.62, W * 0.0)], fill=0)   # notch
    m = m.resize((size, size), Image.LANCZOS)
    yy = np.linspace(0, 1, size, dtype=np.float32)[:, None, None]
    c1, c2 = np.array(hexrgb(color), np.float32), np.array(hexrgb(edge), np.float32)
    rgb = np.broadcast_to(c1 * (1 - 0.35 * yy) + c2 * 0.35 * yy, (size, size, 3))
    return Image.fromarray(np.dstack([rgb, np.asarray(m)]).astype(np.uint8), "RGBA")


def leaf(size=160, color="4E9A55", vein="A8DDA9"):
    S = 4
    W = size * S
    m = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    d = ImageDraw.Draw(m)
    pts = [(W * 0.5 + math.sin(t) * W * 0.28 * math.sin(t / 2) * 1.6, W * (0.08 + 0.84 * t / math.pi))
           for t in np.linspace(0, math.pi, 60)]
    pts2 = [(W - x, y) for x, y in pts[::-1]]
    d.polygon(pts + pts2, fill=hexrgb(color) + (255,))
    d.line([(W * 0.5, W * 0.1), (W * 0.5, W * 0.92)], fill=hexrgb(vein) + (200,), width=3 * S)
    return m.resize((size, size), Image.LANCZOS)


def spark(size=96, color="FFFFFF"):
    im = glow(disc(size, color, alpha=1.0, soft=size // 6), size // 6, 1.6).convert("RGBA")
    # fade to fully transparent before the edge, or the sprite shows as a square on colour
    yy, xx = np.mgrid[0:size, 0:size]
    r = np.hypot(xx - (size - 1) / 2, yy - (size - 1) / 2) / (size / 2)
    a = np.asarray(im).astype(np.float64)
    a[..., 3] *= np.clip((1.0 - r) / 0.25, 0.0, 1.0)
    return Image.fromarray(a.astype(np.uint8), "RGBA")


PHOTO_MOODS = {   # sky top, sky bottom, sun, four ridge colours (far -> near)
    "dusk": ("1B2A4A", "F29B4B", "FFE3A3", ("6B4A6E", "4A3657", "2E2440", "1A1528")),
    "dawn": ("2D5F73", "F7B7A3", "FFF1D6", ("7E8FA6", "5B6E87", "3D4D66", "232F45")),
    "night": ("070B1F", "3B2A6B", "E9ECFF", ("2C2552", "201B40", "16122E", "0B0919")),
    "day": ("4BA3E3", "CFEFFF", "FFFDF0", ("7FA88E", "5C8A70", "3F6B53", "264A37")),
}


def dusk_photo(w=2400, h=1350, seed=11, mood="dusk"):
    """Demo 'photo' (sun over layered mountains) for window, strip, wheel and polaroid recipes.
    mood: dusk | dawn | night | day."""
    rng = np.random.default_rng(seed)
    top, bottom, sun_c, ridges = PHOTO_MOODS[mood]
    sky = vgrad(w, h, top, bottom).convert("RGBA")
    sun = disc(520 if mood != "night" else 300, sun_c, alpha=0.95, soft=40)
    sky.alpha_composite(sun, (int(w * (0.58 if seed % 2 else 0.18)), int(h * (0.42 if mood != "night" else 0.16))))
    for k, (c, base, amp) in enumerate(zip(ridges, (0.62, 0.72, 0.82, 0.92), (0.12, 0.10, 0.08, 0.05))):
        prof = ridge_profile(w, rng, base * h, 6 + k * 2, amp * h)
        m = Image.new("L", (w, h), 0)
        ImageDraw.Draw(m).polygon([(0, h)] + [(x, prof[x]) for x in range(0, w, 4)] + [(w, h)], fill=255)
        lay = rgba_from(hexrgb(c), np.asarray(m, np.float32) / 255.0)
        sky = Image.alpha_composite(sky, lay)
    return sky.convert("RGB")


def make_props(out, seed=7, accent="27E1F5", lacquer="8E1218", gold="D4A24C"):
    rng = np.random.default_rng(seed)
    os.makedirs(out, exist_ok=True)
    items = {}

    def put(name, img, note):
        fn = name + (".jpg" if img.mode == "RGB" else ".png")
        save(img, os.path.join(out, fn))
        items[name] = {"src": fn, "size": list(img.size), "use": note}
    put("door_lacquer_l", door_lacquer(side="l", base=lacquer, gold=gold), "left leaf, box [0,0,960,1080]")
    put("door_lacquer_r", door_lacquer(side="r", base=lacquer, gold=gold), "right leaf, box [960,0,960,1080]")
    put("door_tech_l", door_tech(side="l", accent=accent), "left leaf, box [0,0,960,1080]")
    put("door_tech_r", door_tech(side="r", accent=accent), "right leaf, box [960,0,960,1080]")
    put("brush_wipe", brush_wipe(rng=rng), "ink wipe: off-slide -> centred [-340,-210,2600,1500] -> off-slide")
    put("cloud_wipe", cloud_wipe(rng=rng), "cloud wipe, same moves as brush_wipe")
    put("torn_sheet", torn_sheet(rng=rng), "cover sheet; slide it left to tear-reveal")
    put("film_strip", film_strip(), "8 transparent frames; put photos under it")
    put("hazard_tape", hazard_tape(), "warning tape band; rotate -8..8 deg")
    put("petal", petal(), "particle sprite")
    put("leaf", leaf(), "particle sprite")
    put("spark", spark(), "particle sprite (glow)")
    put("photo_dusk", dusk_photo(seed=seed), "demo photo for windows/strips")
    for i, mood in enumerate(("dawn", "night", "day"), 2):
        put("photo_%s" % mood, dusk_photo(seed=seed + i, mood=mood), "demo photo (%s)" % mood)
    with open(os.path.join(out, "props.json"), "w", encoding="utf-8") as f:
        json.dump(items, f, indent=1)
    return items


KITS = {"ink": kit_ink, "cyber": kit_cyber, "edu": kit_edu, "heritage": kit_heritage,
        "editorial": kit_editorial}


def preview(kit_path, out, zoom=1.0, x=960.0, y=540.0, width=960):
    """Composite a kit as the camera sees it (same parallax maths as build_deck)."""
    with open(kit_path, encoding="utf-8") as f:
        kit = json.load(f)
    base = os.path.dirname(kit_path)
    can = Image.new("RGBA", (1920, 1080), (0, 0, 0, 255))
    for L in kit["layers"]:
        d = L.get("depth", 1.0)
        zd = max(0.05, 1 + (zoom - 1) * d)
        ox, oy = (x - 960) * d, (y - 540) * d
        bx, by, bw, bh = L["box"]
        nx, ny = (bx - 960 - ox) * zd + 960, (by - 540 - oy) * zd + 540
        im = Image.open(os.path.join(base, L["src"])).convert("RGBA").resize(
            (max(1, int(bw * zd)), max(1, int(bh * zd))))
        # crop to the canvas, then alpha-composite (paste() with a mask darkens soft edges)
        x0, y0 = int(nx), int(ny)
        cx0, cy0 = max(0, -x0), max(0, -y0)
        cx1, cy1 = min(im.width, 1920 - x0), min(im.height, 1080 - y0)
        if cx1 > cx0 and cy1 > cy0:
            can.alpha_composite(im.crop((cx0, cy0, cx1, cy1)), (x0 + cx0, y0 + cy0))
    can = can.convert("RGB")
    can.thumbnail((width, width))
    can.save(out)
    return out


# --------------------------------------------------------------------------
# cut-outs
# --------------------------------------------------------------------------
def _unblend(rgb, alpha, bg):
    a = np.clip(alpha, 1e-3, 1)[..., None]
    return np.clip((rgb - (1 - a) * bg[None, None, :]) / a, 0, 255)


def cutout(src, dst, mode="flood", tol=28.0, key="00ff00", feather=1.2, gamma=1.0, trim=False, maxside=None):
    im = Image.open(src).convert("RGB")
    if maxside and max(im.size) > maxside:
        im.thumbnail((maxside, maxside), Image.LANCZOS)
    rgb = np.asarray(im, np.float32)
    if mode == "ink":
        lum = rgb @ np.array([0.299, 0.587, 0.114], np.float32)
        paper = np.percentile(lum, 97)
        alpha = np.clip((paper - lum) / max(paper - 20, 1), 0, 1) ** gamma
        fg = _unblend(rgb, alpha, np.array([paper] * 3, np.float32))
    elif mode == "glow":
        alpha = np.clip(rgb.max(axis=2) / 255.0, 0, 1) ** gamma
        fg = _unblend(rgb, alpha, np.zeros(3, np.float32))
    elif mode == "chroma":
        k = np.array(hexrgb(key), np.float32)
        dist = np.sqrt(((rgb - k) ** 2).sum(axis=2))
        alpha = np.clip((dist - tol) / (tol * 1.5), 0, 1)
        fg = _unblend(rgb, alpha, k)
    elif mode == "flood":
        border = np.concatenate([rgb[0], rgb[-1], rgb[:, 0], rgb[:, -1]])
        bg = np.median(border, axis=0)
        dist = np.sqrt(((rgb - bg) ** 2).sum(axis=2))
        near = dist < tol
        if ndimage is not None:
            lab, _ = ndimage.label(near)
            edge_labels = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
            edge_labels = edge_labels[edge_labels > 0]
            bgmask = np.isin(lab, edge_labels)
        else:
            m = Image.fromarray((near * 255).astype(np.uint8), "L")
            w, h = m.size
            for x in range(0, w, 4):
                for y in (0, h - 1):
                    if m.getpixel((x, y)) == 255:
                        ImageDraw.floodfill(m, (x, y), 128)
            for y in range(0, h, 4):
                for x in (0, w - 1):
                    if m.getpixel((x, y)) == 255:
                        ImageDraw.floodfill(m, (x, y), 128)
            bgmask = np.asarray(m) == 128
        soft = np.clip(dist / (tol * 2.0), 0, 1)   # partial alpha near the edge
        alpha = np.where(bgmask, 0.0, 1.0)
        a_img = Image.fromarray((alpha * 255).astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(feather))
        alpha = np.asarray(a_img, np.float32) / 255.0
        alpha = np.where(bgmask, alpha * soft, alpha)
        fg = _unblend(rgb, alpha, bg.astype(np.float32))
    else:
        raise ValueError("mode must be flood, ink, glow or chroma")
    out = np.dstack([fg, alpha[..., None] * 255]).astype(np.uint8)
    img = Image.fromarray(out, "RGBA")
    if trim:
        bbox = img.getchannel("A").point(lambda v: 255 if v > 8 else 0).getbbox()
        if bbox:
            img = img.crop(bbox)
    save(img, dst)
    return dst


# --------------------------------------------------------------------------
# tone and silhouette: archival looks, duotones, colour accents, glowing shapes
# --------------------------------------------------------------------------
def tone(src, dst, mode="gray", dark="141414", light="F2E6C8", keep_hue=0.0, hue_width=22.0,
         min_sat=0.25, contrast=1.0, grain=0.0, seed=7):
    """Recolour a photo or cut-out (alpha kept).
    gray: black and white; sepia: brown archival; duotone: shadows -> `dark`,
    highlights -> `light`; keep: black and white except colours near `keep_hue`
    (degrees: 0 red, 50 yellow, 120 green, 210 blue) - the colour-accent look."""
    img = Image.open(src).convert("RGBA")
    a = np.asarray(img, np.float32)
    rgb, alpha = a[..., :3], a[..., 3:4]
    lum = rgb[..., 0] * 0.299 + rgb[..., 1] * 0.587 + rgb[..., 2] * 0.114
    lum = np.clip((lum - 128.0) * contrast + 128.0, 0, 255)
    if grain:
        rng = np.random.default_rng(seed)
        lum = np.clip(lum + rng.normal(0, grain * 255, lum.shape), 0, 255)
    gray = np.repeat(lum[..., None], 3, axis=2)
    if mode == "gray":
        out = gray
    elif mode in ("sepia", "duotone"):
        d = np.array(hexrgb("26180E" if mode == "sepia" else dark), np.float32)
        l = np.array(hexrgb("F0DEBE" if mode == "sepia" else light), np.float32)
        t = (lum / 255.0)[..., None]
        out = d + (l - d) * t
    elif mode == "keep":
        hsv = np.asarray(img.convert("RGB").convert("HSV"), np.float32)
        hue = hsv[..., 0] * 360.0 / 255.0
        sat = hsv[..., 1] / 255.0
        dh = np.abs((hue - float(keep_hue) + 180.0) % 360.0 - 180.0)
        wgt = np.clip(1.0 - dh / float(hue_width), 0, 1) * np.clip((sat - min_sat) / 0.2, 0, 1)
        wgt = np.asarray(Image.fromarray((wgt * 255).astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(1.5)),
                         np.float32)[..., None] / 255.0
        out = gray * (1 - wgt) + rgb * wgt
    else:
        raise ValueError("mode must be gray, sepia, duotone or keep")
    res = np.concatenate([np.clip(out, 0, 255), alpha], axis=2).astype(np.uint8)
    save(Image.fromarray(res, "RGBA"), dst)
    return dst


def silhouette(src, dst, color="FFFFFF", glow=0, glow_alpha=0.85, alpha_floor=12):
    """Solid-colour silhouette of a cut-out (same size, so it can sit exactly on
    the original): a white flash before a character appears, a black shadow, a
    glowing outline. `glow` px adds a soft halo (the canvas grows by that much on
    every side; place it with the same centre)."""
    img = Image.open(src).convert("RGBA")
    al = np.asarray(img.getchannel("A"), np.float32)
    al = np.where(al < alpha_floor, 0, al)
    w, h = img.size
    pad = int(glow)
    A = np.zeros((h + 2 * pad, w + 2 * pad), np.float32)
    A[pad:pad + h, pad:pad + w] = al
    if pad:
        halo = np.asarray(Image.fromarray(A.astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(pad / 2.5)),
                          np.float32) * glow_alpha * 1.6
        A = np.maximum(A, np.clip(halo, 0, 255))
    col = np.array(hexrgb(color), np.float32)
    out = np.zeros((A.shape[0], A.shape[1], 4), np.float32)
    out[..., :3] = col
    out[..., 3] = A
    save(Image.fromarray(out.astype(np.uint8), "RGBA"), dst)
    return dst


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    k = sub.add_parser("kit")
    k.add_argument("--preset", required=True, choices=sorted(KITS))
    k.add_argument("--out", required=True)
    k.add_argument("--seed", type=int, default=7)
    k.add_argument("--accent", help="cyber: brand accent hex (lines, grid, ring)")
    k.add_argument("--hot", help="cyber: second colour hex (orb, alert nodes)")
    k.add_argument("--spark", help="cyber: extra particle colour hex")
    k.add_argument("--bg", help="cyber: background 'inner,outer' hex pair")
    pr = sub.add_parser("props")
    pr.add_argument("--out", required=True)
    pr.add_argument("--seed", type=int, default=7)
    pr.add_argument("--accent", default="27E1F5", help="tech door seam colour")
    pr.add_argument("--lacquer", default="8E1218", help="lacquer door colour")
    pr.add_argument("--gold", default="D4A24C", help="lacquer door trim colour")
    pv = sub.add_parser("preview")
    pv.add_argument("kit")
    pv.add_argument("-o", "--out", default="preview.png")
    pv.add_argument("--zoom", type=float, default=1.0)
    pv.add_argument("--x", type=float, default=960)
    pv.add_argument("--y", type=float, default=540)
    c = sub.add_parser("cutout")
    c.add_argument("src")
    c.add_argument("dst")
    c.add_argument("--mode", default="flood", choices=["flood", "ink", "glow", "chroma"])
    c.add_argument("--tol", type=float, default=28.0)
    c.add_argument("--key", default="00ff00")
    c.add_argument("--feather", type=float, default=1.2)
    c.add_argument("--gamma", type=float, default=1.0)
    c.add_argument("--trim", action="store_true")
    c.add_argument("--max", type=int, dest="maxside")
    t = sub.add_parser("tone")
    t.add_argument("src")
    t.add_argument("dst")
    t.add_argument("--mode", default="gray", choices=["gray", "sepia", "duotone", "keep"])
    t.add_argument("--dark", default="141414", help="duotone: shadow colour")
    t.add_argument("--light", default="F2E6C8", help="duotone: highlight colour")
    t.add_argument("--keep-hue", type=float, default=0.0, help="keep: hue to keep in colour (0 red, 50 yellow, 210 blue)")
    t.add_argument("--hue-width", type=float, default=22.0)
    t.add_argument("--contrast", type=float, default=1.0)
    t.add_argument("--grain", type=float, default=0.0, help="film grain, 0-0.1")
    si = sub.add_parser("silhouette")
    si.add_argument("src")
    si.add_argument("dst")
    si.add_argument("--color", default="FFFFFF")
    si.add_argument("--glow", type=int, default=0, help="halo px (canvas grows by this on every side)")
    import fx                                   # overlays, patterns, textures, gif, double, mandala
    fx.add_cli(sub)
    a = ap.parse_args()
    if fx.run_cli(a):
        return
    if a.cmd == "tone":
        tone(a.src, a.dst, a.mode, a.dark.lstrip("#"), a.light.lstrip("#"), a.keep_hue, a.hue_width,
             contrast=a.contrast, grain=a.grain)
        print("tone %s -> %s" % (a.mode, a.dst))
        return
    if a.cmd == "silhouette":
        silhouette(a.src, a.dst, a.color.lstrip("#"), a.glow)
        print("silhouette ->", a.dst)
        return
    if a.cmd == "kit":
        os.makedirs(a.out, exist_ok=True)
        random.seed(a.seed)
        if a.preset == "cyber":
            pal = {}
            if a.accent:
                pal["accent"] = a.accent.lstrip("#")
            if a.hot:
                pal["hot"] = a.hot.lstrip("#")
            if a.spark:
                pal["spark"] = a.spark.lstrip("#")
            if a.bg:
                pal["bg"] = tuple(v.strip().lstrip("#") for v in a.bg.split(","))
            kit = kit_cyber(a.out, a.seed, pal)
        else:
            kit = KITS[a.preset](a.out, a.seed)
        with open(os.path.join(a.out, "kit.json"), "w", encoding="utf-8") as f:
            json.dump(kit, f, indent=1)
        print("kit %s -> %s (%d layers)" % (a.preset, a.out, len(kit["layers"])))
    elif a.cmd == "props":
        items = make_props(a.out, a.seed, a.accent.lstrip("#"), a.lacquer.lstrip("#"), a.gold.lstrip("#"))
        print("props -> %s (%s)" % (a.out, ", ".join(items)))
    elif a.cmd == "preview":
        print("preview ->", preview(a.kit, a.out, a.zoom, a.x, a.y))
    else:
        cutout(a.src, a.dst, a.mode, a.tol, a.key, a.feather, a.gamma, a.trim, a.maxside)
        print("cut-out ->", a.dst)


if __name__ == "__main__":
    main()
