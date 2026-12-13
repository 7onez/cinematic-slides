#!/usr/bin/env python3
"""Build a cinematic PowerPoint deck from a storyboard JSON.

    python build_deck.py storyboard.json -o deck.pptx

Positions are px on a 1920x1080 design grid; font sizes are pt (a 1920-px-wide
slide is 960 pt wide, so 1 px = 0.5 pt). See references/storyboard-spec.md.
Prints warnings for text that will not fit its box, for searchlight beams that
cut a figure in two and for cut-outs whose faint background would show as a
box (fix those before delivery), then lists paragraphs that end on a one-word
line (fix those in titles, headers, labels and chips).

    python build_deck.py storyboard.json --lang en        # one language of a bilingual storyboard
    python build_deck.py storyboard.json --lang all       # every language: NAME_VI.pptx, NAME_EN.pptx
"""
import argparse
import copy
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile

from lxml import etree
import numpy as np
from PIL import Image, ImageFont
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Pt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import macros  # noqa: E402
import motion  # noqa: E402
from presets import PRESETS, color as pcolor, font_family, register_brand  # noqa: E402

PX = 6350                       # EMU per design px
GW, GH = 1920, 1080
INSET_LR, INSET_TB = 14.4, 7.2  # default text insets in design px (0.1in / 0.05in)

SHAPES = {
    "rect": MSO_SHAPE.RECTANGLE, "round": MSO_SHAPE.ROUNDED_RECTANGLE,
    "pill": MSO_SHAPE.ROUNDED_RECTANGLE, "ellipse": MSO_SHAPE.OVAL, "circle": MSO_SHAPE.OVAL,
    "hexagon": MSO_SHAPE.HEXAGON, "chevron": MSO_SHAPE.CHEVRON, "diamond": MSO_SHAPE.DIAMOND,
    "star": MSO_SHAPE.STAR_5_POINT, "arrow": MSO_SHAPE.RIGHT_ARROW,
    "triangle": MSO_SHAPE.ISOSCELES_TRIANGLE, "pentagon": MSO_SHAPE.REGULAR_PENTAGON,
    "banner": MSO_SHAPE.PENTAGON, "seal": MSO_SHAPE.ROUNDED_RECTANGLE,
}
ALIGN = {"left": PP_ALIGN.LEFT, "center": PP_ALIGN.CENTER, "right": PP_ALIGN.RIGHT, "justify": PP_ALIGN.JUSTIFY}
VALIGN = {"top": MSO_ANCHOR.TOP, "middle": MSO_ANCHOR.MIDDLE, "bottom": MSO_ANCHOR.BOTTOM}
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"

# friendly name -> DrawingML preset geometry, for shapes and picture masks
PRST = {
    "rect": "rect", "round": "roundRect", "pill": "roundRect", "ellipse": "ellipse", "circle": "ellipse",
    "hexagon": "hexagon", "chevron": "chevron", "diamond": "diamond", "star": "star5", "arrow": "rightArrow",
    "triangle": "triangle", "pentagon": "pentagon", "banner": "homePlate", "seal": "roundRect",
    "block_arc": "blockArc", "pie": "pie", "donut": "donut", "arc": "arc", "chord": "chord",
    "parallelogram": "parallelogram", "trapezoid": "trapezoid", "octagon": "octagon",
    "teardrop": "teardrop", "frame": "frame", "wave": "wave", "double_wave": "doubleWave",
    "cloud": "cloud", "heart": "heart", "plaque": "plaque", "round_top": "round2SameRect",
    "snip": "snip2SameRect", "snip_corner": "snip1Rect", "round_corner": "round1Rect",
    "right_triangle": "rtTriangle", "moon": "moon", "sun": "sun", "lightning": "lightningBolt",
    "folded": "foldedCorner", "cube": "cube", "can": "can", "bevel": "bevel", "star6": "star6",
    "star8": "star8", "star12": "star12", "starburst": "irregularSeal1", "callout": "wedgeRoundRectCallout",
    "speech": "wedgeEllipseCallout", "cross": "plus", "half_frame": "halfFrame", "corner": "corner",
    "stripe": "diagStripe", "heptagon": "heptagon", "decagon": "decagon", "dodecagon": "dodecagon",
    "gear": "gear9", "gear6": "gear6", "gear9": "gear9", "triangle_down": "flowChartMerge",
    "star4": "star4", "sparkle": "star4", "star7": "star7", "star10": "star10", "star16": "star16",
    "star24": "star24", "puzzle_tab": "flowChartPunchedTape",
}
# adjustment value names where they are not simply adj / adj1..n
ADJ_NAMES = {
    "hexagon": ["adj", "vf"], "star5": ["adj", "hf", "vf"], "star6": ["adj", "hf"], "frame": ["adj1"],
    "pentagon": ["hf", "vf"], "heptagon": ["hf", "vf"], "octagon": ["adj"], "rightArrow": ["adj1", "adj2"],
    "wedgeRoundRectCallout": ["adj1", "adj2", "adj3"], "wedgeEllipseCallout": ["adj1", "adj2"],
}
MULTI_ADJ = {"blockArc", "pie", "arc", "chord", "round2SameRect", "snip2SameRect", "wave", "doubleWave",
             "halfFrame", "corner", "ribbon", "ribbon2", "leftRightArrow", "upDownArrow"}

WARNINGS = []
DEFAULT_LANG = ["vi-VN"]
FIT_SLACK = 1.0         # share of the box width a line may fill (wraps match LibreOffice at 1.0)
FIT_TOLERANCE = 1.10    # free text (no card under it) may run this far past its invisible box
FIT_PENDING = []        # text blocks of the slide being built, judged when it is complete
ORPHANS = []            # one-word last lines, listed after the warnings


def warn(msg):
    WARNINGS.append(msg)


def emu(v):
    return Emu(int(round(v * PX)))


# --------------------------------------------------------------------------
# camera / parallax
# --------------------------------------------------------------------------
def cam_box(box, depth, cam):
    if not cam:
        return list(box)
    z = float(cam.get("zoom", 1.0))
    fx, fy = float(cam.get("x", GW / 2)), float(cam.get("y", GH / 2))
    zd = max(0.05, 1 + (z - 1) * depth)
    ox, oy = (fx - GW / 2) * depth, (fy - GH / 2) * depth
    x, y, w, h = box
    return [(x - GW / 2 - ox) * zd + GW / 2, (y - GH / 2 - oy) * zd + GH / 2, w * zd, h * zd]


# --------------------------------------------------------------------------
# XML helpers
# --------------------------------------------------------------------------
def _srgb(hexv, alpha=None):
    el = etree.Element(A + "srgbClr", val=hexv)
    if alpha is not None and alpha < 1:
        etree.SubElement(el, A + "alpha", val=str(int(round(alpha * 100000))))
    return el


def _effect_lst(glow=None, shadow=None, preset=None, soft_edge=None):
    eff = etree.Element(A + "effectLst")
    if glow:
        g = etree.SubElement(eff, A + "glow", rad=str(int(glow.get("radius", 10) * PX)))
        g.append(_srgb(pcolor(glow.get("color", "$accent"), preset), glow.get("alpha", 0.6)))
    if shadow:
        sh = shadow if isinstance(shadow, dict) else {}
        s = etree.SubElement(eff, A + "outerShdw", blurRad=str(int(sh.get("blur", 24) * PX)),
                             dist=str(int(sh.get("dist", 8) * PX)), dir=str(int(sh.get("angle", 90) * 60000)),
                             algn="t", rotWithShape="0")
        s.append(_srgb(pcolor(sh.get("color", "000000"), preset), sh.get("alpha", 0.35)))
    if soft_edge:      # feathered edges, px (Picture Format > Soft Edges)
        etree.SubElement(eff, A + "softEdge", rad=str(int(float(soft_edge) * PX)))
    return eff


LN_ORDER = ["noFill", "solidFill", "gradFill", "pattFill", "prstDash", "custDash",
            "round", "bevel", "miter", "headEnd", "tailEnd", "extLst"]
LINE_ENDS = {"arrow": "triangle", "triangle": "triangle", "open": "arrow", "stealth": "stealth",
             "diamond": "diamond", "oval": "oval", "dot": "oval", "none": "none"}


def _line_ends(ln, spec):
    """Arrowheads: "line_start" / "line_end": arrow | open | stealth | diamond | oval;
    "line_end_size": sm | med | lg."""
    if ln is None:
        return
    size = spec.get("line_end_size", "med")
    for key, tag in (("line_start", "headEnd"), ("line_end", "tailEnd")):
        v = spec.get(key)
        if not v:
            continue
        for old in ln.findall(A + tag):
            ln.remove(old)
        _insert_in_order(ln, etree.Element(A + tag, type=LINE_ENDS.get(v, v), w=size, len=size), LN_ORDER)


def _insert_in_order(parent, el, order):
    """Insert el into parent respecting the schema child order list (local names)."""
    name = el.tag.split("}")[1]
    idx = order.index(name)
    later = set(order[idx + 1:])
    for i, child in enumerate(parent):
        if child.tag.split("}")[-1] in later:
            parent.insert(i, el)
            return
    parent.append(el)


SPPR_ORDER = ["xfrm", "custGeom", "prstGeom", "noFill", "solidFill", "gradFill", "blipFill", "pattFill",
              "grpFill", "ln", "effectLst", "effectDag", "scene3d", "sp3d", "extLst"]
RPR_ORDER = ["ln", "noFill", "solidFill", "gradFill", "blipFill", "pattFill", "grpFill", "effectLst",
             "effectDag", "highlight", "uLnTx", "uLn", "uFillTx", "uFill", "latin", "ea", "cs", "sym",
             "hlinkClick", "hlinkMouseOver", "rtl", "extLst"]


def _strip_style(shape):
    """Remove the theme style reference (it adds theme shadows/outlines)."""
    st = shape._element.find(qn("p:style"))
    if st is not None:
        shape._element.remove(st)


def prst_name(kind):
    if kind.startswith("prst:"):
        return kind[5:]
    return PRST.get(kind, kind)


def _set_geom(spPr, prst, adj=None):
    """Point the shape's preset geometry at prst and set its adjustment values
    (adj: list of numbers in the shape's own units, usually 1/100000 of the
    short side; angles in 60000ths of a degree)."""
    geom = spPr.find(A + "prstGeom")
    if geom is None:
        return
    geom.set("prst", prst)
    av = geom.find(A + "avLst")
    if av is None:
        av = etree.SubElement(geom, A + "avLst")
    if adj is None:
        return
    for gd in list(av):
        av.remove(gd)
    names = ADJ_NAMES.get(prst)
    if not names:
        names = (["adj"] if len(adj) == 1 and prst not in MULTI_ADJ
                 else ["adj%d" % (i + 1) for i in range(len(adj))])
    for nm, v in zip(names, adj):
        etree.SubElement(av, A + "gd", name=nm, fmla="val %d" % int(round(v)))


