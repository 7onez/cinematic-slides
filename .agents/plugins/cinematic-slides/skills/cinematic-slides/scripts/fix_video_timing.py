#!/usr/bin/env python3
"""Stop effects from waiting behind a video in an existing deck.

    python fix_video_timing.py deck.pptx -o deck_fixed.pptx [--slides 15,22]

PowerPoint starts an "After Previous" effect when the step before it has
finished, and a video's play cue lasts the whole clip. So on a slide whose
video plays automatically, a caption set to leave "after" the video, or bullets
set to come in "after" it, can wait until the clip has played to the end.
check_deck.py warns about these.

This rewrites every click group that plays a video: each effect becomes
"With Previous", with its delay counted from the start of the group, as the
builder now writes them. Videos and looping effects count as taking no time,
so the effects keep the rhythm they were built with. Effect types, durations,
triggers and Morph are unchanged; every other part of the file is copied as is.
"""
import argparse
import shutil
import sys
import tempfile
import zipfile

from lxml import etree

P = "http://schemas.openxmlformats.org/presentationml/2006/main"
NS = {"p": P}
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"


def _q(tag):
    return "{%s}%s" % (P, tag)


def _delay(ctn):
    c = ctn.find("p:stCondLst/p:cond", NS)
    v = c.get("delay") if c is not None else "0"
    return int(v) if v and v.isdigit() else 0


def _set_delay(ctn, ms):
    st = ctn.find("p:stCondLst", NS)
    if st is None:
        st = etree.Element(_q("stCondLst"))
        ctn.insert(0, st)
    c = st.find("p:cond", NS)
    if c is None:
        c = etree.SubElement(st, _q("cond"))
    c.set("delay", str(int(ms)))


def _span(eff):
    """How long an effect occupies its step, in ms (videos and loops: 0)."""
    if eff.get("presetClass") == "mediacall" or eff.get("repeatCount") == "indefinite":
        return 0
    longest = 0
    for b in eff.iterfind(".//p:cBhvr/p:cTn", NS):
        d = b.get("dur", "0")
        longest = max(longest, _delay(b) + (int(d) if d.isdigit() else 0))
    reps = int(eff.get("repeatCount", "1000")) / 1000.0 if (eff.get("repeatCount") or "1000").isdigit() else 1
    rev = 2 if eff.get("autoRev") == "1" else 1
    return _delay(eff) + int(longest * reps * rev)


def fix_slide(root):
    """Rewrite click groups that play a video. Returns the number of groups changed."""
    changed = 0
    seen = set()
    for media in root.iterfind(".//p:timing//p:cTn[@presetClass='mediacall']", NS):
        slot_par = media.getparent().getparent().getparent().getparent()
        group = slot_par.getparent()               # childTnLst of the click group
        if id(group) in seen or group is None:
            continue
        seen.add(id(group))
        slots = [p for p in group if isinstance(p.tag, str) and p.tag == _q("par")]
        if len(slots) < 2 or not any(s.find(".//p:cTn[@nodeType='afterEffect']", NS) is not None
                                     for s in slots[1:]):
            continue
        offset, end, items = 0, 0, []
        for k, s in enumerate(slots):
            offset = 0 if k == 0 else end
            for eff_par in [e for e in s.find("p:cTn/p:childTnLst", NS) if isinstance(e.tag, str)]:
                eff = eff_par.find("p:cTn", NS)
                items.append((eff_par, eff, offset + _delay(eff)))
                end = max(end, offset + _span(eff))
        first = slots[0].find("p:cTn", NS)
        _set_delay(first, 0)
        kids = first.find("p:childTnLst", NS)
        for eff_par, eff, start in items:
            if eff.get("nodeType") in ("afterEffect", "withEffect"):
                eff.set("nodeType", "withEffect")
            _set_delay(eff, start)
            kids.append(eff_par)                   # moves it out of its old step
        for s in slots[1:]:
            group.remove(s)
        changed += 1
    return changed


def slide_parts(z):
    pres = etree.fromstring(z.read("ppt/presentation.xml"))
    rels = etree.fromstring(z.read("ppt/_rels/presentation.xml.rels"))
    rmap = {r.get("Id"): r.get("Target") for r in rels}
    return ["ppt/" + rmap[s.get(R)].lstrip("/").replace("ppt/", "")
            for s in pres.iterfind(".//p:sldIdLst/p:sldId", NS)]


def parse_slides(spec):
    out = set()
    for part in (spec or "").split(","):
        if "-" in part:
            a, b = part.split("-")
            out.update(range(int(a), int(b) + 1))
        elif part.strip():
            out.add(int(part))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("deck")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--slides", help="only these slides, e.g. 15,22-25 (default: all)")
    a = ap.parse_args()
    only = parse_slides(a.slides)
    zin = zipfile.ZipFile(a.deck)
    order = slide_parts(zin)
    new, report = {}, []
    for n, part in enumerate(order, 1):
        if only and n not in only:
            continue
        data = zin.read(part)
        if b"mediacall" not in data:
            continue
        root = etree.fromstring(data)
        k = fix_slide(root)
        if k:
            new[part] = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)
            report.append(n)
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".pptx")
    tmp.close()
    with zipfile.ZipFile(tmp.name, "w") as zout:
        for info in zin.infolist():
            zout.writestr(info, new.get(info.filename, zin.read(info.filename)))
    zin.close()
    shutil.move(tmp.name, a.out)
    if report:
        print("fixed video timing on slide(s): %s -> %s" % (", ".join(map(str, report)), a.out))
    else:
        print("nothing waits behind a video; copied to %s" % a.out)


if __name__ == "__main__":
    sys.exit(main())
