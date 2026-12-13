#!/usr/bin/env python3
"""Check a built deck before delivery.

    python check_deck.py deck.pptx [--out check/] [--no-render] [--dpi 60] [--xsd pml.xsd]
                         [--slides 4,22-23] [--zoom-dpi 110] [--morph-map] [--strict]

1. Structure: every animation target exists on its slide, timing ids are unique,
   build entries point at shapes, and each Morph slide shares '!!' names with
   the slide before it (otherwise Morph has nothing to match and just fades).
1b. Morph map: for every Morph slide, which named objects move (paired with the
   slide before), which fade out and which fade in, plus warnings for the
   mistakes that quietly break the motion: an entrance effect on an object that
   also morphs (it starts hidden, so it vanishes and re-enters instead of
   moving), a looping effect on an auto-advancing slide, macro pieces whose
   count changes between keyframes (extra pieces fade), duplicate '!!' names,
   'After Previous' effects queued behind a video's play cue (PowerPoint can
   wait for the clip to end, so a caption meant to leave stays on the video;
   fix_video_timing.py rewrites them) and
   slides over ~25 objects. Writes check/morph_map.md and check/manifest.json
   (expected transitions and effect counts, read back by powerpoint_check.ps1).
   --morph-map also prints the per-slide lists; --strict makes warnings fail.
2. Schema: each slide's XML (Office extensions reduced to their ISO fallback)
   is validated against the ECMA-376 PresentationML schema when a copy of the
   schema is found (the built-in pptx skill ships one).
3. Render: LibreOffice renders every slide (end state: entrance animations
   shown, Morph not played; full-screen views of small clips left out, since
   they cover the slide until clicked) into check/slide-N.png plus
   check/contact.png.
   Look at contact.png: overlaps, clipped Vietnamese text, contrast.
   --slides 4,22-23 also renders those slides at --zoom-dpi (110) into
   check/zoom/: the contact sheet is too small to show text running past a
   card, one-word last lines, a figure half outside a searchlight beam or a
   faint box around a cut-out, so open every new or changed slide there.
Renders show each slide's end state: objects whose last effect is an exit are
hidden (--show-exits draws them). --fallback Carlito renders the --slides again with
every font replaced (Carlito has Calibri's widths), as PowerPoint shows a deck on a
computer without its fonts.

Exit code 1 when a structural or schema error is found (or any warning, with
--strict).
"""
import argparse
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

from lxml import etree

NS = {
    "p": "http://schemas.openxmlformats.org/presentationml/2006/main",
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "mc": "http://schemas.openxmlformats.org/markup-compatibility/2006",
    "p14": "http://schemas.microsoft.com/office/powerpoint/2010/main",
    "p159": "http://schemas.microsoft.com/office/powerpoint/2015/09/main",
    "p15": "http://schemas.microsoft.com/office/powerpoint/2012/main",
}
MAX_OBJECTS = 25
PRESET_NAMES = {"pageCurlDouble", "pageCurlSingle", "peelOff", "fracture", "crush", "curtains", "wind",
                "airplane", "origami", "fallOver", "drape", "prestige"}
ISO_PREFIX = "http://schemas.openxmlformats.org/"
SCHEMA_GLOBS = [
    "/mnt/skills/public/pptx/scripts/office/schemas/ISO-IEC29500-4_2016/pml.xsd",
    os.path.expanduser("~/.claude/skills/*/pptx/scripts/office/schemas/ISO-IEC29500-4_2016/pml.xsd"),
    os.path.expanduser("~/.claude/skills/*/*/pptx/scripts/office/schemas/ISO-IEC29500-4_2016/pml.xsd"),
    "/mnt/skills/*/*/scripts/office/schemas/ISO-IEC29500-4_2016/pml.xsd",
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "schemas", "pml.xsd"),
    os.path.expanduser("~/.agents/skills/*/scripts/office/schemas/ISO-IEC29500-4_2016/pml.xsd"),
    os.path.expanduser("~/.codex/skills/*/scripts/office/schemas/ISO-IEC29500-4_2016/pml.xsd"),
]