def _tilt3d(spPr, t):
    """3-D camera rotation: {"lat":deg, "lon":deg, "rev":deg, "fov":deg, "camera":"perspectiveFront"}.
    Morph animates a change of these angles between slides."""
    if not t:
        return
    def ang(v):
        return str(int(round((float(v) % 360) * 60000)) % 21600000)
    cam_prst = t.get("camera", "perspectiveFront" if t.get("fov", 45) else "orthographicFront")
    sc = etree.Element(A + "scene3d")
    cam = etree.SubElement(sc, A + "camera", prst=cam_prst)
    if cam_prst.startswith("perspective"):
        cam.set("fov", str(int(min(179, max(0, t.get("fov", 45))) * 60000)))
    etree.SubElement(cam, A + "rot", lat=ang(t.get("lat", 0)), lon=ang(t.get("lon", 0)), rev=ang(t.get("rev", 0)))
    etree.SubElement(sc, A + "lightRig", rig=t.get("light", "threePt"), dir="t")
    _insert_in_order(spPr, sc, SPPR_ORDER)
    if t.get("depth"):
        sp3d = etree.Element(A + "sp3d", extrusionH=str(int(t["depth"] * PX)))
        if t.get("side_color"):
            ec = etree.SubElement(sp3d, A + "extrusionClr")
            ec.append(_srgb(t["side_color"]))
        _insert_in_order(spPr, sp3d, SPPR_ORDER)


GRADIENTS = {   # named text/fill gradients (top -> bottom)
    "gold": ["FFF3C4", "E9C46A", "B9852B", "F6DE8D", "9C6B1E"],
    "silver": ["FFFFFF", "D9DEE6", "9AA3AF", "EEF1F5", "7B8491"],
    "chrome": ["F8FAFF", "AEB8C8", "3E4756", "C9D2E0", "FFFFFF"],
    "rose_gold": ["FFE3D8", "E8A090", "B76E5D", "F4C1B2", "8E4A3E"],
}


def _grad_fill(spec_grad, preset):
    """[c1, c2, ..., angle?] | {"stops": [...], "angle": 90} | "gold" -> a:gradFill element."""
    g = spec_grad
    angle = 90
    if isinstance(g, str):
        stops = GRADIENTS[g]
    elif isinstance(g, dict):
        stops, angle = g["stops"], g.get("angle", 90)
        if isinstance(stops, str):
            stops = GRADIENTS[stops]
    else:
        stops = list(g)
        if isinstance(stops[-1], (int, float)):
            angle = stops.pop()
    gf = etree.Element(A + "gradFill", rotWithShape="1")
    gl = etree.SubElement(gf, A + "gsLst")
    for i, c in enumerate(stops):
        gs = etree.SubElement(gl, A + "gs", pos=str(int(round(i * 100000 / max(1, len(stops) - 1)))))
        gs.append(_srgb(pcolor(c, preset)))
    etree.SubElement(gf, A + "lin", ang=str(int(angle * 60000)), scaled="0")
    return gf


def _set_fill(shape, spec, preset):
    fill = spec.get("fill")
    grad = spec.get("gradient")
    alpha = spec.get("alpha", 1.0)
    spPr = shape._element.spPr
    if grad and (isinstance(grad, (str, dict)) or len([g for g in grad if isinstance(g, str)]) > 2):
        shape.fill.background()
        nf = spPr.find(A + "noFill")
        gf = _grad_fill(grad, preset)
        nf.addprevious(gf)
        spPr.remove(nf)
        if alpha < 1:
            for clr in gf.iter(A + "srgbClr"):
                etree.SubElement(clr, A + "alpha", val=str(int(alpha * 100000)))
    elif grad:
        c1, c2 = pcolor(grad[0], preset), pcolor(grad[1], preset)
        ang = grad[2] if len(grad) > 2 else 90
        shape.fill.gradient()
        shape.fill.gradient_angle = ang
        stops = shape.fill.gradient_stops
        stops[0].color.rgb, stops[0].position = RGBColor.from_string(c1), 0.0
        stops[1].color.rgb, stops[1].position = RGBColor.from_string(c2), 1.0
        if alpha < 1:
            for clr in spPr.iter(A + "srgbClr"):
                etree.SubElement(clr, A + "alpha", val=str(int(alpha * 100000)))
    elif fill in (None, "none"):
        shape.fill.background()
    else:
        shape.fill.solid()
        shape.fill.fore_color.rgb = RGBColor.from_string(pcolor(fill, preset))
        if alpha < 1:
            clr = spPr.find(A + "solidFill").find(A + "srgbClr")
            etree.SubElement(clr, A + "alpha", val=str(int(alpha * 100000)))
    line = spec.get("line")
    if line:
        shape.line.color.rgb = RGBColor.from_string(pcolor(line, preset))
        shape.line.width = emu(spec.get("line_width", 2))
        la = spec.get("line_alpha")
        if la is not None and la < 1:
            ln = spPr.find(A + "ln")
            clr = ln.find(A + "solidFill").find(A + "srgbClr")
            etree.SubElement(clr, A + "alpha", val=str(int(la * 100000)))
        if spec.get("line_gradient"):
            ln = spPr.find(A + "ln")
            sf = ln.find(A + "solidFill")
            sf.addprevious(_grad_fill(spec["line_gradient"], preset))
            ln.remove(sf)
        if spec.get("dash"):
            ln = spPr.find(A + "ln")
            _insert_in_order(ln, etree.Element(A + "prstDash", val=spec["dash"]),
                             ["noFill", "solidFill", "gradFill", "pattFill", "prstDash", "custDash",
                              "round", "bevel", "miter", "headEnd", "tailEnd", "extLst"])
        _line_ends(spPr.find(A + "ln"), spec)
    else:
        shape.line.fill.background()
    if spec.get("shadow") or spec.get("glow") or spec.get("soft_edge"):
        _insert_in_order(spPr, _effect_lst(spec.get("glow"), spec.get("shadow"), preset,
                                           spec.get("soft_edge")), SPPR_ORDER)


# --------------------------------------------------------------------------
# text
# --------------------------------------------------------------------------
TOKEN = re.compile(r"(\*\*.+?\*\*|==.+?==)")


def _runs(text):
    out = []
    for part in TOKEN.split(text):
        if not part:
            continue
        if part.startswith("**") and part.endswith("**"):
            out.append((part[2:-2], {"bold": True}))
        elif part.startswith("==") and part.endswith("=="):
            out.append((part[2:-2], {"accent": True}))
        else:
            out.append((part, {}))
    return out


def _paragraphs(spec):
    if "paragraphs" in spec:
        return [p if isinstance(p, dict) else {"text": p} for p in spec["paragraphs"]]
    return [{"text": t} for t in str(spec.get("text", "")).split("\n")]


def _font_file(family, bold, italic):
    try:
        import fonts
        return fonts.font_path(family, bold, italic)
    except Exception:  # noqa: BLE001
        return None


_PITCH = {}


def _line_pitch(path):
    """Single line spacing as a multiple of the font size, the way LibreOffice
    sets it: the OS/2 typo ascender - descender + line gap, at least 1.2. Most
    fonts come out at 1.2; Vietnamese fonts with tall diacritics (Be Vietnam Pro
    1.27, Chakra Petch 1.3) need more, which is what lets a full card overflow."""
    if path not in _PITCH:
        r = 1.2
        try:
            import struct
            with open(path, "rb") as fh:
                data = fh.read()
            n = struct.unpack(">H", data[4:6])[0]
            tables = {}
            for k in range(n):
                tag, _, off, ln = struct.unpack(">4sIII", data[12 + 16 * k:28 + 16 * k])
                tables[tag] = off
            upm = struct.unpack(">H", data[tables[b"head"] + 18:tables[b"head"] + 20])[0]
            o = tables[b"OS/2"]
            asc, desc, gap = struct.unpack(">hhh", data[o + 68:o + 74])
            r = max(1.2, (asc - desc + gap) / float(upm))
        except Exception:  # noqa: BLE001
            pass
        _PITCH[path] = r
    return _PITCH[path]


def geom_inset(kind, box, radius=None):
    """Text-rectangle inset (px) that a preset shape adds inside its outline."""
    w, h = box[2], box[3]
    ss = min(w, h)
    if kind in ("round", "seal"):
        a = radius if radius is not None else (0.12 if kind == "round" else 0.08)
        return ss * a * 0.29289, ss * a * 0.29289
    if kind == "pill":
        return ss * 0.5 * 0.29289, ss * 0.5 * 0.29289
    if kind in ("ellipse", "circle"):
        return w * 0.1464, h * 0.1464
    if kind == "diamond":
        return w * 0.25, h * 0.25
    if kind in ("hexagon", "chevron", "arrow", "banner", "pentagon"):
        return w * 0.14, h * 0.06
    if kind in ("star", "triangle"):
        return w * 0.25, h * 0.3
    return 0.0, 0.0


def _insets(spec):
    """(left, top, right, bottom) text insets in design px, or None for the defaults.
    `inset` is one number (left/right; top/bottom get half) or a list [l, t, r, b]."""
    ins = spec.get("inset")
    if ins is None:
        return None
    if isinstance(ins, (list, tuple)):
        l, t, r, b = [float(v) for v in ins]
        return l, t, r, b
    return float(ins), float(ins) / 2, float(ins), float(ins) / 2


def _fit_check(spec, paras, family_of, box, label):
    """Estimate wrapped height with the real font; warn when it overflows or a
    paragraph ends on a one-word line. Bullets take their indent out of the
    width, and lines are as far apart as the font's own metrics say (see
    _line_pitch); with both, wraps and heights match LibreOffice's renders."""
    gx, gy = spec.get("_geom_inset", (0.0, 0.0))
    ins = _insets(spec)
    il, tb, ir = (INSET_LR, INSET_TB, INSET_LR) if ins is None else ins[:3]
    w0 = box[2] - il - ir - 2 * gx
    total = 0.0
    nlines = 0
    for p in paras:
        size = p.get("size", spec.get("size", 24))
        bold = p.get("bold", spec.get("bold", False))
        fam = family_of(p)
        path = _font_file(fam, bold, False)
        if not path:
            return
        px = size * 2.0
        f = ImageFont.truetype(path, max(4, int(round(px))))
        trk = (p.get("tracking") or spec.get("tracking") or 0) * 2.0     # pt -> px per character
        caps = p.get("caps", spec.get("caps"))
        w = w0 - (size * 2.8 if p.get("bullet", spec.get("bullet")) else 0)   # bullet indent: size x 1.4 pt
        w *= FIT_SLACK

        def width(t):
            return f.getlength(t.upper() if caps else t) + trk * len(t)
        text = re.sub(r"\*\*|==", "", p.get("text", ""))
        lines = 0
        for part in text.split("\n"):
            words = [wd for wd in part.split(" ") if wd]
            n, cur, last = 1, "", []
            for wd in words:
                trial = (cur + " " + wd).strip()
                if width(trial) <= w or not cur:
                    if width(wd) > w:
                        warn("%s: word %r is wider than its box (%d px > %d px)" % (label, wd, width(wd), w))
                    cur = trial
                    last.append(wd)
                else:
                    n += 1
                    cur, last = wd, [wd]
            lines += n
            if n > 1 and len(last) == 1 and len(words) > 2 and p.get("orphans") is not True \
                    and spec.get("orphans") is not True:
                ORPHANS.append("%s: %r" % (label, last[0]))
        ls = p.get("line_spacing", spec.get("line_spacing", 1.0))
        pitch = _line_pitch(path) * px * ls
        nlines += lines
        # the glyphs of a block span its line pitches plus about 1.2 x size for the last line
        total += (lines - 1) * pitch + 1.2 * px * min(1.0, ls) + p.get("space_after", spec.get("space_after", 0)) * 2
    # judged once the whole slide is placed, against the card the text sits on
    FIT_PENDING.append({"label": label, "need": total, "lines": nlines, "box": list(box),
                        "top": tb + gy, "valign": spec.get("valign", "top")})


