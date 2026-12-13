"""PowerPoint motion XML: Morph and standard transitions, animation timelines.

Writes plain ECMA-376 PresentationML plus the two Office extensions PowerPoint
itself uses for Morph (p14 duration, p159 morph), each wrapped in
mc:AlternateContent with an ISO fallback, so older readers see a fade.

Public API
    set_transition(slide, kind="morph", duration=2.0, advance=None, click=True,
                   option="byObject", direction="l")
    tl = Timeline()
    tl.add(spid, effect, start="click", delay=0, duration=0.6, **opts)
    tl.add_media(spid, duration_ms, start="with", loop=True, mute=True)
    tl.apply(slide, is_sp={spid: bool})

Effects (entrance): appear, fade, fly_in, float_up, float_down, wipe, split,
zoom, rise (fade + small rise, same as float_up but shorter travel), bounce
(drops in and bounces), swivel (turns in like a card), grow_turn (grows while
turning a quarter), spinner (grows while spinning)
Effects (exit): fade_out, fly_out, zoom_out, swivel_out, shrink_turn, wipe_out
(wipes the object away starting from `direction`: an eraser pass)
Effects (emphasis): grow, spin, pulse, teeter (rocks side to side), blink,
flash_color (fill colour flashes to `color` and back; shapes, not pictures)
Motion: drift (straight relative path, dx/dy in design px), path (through
points=[[dx, dy], ...] relative to the start, smooth when curve=True), arc
(dx/dy with a bulge of `height`), circle_path (round trip, `radius`), zigzag
and wave (along dx/dy, `height`, `count`), figure8 (`width`, `height`)
Aliases: typewriter (appear by letter), word_by_word (fade by word),
pop (zoom with a short ease), sweep (wipe from the left), letter_rise (rise by
letter), letter_drop (float_down by letter), word_pop (zoom by word),
drop_in (bounce), heartbeat (pulse, looping), erase (wipe_out from the left)
Videos: add_media() puts a clip's play cue in the timeline. A click group that
plays a video is written with every effect "With Previous" and an absolute
delay: PowerPoint times "After Previous" from the end of the step before, and a
play cue lasts the whole clip, so an "after" effect could wait for the clip.
Options: direction (left|right|up|down), scale (grow), dx/dy (drift and
paths), loop (repeat until end of slide), repeat (play n times), autorev,
ease (out|in_out|none), by ("letter"|"word" for text, with step = seconds
between letters/words), trigger (spid of a shape; the effect plays when that
shape is clicked). Paths are custom motion paths (presetID 0), so PowerPoint
lists them as "Custom Path" and they stay editable there.
"""
import math
from lxml import etree

NS = {
    "p": "http://schemas.openxmlformats.org/presentationml/2006/main",
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "mc": "http://schemas.openxmlformats.org/markup-compatibility/2006",
    "p14": "http://schemas.microsoft.com/office/powerpoint/2010/main",
    "p159": "http://schemas.microsoft.com/office/powerpoint/2015/09/main",
}
P = "{%s}" % NS["p"]
MC = "{%s}" % NS["mc"]

GRID_W, GRID_H = 1920.0, 1080.0  # design grid (px) used for drift distances

# --------------------------------------------------------------------------
# Transitions
# --------------------------------------------------------------------------
_BODIES = {
    "fade": '<p:fade/>',
    "fade_black": '<p:fade thruBlk="1"/>',
    "push": '<p:push dir="{d}"/>',
    "wipe": '<p:wipe dir="{d}"/>',
    "cover": '<p:cover dir="{d}"/>',
    "pull": '<p:pull dir="{d}"/>',
    "split": '<p:split orient="vert" dir="out"/>',
    "zoom": '<p:zoom dir="in"/>',
    "dissolve": '<p:dissolve/>',
    "circle": '<p:circle/>',
    "comb": '<p:comb dir="{hv}"/>',
    "blinds": '<p:blinds dir="{hv}"/>',
    # PowerPoint 2010+ transitions (p14); older readers get a fade
    "gallery": '<p14:gallery dir="{lr}"/>',
    "conveyor": '<p14:conveyor dir="{lr}"/>',
    "vortex": '<p14:vortex dir="{d}"/>',
    "switch": '<p14:switch dir="{lr}"/>',
    "flip": '<p14:flip dir="{lr}"/>',
    "pan": '<p14:pan dir="{d}"/>',
    "ferris": '<p14:ferris dir="{lr}"/>',
    "ripple": '<p14:ripple dir="center"/>',
    "honeycomb": '<p14:honeycomb/>',
    "shred": '<p14:shred pattern="strip" dir="in"/>',
}
_DIRS = {"left": "l", "right": "r", "up": "u", "down": "d", "l": "l", "r": "r", "u": "u", "d": "d"}
# PowerPoint 2013+ "Exciting" transitions (p15:prstTrans); older versions fall back to a fade
P15 = "http://schemas.microsoft.com/office/powerpoint/2012/main"
PRESET_TRANS = {
    "page_curl": "pageCurlDouble", "page_curl_single": "pageCurlSingle", "peel_off": "peelOff",
    "fracture": "fracture", "crush": "crush", "curtains": "curtains", "wind": "wind",
    "airplane": "airplane", "origami": "origami", "fall_over": "fallOver", "drape": "drape",
    "prestige": "prestige",
}


def _transition_attrs(duration, advance, click, with_p14):
    attrs = ' spd="slow"'
    if with_p14:
        attrs += ' p14:dur="%d"' % int(round(duration * 1000))
    if not click:
        attrs += ' advClick="0"'
    if advance is not None:
        attrs += ' advTm="%d"' % int(round(advance * 1000))
    return attrs