def find_schema(xsd=None):
    if xsd and os.path.exists(xsd):
        return xsd
    for g in SCHEMA_GLOBS:
        hits = sorted(glob.glob(g))
        if hits:
            return hits[0]
    return None


def iso_only(root):
    """Copy of root with AlternateContent -> Fallback and non-ISO markup removed."""
    root = etree.fromstring(etree.tostring(root))
    for ac in list(root.iter("{%s}AlternateContent" % NS["mc"])):
        fb = ac.find("mc:Fallback", NS)
        parent = ac.getparent()
        idx = parent.index(ac)
        if fb is not None:
            for i, ch in enumerate(list(fb)):
                parent.insert(idx + i, ch)
        parent.remove(ac)

    def clean(el):
        for k in list(el.attrib):
            if k.startswith("{") and not k[1:].startswith(ISO_PREFIX) and not k.startswith(
                    "{http://www.w3.org/XML/1998/namespace}"):
                del el.attrib[k]
        for ch in list(el):
            if not isinstance(ch.tag, str):
                continue
            if ch.tag.startswith("{") and not ch.tag[1:].startswith(ISO_PREFIX):
                el.remove(ch)
            else:
                clean(ch)
    clean(root)
    for k in list(root.attrib):
        if k.endswith("Ignorable"):
            del root.attrib[k]
    return root


def slide_order(z):
    pres = etree.fromstring(z.read("ppt/presentation.xml"))
    rels = etree.fromstring(z.read("ppt/_rels/presentation.xml.rels"))
    rmap = {r.get("Id"): r.get("Target") for r in rels}
    out = []
    for s in pres.iterfind(".//p:sldIdLst/p:sldId", NS):
        rid = s.get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id")
        out.append("ppt/" + rmap[rid].lstrip("/").replace("ppt/", ""))
    return out


def slide_transition(root):
    """dict(kind, option, duration, advance, click) for a slide, or None."""
    tr = root.find("mc:AlternateContent/mc:Choice/p:transition", NS)
    if tr is None:
        tr = root.find("p:transition", NS)
    if tr is None:
        return None
    kids = [c for c in tr if isinstance(c.tag, str)]
    kind = etree.QName(kids[0]).localname if kids else "none"
    if kind == "prstTrans":             # PowerPoint 2013+ preset transition: name it by its preset
        kind = kids[0].get("prst", "prstTrans")
    dur = tr.get("{%s}dur" % NS["p14"])
    adv = tr.get("advTm")
    return {"kind": kind,
            "option": kids[0].get("option") if kids and kind == "morph" else None,
            "duration": int(dur) / 1000.0 if dur else None,
            "advance": int(adv) / 1000.0 if adv else None,
            "click": tr.get("advClick") != "0"}


def slide_effects(root):
    """List of dict(spid, cls, seq, loop) for every effect on a slide."""
    out = []
    for ctn in root.iterfind(".//p:timing//p:cTn[@presetClass]", NS):
        tgt = ctn.find(".//p:spTgt", NS)
        seq = "main"
        for anc in ctn.iterancestors("{%s}cTn" % NS["p"]):
            if anc.get("nodeType") == "interactiveSeq":
                seq = "interactive"
                break
            if anc.get("nodeType") == "mainSeq":
                break
        out.append({"spid": int(tgt.get("spid")) if tgt is not None else None,
                    "cls": ctn.get("presetClass"), "seq": seq,
                    "loop": ctn.get("repeatCount") == "indefinite"})
    return out