def _visible(spec):
    """A shape you can see the edge of: filled, outlined or shaded."""
    return spec.get("type", "text") == "shape" and spec.get("shape", "rect") != "line" and (
        spec.get("fill") not in (None, "none") or bool(spec.get("gradient")) or bool(spec.get("line")))


def _fit_judge(entries, shapes):
    """Text overflows when its last line runs past the card it sits on (its own
    shape, or the smallest filled or outlined shape under it). Text on nothing
    may run a little past its invisible box before anything shows."""
    for e in entries:
        x, y, w, h = e["box"]
        need = e["need"]
        if e["valign"] == "middle":
            bottom = y + (h - need) / 2 + need
        elif e["valign"] == "bottom":
            bottom = y + h - e["top"]
        else:
            bottom = y + e["top"] + need
        card = None
        if e.get("self_visible"):
            card = (x, y, w, h)
        else:
            for k, (cx, cy, cw, ch) in shapes:
                # a card holds the text box: around its sides and top, and down to at least 90% of its height
                if k < e["i"] and cx <= x + 4 and cx + cw >= x + w - 4 and cy <= y + 4 and cy + ch >= y + h * 0.9:
                    if card is None or cw * ch < card[2] * card[3]:
                        card = (cx, cy, cw, ch)
        if card is not None:
            over = bottom - (card[1] + card[3])
            if over > 4:
                warn("%s: %d line(s) of text run about %d px past the bottom of %s (shorten, shrink or enlarge)"
                     % (e["label"], e["lines"], over, "its shape" if e.get("self_visible") else "the card under it"))
        elif bottom - y > h * FIT_TOLERANCE + 4:
            warn("%s: %d line(s) of text need about %d px but the box is %d px tall (shorten, shrink or enlarge)"
                 % (e["label"], e["lines"], bottom - y, h))
        e["_bottom"] = bottom
    # a block that wraps more than planned can run into the text laid out under it,
    # even while both still sit inside the card (a title spilling over its subtitle)
    for e in entries:
        x, y, w, h = e["box"]
        for o in entries:
            if o is e:
                continue
            ox, oy, ow, oh = o["box"]
            side = min(x + w, ox + ow) - max(x, ox)
            if oy > y + 4 and y + h <= oy + 6 and side > 0.3 * min(w, ow) and e.get("_bottom", 0) > oy + o["top"] + 6:
                warn("%s: %d line(s) of text run about %d px into %s below it (shorten, shrink or enlarge)"
                     % (e["label"], e["lines"], e["_bottom"] - oy - o["top"], o["label"].split(") ")[-1]))


def _style_run(run, rs, spec, p, preset, fonts_override):
    role = rs.get("font") or p.get("font") or spec.get("font", "body")
    fam = font_family(role, preset, fonts_override)
    f = run.font
    f.name = fam
    f.size = Pt(p.get("size", spec.get("size", 24)))
    f.bold = bool(rs.get("bold") or p.get("bold", spec.get("bold", False)))
    f.italic = bool(p.get("italic", spec.get("italic", False)))
    col = (p.get("accent_color", spec.get("accent_color", "$accent")) if rs.get("accent")
           else p.get("color", spec.get("color", "$text")))
    f.color.rgb = RGBColor.from_string(pcolor(col, preset))
    rPr = run._r.get_or_add_rPr()
    rPr.set("lang", spec.get("lang", DEFAULT_LANG[0]))
    grad = p.get("text_gradient", spec.get("text_gradient"))
    if grad and not rs.get("accent"):
        sf = rPr.find(A + "solidFill")
        sf.addprevious(_grad_fill(grad, preset))
        rPr.remove(sf)
    timg = spec.get("_text_image")
    if timg and not rs.get("accent") and not grad:
        rid, src = timg
        bf = etree.Element(A + "blipFill", dpi="0", rotWithShape="1")
        etree.SubElement(bf, A + "blip").set(qn("r:embed"), rid)
        etree.SubElement(bf, A + "srcRect", **{k: str(int(round(v * 100000))) for k, v in src.items() if v})
        etree.SubElement(etree.SubElement(bf, A + "stretch"), A + "fillRect")
        sf = rPr.find(A + "solidFill")
        sf.addprevious(bf)
        rPr.remove(sf)
    ttex = p.get("text_texture", spec.get("text_texture"))
    if ttex and not rs.get("accent") and not grad and not timg:
        sf = rPr.find(A + "solidFill")
        sf.addprevious(_tile_blip(run.part, ttex, _BASE[0]))
        rPr.remove(sf)
    outline = p.get("text_outline", spec.get("text_outline"))
    if outline:
        o = outline if isinstance(outline, dict) else {"color": outline}
        ln = etree.Element(A + "ln", w=str(int(o.get("width", 2) * PX)))
        if o.get("color", "$accent") == "none":
            etree.SubElement(ln, A + "noFill")
        else:
            sfl = etree.SubElement(ln, A + "solidFill")
            sfl.append(_srgb(pcolor(o.get("color", "$accent"), preset), o.get("alpha")))
        _insert_in_order(rPr, ln, RPR_ORDER)
        if o.get("hollow"):          # outline-only lettering
            fill = rPr.find(A + "solidFill")
            if fill is None:
                fill = rPr.find(A + "gradFill")
            if fill is not None:
                fill.addprevious(etree.Element(A + "noFill"))
                rPr.remove(fill)
    if spec.get("tracking") or p.get("tracking"):
        rPr.set("spc", str(int((p.get("tracking") or spec.get("tracking")) * 100)))
    alpha = p.get("alpha", spec.get("text_alpha"))
    if alpha is not None and alpha < 1:
        clr = rPr.find(A + "solidFill").find(A + "srgbClr")
        etree.SubElement(clr, A + "alpha", val=str(int(alpha * 100000)))
    glow, shadow = spec.get("glow"), spec.get("text_shadow")
    if glow or shadow:
        _insert_in_order(rPr, _effect_lst(glow, shadow, preset), RPR_ORDER)
    for tag in ("ea", "cs"):
        if rPr.find(A + tag) is None:
            _insert_in_order(rPr, etree.Element(A + tag, typeface=fam), RPR_ORDER)


def _text_image(shape, spec, box):
    """Resolve `text_image` for a text box: the picture is embedded once and
    stretched over the whole box (that is how PowerPoint fills text with a
    picture), cropped so it covers `window` (default: the box itself). Give the
    text box the same box as a photo panel, or the same window, and the letters
    carry exactly the part of the photo that lies behind them."""
    ti = spec.get("text_image")
    if not ti:
        return spec
    if isinstance(ti, str):
        ti = {"src": ti}
    path = _resolve(_BASE[0], ti["src"])
    path = _fx_copy(path, ti, box)
    _, rid = shape.part.get_or_add_image_part(path)
    with Image.open(path) as im:
        iw, ih = im.size
    win = ti.get("window", list(box))
    wx, wy, ww, wh = [0, 0, GW, GH] if win == "slide" else win
    sc = max(ww / iw, wh / ih)
    pw, ph = iw * sc, ih * sc
    px0, py0 = wx + (ww - pw) / 2, wy + (wh - ph) / 2
    src = {"l": (box[0] - px0) / pw, "t": (box[1] - py0) / ph,
           "r": 1 - (box[0] + box[2] - px0) / pw, "b": 1 - (box[1] + box[3] - py0) / ph}
    return dict(spec, _text_image=(rid, src))


def fill_text(shape, spec, preset, fonts_override, box, label):
    spec = _text_image(shape, spec, box)
    tf = shape.text_frame
    tf.word_wrap = spec.get("wrap", True) is not False
    tf.auto_size = MSO_AUTO_SIZE.NONE
    ins = _insets(spec)
    if ins is not None:
        tf.margin_left, tf.margin_top, tf.margin_right, tf.margin_bottom = [emu(v) for v in ins]
    tf.vertical_anchor = VALIGN.get(spec.get("valign", "top"), MSO_ANCHOR.TOP)
    paras = _paragraphs(spec)
    for i, p in enumerate(paras):
        para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        para.alignment = ALIGN.get(p.get("align", spec.get("align", "left")), PP_ALIGN.LEFT)
        ls = p.get("line_spacing", spec.get("line_spacing"))
        if ls:
            para.line_spacing = ls
        sa = p.get("space_after", spec.get("space_after"))
        if sa:
            para.space_after = Pt(sa)
        bullet = p.get("bullet", spec.get("bullet"))
        if bullet:
            pPr = para._p.get_or_add_pPr()
            size = p.get("size", spec.get("size", 24))
            pPr.set("marL", str(int(size * 1.4 * 12700)))
            pPr.set("indent", str(-int(size * 1.4 * 12700)))
            bc = etree.SubElement(pPr, A + "buClr")
            bc.append(_srgb(pcolor(p.get("bullet_color", spec.get("bullet_color", "$accent")), preset)))
            etree.SubElement(pPr, A + "buChar", char=bullet if isinstance(bullet, str) else "•")
        for txt, rs in _runs(p.get("text", "")):
            run = para.add_run()
            # caps are typed in, not cap="all": LibreOffice drops words of transparent all-caps runs
            run.text = txt.upper() if p.get("caps", spec.get("caps")) else txt
            _style_run(run, rs, spec, p, preset, fonts_override)
    _text_warp(shape, spec)
    if spec.get("long_shadow"):
        _long_shadow(tf._txBody.find(A + "bodyPr"), spec, preset)
    if spec.get("check_fit", True) and not spec.get("text_warp"):
        _fit_check(spec, paras, lambda p: font_family(p.get("font", spec.get("font", "body")), preset,
                                                      fonts_override), box, label)



