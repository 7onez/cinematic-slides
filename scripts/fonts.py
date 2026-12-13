#!/usr/bin/env python3
"""Fetch the preset fonts (OFL, Vietnamese-capable) and install them locally.

    python fonts.py --preset ink --out deck/fonts      # copy for the person + install here
    python fonts.py --all                              # cache + install every preset font
    python fonts.py --storyboard story.json --out deck/fonts   # fonts a storyboard uses (brand too)

Fonts are cached in ~/.cache/cinematic-slides/fonts and installed into
~/.local/share/fonts so LibreOffice renders and text-fit checks use them.
The --out folder gets the .ttf files plus each family's OFL licence, ready to
ship next to the .pptx (the person installs them, or embeds them in PowerPoint).
"""
import argparse
import os
import shutil
import subprocess
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from presets import FONT_FILES, GOOGLE_FONTS_RAW, PRESETS  # noqa: E402

CACHE = os.path.expanduser("~/.cache/cinematic-slides/fonts")
LOCAL = os.path.expanduser("~/.local/share/fonts/cinematic-slides")


def _download(url, dest):
    if os.path.exists(dest) and os.path.getsize(dest) > 1000:
        return dest
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    tmp = dest + ".part"
    with urllib.request.urlopen(url, timeout=60) as r, open(tmp, "wb") as f:
        shutil.copyfileobj(r, f)
    os.replace(tmp, dest)
    return dest


def fetch_family(family):
    """Download one family; return {style: path}. Missing styles are skipped."""
    folder, files = FONT_FILES[family]
    got = {}
    for style, fname in files.items():
        dest = os.path.join(CACHE, folder, fname)
        try:
            got[style] = _download(GOOGLE_FONTS_RAW + folder + "/" + fname, dest)
        except Exception as e:  # noqa: BLE001
            print("  ! %s %s: %s" % (family, style, e), file=sys.stderr)
    try:
        _download(GOOGLE_FONTS_RAW + folder + "/OFL.txt", os.path.join(CACHE, folder, "OFL.txt"))
    except Exception:  # noqa: BLE001
        pass
    return got


def font_path(family, bold=False, italic=False):
    """Local path of a cached font file (downloads on first use), or None."""
    if family not in FONT_FILES:
        return None
    files = fetch_family(family)
    key = ("bold" if bold else "") + ("italic" if italic else "") or "regular"
    return files.get(key) or files.get("bold" if bold else "regular") or files.get("regular")


def families_for(preset):
    return sorted(set(PRESETS[preset]["fonts"].values()))


ROLES = {"display", "heading", "body", "label", "mono"}


def named_families(node, found=None):
    """Every bundled family a storyboard names on an element ("font": "Alfa Slab One")
    or in a per-slide / per-language "fonts" override, anywhere in the JSON."""
    found = set() if found is None else found
    if isinstance(node, dict):
        for k, v in node.items():
            if k in ("font", "hub_font", "label_font", "title_font") and isinstance(v, str) and v not in ROLES:
                found.add(v)
            elif k == "fonts" and isinstance(v, dict):
                found |= {f for f in v.values() if isinstance(f, str)}
            else:
                named_families(v, found)
    elif isinstance(node, list):
        for v in node:
            named_families(v, found)
    return {f for f in found if f in FONT_FILES} | {f for f in found if f not in FONT_FILES and f not in ROLES}


def install(families, out=None):
    os.makedirs(LOCAL, exist_ok=True)
    for fam in families:
        if fam not in FONT_FILES:
            print("  - %s: not a bundled family, skipped" % fam)
            continue
        files = fetch_family(fam)
        folder = FONT_FILES[fam][0]
        for p in files.values():
            shutil.copy2(p, os.path.join(LOCAL, os.path.basename(p)))
            if out:
                os.makedirs(os.path.join(out, folder), exist_ok=True)
                shutil.copy2(p, os.path.join(out, folder, os.path.basename(p)))
        lic = os.path.join(CACHE, folder, "OFL.txt")
        if out and os.path.exists(lic):
            shutil.copy2(lic, os.path.join(out, folder, "OFL.txt"))
        print("  + %s (%d files)" % (fam, len(files)))
    subprocess.run(["fc-cache", "-f", LOCAL], check=False, stdout=subprocess.DEVNULL)
    if out:
        with open(os.path.join(out, "README.txt"), "w", encoding="utf-8") as f:
            f.write("Install these fonts before opening the deck (Windows: right-click > Install for all users;\n"
                    "Mac: double-click > Install Font). Then reopen PowerPoint.\n"
                    "Cai dat cac font nay truoc khi mo slide (Windows: chuot phai > Install for all users;\n"
                    "Mac: nhap dup > Install Font), sau do mo lai PowerPoint.\n"
                    "All fonts are SIL Open Font License (see OFL.txt in each folder).\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--preset", choices=sorted(PRESETS))
    ap.add_argument("--family", action="append", default=[], help="extra family name (repeatable)")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--out", help="folder to copy the font files into, for the person")
    ap.add_argument("--storyboard", help="install the fonts this storyboard uses (preset, brand, overrides)")
    a = ap.parse_args()
    fams = set(a.family)
    if a.storyboard:
        import json
        from presets import register_brand
        with open(a.storyboard, encoding="utf-8") as f:
            sb = json.load(f)
        pre = register_brand(sb["brand"]) if sb.get("brand") else sb.get("preset", "ink")
        fams |= set(families_for(pre)) | set((sb.get("fonts") or {}).values()) | named_families(sb)
    if a.all:
        fams |= set(FONT_FILES)
    if a.preset:
        fams |= set(families_for(a.preset))
    if not fams:
        ap.error("give --preset, --family or --all")
    install(sorted(fams), a.out)


if __name__ == "__main__":
    main()
