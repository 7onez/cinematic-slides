#!/usr/bin/env python3
"""Give the small videos of an existing deck a full-screen view.

    python video_fullscreen.py deck.pptx -o deck_fs.pptx [--slides 43,46] [--all]
        [--captions captions.json] [--accent 22B36C] [--bg 06181D] [--text FFFFFF]
        [--heading "Chakra Petch"] [--label "Chakra Petch"]

A clip that fills only a corner of the slide is hard to see from the back of
the room. For every video smaller than 1600 x 900 on the 1920 x 1080 grid (any
size with --all), this adds on top of the slide a black backdrop and the same
clip fitted to the full slide, hidden until the presenter clicks: the first
click after the slide's own effects grows the clip to full screen and plays it
from the start; the next click fades it away, back to the slide. The small clip
stays where it is as the preview. A one-line note is added to the speaker notes.

Captions: a lower third shows for about 3 s when the clip opens. --captions
gives them per slide: {"43": {"kicker": "VIDEO DEMO", "title": "..."}}. Without
that, slides built by this skill use their own kicker and heading; other slides
get no caption.

The slide's existing effects are kept; effects that waited behind a video's play
cue are first rewritten as in fix_video_timing.py.
"""
import argparse
import copy
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_deck as bd  # noqa: E402
import motion  # noqa: E402
from fix_video_timing import fix_slide, parse_slides  # noqa: E402
from presets import register_brand  # noqa: E402
from lxml import etree  # noqa: E402
from pptx import Presentation  # noqa: E402
from pptx.oxml.ns import qn  # noqa: E402

PX = bd.PX
A = "http://schemas.openxmlformats.org/drawingml/2006/main"
P = "http://schemas.openxmlformats.org/presentationml/2006/main"
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"


def theme_defaults(prs):
    """Accent colour and heading font from the deck's theme."""
    accent, font = "22B36C", "Calibri"
    try:
        from pptx.opc.constants import RELATIONSHIP_TYPE as RT
        theme = prs.slide_masters[0].part.part_related_by(RT.THEME)
        root = etree.fromstring(theme.blob)
        a1 = root.find(".//{%s}accent1/{%s}srgbClr" % (A, A))
        if a1 is not None:
            accent = a1.get("val")
        lat = root.find(".//{%s}majorFont/{%s}latin" % (A, A))
        if lat is not None and lat.get("typeface"):
            font = lat.get("typeface")
    except Exception:  # noqa: BLE001
        pass
    return accent, font


def clip_file(slide, pic, tmp):
    """Write the clip behind a video picture to a temp file; returns its path."""
    for ext in pic._element.iter("{http://schemas.microsoft.com/office/powerpoint/2010/main}media"):
        rid = ext.get("{%s}embed" % R)
        part = slide.part.related_part(rid)
        path = os.path.join(tmp, os.path.basename(str(part.partname)))
        with open(path, "wb") as f:
            f.write(part.blob)
        return path
    vf = pic._element.find(".//{%s}videoFile" % A)
    part = slide.part.related_part(vf.get("{%s}link" % R))
    path = os.path.join(tmp, os.path.basename(str(part.partname)))
    with open(path, "wb") as f:
        f.write(part.blob)
    return path


def media_settings(slide, spid):
    """(duration ms, mute, volume 0-100) of a clip's existing play cue, when it has one."""
    ms, mute, vol = None, True, 80
    for cmd in slide._element.iter("{%s}cmd" % P):
        tgt = cmd.find(".//{%s}spTgt" % P)
        if tgt is not None and tgt.get("spid") == str(spid) and cmd.get("cmd", "").startswith("playFrom"):
            ctn = cmd.find("{%s}cBhvr/{%s}cTn" % (P, P))
            if ctn is not None and (ctn.get("dur") or "").isdigit():
                ms = int(ctn.get("dur"))
    for node in slide._element.iter("{%s}cMediaNode" % P):
        tgt = node.find(".//{%s}spTgt" % P)
        if tgt is not None and tgt.get("spid") == str(spid):
            mute = node.get("mute") == "1"
            vol = int(node.get("vol", "80000")) // 1000
    return ms, mute, vol


