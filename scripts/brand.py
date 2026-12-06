#!/usr/bin/env python3
"""Turn a logo (or a few brand colours) into a brand preset for the storyboard.

    python brand.py logo.png --name acme --out brand/                 # dark theme from the logo
    python brand.py logo.png --name acme --mode light --out brand/
    python brand.py --colors 22B36C,FF5A4E --name acme --out brand/  # no logo, known colours
    python brand.py logo.png --name acme --fonts "display=Bai Jamjuree,body=Be Vietnam Pro" --out brand/

Writes into --out:
    brand.json        {"brand": {...}} - paste the block into the storyboard
    logo.png          the logo with its flat background removed (transparent PNG)
    logo_white.png    one-colour white version for dark slides
    logo_dark.png     one-colour version in the brand's darkest colour for light slides
    icon.png          square icon (the logo centred with padding), for chrome / favicon-style marks
    palette.png       swatches with names and contrast ratios - look at it before building

Colours are suggestions from the pixels: when the brand has an official palette
(brand book, Canva brand kit, website CSS), pass it with --colors instead.
"""
import argparse
import colorsys
import json
import os

from PIL import Image, ImageDraw, ImageFont


def hx(rgb):
    return "%02X%02X%02X" % tuple(int(round(max(0, min(255, c)))) for c in rgb)