# --------------------------------------------------------------------------
# picture checks: cut-out edges and searchlight coverage
# --------------------------------------------------------------------------
_ALPHA = {}


def _alpha(path):
    """Alpha channel of a picture as a numpy array, or None if it has none."""
    if path not in _ALPHA:
        a = None
        try:
            with Image.open(path) as im:
                if im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info):
                    a = np.asarray(im.convert("RGBA"))[..., 3]
        except Exception:  # noqa: BLE001
            a = None
        _ALPHA[path] = a
    return _ALPHA[path]


_HAZE_SEEN = set()


def _haze_check(path, label):
    """A cut-out whose 'empty' area is still faintly opaque shows as a box once it
    sits on a coloured, lit or photo area. Flag it once per file."""
    a = _alpha(path)
    if a is None or path in _HAZE_SEEN:
        return
    _HAZE_SEEN.add(path)
    h, w = a.shape
    r = max(2, int(min(h, w) * 0.02))
    ring = np.concatenate([a[:r].ravel(), a[-r:].ravel(), a[:, :r].ravel(), a[:, -r:].ravel()])
    if (ring == 255).mean() > 0.5:          # an opaque picture, not a cut-out
        return
    haze = ((a > 0) & (a < 24)).mean()
    if (ring > 0).mean() > 0.5 and haze > 0.2:
        warn("%s: %s has a faint, nearly transparent background (alpha 1-23 on %d%% of its pixels, up to "
             "its edges), which shows as a box on lit or coloured areas; clean it with "
             "scripts/clean_alpha.py and rebuild" % (label, os.path.basename(path), round(haze * 100)))


def _beam_coverage(beam, path, box):
    """Share of a cut-out's visible pixels that fall inside a searchlight beam."""
    a = _alpha(path)
    if a is None:
        return None
    h, w = a.shape
    step = max(1, int(max(h, w) / 90))
    ys, xs = np.mgrid[0:h:step, 0:w:step]
    m = a[ys, xs] > 60
    if not m.any():
        return None
    px = box[0] + xs[m] / w * box[2]
    py = box[1] + ys[m] / h * box[3]
    ang = math.radians(beam["angle"])
    ux, uy = math.cos(ang), math.sin(ang)
    vx, vy = px - beam["apex"][0], py - beam["apex"][1]
    along = vx * ux + vy * uy
    perp = np.abs(vx * uy - vy * ux)
    inside = (along > 0) & (perp <= along * math.tan(math.radians(beam["spread"] / 2)))
    return float(inside.mean())


def _searchlight_check(placed, beams, label_of):
    """Warn when a searchlight cone cuts through a cut-out figure under it: lit
    on one side, dark on the other. A figure should be in the beam or out of it."""
    for bz, beam, blabel in beams:
        for z, path, box, label in placed:
            if z > bz:
                continue                    # drawn above the dark cover: never dimmed
            cov = _beam_coverage(beam, path, box)
            if cov is not None and 0.02 < cov < 0.98:
                warn("%s: the searchlight %s lights only %d%% of %s; part of the figure sits in the dark. "
                     "Aim the beam at it (raise the apex, widen the spread, move the figure) so it lights "
                     "the whole figure, or keep the figure out of the beam"
                     % (label_of, blabel, round(cov * 100), label))

# --------------------------------------------------------------------------
# elements
# --------------------------------------------------------------------------
def _resolve(base, path):
    p = path if os.path.isabs(path) else os.path.join(base, path)
    if not os.path.exists(p):
        raise FileNotFoundError("image/video not found: %s" % p)
    return p


def _img_box(path, box):
    if len(box) == 3 or box[3] in (None, 0):
        with Image.open(path) as im:
            w, h = im.size
        return [box[0], box[1], box[2], box[2] * h / w]
    return list(box)


_FX_DIR = []
_BASE = ["."]               # storyboard folder, for pictures named inside text specs


def _fx_copy(path, spec, box):
    """A blurred copy of a picture (cached): `blur` is the radius in design px at
    the size the picture is placed, so the same number looks the same on any source.
    Cut-outs keep their transparency and get soft edges, like a lens out of focus."""
    r = float(spec.get("blur") or 0)
    if r <= 0:
        return path
    if not _FX_DIR:
        _FX_DIR.append(tempfile.mkdtemp(prefix="cslides_fx_"))
    key = "%s_%s_%.1f_%d" % (os.path.basename(path), int(os.path.getmtime(path)), r, int(box[2]))
    out = os.path.join(_FX_DIR[0], re.sub(r"[^A-Za-z0-9_.-]", "_", key) + ".png")
    if not os.path.exists(out):
        from PIL import ImageFilter
        with Image.open(path) as im:
            im = im.convert("RGBA")
            rad = r * im.size[0] / max(1.0, float(box[2]))
            if im.size[0] > 2600:          # big sources: blur at a smaller size, the result is soft anyway
                k = 2600.0 / im.size[0]
                im = im.resize((2600, int(im.size[1] * k)), Image.LANCZOS)
                rad *= k
            a = np.asarray(im)
            if a[..., 3].min() == 255:     # opaque photo: pad by edge pixels so the borders stay solid
                pad = int(rad * 3) + 2
                big = Image.fromarray(np.pad(a, ((pad, pad), (pad, pad), (0, 0)), mode="edge"), "RGBA")
                big = big.filter(ImageFilter.GaussianBlur(rad))
                im = big.crop((pad, pad, pad + im.size[0], pad + im.size[1])).convert("RGB")
            else:
                # premultiply, so the transparent surround does not bleed dark into the subject
                f = a.astype(np.float32) / 255.0
                pm = np.dstack([f[..., :3] * f[..., 3:4], f[..., 3:4]])
                pmi = Image.fromarray((pm * 255).astype(np.uint8), "RGBA").filter(ImageFilter.GaussianBlur(rad))
                b = np.asarray(pmi).astype(np.float32) / 255.0
                al = np.clip(b[..., 3:4], 1e-4, 1)
                rgb = np.clip(b[..., :3] / al, 0, 1)
                im = Image.fromarray((np.dstack([rgb, b[..., 3:4]]) * 255).astype(np.uint8), "RGBA")
            im.save(out)
    return out


def _blip_effects(pic, spec):
    """Native picture recolours PowerPoint keeps editable: grayscale, brightness, contrast."""
    blip = pic._element.find(".//" + A + "blip")
    if spec.get("grayscale"):
        blip.insert(0, etree.Element(A + "grayscl"))
    b, c = spec.get("brightness"), spec.get("contrast")
    if b or c:
        lum = etree.Element(A + "lum")
        if b:
            lum.set("bright", str(int(float(b) * 1000)))
        if c:
            lum.set("contrast", str(int(float(c) * 1000)))
        blip.insert(0, lum)


def add_image(slide, spec, box, base, preset):
    path = _resolve(base, spec["src"])
    box = _img_box(path, box)
    path = _fx_copy(path, spec, box)
    pic = slide.shapes.add_picture(path, emu(box[0]), emu(box[1]), emu(box[2]), emu(box[3]))
    if spec.get("fit") == "cover":
        with Image.open(path) as im:
            iw, ih = im.size
        ia, ba = iw / ih, box[2] / box[3]
        if ia > ba:
            c = (1 - ba / ia) / 2
            pic.crop_left = pic.crop_right = c
        elif ia < ba:
            c = (1 - ia / ba) / 2
            pic.crop_top = pic.crop_bottom = c
    win = spec.get("window")  # the photo covers this area; the box is a window onto it
    if win:
        wx, wy, ww, wh = [0, 0, GW, GH] if win == "slide" else win
        with Image.open(path) as im:
            iw, ih = im.size
        sc = max(ww / iw, wh / ih)
        pw, ph = iw * sc, ih * sc
        px0, py0 = wx + (ww - pw) / 2, wy + (wh - ph) / 2
        pic.crop_left = (box[0] - px0) / pw
        pic.crop_top = (box[1] - py0) / ph
        pic.crop_right = 1 - (box[0] + box[2] - px0) / pw
        pic.crop_bottom = 1 - (box[1] + box[3] - py0) / ph
    crop = spec.get("crop")   # [left, top, right, bottom] fractions
    if crop:
        pic.crop_left, pic.crop_top, pic.crop_right, pic.crop_bottom = crop
    if spec.get("mask"):      # picture clipped to a shape: circle, hexagon, pill, block_arc, ...
        m = spec["mask"]
        adj = spec.get("adj")
        if m == "pill" and adj is None:
            adj = [50000]
        _set_geom(pic._element.spPr, prst_name(m), adj)
    if spec.get("line"):
        pic.line.color.rgb = RGBColor.from_string(pcolor(spec["line"], preset))
        pic.line.width = emu(spec.get("line_width", 2))
    if spec.get("opacity") is not None and spec["opacity"] < 1:
        blip = pic._element.find(".//" + A + "blip")
        blip.insert(0, etree.Element(A + "alphaModFix", amt=str(int(spec["opacity"] * 100000))))
    _blip_effects(pic, spec)
    if spec.get("rotation"):
        pic.rotation = spec["rotation"]
    if spec.get("flip"):
        xfrm = pic._element.spPr.find(A + "xfrm")
        xfrm.set("flipH" if spec["flip"] == "h" else "flipV", "1")
    if spec.get("shadow") or spec.get("glow") or spec.get("soft_edge"):
        _insert_in_order(pic._element.spPr, _effect_lst(spec.get("glow"), spec.get("shadow"), preset,
                                                        spec.get("soft_edge")), SPPR_ORDER)
    _tilt3d(pic._element.spPr, spec.get("tilt3d"))
    return pic