def media_waits(root, by_id):
    """'After Previous' effects that follow a video's play cue in the same click group
    (decks built before 1.2.1, or edited by hand). PowerPoint times After Previous from
    the end of the step before, and a play cue lasts the whole clip, so these can wait
    for the clip to end: a caption meant to leave after 3 s stays on the video."""
    out = []
    for cmd in root.iterfind(".//p:timing//p:cTn[@presetClass='mediacall']", NS):
        slot_par = cmd.getparent().getparent().getparent().getparent()
        slots = [p for p in slot_par.getparent() if etree.QName(p).localname == "par"]
        if slot_par not in slots:
            continue
        clip = cmd.find(".//p:cBhvr/p:cTn", NS)
        secs = int(clip.get("dur", "0")) / 1000.0 if clip is not None and clip.get("dur", "").isdigit() else 0
        late = []
        for s in slots[slots.index(slot_par) + 1:]:
            for c in s.iterfind(".//p:cTn[@nodeType='afterEffect']", NS):
                tgt = c.find(".//p:spTgt", NS)
                if tgt is not None:
                    late.append((by_id.get(int(tgt.get("spid"))) or "id %s" % tgt.get("spid")).lstrip("!"))
        if late:
            out.append("'After Previous' effect(s) on %s follow a video's play cue, so PowerPoint can hold "
                       "them until the %.0f s clip ends. Rebuild with build_deck.py, or run "
                       "fix_video_timing.py (With Previous + delay)" % (", ".join(sorted(set(late))[:6]), secs))
    return out


def family(name):
    """'!!wheel_seg_3' -> '!!wheel_seg' (macro pieces share a family)."""
    return re.sub(r"[_-]?\d+$", "", name)


def morph_audit(n, root, prev, tr, effects):
    """Morph map + warnings for one slide. prev = previous slide's record or None."""
    tree_root = root.find("p:cSld/p:spTree/p:nvGrpSpPr/p:cNvPr", NS)
    cnv = [e for e in root.iterfind(".//p:cSld//p:cNvPr", NS) if e is not tree_root]
    objs = [(int(e.get("id")), e.get("name") or "") for e in cnv]
    texts = {}
    for e in cnv:
        nm = e.get("name") or ""
        if nm.startswith("!!"):
            shape = e.getparent().getparent()
            texts[nm] = "".join(t.text or "" for t in shape.iterfind(".//a:t", NS)).strip()
    top = root.findall("p:cSld/p:spTree/*", NS)
    top = [t for t in top if etree.QName(t).localname not in ("nvGrpSpPr", "grpSpPr")]
    named = [nm for _, nm in objs if nm.startswith("!!")]
    by_id = dict(objs)
    rec = {"slide": n, "transition": tr["kind"] if tr else None,
           "morph_option": tr["option"] if tr else None,
           "duration": tr["duration"] if tr else None,
           "advance": tr["advance"] if tr else None,
           "click": tr["click"] if tr else True,
           "objects": len(objs), "top_level": len(top), "named": sorted(set(named)),
           "main_effects": sum(1 for e in effects if e["seq"] == "main"),
           "interactive_effects": sum(1 for e in effects if e["seq"] == "interactive"),
           "paired": [], "moves": [], "fade_out": [], "fade_in": [], "reenter": [], "unnamed": 0,
           "warnings": [], "_texts": texts}
    w = rec["warnings"]
    dups = sorted({nm for nm in named if named.count(nm) > 1})
    if dups:
        w.append("duplicate '!!' names (Morph pairs only one of each): %s" % ", ".join(dups[:6]))
    if len(objs) > MAX_OBJECTS:
        w.append("%d objects (keep under ~%d; particles count)" % (len(objs), MAX_OBJECTS))
    w.extend(media_waits(root, by_id))
    if tr and tr["advance"] is not None and any(e["loop"] for e in effects):
        w.append("looping effect on a slide that advances by itself after %.1f s "
                 "(loops belong on click-advanced slides)" % tr["advance"])
    if tr and tr["kind"] == "morph" and prev is not None:
        here, before = set(named), set(prev["named"])
        rec["paired"] = sorted(here & before)
        rec["fade_out"] = sorted(before - here)
        rec["fade_in"] = sorted(here - before)
        rec["unnamed"] = sum(1 for _, nm in objs if not nm.startswith("!!"))
        if not rec["paired"]:
            w.append("Morph but no '!!' names shared with slide %d: it will only fade" % (n - 1))
        entr = sorted({by_id.get(e["spid"], "") for e in effects
                       if e["cls"] == "entr" and e["seq"] == "main"} & set(rec["paired"]))
        # new text in the same box (a heading that wipes in again) is a deliberate
        # re-entry; the same content with an entrance is a lost Morph move
        rec["reenter"] = [nm for nm in entr if texts.get(nm) and prev["_texts"].get(nm)
                          and texts[nm] != prev["_texts"][nm]]
        lost = [nm for nm in entr if nm not in rec["reenter"]]
        rec["moves"] = [nm for nm in rec["paired"] if nm not in entr]
        if lost:
            w.append("entrance effect on object(s) that also morph from slide %d: %s. Objects with "
                     "an entrance start hidden, so these fade out and re-enter instead of gliding; "
                     "drop the entrance if they should move" % (n - 1, ", ".join(lost[:6])))
        fam_here, fam_before = {}, {}
        for nm in here:
            fam_here[family(nm)] = fam_here.get(family(nm), 0) + 1
        for nm in before:
            fam_before[family(nm)] = fam_before.get(family(nm), 0) + 1
        for f in sorted(set(fam_here) & set(fam_before)):
            a, b = fam_before[f], fam_here[f]
            if a != b and (a > 1 or b > 1):
                w.append("%s pieces: %d on slide %d, %d here, so %d fade instead of moving "
                         "(keep count/segments/pad the same on both keyframes)"
                         % (f.lstrip("!"), a, n - 1, b, abs(a - b)))
    return rec


