#!/usr/bin/env python3
"""Add cinematic motion to a PowerPoint deck someone already has.

    python retrofit.py in.pptx -o out.pptx [--morph auto|all|none] [--morph-duration 1.8]
        [--entrances auto|none] [--effect auto|rise|fade|zoom|wipe|...] [--stagger 0.15]
        [--max-per-slide 8] [--on-click] [--replace-animations] [--keep-transitions]
        [--report retrofit.md]

Slide by slide:
1. Pairs objects with the slide before: an existing '!!' name, the same picture
   (image hash), the same placeholder (title to title), the same text, or the
   same name and shape type (slides made with Duplicate Slide). Paired objects
   get a shared '!!' name so Morph moves them; a chain across several slides
   keeps one name. Objects that already have an entrance effect are left
   unpaired (they start hidden, so Morph could not move them anyway).
2. Morph: `auto` puts Morph on every slide that shares at least one object with
   the slide before; `all` on every slide but the first (slides with nothing in
   common then crossfade); `none` leaves transitions alone. A slide's own
   auto-advance timing is kept. --keep-transitions leaves slides that already
   have a transition untouched.
3. Entrances: on slides with no animations yet, objects that did not arrive by
   Morph get a staggered entrance (title first, then top to bottom, left to
   right) that plays by itself once the slide has arrived (--on-click waits for
   clicks instead). Full-slide backgrounds, footers, dates, slide numbers, tiny
   shapes and objects the author already named '!!' stay still. Existing animations are kept unless
   --replace-animations.

The input file is never changed. Run check_deck.py on the result and read its
morph map, then open the deck in PowerPoint 2019+ (or run powerpoint_check.ps1).
"""
import argparse
import os
import re
import sys
import unicodedata

from lxml import etree
from pptx import Presentation
from pptx.enum.shapes import PP_PLACEHOLDER
from pptx.oxml.ns import qn

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import motion  # noqa: E402

NS = {"p": "http://schemas.openxmlformats.org/presentationml/2006/main",
      "mc": "http://schemas.openxmlformats.org/markup-compatibility/2006",
      "p14": "http://schemas.microsoft.com/office/powerpoint/2010/main"}
TITLES = {PP_PLACEHOLDER.TITLE, PP_PLACEHOLDER.CENTER_TITLE, PP_PLACEHOLDER.VERTICAL_TITLE}
STILL = {PP_PLACEHOLDER.FOOTER, PP_PLACEHOLDER.DATE, PP_PLACEHOLDER.SLIDE_NUMBER, PP_PLACEHOLDER.HEADER}


# ---------------------------------------------------------------------------
# describing shapes
# ---------------------------------------------------------------------------
class Obj:
    def __init__(self, shape, slide_w, slide_h):
        self.shape = shape
        self.spid = shape.shape_id
        self.name = shape.name or ""
        self.designed = self.name.startswith("!!")   # the author already set it up for Morph
        self.ph = None
        if shape.is_placeholder:
            try:
                self.ph = shape.placeholder_format.type
            except Exception:  # noqa: BLE001
                self.ph = None
        self.img = None
        try:
            self.img = shape.image.sha1
        except Exception:  # noqa: BLE001
            pass
        self.text = ""
        if getattr(shape, "has_text_frame", False) and shape.has_text_frame:
            self.text = re.sub(r"\s+", " ", shape.text_frame.text).strip()
        tag = etree.QName(shape._element).localname
        if self.img:
            self.kind = "pic"
        elif tag == "grpSp":
            self.kind = "group"
        elif tag == "graphicFrame":
            self.kind = "frame"
        elif tag == "cxnSp":
            self.kind = "line"
        else:
            self.kind = "text" if self.text else "shape"
        try:
            self.box = (int(shape.left or 0), int(shape.top or 0), int(shape.width or 0), int(shape.height or 0))
        except Exception:  # noqa: BLE001
            self.box = (0, 0, 0, 0)
        area = max(1, slide_w * slide_h)
        self.cover = self.box[2] * self.box[3] / float(area)
        self.is_sp = shape._element.tag == qn("p:sp")

    @property
    def is_title(self):
        return self.ph in TITLES

    def label(self):
        if self.is_title:
            return "title"
        if self.ph is not None:
            return "body" if self.text else "placeholder"
        if self.kind == "pic":
            return "pic"
        return {"group": "group", "frame": "table", "line": "line"}.get(self.kind, "text" if self.text else "shape")


def _dist(a, b):
    return abs(a.box[0] - b.box[0]) + abs(a.box[1] - b.box[1])