def add_shape(slide, spec, box, preset, fonts_override, label):
    kind = spec.get("shape", "rect")
    if kind == "line":
        x, y, w, h = box
        ln = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, emu(x), emu(y), emu(x + w), emu(y + h))
        _strip_style(ln)
        ln.line.color.rgb = RGBColor.from_string(pcolor(spec.get("line", "$accent"), preset))
        ln.line.width = emu(spec.get("line_width", 3))
        lnel = ln._element.spPr.find(A + "ln")
        if spec.get("dash"):
            _insert_in_order(lnel, etree.Element(A + "prstDash", val=spec["dash"]), LN_ORDER)
        _line_ends(lnel, spec)
        if spec.get("rotation"):
            ln.rotation = spec["rotation"]
        return ln
    if kind in SHAPES:
        shp = slide.shapes.add_shape(SHAPES[kind], emu(box[0]), emu(box[1]), emu(box[2]), emu(box[3]))
    else:
        shp = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, emu(box[0]), emu(box[1]), emu(box[2]), emu(box[3]))
        _set_geom(shp._element.spPr, prst_name(kind), spec.get("adj"))
    _strip_style(shp)
    if kind == "pill":
        shp.adjustments[0] = 0.5
    elif kind in ("round", "seal"):
        shp.adjustments[0] = spec.get("radius", 0.12 if kind == "round" else 0.08)
    if spec.get("adj") and kind in SHAPES:
        _set_geom(shp._element.spPr, prst_name(kind), spec["adj"])
    if spec.get("rotation"):
        shp.rotation = spec["rotation"]
    if spec.get("flip"):
        shp._element.spPr.find(A + "xfrm").set("flipH" if spec["flip"] == "h" else "flipV", "1")
    _set_fill(shp, spec, preset)
    _texture_shape(shp, spec)
    _photo_fill(shp, spec, box)
    _sketch(shp, spec, preset)
    _tilt3d(shp._element.spPr, spec.get("tilt3d"))
    if not (spec.get("text") or spec.get("paragraphs")):
        _long_shadow(shp._element.spPr, spec, preset, SPPR_ORDER)
    if spec.get("text") or spec.get("paragraphs"):
        s = dict(spec)
        s["glow"] = spec.get("text_glow")  # shape glow stays on the shape, not its text
        s.setdefault("valign", "middle")
        s.setdefault("align", "center")
        if kind == "seal":
            s.setdefault("inset", 0)
        s["_geom_inset"] = geom_inset(kind, box, spec.get("radius"))
        fill_text(shp, s, preset, fonts_override, box, label)
    return shp


def add_text(slide, spec, box, preset, fonts_override, label):
    tb = slide.shapes.add_textbox(emu(box[0]), emu(box[1]), emu(box[2]), emu(box[3]))
    fill_text(tb, spec, preset, fonts_override, box, label)
    if spec.get("rotation"):
        tb.rotation = spec["rotation"]
    _tilt3d(tb._element.spPr, spec.get("tilt3d"))
    return tb


def add_path(slide, spec, box, preset, fonts_override=None, label="path"):
    """Freeform shape from commands relative to its box:
    [["M",x,y], ["L",x,y], ["C",x1,y1,x2,y2,x,y], ["Q",x1,y1,x,y], ["Z"]] (design px)."""
    shp = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, emu(box[0]), emu(box[1]), emu(box[2]), emu(box[3]))
    _strip_style(shp)
    spPr = shp._element.spPr
    pg = spPr.find(A + "prstGeom")
    k = 100.0     # path units per px
    cg = etree.Element(A + "custGeom")
    for t in ("avLst", "gdLst", "ahLst", "cxnLst"):
        etree.SubElement(cg, A + t)
    etree.SubElement(cg, A + "rect", l="0", t="0", r="r", b="b")
    pl = etree.SubElement(cg, A + "pathLst")
    path = etree.SubElement(pl, A + "path", w=str(int(box[2] * k)), h=str(int(box[3] * k)))
    if spec.get("fill") in (None, "none") and not any(spec.get(k) for k in ("gradient", "photo", "texture")):
        path.set("fill", "none")

    def pt(parent, x, y):
        etree.SubElement(parent, A + "pt", x=str(int(round(x * k))), y=str(int(round(y * k))))
    for c in spec["commands"]:
        op, v = c[0].upper(), c[1:]
        if op == "M":
            pt(etree.SubElement(path, A + "moveTo"), *v)
        elif op == "L":
            pt(etree.SubElement(path, A + "lnTo"), *v)
        elif op == "C":
            e = etree.SubElement(path, A + "cubicBezTo")
            pt(e, v[0], v[1]), pt(e, v[2], v[3]), pt(e, v[4], v[5])
        elif op == "Q":
            e = etree.SubElement(path, A + "quadBezTo")
            pt(e, v[0], v[1]), pt(e, v[2], v[3])
        elif op == "Z":
            etree.SubElement(path, A + "close")
        else:
            raise SystemExit("path: unknown command %r" % c[0])
    pg.addprevious(cg)
    spPr.remove(pg)
    if spec.get("rotation"):
        shp.rotation = spec["rotation"]
    _set_fill(shp, spec, preset)
    _texture_shape(shp, spec)
    _photo_fill(shp, spec, box)
    _long_shadow(spPr, spec, preset, SPPR_ORDER)
    if spec.get("text") or spec.get("paragraphs"):
        s = dict(spec)
        s["glow"] = spec.get("text_glow")
        s.setdefault("valign", "middle")
        s.setdefault("align", "center")
        fill_text(shp, s, preset, fonts_override, box, label)
    if spec.get("line"):
        ln = spPr.find(A + "ln")
        ln.set("cap", spec.get("cap", "rnd"))
        _insert_in_order(ln, etree.Element(A + "round"), ["noFill", "solidFill", "gradFill", "pattFill",
                                                            "prstDash", "custDash", "round", "bevel", "miter",
                                                            "headEnd", "tailEnd", "extLst"])
    _sketch(shp, spec, preset)
    _tilt3d(spPr, spec.get("tilt3d"))
    return shp



# --------------------------------------------------------------------------
# 9Slide reels (Dec 2026): text warp, long shadow, sketched lines, tiled
# textures, pivot groups and master-slide watermarks
# --------------------------------------------------------------------------
WARPS = {"circle": "textCircle", "arch_up": "textArchUp", "arch_down": "textArchDown",
         "button": "textButton", "wave": "textWave1", "wave2": "textWave2", "double_wave": "textDoubleWave1",
         "inflate": "textInflate", "bulge": "textInflate", "deflate": "textDeflate",
         "triangle": "textTriangle", "triangle_down": "textTriangleInverted", "chevron": "textChevron",
         "chevron_down": "textChevronInverted", "slant_up": "textSlantUp", "slant_down": "textSlantDown",
         "curve_up": "textCurveUp", "curve_down": "textCurveDown", "can_up": "textCanUp",
         "can_down": "textCanDown", "fade_right": "textFadeRight", "fade_left": "textFadeLeft",
         "fade_up": "textFadeUp", "fade_down": "textFadeDown", "stop": "textStop", "ring": "textRingInside"}


def _text_warp(shape, spec):
    """WordArt Transform (Text Effects > Transform): `text_warp` "circle" (text round a circle,
    the box should be square), "arch_up", "wave", ... Optional `warp_adj` list (raw units)."""
    w = spec.get("text_warp")
    if not w:
        return
    prst = WARPS.get(w, w)
    bp = shape.text_frame._txBody.find(A + "bodyPr")
    tw = etree.Element(A + "prstTxWarp", prst=prst)
    av = etree.SubElement(tw, A + "avLst")
    for i, v in enumerate(spec.get("warp_adj") or []):
        etree.SubElement(av, A + "gd", name="adj" if i == 0 and len(spec["warp_adj"]) == 1 else "adj%d" % (i + 1),
                         fmla="val %d" % int(v))
    bp.insert(0, tw)


_OBLIQUE = {"br": "obliqueBottomRight", "bl": "obliqueBottomLeft", "tr": "obliqueTopRight",
            "tl": "obliqueTopLeft", "b": "obliqueBottom", "r": "obliqueRight", "l": "obliqueLeft",
            "t": "obliqueTop"}


def _long_shadow(parent, spec, preset, order=None):
    """Long shadow the way the reels build it: a very deep 3-D extrusion in a flat, darker colour
    seen through an oblique camera (PowerPoint 2010+). `long_shadow`: true or {"color", "length" px,
    "direction": br|bl|tr|tl}. On text it goes into the text body, so the letters cast it."""
    ls = spec.get("long_shadow")
    if not ls:
        return
    ls = ls if isinstance(ls, dict) else {}
    sc = etree.Element(A + "scene3d")
    etree.SubElement(sc, A + "camera", prst=_OBLIQUE.get(ls.get("direction", "br"), "obliqueBottomRight"))
    etree.SubElement(sc, A + "lightRig", rig="flat", dir="t")
    sp3d = etree.Element(A + "sp3d", extrusionH=str(int(float(ls.get("length", 600)) * PX)),
                         prstMaterial="flat")
    ec = etree.SubElement(sp3d, A + "extrusionClr")
    ec.append(_srgb(pcolor(ls.get("color", "000000"), preset), ls.get("alpha")))
    if order:
        _insert_in_order(parent, sc, order)
        _insert_in_order(parent, sp3d, order)
    else:
        parent.append(sc)
        parent.append(sp3d)


SKETCH_NS = "http://schemas.microsoft.com/office/drawing/2018/sketchyshapes"
SKETCH_TYPES = {"curved": "lineSketchCurved", "freehand": "lineSketchFreehand",
                "scribble": "lineSketchScribble", "none": "lineSketchNone"}


def _sketch(shape, spec, preset):
    """PowerPoint 365 'Sketched' outline (Format Shape > Line > Sketched style): hand-drawn look.
    `sketch`: "curved" | "freehand" | "scribble". Older PowerPoint and LibreOffice draw the plain line."""
    kind = spec.get("sketch")
    if not kind:
        return
    spPr = shape._element.spPr
    ln = spPr.find(A + "ln")
    if ln is None or ln.find(A + "noFill") is not None:
        shape.line.color.rgb = RGBColor.from_string(pcolor(spec.get("line", "$text"), preset))
        shape.line.width = emu(spec.get("line_width", 3))
        ln = spPr.find(A + "ln")
    geom = spPr.find(A + "prstGeom")
    if geom is None:
        geom = spPr.find(A + "custGeom")
    ext_lst = ln.find(A + "extLst")
    if ext_lst is None:
        ext_lst = etree.SubElement(ln, A + "extLst")
    ext = etree.SubElement(ext_lst, A + "ext", uri="{C807C97D-BFC1-408E-A445-0C87EB9F89A2}")
    seed = int(hashlib.md5(str(spec.get("name", id(spec))).encode()).hexdigest()[:7], 16)
    props = etree.SubElement(ext, "{%s}lineSketchStyleProps" % SKETCH_NS, nsmap={"ask": SKETCH_NS},
                             sd=str(seed))
    if geom is not None:
        props.append(copy.deepcopy(geom))
    typ = etree.SubElement(props, "{%s}type" % SKETCH_NS)
    etree.SubElement(typ, "{%s}%s" % (SKETCH_NS, SKETCH_TYPES.get(kind, "lineSketchCurved")))


def _tile_blip(part, spec_tex, base):
    """a:blipFill that tiles a picture (Fill > Picture or texture > Tile): patterns, gold foil, paper."""
    t = spec_tex if isinstance(spec_tex, dict) else {"src": spec_tex}
    path = _resolve(base, t["src"])
    _, rid = part.get_or_add_image_part(path)
    sc = float(t.get("scale", 0.5))
    bf = etree.Element(A + "blipFill", dpi="0", rotWithShape="1")
    bl = etree.SubElement(bf, A + "blip")
    bl.set(qn("r:embed"), rid)
    if t.get("alpha") is not None and float(t["alpha"]) < 1:
        etree.SubElement(bl, A + "alphaModFix", amt=str(int(float(t["alpha"]) * 100000)))
    etree.SubElement(bf, A + "srcRect")
    etree.SubElement(bf, A + "tile", tx="0", ty="0", sx=str(int(sc * 100000)), sy=str(int(sc * 100000)),
                     flip=t.get("flip", "none"), algn="tl")
    return bf