def write_map(records, out, deck):
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump({"deck": os.path.basename(deck),
                   "slides": [{k: v for k, v in r.items() if not k.startswith("_")} for r in records]},
                  f, ensure_ascii=False, indent=1)
    lines = ["# Morph map: %s" % os.path.basename(deck), ""]
    for r in records:
        t = r["transition"] or "none"
        if t == "morph":
            t += " %s, %.1f s" % (r["morph_option"] or "byObject", r["duration"] or 0)
        if r["advance"] is not None:
            t += ", auto-advance %.1f s" % r["advance"]
        lines.append("## Slide %d: %s" % (r["slide"], t))
        lines.append("%d objects, %d main + %d click-triggered effects"
                     % (r["objects"], r["main_effects"], r["interactive_effects"]))
        if r["transition"] == "morph":
            lines.append("- moves (%d): %s" % (len(r["moves"]), ", ".join(x[2:] for x in r["moves"]) or "-"))
            lines.append("- fades out (%d): %s" % (len(r["fade_out"]), ", ".join(x[2:] for x in r["fade_out"]) or "-"))
            lines.append("- fades in (%d): %s" % (len(r["fade_in"]), ", ".join(x[2:] for x in r["fade_in"]) or "-"))
            if r["reenter"]:
                lines.append("- re-enters with new text (entrance after the Morph): %s"
                             % ", ".join(x[2:] for x in r["reenter"]))
            if r["unnamed"]:
                lines.append("- unnamed (%d): PowerPoint matches these by content if it can, else fades them"
                             % r["unnamed"])
        for x in r["warnings"]:
            lines.append("- WARNING: " + x)
        lines.append("")
    with open(os.path.join(out, "morph_map.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


FS_VIEW = re.compile(r"^!!.+_fs(_bg|_card|_bar)?$")


def exit_last(root):
    """Shape ids whose last effect in the main sequence is an exit (typing dots, scramble
    frames, tiles that clear, a caption that leaves): gone by the end of the slide."""
    last = {}
    for e in slide_effects(root):
        if e["spid"] is not None and e["seq"] == "main" and e["cls"] in ("entr", "exit", "emph", "path"):
            last[e["spid"]] = e["cls"]
    return {k for k, v in last.items() if v == "exit"}


def render_copy(path, tmp, show_exits=False):
    """A copy of the deck for rendering, as the audience sees each slide at its end:
    without the full-screen views of small clips (drawn on top, they would hide the slide
    in every render) and, unless show_exits, with every object whose last effect is an exit
    hidden. Returns (path to render, slides with views left out, {slide: hidden count})."""
    z = zipfile.ZipFile(path)
    order = slide_order(z)
    changed, views, gone = {}, [], {}
    for n, part in enumerate(order, 1):
        data = z.read(part)
        root = etree.fromstring(data)
        touched = False
        if b"_fs" in data:
            drop = [c.getparent().getparent() for c in root.iterfind(".//p:cSld//p:cNvPr", NS)
                    if FS_VIEW.match(c.get("name") or "")]
            if drop:
                for el in drop:
                    el.getparent().remove(el)
                for t in root.findall("p:timing", NS):
                    root.remove(t)
                views.append(n)
                touched = True
        if not show_exits and root.find("p:timing", NS) is not None:
            ids = exit_last(root)
            k = 0
            for c in root.iterfind(".//p:cSld//p:cNvPr", NS):
                if c.get("id") and int(c.get("id")) in ids:
                    c.set("hidden", "1")
                    k += 1
            if k:
                gone[n] = k
                touched = True
        if touched:
            changed[part] = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)
    if not changed:
        return path, [], {}
    dst = os.path.join(tmp, "render_" + os.path.basename(path))
    with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zo:
        for info in z.infolist():
            zo.writestr(info, changed.get(info.filename, z.read(info.filename)))
    return dst, views, gone


def without_fullscreen_views(path, tmp):
    """Kept for older callers: the render copy with every object shown."""
    dst, views, _ = render_copy(path, tmp, show_exits=True)
    return dst, views


def with_font(path, family, tmp):
    """A render copy with every font replaced by `family`: what PowerPoint shows on a computer
    without the deck fonts (it falls back to Calibri; Carlito has Calibri's widths)."""
    dst = os.path.join(tmp, "fallback_" + os.path.basename(path))
    z = zipfile.ZipFile(path)
    with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zo:
        for info in z.infolist():
            data = z.read(info.filename)
            if info.filename.endswith(".xml"):
                data = re.sub(rb'typeface="(?![+])[^"]*"', b'typeface="' + family.encode() + b'"', data)
            zo.writestr(info, data)
    return dst


def check(path, out, render=True, dpi=60, show_map=False, xsd=None, zoom=None, zoom_dpi=110,
          show_exits=False, fallback=None):
    errors, notes, warnings, records = [], [], [], []
    schema = None
    xsd = find_schema(xsd)
    if xsd:
        try:
            schema = etree.XMLSchema(etree.parse(xsd))
        except Exception as e:  # noqa: BLE001
            notes.append("schema could not be loaded (%s); skipped" % e)
    else:
        notes.append("ECMA schema not found; schema check skipped (pass --xsd path/to/pml.xsd)")
    z = zipfile.ZipFile(path)
    for n, part in enumerate(slide_order(z), 1):
        root = etree.fromstring(z.read(part))
        ids = {int(e.get("id")) for e in root.iterfind(".//p:cSld//p:cNvPr", NS)}
        sp_ids = {int(e.get("id")) for e in root.iterfind(".//p:cSld//p:sp/p:nvSpPr/p:cNvPr", NS)}
        for t in root.iterfind(".//p:timing//p:spTgt", NS):
            if int(t.get("spid")) not in ids:
                errors.append("slide %d: animation targets missing shape id %s" % (n, t.get("spid")))
        ctn = [int(c.get("id")) for c in root.iterfind(".//p:timing//p:cTn", NS)]
        if len(ctn) != len(set(ctn)):
            errors.append("slide %d: duplicate timing node ids" % n)
        for b in root.iterfind(".//p:bldLst/p:bldP", NS):
            if int(b.get("spid")) not in sp_ids:
                errors.append("slide %d: build entry for non-shape id %s" % (n, b.get("spid")))
        tr = slide_transition(root)
        effects = slide_effects(root)
        rec = morph_audit(n, root, records[-1] if records else None, tr, effects)
        records.append(rec)
        line = "slide %d: %d animation(s)" % (n, len(effects))
        if rec["transition"] == "morph":
            line += ", Morph (%d named object(s) shared with previous slide" % len(rec["paired"])
            line += ", %d fade out, %d fade in)" % (len(rec["fade_out"]), len(rec["fade_in"]))
        if root.find(".//p:cSld//a:rPr/a:blipFill", NS) is not None:
            line += "; photo-filled text: the renders draw it flat, judge it in PowerPoint"
        raw = etree.tostring(root)
        if b"lineSketchStyleProps" in raw:
            line += "; hand-drawn outlines (sketch): PowerPoint 365 only, the renders draw them smooth"
        if b"extrusionH" in raw and b"oblique" in raw:
            line += "; long shadows (3-D extrusion): the renders draw them flat, judge them in PowerPoint"
        if b"prstTxWarp" in raw:
            line += "; warped text (text_warp): check the curve in PowerPoint"
        if tr and tr["kind"] in PRESET_NAMES:
            line += "; %s transition (PowerPoint 2013+, a fade elsewhere)" % tr["kind"]
        notes.append(line)
        if show_map and rec["transition"] == "morph":
            notes.append("    moves: %s" % (", ".join(x[2:] for x in rec["moves"]) or "-"))
            notes.append("    fades out: %s" % (", ".join(x[2:] for x in rec["fade_out"]) or "-"))
            notes.append("    fades in: %s" % (", ".join(x[2:] for x in rec["fade_in"]) or "-"))
        warnings.extend("slide %d: %s" % (n, x) for x in rec["warnings"])
        if schema is not None:
            iso = iso_only(root)
            if not schema.validate(iso):
                for e in list(schema.error_log)[:5]:
                    errors.append("slide %d schema: %s" % (n, e.message))
    write_map(records, out, path)
    notes.append("morph map -> %s, manifest -> %s" % (os.path.join(out, "morph_map.md"),
                                                       os.path.join(out, "manifest.json")))
    if render:
        os.makedirs(out, exist_ok=True)
        tmp = tempfile.mkdtemp(prefix="ccheck_")
        try:
            src, hidden, gone = render_copy(path, tmp, show_exits)
            if hidden:
                notes.append("full-screen video views on slide(s) %s are left out of the renders (they "
                             "cover the slide until clicked); play them in PowerPoint"
                             % ", ".join(map(str, hidden)))
            if gone:
                notes.append("renders show each slide's end state: objects that leave (exit last) are hidden "
                             "(%s); pass --show-exits to see them"
                             % ", ".join("slide %d: %d" % kv for kv in sorted(gone.items())))
            r = subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", tmp, src],
                               capture_output=True, text=True, timeout=600)
            pdf = os.path.join(tmp, os.path.splitext(os.path.basename(src))[0] + ".pdf")
            if not os.path.exists(pdf):
                errors.append("LibreOffice could not open the deck: %s" % (r.stderr or r.stdout).strip()[:300])
            else:
                for old in glob.glob(os.path.join(out, "slide-*.png")):
                    os.remove(old)
                subprocess.run(["pdftoppm", "-r", str(dpi), "-png", pdf, os.path.join(out, "slide")], check=True)
                pngs = sorted(glob.glob(os.path.join(out, "slide-*.png")),
                              key=lambda p: int(p.rsplit("-", 1)[1].split(".")[0]))
                contact(pngs, os.path.join(out, "contact.png"))
                notes.append("rendered %d slide(s) -> %s" % (len(pngs), os.path.join(out, "contact.png")))
                if zoom:
                    zdir = os.path.join(out, "zoom")
                    os.makedirs(zdir, exist_ok=True)
                    for old in glob.glob(os.path.join(zdir, "slide-*.png")):
                        os.remove(old)
                    done = []
                    for k in zoom:
                        if 1 <= k <= len(pngs):
                            subprocess.run(["pdftoppm", "-f", str(k), "-l", str(k), "-r", str(zoom_dpi), "-png",
                                            "-singlefile", pdf, os.path.join(zdir, "slide-%02d" % k)], check=True)
                            done.append(k)
                    notes.append("slides %s at %d dpi -> %s: open each one and look for text past its box, "
                                 "one-word last lines, figures cut by a beam and boxes around cut-outs"
                                 % (", ".join(map(str, done)), zoom_dpi, zdir))
                if zoom and fallback:
                    have = subprocess.run(["fc-list", ":family=%s" % fallback], capture_output=True, text=True).stdout
                    if not have.strip():
                        notes.append("fallback font %r is not installed here (Carlito: apt install "
                                     "fonts-crosextra-carlito); fallback renders skipped" % fallback)
                    else:
                        fsrc = with_font(src, fallback, tmp)
                        subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", tmp, fsrc],
                                       capture_output=True, text=True, timeout=600)
                        fpdf = os.path.join(tmp, os.path.splitext(os.path.basename(fsrc))[0] + ".pdf")
                        fdir = os.path.join(out, "fallback")
                        os.makedirs(fdir, exist_ok=True)
                        for old in glob.glob(os.path.join(fdir, "slide-*.png")):
                            os.remove(old)
                        for k in zoom:
                            if os.path.exists(fpdf) and 1 <= k <= len(pngs):
                                subprocess.run(["pdftoppm", "-f", str(k), "-l", str(k), "-r", str(zoom_dpi), "-png",
                                                "-singlefile", fpdf, os.path.join(fdir, "slide-%02d" % k)], check=True)
                        notes.append("the same slides with every font replaced by %s -> %s: what PowerPoint shows "
                                     "where the deck fonts are not installed; a ring, reticle, underline or scan "
                                     "bar must still sit on its characters, and text must stay inside its shape"
                                     % (fallback, fdir))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    return errors, notes, warnings


