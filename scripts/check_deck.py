#!/usr/bin/env python3
"""Check a built deck before delivery.

    python check_deck.py deck.pptx [--out check/] [--no-render] [--dpi 60]

1. Structure: every animation target exists on its slide, timing ids are unique,
   build entries point at shapes, and each Morph slide shares '!!' names with
   the slide before it (otherwise Morph has nothing to match and just fades).
2. Schema: each slide's XML (Office extensions reduced to their ISO fallback)
   is validated against the ECMA-376 PresentationML schema when a copy of the
   schema is found (the built-in pptx skill ships one).
3. Render: LibreOffice renders every slide (end state: entrance animations
   shown, Morph not played) into check/slide-N.png plus check/contact.png.
   Look at contact.png: overlaps, clipped Vietnamese text, contrast.
Exit code 1 when a structural or schema error is found.
"""
import argparse
import glob
import os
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
    "p159": "http://schemas.microsoft.com/office/powerpoint/2015/09/main",
}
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


def find_schema():
    env = os.environ.get("PML_XSD")
    if env and os.path.exists(env):
        return env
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


def check(path, out, render=True, dpi=60):
    errors, notes = [], []
    schema = None
    xsd = find_schema()
    if xsd:
        try:
            schema = etree.XMLSchema(etree.parse(xsd))
        except Exception as e:  # noqa: BLE001
            notes.append("schema could not be loaded (%s); skipped" % e)
    else:
        notes.append("ECMA schema not found; schema check skipped (set PML_XSD to pml.xsd)")
    z = zipfile.ZipFile(path)
    prev_names = None
    for n, part in enumerate(slide_order(z), 1):
        root = etree.fromstring(z.read(part))
        ids = {int(e.get("id")) for e in root.iterfind(".//p:cSld//p:cNvPr", NS)}
        sp_ids = {int(e.get("id")) for e in root.iterfind(".//p:cSld//p:sp/p:nvSpPr/p:cNvPr", NS)}
        names = {e.get("name") for e in root.iterfind(".//p:cSld//p:cNvPr", NS)
                 if (e.get("name") or "").startswith("!!")}
        for t in root.iterfind(".//p:timing//p:spTgt", NS):
            if int(t.get("spid")) not in ids:
                errors.append("slide %d: animation targets missing shape id %s" % (n, t.get("spid")))
        ctn = [int(c.get("id")) for c in root.iterfind(".//p:timing//p:cTn", NS)]
        if len(ctn) != len(set(ctn)):
            errors.append("slide %d: duplicate timing node ids" % n)
        for b in root.iterfind(".//p:bldLst/p:bldP", NS):
            if int(b.get("spid")) not in sp_ids:
                errors.append("slide %d: build entry for non-shape id %s" % (n, b.get("spid")))
        morph = root.find(".//p159:morph", NS) is not None
        effects = len(root.findall(".//p:timing//p:cTn[@presetClass]", NS))
        line = "slide %d: %d animation(s)" % (n, effects)
        if morph:
            shared = len(names & (prev_names or set()))
            line += ", Morph (%d named object(s) shared with previous slide)" % shared
            if prev_names is not None and shared == 0:
                notes.append("slide %d uses Morph but shares no '!!' names with slide %d: it will only fade"
                             % (n, n - 1))
        notes.append(line)
        prev_names = names
        if schema is not None:
            iso = iso_only(root)
            if not schema.validate(iso):
                for e in list(schema.error_log)[:5]:
                    errors.append("slide %d schema: %s" % (n, e.message))
    if render:
        os.makedirs(out, exist_ok=True)
        tmp = tempfile.mkdtemp(prefix="ccheck_")
        try:
            r = subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", tmp, path],
                               capture_output=True, text=True, timeout=600)
            pdf = os.path.join(tmp, os.path.splitext(os.path.basename(path))[0] + ".pdf")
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
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    return errors, notes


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
    a = ap.parse_args()
    out = a.out or os.path.join(os.path.dirname(os.path.abspath(a.deck)), "check")
    errors, notes = check(a.deck, out, not a.no_render, a.dpi)
    for n in notes:
        print("  ", n)
    if errors:
        print("\nERRORS (%d):" % len(errors))
        for e in errors:
            print("  -", e)
        sys.exit(1)
    print("\nOK: structure%s fine" % (" and schema" if find_schema() else ""))


if __name__ == "__main__":
    main()