def shape_text(slide, name):
    for shp in slide.shapes:
        if shp.name == name and shp.has_text_frame:
            return shp.text_frame.text.strip()
    return None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("deck")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--slides", help="only these slides, e.g. 43,46,57-64 (default: all)")
    ap.add_argument("--all", action="store_true", help="every clip, whatever its size")
    ap.add_argument("--captions", help="JSON file: {slide number: {kicker, title}}")
    ap.add_argument("--accent")
    ap.add_argument("--bg", default="06181D")
    ap.add_argument("--text", default="FFFFFF")
    ap.add_argument("--heading")
    ap.add_argument("--label")
    ap.add_argument("--lang", default="vi")
    a = ap.parse_args()

    prs = Presentation(a.deck)
    accent, font = theme_defaults(prs)
    preset = register_brand({"name": "deck_fs", "base": "cyber",
                             "colors": {"accent": a.accent or accent, "bg": a.bg, "text": a.text},
                             "fonts": {"heading": a.heading or font, "label": a.label or a.heading or font}})
    caps = {}
    if a.captions:
        with open(a.captions, encoding="utf-8") as f:
            caps = {int(k): v for k, v in json.load(f).items()}
    only = parse_slides(a.slides)
    tmp = tempfile.mkdtemp(prefix="vfs_")
    done = []
    for n, slide in enumerate(prs.slides, 1):
        if only and n not in only:
            continue
        vids = [s for s in slide.shapes
                if s._element.tag == qn("p:pic") and s._element.find(".//" + qn("a:videoFile")) is not None]
        todo = []
        names = {s.name for s in slide.shapes}
        for pic in vids:
            box = [pic.left / PX, pic.top / PX, pic.width / PX, pic.height / PX]
            if (a.all or (box[2] < bd.FS_MAX[0] and box[3] < bd.FS_MAX[1])) and \
                    "!!%s_fs" % (pic.name or "video").lstrip("!") not in names:
                todo.append(pic)
        if not todo:
            continue
        fix_slide(slide._element)
        tl = motion.Timeline()
        is_sp = {}
        tree = slide.shapes._spTree
        for pic in todo:
            base = (pic.name or "video").lstrip("!")
            path = clip_file(slide, pic, tmp)
            ms, mute, vol = media_settings(slide, pic.shape_id)
            if ms is None:
                ms = int(bd._media_seconds(path) * 1000)
            label = "slide %d %s" % (n, base)
            bg = bd.add_shape(slide, {"shape": "rect", "fill": "000000"}, [0, 0, bd.GW, bd.GH], preset, None, label)
            bg.name = "!!%s_fs_bg" % base
            el = copy.deepcopy(pic._element)       # same clip, same poster, same relationships
            nid = max(int(e.get("id")) for e in slide._element.iter(qn("p:cNvPr"))) + 1
            cnv = el.find(".//" + qn("p:cNvPr"))
            cnv.set("id", str(nid))
            cnv.set("name", "!!%s_fs" % base)
            x, y, w, h = bd.fit_slide(*bd.video_size(path))
            off = el.find(".//" + qn("a:xfrm") + "/" + qn("a:off"))
            ext = el.find(".//" + qn("a:xfrm") + "/" + qn("a:ext"))
            off.set("x", str(x * PX)), off.set("y", str(y * PX))
            ext.set("cx", str(w * PX)), ext.set("cy", str(h * PX))
            for ln in el.iter(qn("a:ln")):           # no frame line around the full-screen clip
                ln.getparent().remove(ln)
            tree.append(el)
            vid = [s for s in slide.shapes if s.shape_id == nid][0]
            view = {"bg": bg, "vid": vid, "ms": ms, "mute": mute, "volume": vol}
            cap = caps.get(n)
            if cap is None and shape_text(slide, "!!heading"):
                cap = {"kicker": shape_text(slide, "!!kicker"), "title": shape_text(slide, "!!heading")}
            if cap and cap.get("title"):
                view["card"], view["bar"] = bd.lower_third(slide, base + "_fs", cap.get("kicker"), cap["title"],
                                                           preset, None, label)
            for spid in bd.fullscreen_effects(tl, view):
                is_sp[spid] = True
        tl.graft(slide, is_sp)
        tf = slide.notes_slide.notes_text_frame
        note = bd.fullscreen_note(a.lang)
        if note not in tf.text:
            tf.text = (tf.text + "\n" if tf.text.strip() else "") + note
        done.append(n)
    prs.save(a.out)
    subprocess.run(["rm", "-rf", tmp], check=False)
    for w in bd.WARNINGS:
        print("WARNING", w)
    if done:
        print("full-screen view added on slide(s): %s -> %s" % (", ".join(map(str, done)), a.out))
    else:
        print("no small videos found; saved %s unchanged" % a.out)


if __name__ == "__main__":
    sys.exit(main())