def parse_slides(spec):
    """'4,22-23' -> [4, 22, 23]"""
    if not spec:
        return None
    out = []
    for part in spec.split(","):
        part = part.strip()
        if "-" in part:
            a, b = part.split("-", 1)
            out += list(range(int(a), int(b) + 1))
        elif part:
            out.append(int(part))
    return out


def contact(pngs, dest, cols=3, width=640):
    from PIL import Image, ImageDraw
    if not pngs:
        return
    ims = [Image.open(p).convert("RGB") for p in pngs]
    h = int(width * ims[0].height / ims[0].width)
    rows = (len(ims) + cols - 1) // cols
    pad = 28
    sheet = Image.new("RGB", (cols * (width + 10) + 10, rows * (h + pad + 10) + 10), (40, 40, 40))
    d = ImageDraw.Draw(sheet)
    for i, im in enumerate(ims):
        x = 10 + (i % cols) * (width + 10)
        y = 10 + (i // cols) * (h + pad + 10)
        d.text((x, y + 4), "slide %d" % (i + 1), fill=(230, 230, 230))
        sheet.paste(im.resize((width, h)), (x, y + pad))
    sheet.save(dest)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("deck")
    ap.add_argument("--out", default=None)
    ap.add_argument("--no-render", action="store_true")
    ap.add_argument("--dpi", type=int, default=60)
    ap.add_argument("--slides", help="also render these slides large (e.g. 4,22-23): every new or changed slide")
    ap.add_argument("--zoom-dpi", type=int, default=110, help="resolution for --slides (default 110)")
    ap.add_argument("--morph-map", action="store_true", help="print which objects move, fade out and fade in")
    ap.add_argument("--strict", action="store_true", help="fail on warnings too")
    ap.add_argument("--xsd", help="path to an ECMA-376 pml.xsd for the schema check (searched for if omitted)")
    ap.add_argument("--fallback", metavar="FAMILY",
                    help="also render the --slides with every font replaced by FAMILY (Carlito = Calibri's widths): "
                         "what PowerPoint shows without the deck fonts")
    ap.add_argument("--show-exits", action="store_true",
                    help="render objects that leave (typing dots, scramble frames, captions) instead of hiding them")
    a = ap.parse_args()
    out = a.out or os.path.join(os.path.dirname(os.path.abspath(a.deck)), "check")
    errors, notes, warnings = check(a.deck, out, not a.no_render, a.dpi, a.morph_map, a.xsd,
                                    parse_slides(a.slides), a.zoom_dpi, a.show_exits, a.fallback)
    for n in notes:
        print("  ", n)
    if warnings:
        print("\nWARNINGS (%d):" % len(warnings))
        for w in warnings:
            print("  -", w)
    if a.strict and warnings:
        errors = errors + ["%d warning(s) with --strict" % len(warnings)]
    if errors:
        print("\nERRORS (%d):" % len(errors))
        for e in errors:
            print("  -", e)
        sys.exit(1)
    print("\nOK: structure%s fine" % (" and schema" if find_schema(a.xsd) else ""))


if __name__ == "__main__":
    main()
