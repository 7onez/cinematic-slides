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
zoom, rise (fade + small rise, same as float_up but shorter travel)
Effects (exit): fade_out, fly_out, zoom_out
Effects (emphasis): grow, spin, pulse
Motion: drift (straight relative path, dx/dy in design px), path (through
points=[[dx, dy], ...] relative to the start, smooth when curve=True)
Aliases: typewriter (appear by letter), word_by_word (fade by word),
pop (zoom with a short ease), sweep (wipe from the left)
Options: direction (left|right|up|down), scale (grow), dx/dy (drift),
loop (repeat until end of slide), autorev, ease (out|in_out|none),
by ("letter"|"word" for text, with step = seconds between letters/words),
trigger (spid of a shape; the effect plays when that shape is clicked).
"""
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

ENTRANCE = {"appear", "fade", "fly_in", "float_up", "float_down", "rise", "wipe", "split", "zoom"}
EXIT = {"fade_out", "fly_out", "zoom_out"}
EMPHASIS = {"grow", "spin", "pulse"}
PATH = {"drift", "path"}
ALL_EFFECTS = ENTRANCE | EXIT | EMPHASIS | PATH
# friendly names -> (effect, default options)
ALIASES = {
    "typewriter": ("appear", {"by": "letter", "step": 0.045}),
    "word_by_word": ("fade", {"by": "word", "step": 0.16}),
    "pop": ("zoom", {}),
    "sweep": ("wipe", {"direction": "left"}),
}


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
            # looping (ambient) effects never hold up the next "after" effect
            span = 0 if o.get("loop") else it["delay"] + it["dur"] * (2 if o.get("autorev") else 1)
            end = max(end, offset + span)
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
        if o.get("autorev"):
            attrs += ' autoRev="1"'
        ease = o.get("ease", "in_out" if it["effect"] in ("drift", "path", "grow", "pulse") else
                     "out" if it["effect"] in ("fly_in", "float_up", "float_down", "rise", "zoom") else None)
        if ease == "out":
            attrs += ' decel="100000"'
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

        parts = ['<p:timing xmlns:p="%s"><p:tnLst><p:par><p:cTn id="%d" dur="indefinite" '
                 'restart="never" nodeType="tmRoot"><p:childTnLst>' % (NS["p"], root_id)]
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