def _texture_shape(shape, spec):
    tex = spec.get("texture")
    if not tex:
        return
    spPr = shape._element.spPr
    for tag in ("noFill", "solidFill", "gradFill", "blipFill", "pattFill"):
        for e in spPr.findall(A + tag):
            spPr.remove(e)
    _insert_in_order(spPr, _tile_blip(shape.part, tex, _BASE[0]), SPPR_ORDER)


def _pivot_point(spec, box):
    pv = spec.get("pivot")
    x, y, w, h = box
    if isinstance(pv, str):
        return {"top": (x + w / 2, y), "bottom": (x + w / 2, y + h), "left": (x, y + h / 2),
                "right": (x + w, y + h / 2), "center": (x + w / 2, y + h / 2),
                "top_left": (x, y), "top_right": (x + w, y), "bottom_left": (x, y + h),
                "bottom_right": (x + w, y + h)}[pv]
    return float(pv[0]), float(pv[1])


def pivot_group(slide, shp, spec, box):
    """Turn about a chosen point (a clock hand about the dial centre, a lamp about its hook, an arm
    about the shoulder): the reels' trick, done for you. The element goes in a group with an
    invisible copy of its box mirrored through the pivot, so the group's centre IS the pivot; Spin,
    Teeter, `swing` and a Morph change of `rotation` then turn it about that point. The group takes
    the element's name and rotation."""
    px, py = _pivot_point(spec, box)
    x, y, w, h = box
    grp = slide.shapes.add_group_shape([shp])
    cw = grp.shapes.add_shape(MSO_SHAPE.RECTANGLE, emu(2 * px - x - w), emu(2 * py - y - h), emu(w), emu(h))
    _strip_style(cw)
    cw.fill.background()
    cw.line.fill.background()
    nm = spec.get("name", "pivot")
    shp.name = "!!%s_body" % nm
    cw.name = "!!%s_pivot" % nm
    rot = spec.get("rotation")
    if rot:
        shp.rotation = 0
        grp._element.grpSpPr.find(A + "xfrm").set("rot", str(int(round((float(rot) % 360) * 60000))))
    return grp


def add_master_elements(prs, sb, base, preset, fonts_override):
    """Deck-level `master`: elements drawn on the slide master, so they sit on every slide and
    cannot be clicked, moved or deleted from Normal view (a watermark or a logo that protects
    the deck, 9Slide #139). Edit them in View > Slide Master."""
    m = sb.get("master")
    if not m:
        return
    master = prs.slide_master
    tmp = prs.slides.add_slide(prs.slide_layouts[6])      # built here, then moved onto the master
    tree = master.shapes._spTree
    for i, el in enumerate(m.get("elements", [])):
        box = el.get("box", [0, 0, GW, GH])
        t = el.get("type", "text")
        label = "master %s" % el.get("name", t + str(i))
        shp = add_any(tmp, el, box, base, preset, fonts_override, label)
        shp.name = "master " + el.get("name", t + str(i))
        xml = shp._element
        for node in xml.iter():
            for att in (qn("r:embed"), qn("r:link")):
                rid = node.get(att)
                if rid:
                    node.set(att, master.part.relate_to(tmp.part.related_part(rid), tmp.part.rels[rid].reltype))
        ext = tree.find(qn("p:extLst"))
        if ext is not None:
            ext.addprevious(xml)
        else:
            tree.append(xml)
    sld_ids = prs.slides._sldIdLst
    for sid in list(sld_ids):
        if prs.part.related_part(sid.rId) is tmp.part:
            prs.part.drop_rel(sid.rId)
            sld_ids.remove(sid)


def _photo_crop(path, win, box):
    """The part of a picture that a shape at `box` shows when the picture covers `win`, as its
    own file (cached). Areas past the picture's edge repeat its edge pixels."""
    if not _FX_DIR:
        _FX_DIR.append(tempfile.mkdtemp(prefix="cslides_fx_"))
    key = "%s_%d_win%s_box%s" % (os.path.basename(path), int(os.path.getmtime(path)),
                                 "_".join("%d" % v for v in win), "_".join("%d" % v for v in box))
    out = os.path.join(_FX_DIR[0], re.sub(r"[^A-Za-z0-9_.-]", "_", key) + ".png")
    if os.path.exists(out):
        return out
    with Image.open(path) as im:
        im = im.convert("RGBA")
        iw, ih = im.size
        wx, wy, ww, wh = win
        sc = max(ww / float(iw), wh / float(ih))          # cover the window
        px0, py0 = wx + (ww - iw * sc) / 2, wy + (wh - ih * sc) / 2
        l, t = (box[0] - px0) / sc, (box[1] - py0) / sc   # box in source pixels
        r, btm = l + box[2] / sc, t + box[3] / sc
        pad = int(max(0, -l, -t, r - iw, btm - ih)) + 2
        a = np.asarray(im)
        if pad > 2:
            a = np.pad(a, ((pad, pad), (pad, pad), (0, 0)), mode="edge")
        big = Image.fromarray(a, "RGBA")
        crop = big.crop((int(round(l + pad if pad > 2 else l)), int(round(t + pad if pad > 2 else t)),
                         int(round(r + pad if pad > 2 else r)), int(round(btm + pad if pad > 2 else btm))))
        k = min(1.0, 2600.0 / max(crop.size))
        if k < 1:
            crop = crop.resize((int(crop.size[0] * k), int(crop.size[1] * k)), Image.LANCZOS)
        if np.asarray(crop)[..., 3].min() == 255:
            crop = crop.convert("RGB")
        crop.save(out)
    return out


def _photo_fill(shape, spec, box):
    """`photo` on a shape or path: the picture fills it, laid out to cover `window` (default the
    box), so several pieces with the same window show one continuous photo (jigsaw pieces, shards,
    hexagon cells). Each piece gets its own cropped copy, which PowerPoint and LibreOffice draw
    the same way, and which travels with the piece when Morph moves it."""
    ph = spec.get("photo")
    if not ph:
        return
    ph = ph if isinstance(ph, dict) else {"src": ph}
    path = _resolve(_BASE[0], ph["src"])
    path = _fx_copy(path, ph, box)
    win = ph.get("window", list(box))
    win = [0, 0, GW, GH] if win == "slide" else [float(v) for v in win]
    path = _photo_crop(path, win, [float(v) for v in box])
    _, rid = shape.part.get_or_add_image_part(path)
    spPr = shape._element.spPr
    for tag in ("noFill", "solidFill", "gradFill", "blipFill", "pattFill"):
        for e in spPr.findall(A + tag):
            spPr.remove(e)
    bf = etree.Element(A + "blipFill", dpi="0", rotWithShape="1")
    bl = etree.SubElement(bf, A + "blip")
    bl.set(qn("r:embed"), rid)
    etree.SubElement(etree.SubElement(bf, A + "stretch"), A + "fillRect")
    _insert_in_order(spPr, bf, SPPR_ORDER)


def add_any(slide, el, box, base, preset, fonts_override, label):
    """One plain element (image, shape, text, path) or a nested group."""
    t = el.get("type", "text")
    if t == "image":
        return add_image(slide, el, box, base, preset)
    if t == "shape":
        return add_shape(slide, el, box, preset, fonts_override, label)
    if t == "path":
        return add_path(slide, el, box, preset, fonts_override, label)
    if t == "group":
        return add_group(slide, el, base, preset, fonts_override, label)
    return add_text(slide, el, box, preset, fonts_override, label)


def add_group(slide, el, base, preset, fonts_override, label):
    """`group`: its `elements` built and grouped, so they move, spin and Morph as one object
    (rings of `orbits`, a logo built from shapes). Children keep their own names (!!-prefixed)."""
    kids = []
    for j, c in enumerate(el.get("elements", [])):
        shp = add_any(slide, c, c.get("box", [0, 0, GW, GH]), base, preset, fonts_override,
                      "%s/%s" % (label, c.get("name", j)))
        shp.name = ("!!" + c["name"]) if c.get("name") else "%s part %d" % (el.get("name", "group"), j + 1)
        kids.append(shp)
    grp = slide.shapes.add_group_shape(kids)
    if el.get("rotation"):
        grp._element.grpSpPr.find(A + "xfrm").set("rot", str(int(round((float(el["rotation"]) % 360) * 60000))))
    return grp

def _media_seconds(path):
    try:
        out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of",
                              "default=nw=1:nk=1", path], capture_output=True, text=True, timeout=30)
        return float(out.stdout.strip())
    except Exception:  # noqa: BLE001
        return 60.0


FS_MAX = (1600, 900)    # a clip smaller than this on the 1920x1080 grid is hard to see from the room
FS_NOTES = []           # "slide N: clip X opens full screen on a click", printed after the build


def video_size(path):
    """(width, height) of a clip as it plays (phone clips with a rotation flag swapped)."""
    try:
        out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                              "stream=width,height:stream_tags=rotate:stream_side_data=rotation", "-of", "json",
                              path], capture_output=True, text=True, timeout=30)
        st = json.loads(out.stdout)["streams"][0]
        w, h = int(st["width"]), int(st["height"])
        rot = st.get("tags", {}).get("rotate") or next((str(d.get("rotation")) for d in st.get("side_data_list", [])
                                                        if "rotation" in d), "0")
        return (h, w) if abs(int(float(rot))) % 180 == 90 else (w, h)
    except Exception:  # noqa: BLE001
        return (1920, 1080)


def fit_slide(vw, vh):
    """The biggest box with the clip's shape that fits the slide, centred."""
    s = min(GW / float(vw), GH / float(vh))
    w, h = vw * s, vh * s
    return [round((GW - w) / 2), round((GH - h) / 2), round(w), round(h)]


def wants_fullscreen(el, box):
    """`fullscreen`: "auto" (default: clips smaller than FS_MAX), true or false."""
    fs = el.get("fullscreen", "auto")
    if fs == "auto":
        return box[2] < FS_MAX[0] and box[3] < FS_MAX[1]
    return bool(fs)


def text_width(text, family, size_pt, bold=False, tracking_pt=0.0):
    """Width in design px of one line (1 pt = 2 px on the grid)."""
    path = _font_file(family, bold, False)
    px = size_pt * 2
    if path:
        return ImageFont.truetype(path, int(round(px))).getlength(text) + tracking_pt * 2 * len(text)
    return len(text) * px * 0.55 + tracking_pt * 2 * len(text)