def entrance_spids(slide):
    """spids that already have an entrance effect in a slide's main sequence."""
    out = set()
    for ctn in slide._element.iterfind(".//p:timing//p:cTn[@presetClass='entr']", NS):
        t = ctn.find(".//p:spTgt", NS)
        if t is not None:
            out.add(int(t.get("spid")))
    return out


def has_animations(slide):
    return slide._element.find(".//p:timing//p:cTn[@presetClass]", NS) is not None


def current_transition(slide):
    """(exists, kind, advance_seconds, click) of a slide's transition."""
    sld = slide._element
    tr = sld.find("mc:AlternateContent/mc:Choice/p:transition", NS)
    if tr is None:
        tr = sld.find("p:transition", NS)
    if tr is None:
        return False, None, None, True
    kids = [c for c in tr if isinstance(c.tag, str)]
    kind = etree.QName(kids[0]).localname if kids else "none"
    adv = tr.get("advTm")
    return True, kind, (int(adv) / 1000.0 if adv else None), tr.get("advClick") != "0"


# ---------------------------------------------------------------------------
# pairing
# ---------------------------------------------------------------------------
def pair(prev, cur, blocked):
    """Greedy one-to-one pairs [(prev_obj, cur_obj, reason)] between two slides."""
    pairs, used_p, used_c = [], set(), set()

    def take(test, reason):
        for c in cur:
            if c.spid in used_c or c.spid in blocked:
                continue
            cands = [p for p in prev if p.spid not in used_p and test(p, c)]
            if cands:
                p = min(cands, key=lambda p: _dist(p, c))
                pairs.append((p, c, reason))
                used_p.add(p.spid)
                used_c.add(c.spid)

    take(lambda p, c: p.name.startswith("!!") and p.name == c.name, "same '!!' name")
    take(lambda p, c: c.img is not None and p.img == c.img, "same picture")
    take(lambda p, c: c.is_title and p.is_title, "title")
    take(lambda p, c: c.ph is not None and p.ph == c.ph and c.ph not in STILL and c.ph not in TITLES
         and p.shape.placeholder_format.idx == c.shape.placeholder_format.idx, "same placeholder")
    take(lambda p, c: len(c.text) >= 2 and p.text == c.text and p.kind == c.kind, "same text")
    # Duplicate Slide keeps names, so equal names of the same kind are the same object
    take(lambda p, c: c.name and p.name == c.name and p.kind == c.kind and c.ph is None, "same name")
    return pairs


GENERIC = re.compile(r"^(rectangle|rounded rectangle|textbox|text box|oval|picture|title|subtitle|"
                     r"content placeholder|text placeholder|picture placeholder|google shape|shape|"
                     r"group|graphic|chart|table|freeform|straight connector|connector)?\s*\d*$", re.I)


def slug(s, words=3):
    s = unicodedata.normalize("NFKD", s.replace("đ", "d").replace("Đ", "D"))
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    s = "_".join(re.findall(r"[A-Za-z0-9]+", s)[:words]).lower()
    return s[:28] or "obj"


def base_name(o):
    """A readable name for a pair: the author's own shape name, else its role or first words."""
    if o.name and not GENERIC.match(o.name) and not o.name.startswith("!!"):
        return slug(o.name)
    if o.label() in ("text", "body", "shape") and o.text:
        return slug(o.text)
    return o.label()


def set_name(obj, name):
    obj.shape._element.xpath("./*[1]/p:cNvPr")[0].set("name", name)
    obj.name = name


# ---------------------------------------------------------------------------
# entrances
# ---------------------------------------------------------------------------
AUTO = {"title": ("wipe", {"direction": "left"}, 0.6), "body": ("rise", {}, 0.5),
        "text": ("rise", {}, 0.5), "pic": ("fade", {}, 0.7), "group": ("rise", {}, 0.5),
        "table": ("fade", {}, 0.6), "line": ("wipe", {"direction": "left"}, 0.5),
        "shape": ("zoom", {}, 0.45), "placeholder": ("fade", {}, 0.5)}


def add_entrances(slide, objs, morphed, a):
    cands = [o for o in objs if o.spid not in morphed and not o.designed and 0.002 < o.cover < 0.85
             and o.ph not in STILL]
    cands.sort(key=lambda o: (0 if o.is_title else 1, round(o.box[1] / 300000.0), o.box[0]))
    cands = cands[:a.max_per_slide]
    if not cands:
        return []
    tl = motion.Timeline()
    is_sp, done = {}, []
    for i, o in enumerate(cands):
        if a.effect == "auto":
            eff, opts, dur = AUTO[o.label()]
        else:
            eff, opts, dur = a.effect, {}, 0.55
        if a.on_click:
            start, delay = "click", 0.0
        else:
            start, delay = ("after", 0.0) if i == 0 else ("with", a.stagger * i)
        tl.add(o.spid, eff, start, delay, dur, **opts)
        is_sp[o.spid] = o.is_sp
        done.append("%s %s" % (o.label(), eff))
    tl.apply(slide, is_sp)
    return done