def transition_xml(kind="morph", duration=2.0, advance=None, click=True,
                   option="byObject", direction="left"):
    """Return an mc:AlternateContent element holding the transition."""
    d = _DIRS.get(direction, "l")
    if kind == "morph":
        if option not in ("byObject", "byWord", "byChar"):
            raise ValueError("morph option must be byObject, byWord or byChar")
        choice = ('<mc:Choice xmlns:p159="%s" Requires="p159">'
                  '<p:transition%s><p159:morph option="%s"/></p:transition></mc:Choice>'
                  % (NS["p159"], _transition_attrs(duration, advance, click, True), option))
        fallback_body = _BODIES["fade"]
    elif kind in PRESET_TRANS:
        inv = ' invX="1"' if d == "r" else ""
        choice = ('<mc:Choice xmlns:p15="%s" Requires="p15"><p:transition%s><p15:prstTrans prst="%s"%s/>'
                  '</p:transition></mc:Choice>'
                  % (P15, _transition_attrs(duration, advance, click, True), PRESET_TRANS[kind], inv))
        fallback_body = _BODIES["fade"]
    else:
        if kind not in _BODIES:
            raise ValueError("unknown transition %r" % kind)
        lr = "r" if d == "r" else "l"
        hv = "vert" if direction in ("up", "down", "u", "d", "vertical", "vert") else "horz"
        body = _BODIES[kind].format(d=d, lr=lr, hv=hv)
        choice = ('<mc:Choice xmlns:p14="%s" Requires="p14"><p:transition%s>%s</p:transition></mc:Choice>'
                  % (NS["p14"], _transition_attrs(duration, advance, click, True), body))
        fallback_body = _BODIES["fade"] if body.startswith("<p14:") else body
    fallback = ('<mc:Fallback><p:transition%s>%s</p:transition></mc:Fallback>'
                % (_transition_attrs(duration, advance, click, False), fallback_body))
    xml = ('<mc:AlternateContent xmlns:mc="%s" xmlns:p="%s" xmlns:p14="%s">%s%s</mc:AlternateContent>'
           % (NS["mc"], NS["p"], NS["p14"], choice, fallback))
    return etree.fromstring(xml)


def _remove_transitions(sld):
    for el in list(sld):
        if el.tag == P + "transition":
            sld.remove(el)
        elif el.tag == MC + "AlternateContent" and el.find(".//" + P + "transition") is not None:
            sld.remove(el)


def _insert_after_clrmap(sld, el):
    """Insert el in schema order: after cSld/clrMapOvr, before timing/extLst."""
    anchor = sld.find(P + "clrMapOvr")
    if anchor is None:
        anchor = sld.find(P + "cSld")
    anchor.addnext(el)


def set_transition(slide, kind="morph", duration=2.0, advance=None, click=True,
                   option="byObject", direction="left"):
    sld = slide._element
    _remove_transitions(sld)
    if kind in (None, "none"):
        if advance is None:
            return
        # plain auto-advance, no visual transition
        el = etree.fromstring('<p:transition xmlns:p="%s"%s/>'
                              % (NS["p"], _transition_attrs(0, advance, click, False)))
        _insert_after_clrmap(sld, el)
        return
    _insert_after_clrmap(sld, transition_xml(kind, duration, advance, click, option, direction))


# --------------------------------------------------------------------------
# Animation effects
# --------------------------------------------------------------------------
class _Ids:
    def __init__(self, start=0):
        self.n = start

    def __call__(self):
        self.n += 1
        return self.n


def _tgt(spid):
    return '<p:tgtEl><p:spTgt spid="%d"/></p:tgtEl>' % spid


def _set_vis(ids, spid, val="visible", delay=0):
    return ('<p:set><p:cBhvr><p:cTn id="%d" dur="1" fill="hold"><p:stCondLst><p:cond delay="%d"/>'
            '</p:stCondLst></p:cTn>%s<p:attrNameLst><p:attrName>style.visibility</p:attrName>'
            '</p:attrNameLst></p:cBhvr><p:to><p:strVal val="%s"/></p:to></p:set>'
            % (ids(), delay, _tgt(spid), val))


def _anim(ids, spid, attr, frm, to, dur):
    return ('<p:anim calcmode="lin" valueType="num"><p:cBhvr additive="base">'
            '<p:cTn id="%d" dur="%d" fill="hold"/>%s<p:attrNameLst><p:attrName>%s</p:attrName>'
            '</p:attrNameLst></p:cBhvr><p:tavLst><p:tav tm="0"><p:val><p:strVal val="%s"/></p:val>'
            '</p:tav><p:tav tm="100000"><p:val><p:strVal val="%s"/></p:val></p:tav></p:tavLst></p:anim>'
            % (ids(), dur, _tgt(spid), attr, frm, to))


def _filter(ids, spid, transition, flt, dur):
    return ('<p:animEffect transition="%s" filter="%s"><p:cBhvr><p:cTn id="%d" dur="%d"/>%s'
            '</p:cBhvr></p:animEffect>' % (transition, flt, ids(), dur, _tgt(spid)))


def _val(v):
    if isinstance(v, (int, float)):
        return '<p:fltVal val="%s"/>' % ("%.5f" % v).rstrip("0").rstrip(".")
    return '<p:strVal val="%s"/>' % v


def _anim_keys(ids, spid, attr, keys, dur, fmla=None):
    """p:anim through keyframes [(t in 0..1, value)]; numbers are written as fltVal."""
    tavs = []
    for i, (t, v) in enumerate(keys):
        f = ' fmla="%s"' % fmla if (fmla and i == 0) else ""
        tavs.append('<p:tav tm="%d"%s><p:val>%s</p:val></p:tav>' % (int(round(t * 100000)), f, _val(v)))
    return ('<p:anim calcmode="lin" valueType="num"><p:cBhvr><p:cTn id="%d" dur="%d" fill="hold"/>%s'
            '<p:attrNameLst><p:attrName>%s</p:attrName></p:attrNameLst></p:cBhvr><p:tavLst>%s'
            '</p:tavLst></p:anim>' % (ids(), dur, _tgt(spid), attr, "".join(tavs)))