def lower_third(slide, name, kicker, title, preset, fonts_override, label, x=128, y=856):
    """Caption card + accent bar in a lower corner (recipe 12). Returns (card, bar)."""
    head = font_family("heading", preset, fonts_override)
    lab = font_family("label", preset, fonts_override)
    w = max(text_width(title, head, 22, True), text_width(kicker or "", lab, 11.5, True, 2)) + 64 + 40 + 16
    w = min(round(w), GW - 2 * x)
    h = 136
    paras = [{"text": title, "font": "heading", "size": 22, "bold": True, "color": "$text"}]
    if kicker:
        paras.insert(0, {"text": kicker, "font": "label", "size": 11.5, "bold": True, "color": "$accent",
                         "tracking": 2, "space_after": 4})
    card = add_shape(slide, {"shape": "round", "radius": 0.1, "fill": "$bg", "alpha": 0.86, "line": "$accent",
                             "line_width": 2, "line_alpha": 0.55, "align": "left", "valign": "middle", "inset": 0,
                             "shadow": {"blur": 24, "dist": 6, "angle": 90, "color": "000000", "alpha": 0.45},
                             "paragraphs": paras}, [x, y, w, h], preset, fonts_override, label)
    tf = card.text_frame
    tf.margin_left, tf.margin_right = emu(64), emu(40)
    tf.margin_top = tf.margin_bottom = emu(10)
    bar = add_shape(slide, {"shape": "pill", "fill": "$accent"}, [x + 22, y + 26, 8, h - 52], preset,
                    fonts_override, label)
    card.name, bar.name = "!!%s_card" % name, "!!%s_bar" % name
    return card, bar


def add_fullscreen_view(slide, el, base, tmpdir, preset, fonts_override, label):
    """A small clip's full-screen view: black backdrop, the same clip fitted to the
    slide and, with `caption`, a lower third. Hidden until the presenter clicks."""
    name = el.get("name", "video")
    path = _resolve(base, el["src"])
    bg = add_shape(slide, {"shape": "rect", "fill": "000000"}, [0, 0, GW, GH], preset, fonts_override, label)
    bg.name = "!!%s_fs_bg" % name
    vid, ms = add_video(slide, el, fit_slide(*video_size(path)), base, tmpdir)
    vid.name = "!!%s_fs" % name
    view = {"bg": bg, "vid": vid, "ms": ms, "mute": el.get("mute", True), "volume": el.get("volume", 80)}
    cap = el.get("caption")
    if cap:
        view["card"], view["bar"] = lower_third(slide, name + "_fs", cap.get("kicker"), cap["title"], preset,
                                                fonts_override, label)
    return view


def fullscreen_effects(tl, view):
    """Click: the backdrop fades in, the clip grows to full screen and plays from the
    start, the caption shows for about 3 s. Next click: back to the slide."""
    tl.add(view["bg"].shape_id, "fade", "click", 0, 0.35)
    tl.add(view["vid"].shape_id, "zoom", "with", 0, 0.45)
    tl.add_media(view["vid"].shape_id, view["ms"], start="with", loop=True, mute=view["mute"],
                 volume=view["volume"])
    if view.get("card") is not None:
        tl.add(view["bar"].shape_id, "wipe", "with", 0.5, 0.35, direction="down")
        tl.add(view["card"].shape_id, "wipe", "with", 0.6, 0.5, direction="left")
        tl.add(view["card"].shape_id, "wipe_out", "with", 3.6, 0.45, direction="right")
        tl.add(view["bar"].shape_id, "wipe_out", "with", 3.9, 0.3, direction="up")
    tl.add(view["vid"].shape_id, "fade_out", "click", 0, 0.3)
    tl.add(view["bg"].shape_id, "fade_out", "with", 0, 0.3)
    return [view[k].shape_id for k in ("bg", "card", "bar") if view.get(k) is not None]


def fullscreen_note(lang):
    if (lang or "vi").startswith("vi"):
        return "▶ Video: BẤM để xem toàn màn hình (chạy lại từ đầu), BẤM lần nữa để thu về."
    return "▶ Video: CLICK to play it full screen (from the start), CLICK again to go back."


def add_video(slide, spec, box, base, tmpdir):
    path = _resolve(base, spec["src"])
    poster = spec.get("poster")
    if poster:
        poster = _resolve(base, poster)
    else:
        poster = os.path.join(tmpdir, os.path.basename(path) + ".poster.png")
        at = "1" if _media_seconds(path) > 2 else "0"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", at, "-i", path, "-frames:v", "1", poster],
                       check=False)
        if not os.path.exists(poster):
            poster = None
    mov = slide.shapes.add_movie(path, emu(box[0]), emu(box[1]), emu(box[2]), emu(box[3]),
                                 poster_frame_image=poster, mime_type="video/mp4")
    return mov, int(_media_seconds(path) * 1000)


# --------------------------------------------------------------------------
# links
# --------------------------------------------------------------------------
JUMPS = {"next": "nextslide", "prev": "previousslide", "first": "firstslide", "last": "lastslide",
         "end": "endshow"}


def set_link(shape, target, slides_by_id):
    if target in JUMPS:
        cNvPr = shape._element.find(".//" + qn("p:cNvPr"))
        for old in cNvPr.findall(A + "hlinkClick"):
            cNvPr.remove(old)
        h = etree.SubElement(cNvPr, A + "hlinkClick")
        h.set(qn("r:id"), "")
        h.set("action", "ppaction://hlinkshowjump?jump=" + JUMPS[target])
    elif target.startswith("http"):
        shape.click_action.hyperlink.address = target
    else:
        if target not in slides_by_id:
            warn("link to unknown slide id %r" % target)
            return
        shape.click_action.target_slide = slides_by_id[target]


# --------------------------------------------------------------------------
# build
# --------------------------------------------------------------------------
def load_scenes(sb, base):
    scenes = {}
    for name, sc in sb.get("scenes", {}).items():
        layers, lbase = [], base
        if "kit" in sc:
            kp = _resolve(base, sc["kit"])
            with open(kp, encoding="utf-8") as f:
                kit = json.load(f)
            lbase = os.path.dirname(kp)
            layers = [dict(l, src=os.path.join(lbase, l["src"])) for l in kit["layers"]]
        for l in sc.get("layers", []):
            l = dict(l)
            l["src"] = l["src"] if os.path.isabs(l["src"]) else os.path.join(base, l["src"])
            # replace a kit layer with the same id, else add (optionally before another layer)
            idx = next((i for i, x in enumerate(layers) if x["id"] == l["id"]), None)
            if idx is not None:
                layers[idx] = dict(layers[idx], **l)
            elif l.get("before"):
                j = next((i for i, x in enumerate(layers) if x["id"] == l["before"]), len(layers))
                layers.insert(j, l)
            else:
                layers.append(l)
        only, exclude = sc.get("only"), set(sc.get("exclude", []))
        layers = [l for l in layers if (not only or l["id"] in only) and l["id"] not in exclude]
        scenes[name] = layers
    return scenes


def expand_animations(anims):
    out = []
    for a in anims:
        targets = a.get("targets") or [a.get("target")]
        st = a.get("stagger")
        for i, t in enumerate(targets):
            b = dict(a)
            b.pop("targets", None)
            b["target"] = t
            if i > 0 and st is not None:
                b["start"] = "with"
                b["delay"] = a.get("delay", 0) + st * i
            elif i > 0 and len(targets) > 1:
                b["start"] = "with"
            out.append(b)
    return out


LANG_TAGS = {"vi": "vi-VN", "en": "en-US", "ja": "ja-JP", "ko": "ko-KR", "zh": "zh-CN", "th": "th-TH",
             "fr": "fr-FR", "de": "de-DE", "es": "es-ES", "km": "km-KH", "lo": "lo-LA", "id": "id-ID"}


def resolve_lang(obj, langs, lang):
    """Replace every {"vi": ..., "en": ...} value (keys all in langs) by the chosen language."""
    if isinstance(obj, dict):
        if obj and set(obj) <= set(langs):
            return resolve_lang(obj.get(lang, obj[next(iter(obj))]), langs, lang)
        return {k: resolve_lang(v, langs, lang) for k, v in obj.items()}
    if isinstance(obj, list):
        return [resolve_lang(v, langs, lang) for v in obj]
    return obj


def _tokens(obj, tok):
    if isinstance(obj, str):
        for k, v in tok.items():
            obj = obj.replace("{%s}" % k, str(v))
        return obj
    if isinstance(obj, dict):
        return {k: _tokens(v, tok) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_tokens(v, tok) for v in obj]
    return obj


def prepare(sb, lang, tmpdir):
    """Resolve languages, register the brand, add repeated chrome and expand macros.
    Returns (storyboard, preset name)."""
    import copy
    sb = copy.deepcopy(sb)
    langs = sb.get("languages") or []
    if langs:
        lang = lang or sb.get("lang") or langs[0]
        if lang not in langs:
            raise SystemExit("language %r not in the storyboard's languages %s" % (lang, langs))
        sb["slides"] = [sp for sp in sb["slides"] if lang in sp.get("langs", langs)]
        sb = resolve_lang(sb, langs, lang)
    DEFAULT_LANG[0] = LANG_TAGS.get(lang or sb.get("lang", "vi"), lang or "vi-VN")
    if sb.get("brand"):
        sb["preset"] = register_brand(sb["brand"])
    preset = sb.get("preset", "ink")
    if preset not in PRESETS:
        raise SystemExit("unknown preset %r (have: %s)" % (preset, ", ".join(PRESETS)))
    fonts_override = sb.get("fonts")
    # repeated chrome: page numbers, logo, progress bar ... same names on every slide so Morph keeps them still
    ch = sb.get("chrome")
    if ch:
        skip = set(ch.get("skip", []))
        slides = sb["slides"]
        counted = [sp for i, sp in enumerate(slides, 1)
                   if sp.get("chrome", True) and sp.get("id", "s%d" % i) not in skip]
        total = len(slides) if ch.get("count", "all") == "all" else len(counted)
        k = 0
        for i, sp in enumerate(slides, 1):
            sid = sp.get("id", "s%d" % i)
            if not sp.get("chrome", True) or sid in skip:
                continue
            k += 1
            n = i if ch.get("count", "all") == "all" else k
            tok = {"n": n, "total": total, "n2": "%02d" % n, "total2": "%02d" % total, "id": sid,
                   "title": sb.get("title", ""), "pct": int(round(100.0 * n / max(1, total)))}
            els = _tokens(copy.deepcopy(ch["elements"]), tok)
            for e in els:     # progress bars: width scales with n/total
                if e.get("progress") and e.get("box"):
                    e["box"] = [e["box"][0], e["box"][1], e["box"][2] * n / max(1, total), e["box"][3]]
            sp["elements"] = (els + sp.get("elements", [])) if ch.get("back") else (sp.get("elements", []) + els)
    ctx = {"font_path": _font_file, "tmpdir": tmpdir,
           "family": lambda role: font_family(role, preset, fonts_override),
           "color": lambda c: pcolor(c, preset)}
    for sp in sb["slides"]:
        macros.expand(sp, ctx)
    return sb, preset