# ---------------------------------------------------------------------------
def retrofit(src, dst, a):
    prs = Presentation(src)
    sw, sh = prs.slide_width, prs.slide_height
    report, prev_objs = [], None
    counter = [0]
    for n, slide in enumerate(prs.slides, 1):
        objs = [Obj(s, sw, sh) for s in slide.shapes]
        line = {"slide": n, "pairs": [], "morph": False, "entrances": [], "notes": []}
        animated = has_animations(slide)
        if animated and a.replace_animations:
            for t in slide._element.findall(qn("p:timing")):
                slide._element.remove(t)
            animated = False
        blocked = entrance_spids(slide) if animated else set()
        morphed = set()
        if prev_objs is not None and a.morph != "none":
            pairs = pair(prev_objs, objs, blocked)
            names_here = {o.name for o in objs}
            for p, c, why in pairs:
                if p.name.startswith("!!"):
                    nm = p.name
                else:
                    counter[0] += 1
                    nm = "!!%s_%d" % (base_name(p), counter[0])
                    set_name(p, nm)
                if c.name != nm:
                    if nm in names_here:
                        line["notes"].append("name %s already used on this slide; kept it" % nm)
                        continue
                    set_name(c, nm)
                names_here.add(nm)
                morphed.add(c.spid)
                line["pairs"].append("%s (%s)" % (nm[2:], why))
            exists, kind, adv, click = current_transition(slide)
            want = a.morph == "all" or (a.morph == "auto" and morphed)
            if want and kind == "morph":
                line["morph"] = True                # already Morph: keep its own timing
            elif want and not (a.keep_transitions and exists and kind not in (None, "none")):
                motion.set_transition(slide, "morph", a.morph_duration, adv, click)
                line["morph"] = True
            elif want:
                line["notes"].append("kept its %s transition (--keep-transitions)" % kind)
            if not line["morph"]:
                morphed = set()
        if a.entrances != "none" and not animated:
            line["entrances"] = add_entrances(slide, objs, morphed, a)
        elif animated:
            line["notes"].append("already animated: kept its animations")
        report.append(line)
        prev_objs = objs
    prs.save(dst)
    return report


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("deck")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--morph", choices=["auto", "all", "none"], default="auto")
    ap.add_argument("--morph-duration", type=float, default=1.8)
    ap.add_argument("--entrances", choices=["auto", "none"], default="auto")
    ap.add_argument("--effect", default="auto", help="entrance for every non-title object (default: by type)")
    ap.add_argument("--stagger", type=float, default=0.15)
    ap.add_argument("--max-per-slide", type=int, default=8)
    ap.add_argument("--on-click", action="store_true", help="each entrance waits for a click")
    ap.add_argument("--replace-animations", action="store_true")
    ap.add_argument("--keep-transitions", action="store_true")
    ap.add_argument("--report", help="also write the report as markdown")
    a = ap.parse_args()
    if a.effect != "auto":
        eff = motion.ALIASES.get(a.effect, (a.effect, {}))[0]
        if eff not in motion.ENTRANCE:
            ap.error("--effect must be an entrance effect: %s" % ", ".join(sorted(motion.ENTRANCE)))
    if os.path.abspath(a.deck) == os.path.abspath(a.out):
        ap.error("write to a new file; the input is never changed")
    rep = retrofit(a.deck, a.out, a)
    lines = []
    for r in rep:
        s = "slide %d:" % r["slide"]
        if r["morph"]:
            s += " Morph, %d moving (%s)" % (len(r["pairs"]), ", ".join(r["pairs"]) or "-")
        if r["entrances"]:
            s += "%s %d entrance(s): %s" % (";" if r["morph"] else "", len(r["entrances"]), ", ".join(r["entrances"]))
        if r["notes"]:
            s += " [%s]" % "; ".join(r["notes"])
        if s.endswith(":"):
            s += " unchanged"
        lines.append(s)
    print("\n".join(lines))
    print("\nwrote %s; now run check_deck.py on it" % a.out)
    if a.report:
        with open(a.report, "w", encoding="utf-8") as f:
            f.write("# Retrofit: %s\n\n" % os.path.basename(a.deck) + "\n".join("- " + x for x in lines) + "\n")


if __name__ == "__main__":
    main()