def _rot(ids, spid, by_deg, dur, delay=0):
    return ('<p:animRot by="%d"><p:cBhvr><p:cTn id="%d" dur="%d" fill="hold"><p:stCondLst>'
            '<p:cond delay="%d"/></p:stCondLst></p:cTn>%s<p:attrNameLst><p:attrName>r</p:attrName>'
            '</p:attrNameLst></p:cBhvr></p:animRot>' % (int(round(by_deg * 60000)), ids(), max(1, dur),
                                                        delay, _tgt(spid)))


def _motion(ids, spid, path, end, dur):
    ex, ey = end
    return ('<p:animMotion origin="layout" path="%s" pathEditMode="relative">'
            '<p:cBhvr><p:cTn id="%d" dur="%d" fill="hold"/>%s<p:attrNameLst>'
            '<p:attrName>ppt_x</p:attrName><p:attrName>ppt_y</p:attrName></p:attrNameLst>'
            '</p:cBhvr><p:rCtr x="%d" y="%d"/></p:animMotion>'
            % (path, ids(), dur, _tgt(spid), int(ex * 50000), int(ey * 50000)))


def _bounce_keys(drop=0.3, bounces=3, keep=0.4):
    """ppt_y keyframes for a ball dropped from `drop` (fraction of slide) above its place."""
    heights = [drop] + [drop * keep ** (i + 1) for i in range(bounces)]
    spans = [math.sqrt(heights[0])] + [2 * math.sqrt(h) for h in heights[1:]]
    total = sum(spans)
    keys, t0 = [], 0.0
    for i, (h, sp) in enumerate(zip(heights, spans)):
        steps = 6
        for k in range(steps + (1 if i == len(heights) - 1 else 0)):
            u = k / float(steps)
            if i == 0:                       # fall: height h*(1-u^2)
                off = h * (1 - u * u)
            else:                            # bounce: parabola 0 -> h -> 0
                off = h * (1 - (2 * u - 1) ** 2)
            keys.append((min(1.0, (t0 + u * sp) / total), off))
        t0 += sp
    out = []
    for t, off in keys:
        v = "#ppt_y" if off < 1e-4 else "#ppt_y-%.4f" % off
        if not out or t > out[-1][0]:
            out.append((t, v))
    out[-1] = (1.0, "#ppt_y")
    return out


def _px(dx, dy):
    return float(dx) / GRID_W, float(dy) / GRID_H


def _path_shape(effect, o):
    """(path string, end point) for the preset motion paths; sizes in design px."""
    if effect == "arc":
        ex, ey = _px(o.get("dx", 480), o.get("dy", 0))
        h = o.get("height", 180) / GRID_H * (1 if o.get("direction", "up") == "down" else -1)
        k = 4.0 / 3.0 * h
        path = "M 0 0 C %.5f %.5f %.5f %.5f %.5f %.5f E" % (ex / 4, ey / 4 + k, 3 * ex / 4, 3 * ey / 4 + k, ex, ey)
        return path, (ex, ey)
    if effect == "circle_path":
        r = o.get("radius", 140)
        rx, ry = r / GRID_W, r / GRID_H
        s = -1 if o.get("clockwise", True) else 1   # y grows downwards on screen
        k = 0.5523
        segs = [((0, s * k * ry), (rx - k * rx, s * ry), (rx, s * ry)),
                ((rx + k * rx, s * ry), (2 * rx, s * k * ry), (2 * rx, 0)),
                ((2 * rx, -s * k * ry), (rx + k * rx, -s * ry), (rx, -s * ry)),
                ((rx - k * rx, -s * ry), (0, -s * k * ry), (0, 0))]
        path = "M 0 0 " + " ".join("C %.5f %.5f %.5f %.5f %.5f %.5f" % (a + b + c) for a, b, c in segs) + " E"
        return path, (0.0, 0.0)
    if effect == "zigzag":
        ex, ey = _px(o.get("dx", 600), o.get("dy", 0))
        n = max(1, int(o.get("count", 4)))
        h = o.get("height", 80) / GRID_H
        pts = []
        for i in range(1, 2 * n + 1):
            f = i / (2.0 * n)
            pts.append((ex * f, ey * f - (h if i % 2 else 0)))
        return "M 0 0 " + " ".join("L %.5f %.5f" % p for p in pts) + " E", (ex, ey)
    if effect == "wave":
        ex, ey = _px(o.get("dx", 600), o.get("dy", 0))
        n = max(1, int(o.get("count", 2)))
        h = o.get("height", 60) / GRID_H
        steps = 8 * n
        pts = [(ex * i / steps, ey * i / steps - h * math.sin(2 * math.pi * n * i / steps))
               for i in range(1, steps + 1)]
        return _smooth_path(pts), (ex, ey)
    if effect == "figure8":
        w, h = _px(o.get("width", 320), o.get("height", 160))
        steps = 24
        pts = [(w / 2 * math.sin(2 * math.pi * i / steps), h / 2 * math.sin(4 * math.pi * i / steps))
               for i in range(1, steps + 1)]
        pts[-1] = (0.0, 0.0)
        return _smooth_path(pts), (0.0, 0.0)
    raise ValueError(effect)