def adapt_template(prs, preset, fonts_override):
    """Widen the default 4:3 masters/layouts to 16:9 and set the theme fonts, so
    slides the person adds later in PowerPoint match the deck."""
    k = 16.0 / 12.0
    for master in prs.slide_masters:
        for holder in [master] + list(master.slide_layouts):
            for off in holder._element.iter(A + "off"):
                off.set("x", str(int(int(off.get("x")) * k)))
            for ext in holder._element.iter(A + "ext"):
                if ext.get("cx") is not None:
                    ext.set("cx", str(int(int(ext.get("cx")) * k)))
        try:
            from pptx.opc.constants import RELATIONSHIP_TYPE as RT
            theme = master.part.part_related_by(RT.THEME)
            root = etree.fromstring(theme.blob)
            for tag, role in (("majorFont", "heading"), ("minorFont", "body")):
                latin = root.find(".//" + A + tag + "/" + A + "latin")
                if latin is not None:
                    latin.set("typeface", font_family(role, preset, fonts_override))
            theme._blob = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)
        except Exception as e:  # noqa: BLE001
            warn("theme fonts not set (%s)" % e)


def build(sb_path, out_path, lang=None):
    base = os.path.dirname(os.path.abspath(sb_path))
    _BASE[0] = base
    with open(sb_path, encoding="utf-8") as f:
        sb = json.load(f)
    tmpdir = tempfile.mkdtemp(prefix="cslides_")
    sb, preset = prepare(sb, lang, tmpdir)
    fonts_override = sb.get("fonts")
    prs = Presentation()
    prs.slide_width, prs.slide_height = Emu(GW * PX), Emu(GH * PX)
    adapt_template(prs, preset, fonts_override)
    add_master_elements(prs, sb, base, preset, fonts_override)
    blank = prs.slide_layouts[6]
    scenes = load_scenes(sb, base)
    slides_by_id, pending_links = {}, []
    default_bg = PRESETS[preset]["colors"][PRESETS[preset]["background"]]

    for n, sp in enumerate(sb["slides"], 1):
        sid = sp.get("id", "s%d" % n)
        slide = prs.slides.add_slide(blank)
        slides_by_id[sid] = slide
        bg = sp.get("background", "$" + PRESETS[preset]["background"] if default_bg else None)
        if bg:
            slide.background.fill.solid()
            slide.background.fill.fore_color.rgb = RGBColor.from_string(pcolor(bg, preset))
        names = {}          # name -> shape
        cam = sp.get("camera")
        # scene layers
        if sp.get("scene"):
            if sp["scene"] not in scenes:
                raise SystemExit("slide %s: unknown scene %r" % (sid, sp["scene"]))
            hide = set(sp.get("hide", []))
            over = sp.get("layers", {})
            for l in scenes[sp["scene"]]:
                if l["id"] in hide:
                    continue
                l = dict(l, **over.get(l["id"], {}))
                box = cam_box(_img_box(l["src"], l["box"]), l.get("depth", 1.0), cam)
                pic = add_image(slide, l, box, base, preset)
                pic.name = "!!" + l["id"]
                names[l["id"]] = pic
        # elements
        placed, beams = [], []      # cut-outs and searchlight covers, for the coverage check
        cards, fits = [], []        # visible shapes and text blocks, for the overflow check
        for i, el in enumerate(sp.get("elements", [])):
            del FIT_PENDING[:]
            label = "slide %d (%s) %s" % (n, sid, el.get("name", el.get("type", "?") + str(i)))
            box = el.get("box", [0, 0, GW, GH])
            if "depth" in el:
                box = cam_box(box if el.get("type") != "image" else _img_box(_resolve(base, el["src"]), box),
                              el["depth"], cam)
                if isinstance(el.get("window"), list):
                    el = dict(el, window=cam_box(el["window"], el["depth"], cam))
            t = el.get("type", "text")
            if t == "image":
                shp = add_image(slide, el, box, base, preset)
                ipath = _resolve(base, el["src"])
                if not el.get("blur"):
                    _haze_check(ipath, label)
                if not any(el.get(k) for k in ("rotation", "crop", "window", "fit", "mask", "flip")):
                    placed.append((i, ipath, _img_box(ipath, box), el.get("name", os.path.basename(ipath))))
            elif t == "shape":
                shp = add_shape(slide, el, box, preset, fonts_override, label)
                if el.get("_beam"):
                    beams.append((i, el["_beam"], el.get("name", "beam")))
            elif t == "text":
                shp = add_text(slide, el, box, preset, fonts_override, label)
            elif t == "path":
                shp = add_path(slide, el, box, preset, fonts_override, label)
            elif t == "group":
                shp = add_group(slide, el, base, preset, fonts_override, label)
            elif t == "video":
                shp, ms = add_video(slide, el, box, base, tmpdir)
                el = dict(el, _media_ms=ms)
            else:
                raise SystemExit("%s: unknown element type %r" % (label, t))
            if el.get("pivot") and t != "video":
                shp = pivot_group(slide, shp, el, box)
            for e in FIT_PENDING:
                e.update(i=i, self_visible=_visible(el))
                fits.append(e)
            if _visible(el) and not el.get("rotation"):
                cards.append((i, list(box)))
            nm = el.get("name")
            shp.name = ("!!" + nm) if nm else "%s %d" % (t, i + 1)
            if nm:
                names[nm] = shp
            if el.get("behind"):
                ref = names.get(el["behind"])
                if ref is None:
                    warn("%s: 'behind' names unknown layer %r" % (label, el["behind"]))
                else:
                    ref._element.addprevious(shp._element)
            if el.get("link"):
                pending_links.append((shp, el["link"]))
            if t == "video":
                sp.setdefault("_media", []).append((shp, el))
        if beams and placed:
            _searchlight_check(placed, beams, "slide %d (%s)" % (n, sid))
        _fit_judge(fits, cards)
        # small clips get a full-screen view on top of everything (chrome included)
        views = []
        for shp, el in sp.get("_media", []):
            box = [shp.left / PX, shp.top / PX, shp.width / PX, shp.height / PX]
            if wants_fullscreen(el, box):
                views.append(add_fullscreen_view(slide, el, base, tmpdir, preset, fonts_override,
                                                 "slide %d (%s) %s" % (n, sid, el.get("name", "video"))))
                FS_NOTES.append("slide %d (%s): video %r opens full screen on a click, closes on the next"
                                % (n, sid, el.get("name", "video")))
        # transition
        tr = sp.get("transition")
        if tr:
            motion.set_transition(slide, tr.get("type", "morph"), tr.get("duration", 2.0),
                                  tr.get("advance"), tr.get("click", True), tr.get("option", "byObject"),
                                  tr.get("direction", "left"))
        # animations
        tl = motion.Timeline()
        for shp, el in sp.get("_media", []):
            if el.get("autoplay", True):
                tl.add_media(shp.shape_id, el["_media_ms"], start="with", loop=el.get("loop", True),
                             mute=el.get("mute", True), volume=el.get("volume", 80))
        is_sp = {}
        for a in expand_animations(sp.get("animations", [])):
            tgt = names.get(a["target"])
            if tgt is None:
                raise SystemExit("slide %d (%s): animation target %r not found (names: %s)"
                                 % (n, sid, a["target"], ", ".join(sorted(k for k in names if k[0] != "_"))))
            is_sp[tgt.shape_id] = tgt._element.tag == qn("p:sp")
            opts = {k: v for k, v in a.items() if k in ("direction", "scale", "dx", "dy", "loop", "autorev",
                                                        "ease", "by", "step", "distance", "orient", "degrees",
                                                        "points", "curve", "repeat", "height", "width",
                                                        "radius", "count", "clockwise", "color", "drop",
                                                        "bounces", "spokes")}
            if a.get("effect") == "pulse":
                opts.setdefault("autorev", True)
            if "color" in opts:
                opts["color"] = pcolor(opts["color"], preset)
            if a.get("trigger"):
                trg = names.get(a["trigger"])
                if trg is None:
                    raise SystemExit("slide %s: trigger %r not found" % (sid, a["trigger"]))
                opts["trigger"] = trg.shape_id
            tl.add(tgt.shape_id, a["effect"], a.get("start", "click"), a.get("delay", 0.0),
                   a.get("duration", 0.6), **opts)
        for view in views:              # after the slide's own effects: click in, click out
            for spid in fullscreen_effects(tl, view):
                is_sp[spid] = True
        tl.apply(slide, is_sp)
        notes = sp.get("notes")
        if views:
            notes = (notes + "\n" if notes else "") + fullscreen_note(DEFAULT_LANG[0])
        if notes:
            slide.notes_slide.notes_text_frame.text = notes
    for shp, target in pending_links:
        set_link(shp, target, slides_by_id)
    prs.core_properties.title = sb.get("title", "")
    prs.core_properties.author = sb.get("author", "")
    prs.save(out_path)
    shutil.rmtree(tmpdir, ignore_errors=True)
    if _FX_DIR:
        shutil.rmtree(_FX_DIR.pop(), ignore_errors=True)
    return out_path


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("storyboard")
    ap.add_argument("-o", "--out", default=None)
    ap.add_argument("--lang", default=None, help="language of a bilingual storyboard, or 'all'")
    a = ap.parse_args()
    out = a.out or os.path.splitext(a.storyboard)[0] + ".pptx"
    jobs = [(a.lang, out)]
    if a.lang == "all":
        with open(a.storyboard, encoding="utf-8") as f:
            langs = json.load(f).get("languages") or []
        if not langs:
            raise SystemExit("--lang all needs a \"languages\" list in the storyboard")
        stem, ext = os.path.splitext(out)
        jobs = [(lg, "%s_%s%s" % (stem, lg.upper(), ext)) for lg in langs]
    failed = False
    for lg, path in jobs:
        del WARNINGS[:]
        del ORPHANS[:]
        del FS_NOTES[:]
        build(a.storyboard, path, lg)
        print("built", path, "(%.1f MB)" % (os.path.getsize(path) / 1e6))
        for note in FS_NOTES:
            print("  full-screen view:", note)
        if WARNINGS:
            failed = True
            print("WARNINGS (%d):" % len(WARNINGS))
            for w in WARNINGS:
                print("  -", w)
        else:
            print("no warnings (text fit, searchlight coverage, cut-out edges)")
        if ORPHANS:
            print("ONE-WORD LAST LINES (%d): reword titles, headers, labels and chips that end on a single "
                  "word, or change their size or box; body text may keep them:" % len(ORPHANS))
            for o in ORPHANS:
                print("  -", o)
    if failed:
        print("\nFix every warning, rebuild, then run check_deck.py.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