def rgb_of(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def lum(rgb):
    def ch(c):
        c /= 255.0
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = rgb
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def contrast(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def hls(rgb):
    return colorsys.rgb_to_hls(*[c / 255.0 for c in rgb])


def from_hls(h, l, s):
    return tuple(c * 255 for c in colorsys.hls_to_rgb(h, max(0, min(1, l)), max(0, min(1, s))))


# ---------------------------------------------------------------------------
def remove_background(im, tol=28):
    """Flat background (sampled at the corners) -> transparent."""
    im = im.convert("RGBA")
    px = im.load()
    w, h = im.size
    corners = [px[0, 0], px[w - 1, 0], px[0, h - 1], px[w - 1, h - 1]]
    if all(c[3] < 20 for c in corners):
        return im                       # already transparent
    bg = max(set(corners), key=corners.count)
    if sum(abs(bg[i] - c[i]) for c in corners for i in range(3)) / 4 > tol * 3:
        return im                       # busy corners: leave as is
    seen, stack = set(), [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)]
    while stack:
        x, y = stack.pop()
        if (x, y) in seen or not (0 <= x < w and 0 <= y < h):
            continue
        seen.add((x, y))
        c = px[x, y]
        if max(abs(c[i] - bg[i]) for i in range(3)) <= tol:
            px[x, y] = (c[0], c[1], c[2], 0)
            stack.extend(((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)))
    return im


def logo_colours(im, k=8):
    """Distinct colours of the opaque pixels, most prominent first, as (rgb, share)."""
    small = im.copy()
    small.thumbnail((240, 240))
    data = small.get_flattened_data() if hasattr(small, "get_flattened_data") else small.getdata()
    pix = [p[:3] for p in data if p[3] > 200]
    if not pix:
        raise SystemExit("the logo has no opaque pixels")
    tmp = Image.new("RGB", (len(pix), 1))
    tmp.putdata(pix)
    q = tmp.quantize(colors=k, method=Image.Quantize.MEDIANCUT)
    pal = q.getpalette()
    counts = sorted(q.getcolors(), reverse=True)
    out = []
    for n, idx in counts:                  # merge near-duplicates (anti-aliasing, JPEG noise)
        rgb = tuple(pal[idx * 3: idx * 3 + 3])
        share = n / float(len(pix))
        for j, (c, sh) in enumerate(out):
            if sum((c[i] - rgb[i]) ** 2 for i in range(3)) ** 0.5 < 60:
                out[j] = (c, sh + share)
                break
        else:
            out.append((rgb, share))
    return sorted(out, key=lambda cs: -cs[1])


def pick(colours):
    """(accent, second) - the most prominent saturated colour, then one with a different hue."""
    sat = [(c, s) for c, s in colours if hls(c)[2] > 0.25 and 0.18 < hls(c)[1] < 0.82]
    if not sat:
        sat = colours
    sat.sort(key=lambda cs: cs[1] * (0.4 + hls(cs[0])[2]), reverse=True)
    accent = sat[0][0]
    h0 = hls(accent)[0]
    second = None
    for c, _ in sat[1:]:
        dh = abs(hls(c)[0] - h0)
        if min(dh, 1 - dh) > 0.08:
            second = c
            break
    if second is None:                  # derive a complementary-ish partner
        h, l, s = hls(accent)
        second = from_hls((h + 0.08) % 1, min(0.7, l + 0.15), s)
    return accent, second


def build_palette(accent, second, mode):
    h, l, s = hls(accent)
    if mode == "dark":
        bg = from_hls(h, 0.055, min(0.6, s * 0.7))
        cols = {
            "bg": bg, "bg2": from_hls(h, 0.14, min(0.5, s * 0.55)), "card": from_hls(h, 0.11, min(0.5, s * 0.55)),
            "line": from_hls(h, 0.24, min(0.4, s * 0.45)), "text": from_hls(h, 0.95, 0.25),
            "muted": from_hls(h, 0.72, 0.18), "accent": accent, "accent2": second,
            "glow": from_hls(h, min(0.72, l + 0.2), min(1, s + 0.1)),
        }
    else:
        cols = {
            "bg": from_hls(h, 0.975, 0.3), "bg2": from_hls(h, 0.93, 0.35), "card": (255, 255, 255),
            "line": from_hls(h, 0.86, 0.2), "text": from_hls(h, 0.12, 0.35), "muted": from_hls(h, 0.4, 0.12),
            "accent": accent if lum(accent) < 0.35 else from_hls(h, 0.38, s), "accent2": second,
            "glow": from_hls(h, 0.6, s),
        }
    a = cols["accent"]
    cols["on_accent"] = (255, 255, 255) if contrast(a, (255, 255, 255)) >= contrast(a, (16, 16, 16)) else (16, 16, 16)
    return {k: hx(v) for k, v in cols.items()}


def one_colour(im, rgb):
    out = Image.new("RGBA", im.size, rgb + (0,))
    out.putalpha(im.getchannel("A"))
    return out


def icon(im, size=512, pad=0.14):
    bb = im.getchannel("A").getbbox() or (0, 0) + im.size
    crop = im.crop(bb)
    inner = int(size * (1 - 2 * pad))
    crop.thumbnail((inner, inner), Image.LANCZOS)
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.alpha_composite(crop, ((size - crop.width) // 2, (size - crop.height) // 2))
    return out


def swatches(cols, path, title):
    names = list(cols)
    w, h = 220, 170
    img = Image.new("RGB", (w * 4 + 40, 70 + h * ((len(names) + 3) // 4) + 20), (245, 245, 245))
    d = ImageDraw.Draw(img)
    try:
        f = ImageFont.truetype("DejaVuSans.ttf", 18)
        fb = ImageFont.truetype("DejaVuSans-Bold.ttf", 24)
    except OSError:
        f = fb = ImageFont.load_default()
    d.text((20, 20), title, fill=(20, 20, 20), font=fb)
    bg = rgb_of(cols["bg"])
    for i, n in enumerate(names):
        x, y = 20 + (i % 4) * w, 70 + (i // 4) * h
        c = rgb_of(cols[n])
        d.rounded_rectangle([x, y, x + w - 20, y + 100], 14, fill=c, outline=(200, 200, 200))
        d.text((x, y + 106), "%s  #%s" % (n, cols[n]), fill=(30, 30, 30), font=f)
        d.text((x, y + 130), "vs bg %.1f:1" % contrast(c, bg), fill=(90, 90, 90), font=f)
    img.save(path)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("logo", nargs="?")
    ap.add_argument("--name", default="brand")
    ap.add_argument("--out", default="brand")
    ap.add_argument("--mode", choices=["dark", "light"], default="dark")
    ap.add_argument("--base", default=None, help="preset to inherit the rest from (default cyber/editorial)")
    ap.add_argument("--colors", default=None, help="known brand colours, accent first: 22B36C,FF5A4E")
    ap.add_argument("--fonts", default=None, help='"display=Bai Jamjuree,body=Be Vietnam Pro"')
    a = ap.parse_args()
    if not a.logo and not a.colors:
        ap.error("give a logo, --colors, or both")
    os.makedirs(a.out, exist_ok=True)
    if a.colors:
        cs = [rgb_of(c) for c in a.colors.split(",")]
        accent, second = cs[0], (cs[1] if len(cs) > 1 else pick([(cs[0], 1.0)])[1])
    im = None
    if a.logo:
        im = remove_background(Image.open(a.logo))
        im.save(os.path.join(a.out, "logo.png"))
        if not a.colors:
            accent, second = pick(logo_colours(im))
    cols = build_palette(accent, second, a.mode)
    if im is not None:
        one_colour(im, (255, 255, 255)).save(os.path.join(a.out, "logo_white.png"))
        one_colour(im, rgb_of(cols["bg"] if a.mode == "dark" else cols["text"])).save(
            os.path.join(a.out, "logo_dark.png"))
        icon(im).save(os.path.join(a.out, "icon.png"))
    brand = {"name": a.name, "base": a.base or ("cyber" if a.mode == "dark" else "editorial"),
             "colors": cols, "background": "bg"}
    if a.fonts:
        brand["fonts"] = {}
        for part in a.fonts.split(","):
            k, v = part.split("=", 1)
            brand["fonts"][k.strip()] = v.strip()
    with open(os.path.join(a.out, "brand.json"), "w", encoding="utf-8") as f:
        json.dump({"brand": brand}, f, indent=2, ensure_ascii=False)
    swatches(cols, os.path.join(a.out, "palette.png"), "%s (%s)" % (a.name, a.mode))
    print(json.dumps({"brand": brand}, indent=2, ensure_ascii=False))
    low = [n for n in ("text", "accent", "muted") if contrast(rgb_of(cols[n]), rgb_of(cols["bg"])) < 4.5]
    if low:
        print("\nlow contrast on the background (< 4.5:1): %s - use them for large text only, or adjust"
              % ", ".join(low))
    print("\nwrote %s/brand.json, palette.png%s" % (a.out, ", logo*.png, icon.png" if im is not None else ""))


if __name__ == "__main__":
    main()