_FLY = {  # direction -> (subtype, x_from, y_from) for entrance; exit reverses
    "down": (4, "#ppt_x", "1+#ppt_h/2"),     # from bottom
    "up": (1, "#ppt_x", "0-#ppt_h/2"),       # from top
    "left": (8, "0-#ppt_w/2", "#ppt_y"),     # from left
    "right": (2, "1+#ppt_w/2", "#ppt_y"),    # from right
}
_WIPE = {"left": (8, "wipe(left)"), "right": (2, "wipe(right)"),
         "up": (1, "wipe(up)"), "down": (4, "wipe(down)")}
_SPLIT = {"horizontal": (37, "barn(outVertical)"),   # opens left/right from a centre line
          "vertical": (42, "barn(outHorizontal)")}   # opens up/down from a centre line

ENTRANCE = {"appear", "fade", "fly_in", "float_up", "float_down", "rise", "wipe", "split", "zoom",
            "bounce", "swivel", "grow_turn", "spinner", "wheel", "stretch"}
EXIT = {"fade_out", "fly_out", "zoom_out", "swivel_out", "shrink_turn", "wipe_out", "wheel_out"}
EMPHASIS = {"grow", "spin", "pulse", "teeter", "blink", "flash_color", "swing"}
PATH = {"drift", "path", "arc", "circle_path", "zigzag", "wave", "figure8"}
ALL_EFFECTS = ENTRANCE | EXIT | EMPHASIS | PATH
# friendly names -> (effect, default options)
ALIASES = {
    "typewriter": ("appear", {"by": "letter", "step": 0.045}),
    "word_by_word": ("fade", {"by": "word", "step": 0.16}),
    "pop": ("zoom", {}),
    "sweep": ("wipe", {"direction": "left"}),
    "letter_rise": ("rise", {"by": "letter", "step": 0.04}),
    "letter_drop": ("float_down", {"by": "letter", "step": 0.04, "distance": 0.06}),
    "word_pop": ("zoom", {"by": "word", "step": 0.12}),
    "drop_in": ("bounce", {}),
    "heartbeat": ("pulse", {"loop": True, "autorev": True, "scale": 1.08}),
    "erase": ("wipe_out", {"direction": "left"}),
    # 9Slide reels (Dec 2026)
    "hover": ("drift", {"dx": 0, "dy": -18, "loop": True, "autorev": True, "ease": "in_out"}),
    "twinkle": ("pulse", {"loop": True, "autorev": True, "scale": 1.35}),
    "clock_sweep": ("wheel", {}),
    "pendulum": ("swing", {"loop": True}),
}
# effect -> default ease when the storyboard gives none
EASE = {"swing": "none", "wheel": "none", "drift": "in_out", "path": "in_out", "grow": "in_out", "pulse": "in_out", "arc": "in_out",
        "circle_path": "in_out", "zigzag": "none", "wave": "in_out", "figure8": "in_out",
        "fly_in": "out", "float_up": "out", "float_down": "out", "rise": "out", "zoom": "out",
        "grow_turn": "out", "spinner": "out", "shrink_turn": "in"}


def _smooth_path(pts):
    """Catmull-Rom through (0,0)+pts (fractions of the slide) -> PowerPoint path string."""
    pts = [(0.0, 0.0)] + pts
    if len(pts) == 2:
        return "M 0 0 L %.5f %.5f E" % pts[1]
    out = ["M 0 0"]
    for i in range(len(pts) - 1):
        p0 = pts[i - 1] if i > 0 else pts[i]
        p1, p2 = pts[i], pts[i + 1]
        p3 = pts[i + 2] if i + 2 < len(pts) else p2
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        out.append("C %.5f %.5f %.5f %.5f %.5f %.5f" % (c1 + c2 + p2))
    return " ".join(out) + " E"


