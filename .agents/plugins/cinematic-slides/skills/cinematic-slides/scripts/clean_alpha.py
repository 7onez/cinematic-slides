#!/usr/bin/env python3
"""Remove the faint, nearly transparent background left around a cut-out.

    python clean_alpha.py art/cut/agent.png [more.png ...]        # cleans in place, keeps NAME.orig.png
    python clean_alpha.py art/cut/agent.png -o art/cut/agent_clean.png
    python clean_alpha.py art/cut/agent.png --threshold 20 --gamma 0.9

Background removers and glow renders often leave alpha at 2-20 over the whole
rectangle. On black it is invisible; on a lit beam, a coloured card or a photo
it shows as a box around the figure. This finds the haze level from the
picture's border (where only background should be), sets everything at or below
it to fully transparent, and stretches the rest so soft glows stay soft.
build_deck.py names the files that need it.
"""
import argparse
import os
import shutil
import sys

import numpy as np
from PIL import Image


def border(a, frac=0.02):
    r = max(2, int(min(a.shape) * frac))
    return np.concatenate([a[:r].ravel(), a[-r:].ravel(), a[:, :r].ravel(), a[:, -r:].ravel()])


def clean(src, dst, threshold=None, gamma=0.9):
    im = Image.open(src).convert("RGBA")
    px = np.asarray(im).astype(np.float64)
    a = px[..., 3]
    ring = border(a)
    # 90th percentile: the figure itself may touch the border (feet, head), the haze covers the rest
    t = threshold if threshold is not None else min(40.0, float(np.percentile(ring, 90)) + 2.0)
    before = ((a > 0) & (a < 24)).mean()
    over = np.clip((a - t) / (255.0 - t), 0.0, 1.0)
    px[..., 3] = np.where(a > t, 255.0 * over ** gamma, 0.0)
    out = Image.fromarray(np.clip(px, 0, 255).astype(np.uint8), "RGBA")
    out.save(dst, optimize=True)
    na = px[..., 3]
    after = ((na > 0) & (na < 24)).mean()
    print("%s: threshold %d, faint pixels %.0f%% -> %.0f%%, border opaque %.0f%% -> %.0f%%"
          % (os.path.basename(dst), t, before * 100, after * 100, (ring > 0).mean() * 100,
             (border(na) > 0).mean() * 100))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("images", nargs="+")
    ap.add_argument("-o", "--out", help="output file (one input only); default: clean in place")
    ap.add_argument("--threshold", type=float, help="alpha at or below this becomes transparent (default: from the border)")
    ap.add_argument("--gamma", type=float, default=0.9, help="below 1 keeps faint glows brighter (default 0.9)")
    a = ap.parse_args()
    if a.out and len(a.images) > 1:
        raise SystemExit("-o works with one input; leave it out to clean several files in place")
    for src in a.images:
        dst = a.out
        if not dst:
            stem, ext = os.path.splitext(src)
            backup = stem + ".orig" + ext
            if not os.path.exists(backup):
                shutil.copy2(src, backup)
            dst = src
        clean(src, dst, a.threshold, a.gamma)
    return 0


if __name__ == "__main__":
    sys.exit(main())