def _effect(ids, spid, effect, dur, o):
    """Return (presetID, presetClass, presetSubtype, behaviours_xml)."""
    d = o.get("direction", "down")
    if effect == "appear":
        return 1, "entr", 0, _set_vis(ids, spid)
    if effect == "fade":
        return 10, "entr", 0, _set_vis(ids, spid) + _filter(ids, spid, "in", "fade", dur)
    if effect == "fly_in":
        sub, fx, fy = _FLY.get(d, _FLY["down"])
        return 2, "entr", sub, (_set_vis(ids, spid) + _anim(ids, spid, "ppt_x", fx, "#ppt_x", dur)
                                + _anim(ids, spid, "ppt_y", fy, "#ppt_y", dur))
    if effect in ("float_up", "float_down", "rise"):
        dist = o.get("distance", 0.1 if effect != "rise" else 0.04)
        frm = "#ppt_y+%s" % dist if effect != "float_down" else "#ppt_y-%s" % dist
        return 42, "entr", 0, (_set_vis(ids, spid) + _filter(ids, spid, "in", "fade", dur)
                               + _anim(ids, spid, "ppt_x", "#ppt_x", "#ppt_x", dur)
                               + _anim(ids, spid, "ppt_y", frm, "#ppt_y", dur))
    if effect == "wipe":
        sub, flt = _WIPE.get(d, _WIPE["left"])
        return 22, "entr", sub, _set_vis(ids, spid) + _filter(ids, spid, "in", flt, dur)
    if effect == "split":
        sub, flt = _SPLIT.get(o.get("orient", "horizontal"), _SPLIT["horizontal"])
        return 16, "entr", sub, _set_vis(ids, spid) + _filter(ids, spid, "in", flt, dur)
    if effect == "zoom":
        return 53, "entr", 16, (_set_vis(ids, spid) + _anim(ids, spid, "ppt_w", "0", "#ppt_w", dur)
                                + _anim(ids, spid, "ppt_h", "0", "#ppt_h", dur)
                                + _filter(ids, spid, "in", "fade", dur))
    if effect in ("wheel", "wheel_out"):
        # clock-sweep reveal from 12 o'clock (PowerPoint "Wheel", 1 spoke): rings, loading circles, gauges
        n = int(o.get("spokes", 1))
        if effect == "wheel":
            return 21, "entr", n, _set_vis(ids, spid) + _filter(ids, spid, "in", "wheel(%d)" % n, dur)
        return 21, "exit", n, (_filter(ids, spid, "out", "wheel(%d)" % n, dur)
                               + _set_vis(ids, spid, "hidden", max(dur - 1, 0)))
    if effect == "stretch":
        # PowerPoint "Stretch" across: a loading bar or a banner grows from its centre line
        return 17, "entr", 10, (_set_vis(ids, spid) + _anim(ids, spid, "ppt_w", "0", "#ppt_w", dur)
                                + _anim(ids, spid, "ppt_h", "#ppt_h", "#ppt_h", dur))
    if effect == "wipe_out":
        sub, flt = _WIPE.get(o.get("direction", "left"), _WIPE["left"])
        return 22, "exit", sub, (_filter(ids, spid, "out", flt, dur)
                                 + _set_vis(ids, spid, "hidden", max(dur - 1, 0)))
    if effect == "fade_out":
        return 10, "exit", 0, (_filter(ids, spid, "out", "fade", dur)
                               + _set_vis(ids, spid, "hidden", max(dur - 1, 0)))
    if effect == "fly_out":
        sub, fx, fy = _FLY.get(d, _FLY["down"])
        return 2, "exit", sub, (_anim(ids, spid, "ppt_x", "#ppt_x", fx, dur)
                                + _anim(ids, spid, "ppt_y", "#ppt_y", fy, dur)
                                + _set_vis(ids, spid, "hidden", max(dur - 1, 0)))
    if effect == "zoom_out":
        return 53, "exit", 32, (_anim(ids, spid, "ppt_w", "#ppt_w", "0", dur)
                                + _anim(ids, spid, "ppt_h", "#ppt_h", "0", dur)
                                + _filter(ids, spid, "out", "fade", dur)
                                + _set_vis(ids, spid, "hidden", max(dur - 1, 0)))
    if effect in ("grow", "pulse"):
        s = o.get("scale", 1.1 if effect == "grow" else 1.06)
        v = int(round(s * 100000))
        return 6, "emph", 0, ('<p:animScale><p:cBhvr><p:cTn id="%d" dur="%d" fill="hold"/>%s</p:cBhvr>'
                              '<p:by x="%d" y="%d"/></p:animScale>' % (ids(), dur, _tgt(spid), v, v))
    if effect == "spin":
        deg = o.get("degrees", 360)
        return 8, "emph", 0, ('<p:animRot by="%d"><p:cBhvr><p:cTn id="%d" dur="%d" fill="hold"/>%s'
                              '<p:attrNameLst><p:attrName>r</p:attrName></p:attrNameLst></p:cBhvr></p:animRot>'
                              % (int(deg * 60000), ids(), dur, _tgt(spid)))
    if effect == "drift":
        dx = o.get("dx", 60) / GRID_W
        dy = o.get("dy", 0) / GRID_H
        path = "M 0 0 L %.5f %.5f E" % (dx, dy)
        return 0, "path", 0, ('<p:animMotion origin="layout" path="%s" pathEditMode="relative" ptsTypes="AA">'
                              '<p:cBhvr><p:cTn id="%d" dur="%d" fill="hold"/>%s<p:attrNameLst>'
                              '<p:attrName>ppt_x</p:attrName><p:attrName>ppt_y</p:attrName></p:attrNameLst>'
                              '</p:cBhvr><p:rCtr x="%d" y="%d"/></p:animMotion>'
                              % (path, ids(), dur, _tgt(spid), int(dx * 50000), int(dy * 50000)))
    if effect == "path":
        pts = [(float(x) / GRID_W, float(y) / GRID_H) for x, y in o.get("points", [[120, 0]])]
        if o.get("curve", True):
            path = _smooth_path(pts)
        else:
            path = "M 0 0 " + " ".join("L %.5f %.5f" % p for p in pts) + " E"
        ex, ey = pts[-1]
        return 0, "path", 0, ('<p:animMotion origin="layout" path="%s" pathEditMode="relative">'
                              '<p:cBhvr><p:cTn id="%d" dur="%d" fill="hold"/>%s<p:attrNameLst>'
                              '<p:attrName>ppt_x</p:attrName><p:attrName>ppt_y</p:attrName></p:attrNameLst>'
                              '</p:cBhvr><p:rCtr x="%d" y="%d"/></p:animMotion>'
                              % (path, ids(), dur, _tgt(spid), int(ex * 50000), int(ey * 50000)))
    if effect == "bounce":
        keys = _bounce_keys(o.get("drop", 0.3), int(o.get("bounces", 3)))
        return 26, "entr", 0, (_set_vis(ids, spid) + _anim_keys(ids, spid, "ppt_y", keys, dur)
                               + _anim_keys(ids, spid, "ppt_x", [(0, "#ppt_x"), (1, "#ppt_x")], dur))
    if effect in ("swivel", "swivel_out"):
        w = _anim_keys(ids, spid, "ppt_w", [(0, 0), (1, 1)] if effect == "swivel" else [(0, 1), (1, 0)],
                       dur, fmla="#ppt_w*sin(2.5*pi*$)")
        if effect == "swivel":
            return 19, "entr", 0, _set_vis(ids, spid) + w + _filter(ids, spid, "in", "fade", dur)
        return 19, "exit", 0, (w + _filter(ids, spid, "out", "fade", dur)
                               + _set_vis(ids, spid, "hidden", max(dur - 1, 0)))
    if effect in ("grow_turn", "spinner", "shrink_turn"):
        deg = o.get("degrees", 90 if effect != "spinner" else 360)
        if effect == "shrink_turn":
            return 31, "exit", 0, (_anim_keys(ids, spid, "ppt_w", [(0, "#ppt_w"), (1, "0")], dur)
                                   + _anim_keys(ids, spid, "ppt_h", [(0, "#ppt_h"), (1, "0")], dur)
                                   + _anim_keys(ids, spid, "style.rotation", [(0, 0), (1, deg)], dur)
                                   + _filter(ids, spid, "out", "fade", dur)
                                   + _set_vis(ids, spid, "hidden", max(dur - 1, 0)))
        return (31 if effect == "grow_turn" else 49), "entr", 0, (
            _set_vis(ids, spid) + _anim_keys(ids, spid, "ppt_w", [(0, "0"), (1, "#ppt_w")], dur)
            + _anim_keys(ids, spid, "ppt_h", [(0, "0"), (1, "#ppt_h")], dur)
            + _anim_keys(ids, spid, "style.rotation", [(0, -deg), (1, 0)], dur)
            + _filter(ids, spid, "in", "fade", dur))
    if effect == "teeter":
        a = o.get("degrees", 4)
        parts, t = [], 0
        for by, w in ((a, 1), (-2 * a, 2), (2 * a, 2), (-2 * a, 2), (a, 1)):
            d = int(round(dur * w / 8.0))
            parts.append(_rot(ids, spid, by, d, t))
            t += d
        return 32, "emph", 0, "".join(parts)
    if effect == "swing":
        # pendulum: out to +a, across to -a, back to rest, eased at each end; loop it for a
        # hanging lamp, a sign or a clock pendulum (give the element a `pivot` at its hook)
        a = o.get("degrees", 12)
        parts, t = [], 0
        for by, w in ((a, 1), (-2 * a, 2), (a, 1)):
            d = max(1, int(round(dur * w / 4.0)))
            parts.append('<p:animRot by="%d"><p:cBhvr><p:cTn id="%d" dur="%d" accel="50000" decel="50000" '
                         'fill="hold"><p:stCondLst><p:cond delay="%d"/></p:stCondLst></p:cTn>%s<p:attrNameLst>'
                         '<p:attrName>r</p:attrName></p:attrNameLst></p:cBhvr></p:animRot>'
                         % (int(round(by * 60000)), ids(), d, t, _tgt(spid)))
            t += d
        return 32, "emph", 0, "".join(parts)
    if effect == "blink":
        half = max(1, dur // 2)
        return 35, "emph", 0, (
            '<p:set><p:cBhvr><p:cTn id="%d" dur="%d"><p:stCondLst><p:cond delay="0"/></p:stCondLst>'
            '</p:cTn>%s<p:attrNameLst><p:attrName>style.visibility</p:attrName></p:attrNameLst>'
            '</p:cBhvr><p:to><p:strVal val="hidden"/></p:to></p:set>' % (ids(), half, _tgt(spid))
            + '<p:set><p:cBhvr><p:cTn id="%d" dur="%d"><p:stCondLst><p:cond delay="%d"/></p:stCondLst>'
            '</p:cTn>%s<p:attrNameLst><p:attrName>style.visibility</p:attrName></p:attrNameLst>'
            '</p:cBhvr><p:to><p:strVal val="visible"/></p:to></p:set>' % (ids(), dur - half, half, _tgt(spid)))
    if effect == "flash_color":
        col = str(o.get("color", "FFD400")).lstrip("#").upper()
        return 1, "emph", 0, (
            '<p:animClr clrSpc="rgb" dir="cw"><p:cBhvr><p:cTn id="%d" dur="%d" fill="hold"/>%s'
            '<p:attrNameLst><p:attrName>fillcolor</p:attrName></p:attrNameLst></p:cBhvr>'
            '<p:to><a:srgbClr val="%s"/></p:to></p:animClr>' % (ids(), dur, _tgt(spid), col)
            + '<p:set><p:cBhvr><p:cTn id="%d" dur="%d" fill="hold"/>%s<p:attrNameLst><p:attrName>fill.type'
            '</p:attrName></p:attrNameLst></p:cBhvr><p:to><p:strVal val="solid"/></p:to></p:set>'
            % (ids(), dur, _tgt(spid))
            + '<p:set><p:cBhvr><p:cTn id="%d" dur="%d" fill="hold"/>%s<p:attrNameLst><p:attrName>fill.on'
            '</p:attrName></p:attrNameLst></p:cBhvr><p:to><p:strVal val="true"/></p:to></p:set>'
            % (ids(), dur, _tgt(spid)))
    if effect in ("arc", "circle_path", "zigzag", "wave", "figure8"):
        path, end = _path_shape(effect, o)
        return 0, "path", 0, _motion(ids, spid, path, end, dur)
    raise ValueError("unknown effect %r (known: %s)" % (effect, ", ".join(sorted(ALL_EFFECTS | set(ALIASES)))))


class Timeline:
    """Collects effects for one slide and writes its <p:timing>."""

    def __init__(self):
        self.items = []
        self.media = []

    def add(self, spid, effect, start="click", delay=0.0, duration=0.6, **opts):
        if start not in ("click", "with", "after"):
            raise ValueError("start must be click, with or after")
        if effect in ALIASES:
            effect, defaults = ALIASES[effect]
            opts = dict(defaults, **opts)
        if effect not in ALL_EFFECTS:
            raise ValueError("unknown effect %r (known: %s)" % (effect, ", ".join(sorted(ALL_EFFECTS | set(ALIASES)))))
        self.items.append(dict(kind="effect", spid=spid, effect=effect, start=start,
                               delay=int(round(delay * 1000)),
                               dur=max(1, int(round(duration * 1000))), opts=opts))

    def add_media(self, spid, duration_ms, start="with", delay=0.0, loop=True, mute=True,
                  volume=80, trigger=None):
        self.items.append(dict(kind="media", spid=spid, effect="play", start=start,
                               delay=int(round(delay * 1000)), dur=int(duration_ms),
                               opts={"trigger": trigger}))
        self.media.append(dict(spid=spid, loop=loop, mute=mute, volume=volume))

    # ------------------------------------------------------------------
    def _groups(self, items):
        """Split effects into click groups -> list of (auto_start, [items])."""
        groups = []
        for it in items:
            if it["start"] == "click" or not groups:
                groups.append([it["start"] != "click", [it]])
            else:
                groups[-1][1].append(it)
        return groups

    def _group_xml(self, ids, group_items, outer_conds, grp_counter, builds, is_sp):
        outer_id = ids()
        # lay effects into time slots (inner pars)
        slots = []          # [offset_ms, [items]]
        end = 0
        for i, it in enumerate(group_items):
            if i == 0 or it["start"] == "after":
                offset = 0 if i == 0 else end
                slots.append([offset, []])
            offset = slots[-1][0]
            slots[-1][1].append(it)
            o = it["opts"]
            # looping (ambient) effects and videos never hold up the next "after" effect:
            # a video's play cue lasts the whole clip, so counting it would delay every
            # "after" entrance on the slide until the video had finished
            reps = float(o.get("repeat") or 1)
            rev = 2 if (o.get("autorev") or it["effect"] == "flash_color") else 1
            span = 0 if (o.get("loop") or it["kind"] == "media") else it["delay"] + int(it["dur"] * rev * reps)
            end = max(end, offset + span)
        if len(slots) > 1 and any(it["kind"] == "media" for it in group_items):
            # PowerPoint times an "After Previous" effect from the end of the step before
            # it, and a video's play cue lasts the whole clip, so an effect set "after" a
            # video can wait until the clip has played (a caption meant to leave after 3 s
            # stays on the video). In a group that plays a video, every effect is written
            # "With Previous" with its start counted from the start of the group: the same
            # timing, with nothing for PowerPoint to chain behind the clip.
            flat = []
            for offset, slot_items in slots:
                for it in slot_items:
                    flat.append(dict(it, start="click" if it["start"] == "click" else "with",
                                     delay=offset + it["delay"]))
            slots = [[0, flat]]
        out = ['<p:par><p:cTn id="%d" fill="hold"><p:stCondLst>%s</p:stCondLst><p:childTnLst>'
               % (outer_id, outer_conds)]
        first = True
        for offset, slot_items in slots:
            out.append('<p:par><p:cTn id="%d" fill="hold"><p:stCondLst><p:cond delay="%d"/>'
                       '</p:stCondLst><p:childTnLst>' % (ids(), offset))
            for it in slot_items:
                node = {"click": "clickEffect", "with": "withEffect", "after": "afterEffect"}[it["start"]]
                if first and it["start"] == "click":
                    node = "clickEffect"
                first = False
                out.append(self._effect_xml(ids, it, node, grp_counter, builds, is_sp))
            out.append('</p:childTnLst></p:cTn></p:par>')
        out.append('</p:childTnLst></p:cTn></p:par>')
        return "".join(out)

    def _effect_xml(self, ids, it, node, grp_counter, builds, is_sp):
        spid = it["spid"]
        grp = grp_counter.get(spid, 0)
        grp_counter[spid] = grp + 1
        eff_id = ids()
        o = it["opts"]
        if it["kind"] == "media":
            pid, pcls, psub = 1, "mediacall", 0
            beh = ('<p:cmd type="call" cmd="playFrom(0.0)"><p:cBhvr><p:cTn id="%d" dur="%d" fill="hold"/>'
                   '%s</p:cBhvr></p:cmd>' % (ids(), it["dur"], _tgt(spid)))
        else:
            pid, pcls, psub, beh = _effect(ids, spid, it["effect"], it["dur"], o)
        attrs = ('presetID="%d" presetClass="%s" presetSubtype="%d"' % (pid, pcls, psub))
        if o.get("loop"):
            attrs += ' repeatCount="indefinite"'
        elif o.get("repeat"):
            attrs += ' repeatCount="%d"' % int(round(float(o["repeat"]) * 1000))
        if o.get("autorev") or (it["effect"] == "flash_color" and o.get("autorev", True)):
            attrs += ' autoRev="1"'
        ease = o.get("ease", EASE.get(it["effect"]))
        if ease == "out":
            attrs += ' decel="100000"'
        elif ease == "in":
            attrs += ' accel="100000"'
        elif ease == "in_out":
            attrs += ' accel="50000" decel="50000"'
        iterate = ""
        by = o.get("by")
        if by in ("letter", "word") and is_sp.get(spid):
            step = o.get("step", 0.05)  # seconds between letters/words
            pct = max(1, min(100000, int(round(step * 1000.0 / max(it["dur"], 1) * 100000))))
            iterate = '<p:iterate type="%s"><p:tmPct val="%d"/></p:iterate>' % (
                "lt" if by == "letter" else "wd", pct)
        if is_sp.get(spid) and pcls in ("entr", "exit", "emph", "path"):
            builds.append((spid, grp))
        return ('<p:par><p:cTn id="%d" %s fill="hold" grpId="%d" nodeType="%s"><p:stCondLst>'
                '<p:cond delay="%d"/></p:stCondLst>%s<p:childTnLst>%s</p:childTnLst></p:cTn></p:par>'
                % (eff_id, attrs, grp, node, it["delay"], iterate, beh))

    def to_xml(self, is_sp=None):
        is_sp = is_sp or {}
        if not self.items:
            return None
        ids = _Ids()
        root_id = ids()
        grp_counter, builds = {}, []
        main = [it for it in self.items if not it["opts"].get("trigger")]
        triggered = {}
        for it in self.items:
            t = it["opts"].get("trigger")
            if t:
                triggered.setdefault(t, []).append(it)

        parts = ['<p:timing xmlns:p="%s" xmlns:a="%s"><p:tnLst><p:par><p:cTn id="%d" dur="indefinite" '
                 'restart="never" nodeType="tmRoot"><p:childTnLst>' % (NS["p"], NS["a"], root_id)]
        if main:
            seq_id = ids()
            parts.append('<p:seq concurrent="1" nextAc="seek"><p:cTn id="%d" dur="indefinite" '
                         'nodeType="mainSeq"><p:childTnLst>' % seq_id)
            for auto, items in self._groups(main):
                conds = '<p:cond delay="indefinite"/>'
                if auto:
                    conds += '<p:cond evt="onBegin" delay="0"><p:tn val="%d"/></p:cond>' % seq_id
                parts.append(self._group_xml(ids, items, conds, grp_counter, builds, is_sp))
            parts.append('</p:childTnLst></p:cTn><p:prevCondLst><p:cond evt="onPrev" delay="0">'
                         '<p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:prevCondLst><p:nextCondLst>'
                         '<p:cond evt="onNext" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond>'
                         '</p:nextCondLst></p:seq>')
        for trig_spid, items in triggered.items():
            items = [dict(it, start=("click" if i == 0 else (it["start"] if it["start"] != "click" else "after")))
                     for i, it in enumerate(items)]
            seq_id = ids()
            parts.append('<p:seq concurrent="1" nextAc="seek"><p:cTn id="%d" restart="whenNotActive" '
                         'fill="hold" evtFilter="cancelBubble" nodeType="interactiveSeq"><p:stCondLst>'
                         '<p:cond evt="onClick" delay="0">%s</p:cond></p:stCondLst><p:endSync evt="end" '
                         'delay="0"><p:rtn val="all"/></p:endSync><p:childTnLst>' % (seq_id, _tgt(trig_spid)))
            parts.append(self._group_xml(ids, items, '<p:cond delay="0"/>', grp_counter, builds, is_sp))
            parts.append('</p:childTnLst></p:cTn><p:nextCondLst><p:cond evt="onClick" delay="0">%s'
                         '</p:cond></p:nextCondLst></p:seq>' % _tgt(trig_spid))
        for m in self.media:
            attrs = ' vol="%d"' % int(m["volume"] * 1000)
            if m["mute"]:
                attrs += ' mute="1"'
            rep = ' repeatCount="indefinite"' if m["loop"] else ""
            parts.append('<p:video><p:cMediaNode%s><p:cTn id="%d"%s fill="hold"><p:stCondLst>'
                         '<p:cond delay="indefinite"/></p:stCondLst></p:cTn>%s</p:cMediaNode></p:video>'
                         % (attrs, ids(), rep, _tgt(m["spid"])))
        parts.append('</p:childTnLst></p:cTn></p:par></p:tnLst>')
        if builds:
            parts.append('<p:bldLst>')
            seen = set()
            for spid, grp in builds:
                if (spid, grp) in seen:
                    continue
                seen.add((spid, grp))
                parts.append('<p:bldP spid="%d" grpId="%d" animBg="1"/>' % (spid, grp))
            parts.append('</p:bldLst>')
        parts.append('</p:timing>')
        return etree.fromstring("".join(parts))

    def apply(self, slide, is_sp=None):
        sld = slide._element
        for old in sld.findall(P + "timing"):
            sld.remove(old)
        el = self.to_xml(is_sp)
        if el is None:
            return
        # schema order: cSld, clrMapOvr, transition, timing, extLst
        ext = sld.find(P + "extLst")
        if ext is not None:
            ext.addprevious(el)
        else:
            sld.append(el)

    def graft(self, slide, is_sp=None):
        """Add this timeline's click groups after the slide's existing effects
        (keeps whatever the slide already plays; for decks that are not rebuilt)."""
        sld = slide._element
        old = sld.find(P + "timing")
        if old is None:
            self.apply(slide, is_sp)
            return
        new = self.to_xml(is_sp)
        if new is None:
            return
        top = max([int(c.get("id")) for c in old.iter(P + "cTn")] or [1])
        for c in new.iter(P + "cTn"):
            c.set("id", str(int(c.get("id")) + top))
        for t in new.iter(P + "tn"):
            t.set("val", str(int(t.get("val")) + top))
        root_kids = old.find("p:tnLst/p:par/p:cTn/p:childTnLst", NS)
        main_old = old.find(".//p:cTn[@nodeType='mainSeq']/p:childTnLst", NS)
        main_new = new.find(".//p:cTn[@nodeType='mainSeq']/p:childTnLst", NS)
        if main_new is not None:
            if main_old is None:          # the slide had only click triggers: bring the whole main sequence
                seq = main_new.getparent().getparent()
                root_kids.insert(0, seq)
            else:
                for par in list(main_new):
                    main_old.append(par)
        for v in new.iterfind("p:tnLst/p:par/p:cTn/p:childTnLst/p:video", NS):
            root_kids.append(v)
        for v in new.iterfind("p:tnLst/p:par/p:cTn/p:childTnLst/p:audio", NS):
            root_kids.append(v)
        bld_new = new.find("p:bldLst", NS)
        if bld_new is not None:
            bld_old = old.find("p:bldLst", NS)
            if bld_old is None:
                old.append(bld_new)
            else:
                for b in list(bld_new):
                    bld_old.append(b)
