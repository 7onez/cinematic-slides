# Motion recipes

Recipes 1-18, 21, 23-25 and 27-45 are built and checked in `examples/`
(`showcase_demo.json` has 13-18, 21, 23-25, 27 and 28; `tricks_demo.json` has
29-36; `alod_demo.json` has 37-40 and 43-45, the echo rings of 47 and the
punchline of 48, with `art.py tone` from 42); 19, 20, 22, 26, 41, 46 and the
rest of 47-48 are layouts made from the same plain elements, without an example
deck yet. `jr_demo.json` has 49-59.
`nineslide_demo.json` has 60, 61, 66-77, 79 (the mandala), 80-82, 91 and the
watermark of 92, and 93; 78 and the sunburst of 79 were checked in a test deck; 62-65
and 83-90 are layouts made from existing elements and effects, without an
example deck yet. Morph moves anything that keeps its `name`
from one slide to the next; animations then play on the arrived slide.

## 1. Fly-through intro (auto-playing)

Two or three keyframe slides on one scene, each with a different camera, each
advancing by itself. Foreground layers (depth > 1) rush past; far layers barely move.

```json
{"id": "open", "scene": "valley", "camera": {"zoom": 1.0},
 "transition": {"type": "fade_black", "duration": 1.2, "advance": 0.6}},
{"id": "fly", "scene": "valley", "camera": {"zoom": 1.9, "x": 960, "y": 560},
 "transition": {"type": "morph", "duration": 3.0, "advance": 0.2}}
```

Variations: start zoomed in and pull back to reveal (`cyber_demo` boot → reveal);
pan sideways with `x`; tilt up with a smaller `y`. No `loop` animations on these slides.

## 2. Scroll unroll with title reveal

Closed scroll on one slide, open on the next, same names. Morph animates the crop
and the rods moving apart. The title appears letter by letter after it opens.

```json
"elements": [
 {"type": "image", "name": "scroll_paper", "src": "art/ink/scroll_paper.png", "box": [947, 228, 26, 624], "crop": [0.49, 0, 0.49, 0]},
 {"type": "image", "name": "rod_l", "src": "art/ink/scroll_rod.png", "box": [905, 190, 48, 700]},
 {"type": "image", "name": "rod_r", "src": "art/ink/scroll_rod.png", "box": [967, 190, 48, 700]}]
```
Next slide: paper `box [310, 228, 1300, 624]` without crop, rods at x 270 and
1602, plus the title text with
`{"target": "title_big", "effect": "fade", "start": "after", "duration": 1.0, "by": "letter", "step": 0.12}`.
The same trick reveals any image: a banner, a photo strip, a map.

## 3. Dive into an object (section divider) and back out

Make one layer (the sun, a seal, a lantern) fill the screen on the divider slide
while the camera tilts away, then return it to normal on the next slide.

```json
{"id": "part1", "scene": "valley", "camera": {"zoom": 1.0, "y": -420},
 "hide": ["cloud_a", "cloud_b"],
 "layers": {"sun": {"depth": 0, "box": [-400, -820, 2720, 2720]}},
 "transition": {"type": "morph", "duration": 2.2},
 "elements": [{"type": "text", "name": "part_title", "text": "Nhận diện", "font": "display", "size": 120, "color": "$on_accent", "align": "center", "box": [360, 380, 1200, 300]}]}
```
The object must be big enough to cover the corners (radius > 1150 px from the
centre). On the next slide leave the layer at its kit box: Morph shrinks it back.

## 4. Camera to the sky for content

Content slides reuse the scene with `"camera": {"y": 300}`: the landscape sinks
to the bottom third and the paper sky holds the text. Pin decorations that would
cross the text: `"layers": {"branch": {"depth": 0, "box": [1440, -40, 560, 458]}}`.
Moving between content slides with the same camera keeps the background still
while cards Morph or fade.

## 5. Staggered card reveal

```json
{"targets": ["c1", "c2", "c3", "c4"], "effect": "float_up", "start": "after", "duration": 0.7, "stagger": 0.2}
```
Use `zoom` for playful decks, `fly_in` with `direction: "down"` for tech decks,
`float_up` for elegant ones. Put a heading `wipe` (`direction: "left"`) first.

## 6. Header that travels between slides

Give the slide heading the same `name` (e.g. `heading`) on consecutive slides with
different text or position: Morph slides it into place. With
`"option": "byChar"` on the transition, letters shared by both titles fly into
their new places.

## 7. Living background

On slides advanced by click only:
```json
{"target": "cloud_a", "effect": "drift", "start": "with", "dx": 140, "duration": 14, "loop": true, "autorev": true},
{"target": "ring", "effect": "spin", "start": "with", "duration": 24, "loop": true, "ease": "none"},
{"target": "cta", "effect": "pulse", "start": "after", "duration": 0.6, "scale": 1.06, "loop": true}
```
Keep loops slow (8-30 s) and away from text the audience is reading.

## 8. Click-to-reveal quiz (triggers)

Buttons are shapes with names; each feedback badge has an entrance effect with
`trigger` set to its button. Badges stay hidden until their button is clicked;
clicking elsewhere moves to the next slide.

```json
{"target": "fb_good", "effect": "zoom", "duration": 0.4, "trigger": "btn_scam"},
{"target": "fb_bad", "effect": "zoom", "duration": 0.4, "trigger": "btn_safe"},
{"target": "fb_good", "effect": "pulse", "start": "after", "scale": 1.08, "duration": 0.5, "trigger": "btn_scam"}
```
Several badges can share a spot (only the clicked one appears). For hand-raise
quizzes, reveal after the room has voted.

## 9. Clickable menu and "back" buttons

Cards with `"link": "<slide id>"` jump to sections; a small shape with
`"link": "menu"` on each section returns. Links work in Slide Show only.

## 10. Exit, then enter

```json
{"target": "loading", "effect": "fade", "start": "after", "duration": 0.4},
{"target": "loading", "effect": "fade_out", "start": "after", "delay": 0.6, "duration": 0.3},
{"targets": ["k1", "k2", "k3"], "effect": "fly_in", "direction": "down", "start": "after", "stagger": 0.15}
```

## 11. Title rising from behind the landscape

Place the title in the scene's sky and draw it under the near mountains with
`"behind": "near"`, then `{"effect": "rise", "distance": 0.15}`: it emerges from
behind the ridge.

## 12. Video panel or background

```json
{"type": "video", "name": "feed", "src": "media/feed.mp4", "box": [1046, 286, 720, 405], "autoplay": true, "loop": true, "mute": true}
```
Short (5-15 s), H.264 .mp4, 1080p at most, muted. Frame it with a shape behind it.
Label simulations as such ("MÔ PHỎNG").

**Full-screen demo clip** (a screen recording, a deepfake demo, a news clip). Show
only the part the slide is about: trim with
`ffmpeg -ss <start> -i in.mp4 -c:v libx264 -preset veryfast -crf 20 -pix_fmt yuv420p -c:a aac clip.mp4`
(look at a frame sheet first: `ffmpeg -i in.mp4 -vf "fps=1/3,scale=480:-1,tile=5x6" sheet.jpg`)
and let the poster be the clip's first frame, so the slide does not flash a
different picture as it starts. Keep the slide's title off the video: a lower
third in a corner the clip leaves empty in its first seconds, in on arrival,
out after about 3 s.

```json
{"type": "video", "name": "vid", "src": "media/demo.mp4", "box": [0, 0, 1920, 1080]},
{"type": "shape", "name": "lt_card", "shape": "round", "radius": 0.1, "box": [128, 856, 1100, 136],
 "fill": "$bg", "alpha": 0.86, "line": "$accent", "line_width": 2, "line_alpha": 0.55, "align": "left", "inset": 48,
 "paragraphs": [{"text": "VIDEO DEMO · PASSKEY", "font": "label", "size": 11.5, "bold": true, "color": "$accent", "tracking": 2},
                {"text": "Cùng một trang giả — passkey không bị lừa", "font": "heading", "size": 22, "bold": true}]},
{"type": "shape", "name": "lt_bar", "shape": "pill", "box": [150, 882, 8, 84], "fill": "$accent"}
```
```json
{"target": "lt_bar", "effect": "wipe", "direction": "down", "start": "with", "delay": 0.2, "duration": 0.35},
{"target": "lt_card", "effect": "wipe", "direction": "left", "start": "with", "delay": 0.3, "duration": 0.5},
{"target": "lt_card", "effect": "wipe_out", "direction": "right", "start": "with", "delay": 3.3, "duration": 0.45},
{"target": "lt_bar", "effect": "wipe_out", "direction": "up", "start": "with", "delay": 3.6, "duration": 0.3}
```
Size the card to its title (about 22 px a character at 22 pt, plus the insets).
The slide after such a video shares nothing with it: give it a `fade`, not Morph.

**Small clip, full-screen view.** A clip that only fills a corner (a phone
recording beside the bullets, a quiz clip next to its answer buttons) is hard to
see. Keep it there as the preview and let the builder add its full-screen view
(`fullscreen` is on by default for clips under 1600 × 900 px):

```json
{"type": "video", "name": "demo", "src": "media/app_gia.mp4", "box": [1584, 250, 208, 370],
 "caption": {"kicker": "VIDEO DEMO · APP GIẢ", "title": "App “dịch vụ công” giả chiếm điện thoại"}}
```
The presenter talks over the slide, clicks: the clip grows to full screen and
plays from the start, its caption shows for about 3 s; clicks again: back to the
slide, then on to the next. This keeps a Morph series intact (a separate video
slide in the middle of one would break it). For a deck that is already built,
`scripts/video_fullscreen.py deck.pptx -o deck_fs.pptx [--captions caps.json]`
adds the same view to every small clip.

## 13. Doors bookend (gate opens the deck, closes it at the end)

Slide 1 holds the closed doors; slide 2 opens them with a Morph; the last two
slides do the reverse. Props: `art.py props --out art/props` (tech doors, lacquer
doors) or the person's own gate image, cut in two by the macro.

```json
{"id": "gate", "chrome": false, "transition": {"type": "fade", "duration": 0.8},
 "elements": [{"type": "split", "name": "door", "src_a": "art/props/door_lacquer_l.png", "src_b": "art/props/door_lacquer_r.png", "open": 0}]},
{"id": "title", "transition": {"type": "morph", "duration": 1.8},
 "elements": ["...title...", {"type": "split", "name": "door", "src_a": "...", "src_b": "...", "open": 1}]}
```
Put the doors last in the element list so they slide over the content. One
image (`"src"`) is cut down the middle instead; `"axis": "v"` opens top/bottom.

## 14. Wipes: ink brush, cloud, petals

A cover image crosses the slide in three keyframes: off-slide left → covering →
off-slide right. The middle slide auto-advances, so it plays as one sweep.

```json
{"id": "a", "elements": ["...", {"type": "image", "name": "wipe", "src": "art/props/brush_wipe.png", "box": [-2700, -210, 2600, 1500]}]},
{"id": "cover", "chrome": false, "transition": {"type": "morph", "duration": 1.1, "advance": 0, "click": false},
 "elements": [{"type": "image", "name": "wipe", "src": "art/props/brush_wipe.png", "box": [-340, -210, 2600, 1500]}]},
{"id": "b", "transition": {"type": "morph", "duration": 1.2},
 "elements": [{"type": "image", "name": "wipe", "src": "art/props/brush_wipe.png", "box": [1960, -210, 2600, 1500]}, "..."]}
```
`cloud_wipe.png` for smoke and mist; `torn_sheet.png` slid sideways for a torn-paper
reveal. Petal or leaf storms: a `particles` macro with many sprites, or a cluster
of named petals that Morph from clustered to the slide edges.

## 15. Photo windows (strips, pills, slats, triptych, mosaic)

One photo seen through several frames. Change heights, shapes or gaps on the
next slide and Morph re-cuts the windows while the photo stays put.

```json
{"type": "photo_strips", "name": "win", "src": "art/photo.jpg", "area": [1010, 190, 760, 700],
 "count": 6, "gap": 18, "heights": "equalizer", "shape": "pill"}
```
- Equaliser pills: `heights "equalizer"` or `"wave"`, `shape "pill"`; next slide a new `seed`.
- Skyline / arch: `heights "arch"` or `"valley"`, `shape "round_top"`.
- Skewed slats: `shape "parallelogram"`, `skew 0.25`, gap 24.
- Triptych: `count 3`, `heights "even"`, `shape "round"`.
- Close up into a full-bleed background: next slide `area [0,0,1920,1080]`,
  `gap 0`, `shape "rect"`, `window [0,0,1920,1080]` (strips overlap 1.5 px, no seams).
- Any other layout (diamond mosaic, wavy strips, giant digits): plain images
  with the same `window` and a `mask` each, e.g. diamonds `"mask": "diamond"`.

## 16. Morph wheel (rotating menu)

```json
{"type": "wheel", "name": "w", "center": [600, 540], "radius": 400, "segments": 4,
 "thickness": 0.46, "gap": 3, "rotate": 45, "images": ["p1.jpg", "p2.jpg", "p3.jpg", "p4.jpg"]}
```
Next slide: same wheel with `rotate` 45 - 360/segments; a fixed pointer (triangle)
at 3 o'clock marks the active segment; change the side text per slide. A hub
circle over the centre holds the number ("01"). `thickness 1` makes a pie;
`fills` instead of `images` makes a coloured ring; `labels` writes along each
segment. Half-dial: put `center` on the slide edge (x = 0) so half the ring shows.

## 17. Curved dial timeline (orbit)

Labels sit on a big circle whose centre is below the slide; turning the circle
brings the next item to the top. Each label box is centred on the circle centre,
so Morph swings it along the arc.

```json
{"type": "orbit", "name": "dial", "center": [960, 1760], "radius": 1180, "step": 19,
 "start": 0, "active": 0, "items": ["2019", "2021", "2023", "2025", "2026"], "fade_beyond": 45}
```
Next slide: `start -19`, `active 1`. Add a thin `arc` shape on the same circle
(`box` centred on `center`, `adj` [start, end] angles) as the rail. Items: years,
steps, chapters. For a dial on the left edge, use `center` [-400, 540] and
`start` 90 (labels then read sideways: keep them short).

## 18. Odometer (rolling number)

```json
{"type": "counter", "name": "odo", "value": "0000", "pad": 4, "box": [500, 350, 920, 280], "font": "display", "size": 130}
```
Next slide: same element with `"value": "1938"`: every digit rolls through the
crop window. Keep `pad` the same so each digit keeps its name. Put it on a card or
over a darkened photo; label what the number is. Only real, sourced figures.
Countdown intro: three auto-advancing slides "03" → "02" → "01" (`advance 0`).

## 19. Cover-flow, card queue, thumbnail → hero

Give each photo a fixed name and move the boxes between slides:
- Cover-flow: 5 photos in a row, the centre one largest, sizes taper outward;
  next slide shifts every box one slot left (the leftmost goes off-slide, a new
  one enters from the right).
- Card queue: one big active card + small cards queued beyond the right edge.
- Thumbnail → hero: three small framed thumbnails on the right; the clicked one
  becomes the full-bleed background on the next slide (same name, new box). Use
  `link` on the thumbnails for a clickable version.
- Grid → detail: a 2×2 grid of tiles; the next slide grows one tile to the full
  slide (same name) with its text.

## 20. Accordion pillars

Four tall pillars (`round` shapes or photo `window` strips) with vertical titles
(`rotation` -90). On each following slide one pillar is wide (photo + text) and
the others narrow; Morph opens and closes them. Use `link` for a clickable menu.

## 21. Lens and portal (circle, diamond, scope)

A photo `mask`ed to a circle (lens) or diamond (portal), small on one slide and
far larger than the slide on the next: Morph flies through it.

```json
{"type": "image", "name": "portal", "src": "night.jpg", "box": [1170, 300, 480, 480], "mask": "diamond", "window": [1170, 300, 480, 480]}
{"type": "image", "name": "portal", "src": "night.jpg", "box": [-580, -1000, 3080, 3080], "mask": "diamond", "window": [0, 0, 1920, 1080]}
```
Add thin concentric `ellipse` rings (fill none, line alpha 0.4) around a lens.
Lens at the slide edge: half the circle off-slide, text beside it.

## 22. Depth sandwich and pop-out

Background photo → big title → cut-out subject on top (`art.py cutout`), all
with names: the subject seems to stand in front of the word. Pop-out of a frame:
a device or card frame, the photo cropped inside it, and the cut-out copy of
the subject overlapping the frame edge; Morph or `float_up` the cut-out last.

## 23. 3-D tilt, isometric wall, flip

`tilt3d` on images, shapes and text: `{"lon": 335, "lat": 8}` for a receding
wall, `{"lat": 300, "lon": 45}` isometric, `{"lat": 90}` edge-on (invisible).
Keyframes: tilted → flat (cards turn to face the audience), or edge-on → flat
(a card flips in). LibreOffice previews show tilts flat; check in PowerPoint.

## 24. Polaroid collage and scrapbook

`polaroid` macros at small rotations (-8..8°), overlapping; `float_up` them in
turn (`targets` with NAME, NAME_img, NAME_cap together). Tape: small `rect`
shapes in `amber` at alpha 0.6, rotated, over the corners. Hazard tape:
`art/props/hazard_tape.png` across a warning slide at -6°.

## 25. Kinetic quote

```json
{"type": "text", "name": "quote", "text": "Đừng trình chiếu ==thông tin==. Hãy dẫn khán giả ==đi qua== nó.",
 "font": "display", "size": 52, "bold": true, "accent_color": "$amber", "align": "center"},
{"target": "quote", "effect": "word_by_word", "start": "after", "step": 0.22}
```
Beats: dark slide, one line per slide, `fade_black` transitions between lines,
key word in the accent colour or `text_gradient: "gold"`. A giant faint word
behind (size 200+, `text_alpha` 0.2-0.3) adds depth.

## 26. Credits roll and closing

Credits: one tall text box (names, roles, sources) placed below the slide, and a
`drift` with `dy` -(height + 1080) over 15-25 s, `ease none`, start `after`.
Close with the opening image again (the hero or doors return: bookend).

## 27. Living extras

- Falling petals, leaves, sparks: `particles` macro (`src` from `art.py props`).
- A light that wanders: an image with the `path` effect, `points`, `loop`, `autorev`.
- Rolling waves: two `path` elements with `preset "wave_band"` and different
  `phase` on consecutive slides, or a `drift` loop on a wide wave.
- Typewriter kicker: `{"effect": "typewriter"}`.
- Corner wheels: two `wheel` macros with `center` [1920, 0] and [0, 1080]
  (photo segments) and one `spin` loop on all their names, `duration` 30-40,
  `ease none`: a closing or title slide that keeps turning.

## 28. Navigation chrome

Page number "03 / 18", a progress bar, and the logo through the deck `chrome`
block (storyboard-spec.md). Tab pills or dots for sections: a row of small
named shapes, the active one filled; with Morph the highlight slides along.
Back button: a small pill with `"link": "menu"`.

## 29. Spotlight hole (focus one card, one region of a screenshot)

One dark overlay far bigger than the slide with a single hole; the next slide
moves the hole to the next card. Same hole size on both slides = same geometry,
so Morph only slides the overlay.

```json
{"type": "spotlight", "name": "spot", "hole": [98, 208, 424, 644], "shape": "round", "radius": 0.07,
 "color": "000000", "alpha": 0.72, "line": "$accent", "line_width": 3}
```
Next slide: `"hole": [965, 208, 424, 644]`. Draw it after the cards. `shape`:
`round`, `pill`, `ellipse`, `rect`; `line` rings the hole; `soft_edge` 20-40
feathers it into a soft spotlight. Good for walking through a phishing page or
a dashboard screenshot one region at a time.

## 30. Soft-edge photo into black, and the before/after hook

```json
{"type": "image", "name": "hero", "src": "art/portrait.jpg", "box": [-260, -80, 1380, 1240], "fit": "cover", "soft_edge": 110}
```
Slide `background` black, the photo bigger than its half of the slide and
bleeding off the edges, `soft_edge` 60-120 px so it melts into the dark; a big
condensed title (gold gradient) and a small letter-spaced kicker on the other
side. The next slide keeps the layout with a new photo and a new tint (Morph).
For a reel or a talk opener, put the plain version first: the photo pasted as a
hard rectangle with a red ✕ (two rotated `rect` shapes) and a "TRƯỚC" tag, then
this slide with "SAU".

## 31. Searchlight sweep (CCTV, "đang bị theo dõi")

A pie far bigger than the slide, its centre on a camera icon, with a narrow
missing wedge: the beam. Turning it sweeps the cone; text sits inside the cone
and moves with it (same name).

```json
{"type": "searchlight", "name": "beam", "apex": [1830, 110], "angle": 155, "spread": 30,
 "color": "000000", "alpha": 0.94, "beam": "$cyan", "beam_alpha": 0.16}
```
Next slides: `angle` 128, then 172; move the text box along the beam (about
800-900 px from the apex in the beam's direction). `angle` is clockwise from
3 o'clock (180 = the beam points left). Keep `spread` the same on every slide.
Put the camera icon and the text after the macro, and any label that must stay
readable outside the beam too.

When the beam picks out cut-out figures one by one, light each figure whole.
A low apex beside the figures crosses them at a slant, so the beam's edge
cuts a head or an arm off into the dark; the builder warns with the share lit.
Put the apex high above the row (about y -350 over three figures 530 px apart),
use a `spread` of about 36, and aim each keyframe at a figure's centre:

```json
{"type": "searchlight", "name": "beam", "apex": [960, -350], "angle": 117.2, "spread": 36,
 "radius": 1900, "color": "000000", "alpha": 0.94, "beam": "$human", "beam_alpha": 0.18}
```
then `angle` 90 and 56.7 for figures at x 430, 960 and 1490 (700 px tall, top
240). Clean the cut-outs first (`clean_alpha.py`): a faint background that is
invisible on black shows as a box inside the lit wedge.

## 32. Branch hub (process, causes, options)

```json
{"type": "branches", "name": "br", "hub": [360, 580], "hub_radius": 170, "title": "XỬ LÝ\nNGHI NGỜ",
 "area": [900, 210, 900, 760], "animate": true,
 "items": [{"title": "Dừng lại", "text": "Không bấm link, không chuyển tiền"}, {"title": "Kiểm tra", "text": "..."}]}
```
Makes the hub circle (`NAME_hub`, a ring arc `NAME_ring`), one curved line per
item (`NAME_line_i`; `"curve": "elbow"` for right angles, `line_end` for
arrowheads), numbered badges (`NAME_badge_i`) and cards (`NAME_card_i`) in the
`area`. `animate: true` adds the build after the slide's own effects: lines
draw (wipe from the left), badges pop, cards fly in. Colours come from the
preset unless `colors` is given. 3-6 items. For colour variants (light, dark,
brand), repeat the slide with a new `background` and `hub_fill` and a `gallery`
or `conveyor` transition.

## 33. Team spotlight and lineup

Five circle portraits (`mask circle`) in a plus-shaped cluster: one big in the
centre, four small around it. Each next slide swaps which one is big (same
names, new boxes) and changes the name/role text; a full-slide `rect` named
`tint` under everything changes colour, and Morph blends it.

```json
{"type": "shape", "name": "tint", "shape": "rect", "box": [0, 0, 1920, 1080], "fill": "0B1F3A"},
{"type": "image", "name": "m1", "src": "team/a.jpg", "box": [260, 290, 500, 500], "fit": "cover", "mask": "circle", "line": "$accent", "line_width": 4},
{"type": "image", "name": "m2", "src": "team/b.jpg", "box": [430, 120, 160, 160], "fit": "cover", "mask": "circle"}
```
Lineup variant: cut-outs (`art.py cutout`) standing small in a row along the
bottom; the featured one grows to hero size on the right while the bio on the
left changes. Use the person's own team photos, never real public figures.

## 34. Slices that assemble, title from off-slide

```json
{"type": "photo_strips", "name": "slat", "src": "art/photo.jpg", "area": [880, 160, 920, 760], "count": 7,
 "gap": 14, "shape": "pointed", "heights": "arch", "align": "center", "offset": 200}
```
Next slide: the same macro with `"offset": 0`. Each strip keeps its own slice of
the photo, so the pieces slide into one picture. `offset` alternates up/down; a
list gives one value per strip. Put the title off-slide (x 2000) on the first
keyframe and in place on the second so it slides in during the same Morph;
with a cut-out of the subject on top (recipe 22) the word passes behind it.
`shape "pointed"` makes slats with pointed ends (`point` 0-0.5).

## 35. Journey and panning timelines

- Journey: a line (`rail`) and a road; milestones hang from the rail as
  `prst:flowChartOffpageConnector` pennants. A mascot (icon, badge, cut-out)
  moves along the road one stop per slide (same name, new x); the next pennant
  starts as a 24 px stub with no text and grows to full height on its slide.
- Panning strip: lay the whole timeline out across two or three slide widths
  (line, callouts above and below, years). Each next slide shifts every element
  left by one step (same names, x - step) and moves a dot to the new milestone.
  Keep it to about 20 named pieces.

## 36. Drawer and tuck-behind

Objects can wait behind a panel instead of off-slide. A sidebar `rect` drawn
last holds the icons; the tabs (`banner` shapes = arrow tabs) sit behind it on
the first keyframe and out to the right on the next; Morph slides them out and
the step text fades in after. Variant: a white panel with semicircle bumps on its
left edge (a `round` card plus `circle` shapes of the same fill) holding number
badges, parked off the right edge with only the numbers peeking in, then slid
left to reveal the items.

## 37. Led wipe: a moving object writes the title (and erases it)

A mascot, a comet or a bird crosses the slide and the title appears in its wake
[AL1, AL6]. The object moves with a `drift` (`ease: "none"`, constant speed);
the text `wipe`s from the side it comes from, `with` it, delayed until the
object reaches the text's left edge. Timing: with the object starting at x0 and
drifting dx over D s, it reaches x at `(x - x0) / dx * D`. A trail is a thin
`rect` with a `gradient` from the background colour to white, drifting with it.

```json
{"type": "shape", "name": "comet", "shape": "star", "box": [-160, 470, 100, 100], "fill": "FFFFFF", "glow": {"color": "$cyan", "radius": 30, "alpha": 0.6}},
{"type": "shape", "name": "trail", "shape": "rect", "box": [-880, 514, 760, 10], "gradient": ["$bg", "FFFFFF", 0]},
...
{"target": "comet", "effect": "drift", "dx": 2400, "start": "after", "duration": 1.8, "ease": "none"},
{"target": "trail", "effect": "drift", "dx": 2400, "start": "with", "duration": 1.8, "ease": "none"},
{"target": "thank", "effect": "wipe", "direction": "left", "start": "with", "delay": 0.28, "duration": 1.05}
```
The return pass erases it: a second object parked off the right edge drifts
left and the text plays `erase` (`wipe_out`) with `direction: "right"`. Use a
second object rather than a second path on the first one. Variants: hanging
stars on strings that drop in (`line` + `star`, `float_down`, staggered) before
the comet passes [AL6]; a flying crane or paper plane on a `path` effect across
a landscape [AL2].

## 38. Pixel tiles: cover, mosaic, pixel cluster

`tiles` lays a grid of square tiles over an area and plays them in an order
(`diagonal`, `anti`, `center`, `edges`, `left`, `right`, `top`, `bottom`,
`random`), tile 1 first [AL3, AL7].

- Cover that clears: `mode "out"`, tiles in two or three brand colours,
  `pick "random"`, drawn last so they sit on top; the slide arrives covered and
  the tiles shrink away diagonally (`effect zoom`, exit `zoom_out`). Use `"last":
  true` on any other macro that should play after them.
- Pixel wipe between looks: `mode "inout"` on the outgoing slide (cover, hold,
  clear) with the next slide's colours behind; or `mode "in"` then a plain cut.
- Mosaic photo swap: `src` = the new photo; every tile shows its own slice of
  it (`window`), so the new photo assembles tile by tile over the old one
  (`order center`, `cols` 5-6). Touching tiles overlap by `bleed` 1.5 px so no
  seam shows.
- Pixel cluster: `keep` 0.3-0.5 scatters a few tiles (a logo breaking into
  pixels, corner decoration); `mode "none"` keeps them still for Morph.

```json
{"type": "tiles", "name": "px", "area": [0, 0, 1920, 1080], "cols": 8, "colors": ["$cyan", "$bg2", "$magenta"],
 "pick": "random", "mode": "out", "order": "diagonal", "effect": "zoom", "spread": 1.0, "duration": 0.3}
```
Eight columns make 40 tiles: check_deck reports the slide as over ~25 objects;
that is expected for a tile cover. Keep `cols` at 8 or fewer.

## 39. Target lock and profile card

A row of tokens (accounts, numbers, wallets, suspects) with a `reticle` that
hops between them on two or three auto-advancing keyframes (`morph` 0.6-0.7 s,
`advance` 0.15), then locks: `lock: true` pulses the ring and types the
`label` [AL10]. Change `rotate` by 45° per hop so the ticks swing. On the next
slide the locked token keeps its name and grows into the profile portrait,
the reticle grows around it, hazard tape (`art.py props`) flies in, the name
arrives as `glitch` text and a full-slide `tint` turns the room red.

```json
{"type": "reticle", "name": "aim", "center": [1120, 600], "radius": 130, "rotate": 90, "color": "$danger",
 "inner": true, "cross": false, "lock": true, "label": "ĐÃ KHÓA MỤC TIÊU", "label_box": [800, 820, 640, 56], "label_align": "center"}
```
For threat-intel talks: tokens are case data the person supplies (use
placeholders such as `[số liệu]` otherwise); never a real person's photo.

## 40. Glitch cut and character-select rail

`glitch` gives a title a red and a cyan copy pushed sideways and a few slice
bars; with `animate: true` they flicker away after the slide arrives and the
clean title stays [AL14]. Between members of a lineup: fade through black
(`fade_black` 0.4) or cut, with the next name glitching in. A vertical rail of
small thumbnails on the left with a highlight frame (`round`, `line` only) that
moves down one slot per slide (same name, new y) reads like a game's
character-select screen; the big name sits behind the cut-out (recipe 22).
Opening tease: two glowing eyes (a cut-out, or two `ellipse` shapes with `glow`)
on black, then the title drops over them.

## 41. Zoom chain, match cut and portal

- Zoom chain [AL15, AL2]: space → country → city. Slide A shows the wide
  image; the close-up image sits inside it at the exact spot it shows, at small
  size and opacity 0. Slide B: the wide image scaled up about that spot until
  the close-up box fills the slide (same names), close-up opacity 1. Chain two
  or three; a highlighted map outline and lines that `wipe` in finish it.
- Match cut through a shared shape [AL8]: an object that stays in the same
  place while everything around it changes (a star in the pupil of an eye, then
  on a flag, then over a date). Give it the same name and box on every slide;
  only the scene behind changes (`fade` 0.6 or Morph).
- Moon or sun portal [AL2]: a `circle` grows to fill the slide (Morph), the
  next slide starts with the same circle full size and shrinks it back to a
  moon in the night version of the scene: same scene layers in a night palette
  (`art.py tone --mode duotone`, or the kit drawn twice), same layer names.

## 42. Archival tone and colour accent

`art.py tone in.jpg out.png --mode gray|sepia|duotone|keep` [AL8]:
black-and-white archive photos with film grain (`--grain 0.03`), a yellow
duotone close-up (`--mode duotone --dark 1A1206 --light F2D24B`), or black and
white with one colour kept (`--mode keep --keep-hue 0` keeps reds: a banner, a
flag). Over a gray photo, colour bands (`rect`, alpha 0.6-0.75) tint it like a
flag; thin white `rect` streaks drifting sideways add a worn-film glitch.
Years roll with `counter` (recipe 18). Label archive images as such and use
only images the person has rights to.

## 43. Sliding glass strip (the photo stays, the window moves)

A dimmed or gray copy of a photo fills the slide; a narrow strip of the colour
photo with `window: "slide"` sits on top. On the next keyframe only the strip's
`box` moves, so Morph glides the window while the picture inside stays put
[AL18]. A last keyframe widens the strip to the whole slide: the colour photo
becomes the background. Give the strip a white `line` and a soft `glow`.

```json
{"type": "image", "name": "l_bg", "src": "art/props/photo_day_gray.png", "box": [0, 0, 1920, 1080], "fit": "cover"},
{"type": "shape", "name": "l_shade", "shape": "rect", "box": [0, 0, 1920, 1080], "fill": "000000", "alpha": 0.35},
{"type": "image", "name": "l_strip", "src": "art/props/photo_day.jpg", "box": [160, 0, 280, 1080], "window": "slide",
 "line": "FFFFFF", "line_width": 3}
```
Variant: thumbnail → background [AL11]: a small rounded card of the next photo
(white 1.5 px border) grows into the full background on the next slide while a
new card slides into the queue (recipe 19); a pin label and a gradient bar at
the top keep the place name readable.

## 44. Parting slanted panels

Three `parallelogram` panels stacked almost on top of each other (two brand
colours, a dark one in the middle) cover the subject on the first keyframe;
on the next they slide apart sideways and the subject (a cut-out, a phone, a
product) sits between layers 2 and 3, slightly bigger, with a `shadow` [AL17].
Draw order: panel 1, panel 2, subject, panel 3, then text. Keep text inside a
panel at every height: a parallelogram's left edge moves right by the skew as
it goes up (`adj` [25000] = a quarter of the width).

## 45. Game-show quiz

Title card with a start button, a loading screen, then questions [AL5, AL9]:
- Loading: a `pill` track and a `pill` fill that `wipe`s in over 2-3 s while a
  mascot `drift`s along it and `spin`s; "ĐANG TẢI…" `blink`s (`repeat` 3);
  `advance` 0.3 moves on by itself.
- Question: a coloured question card and two or four answer buttons. Each
  answer `trigger`s its own reaction: a full-slide `rect` dim layer (alpha
  0.6) fades in, a big badge `zoom`s in and `teeter`s (wrong) or `pulse`s
  (right), a line of feedback rises. Clicking the dim layer (`trigger` on it)
  fades the reaction out so the next answer can be tried.
- A new colour per question (yellow, blue, green); a small host mascot in a
  corner; mascots peeking up from the bottom edge.
Mascots are the person's own or generic shapes, never known characters.

## 46. Zoomable timeline (one canvas, camera to each node)

All nodes (dot, year, text) laid out along a line on one wide photo [AL12].
Overview slide first; then each node slide scales and shifts the whole canvas
(photo and nodes, same names) so the camera seems to fly into that node and
pan to the next. With a scene, put the nodes in the camera (`depth: 1`) and
change only `camera` per slide. PowerPoint's own Slide Zoom (Insert › Zoom ›
Slide Zoom, with Zoom Background on) does the same for a presenter who wants to
click nodes in any order; the builder cannot write Slide Zoom, so describe
those steps if asked.

## 47. Echo rings, silhouette reveal, colour flood

- `echo`: nested copies of one shape, each bigger and fainter. Radar rings
  around an alert badge (`fill "none"` + `line`), concentric hearts behind a
  line of text [AL16]; `pulse: true` makes them beat one after another
  (click-advanced slides only).
- Silhouette reveal [AL13]: `art.py silhouette hero.png hero_white.png --glow 24`
  makes a white glowing copy of a cut-out; place it over the hero (same centre)
  and `fade_out` it after the slide arrives, so the character flashes in white
  and then shows its colours.
- Colour flood: a full-slide `rect` named `tint` changes colour on every item
  slide; a rainbow ring is a `wheel` with 12-24 segments of graded hues, gap 0,
  `rotate` changed per slide [AL13].

## 48. Rapid montage and the punchline ending

- Rapid montage [AL3]: one layout, many slides, `advance` 0.3-0.6 s with no
  transition or a 0.2 s fade; only the photo, the name and the tint change.
  Twenty to sixty items read as a flood; end on one hero symbol held 2 s.
- Setup → punchline [AL1]: slide A has one line big and centred; slide B
  shrinks it to a corner (Morph) and pops the punchline (`word_pop`), while a
  mascot peeks a little higher from the bottom edge (`teeter`). Ends a talk on
  a laugh; keep the joke kind.

## 49. Photo-filled lettering

The letters carry a photo [JR12, JR15, JR29, JR34]: give a big, heavy title
`text_image` with the photo. To make the word straddle a photo panel, put the
panel image (`window: "slide"`) under a dark `rect` (alpha 0.5-0.65) and give
the title the same `window`: over the panel the letters show the same part of
the photo, brighter than the shaded panel; over the plain background they show
the rest of it (`jr_demo` slide 1). Morph the panel or the title box on the next
slide (crop the photo to half the slide, slide the word across). Bookend it: the
closing slide brings the same photo-filled lettering back. LibreOffice previews
draw these letters white; check them in PowerPoint. The reels build this with
Merge Shapes › Intersect or Fragment, which turns the word into a shape;
`text_image` keeps it editable text.

```json
{"type": "image", "name": "panel", "src": "art/photo.jpg", "box": [960, 0, 960, 1080], "window": "slide"},
{"type": "shape", "name": "shade", "shape": "rect", "box": [960, 0, 960, 1080], "fill": "#000000", "alpha": 0.62},
{"type": "text", "name": "title", "text": "LỪA ĐẢO\nKHÔNG CHỪA AI", "box": [130, 290, 1700, 480], "size": 96,
 "font": "display", "bold": true, "text_image": {"src": "art/photo.jpg", "window": "slide"}}
```

## 50. Depth of field: lineup, rack focus, photo extend

`blur` (px) makes depth without 3-D [JR14, JR16, JR36, JR48]:
- Depth lineup: the active person or product big, sharp and in front; the
  others smaller, behind and blurred (`blur` 10-16, `opacity` 0.8); a big dark
  `ellipse` floor half off the bottom edge; a full-slide `tint` rect that
  changes colour per item. Each next slide gives the next item the front spot
  and no blur; Morph moves everyone and crossfades the sharp and blurred
  copies (`jr_demo` slides 2-4). With cut-outs this is the fashion lookbook
  [JR16]; add a column of product cards for a catalogue.
- Rack focus: giant blurred copies of the subject in two corners, half off the
  slide, in front of everything; a small sharp copy beside the title. On the
  next slide the giants slide in from the corners (Morph) [JR14].
- Photo extend [JR36]: a photo too small for the slide sits sharp with
  `soft_edge` 20-40, over the same photo with `fit: "cover"`, `blur` 30-50 and
  `brightness` -30 filling the slide; the title goes in the dark part. Never
  stretch the small photo itself.

## 51. Notebook spread and the page turn

A spiral notebook [JR19]: `notebook` (board, two pages, coil rings), a title and
a short note on the left page, bullets on the right. The next spread keeps the
same names and arrives with `"transition": {"type": "page_curl", "duration":
1.4}`, so the page turns over. Light pages on a dark slide read best; give the
text a dark ink colour. For a book or diary look, `page_curl_single` turns one
page; `peel_off` peels the whole slide away.

## 52. Gears that drive each other

`gears` [JR51] for a mechanism: how a fraud ring runs, how a process feeds the
next. Three to four gears of different sizes, one label in each hub, the text
beside them. `spin` 10-14 s per turn on a click-advanced slide keeps them
turning, neighbours in opposite directions; or change `rotate` between two
slides and Morph turns the chain once. Keep the labels short (two short lines
in the hub).

## 53. Hierarchy tree from an outline

Type the structure as an indented outline and let `tree` lay it out [JR33]: an
org chart, an attack tree, the structure of a fraud ring (illustrative, never a
real person's name unless the person's own sourced case says so). Elbow
connectors run from each parent to its children; `reveal: "levels"` shows the
root, then each level's links wipe in and its nodes rise. Two levels below the
root and up to about 8 leaves fit a slide; wider trees go `orient: "right"` or
split over two slides. Over a photo background, add a `rect` shade first.

## 54. Endless marquee

A row of tags, logos or cards that slides sideways forever [JR40]: `marquee`.
The set repeats until it covers the slide plus one set; every piece drifts
exactly one set width, linear, and the loop restarts where the next copy
already stands, so no seam shows. 60-100 px/s reads calmly. Two rows going
opposite ways look rich but double the objects: keep the total under ~25 (use
fewer, wider items). Click-advanced slides only.

## 55. Petals, darts and a pointer that turns

- Pinwheel of darts or a quatrefoil of teardrops [JR17, JR50]: `petals` with
  `active` (coloured, on top) and a hub circle with the step number. The next
  slide sets `rotate` 90° further and `active` to the next index, so the new
  active petal turns to the top as the text changes (`jr_demo` slides 10-11).
  A big circle photo in front of a quatrefoil, changing per slide, is the
  travel version [JR50].
- Compass pointer [JR41]: a slim `diamond` (or a `prst:triangle`, red half on
  white half as two shapes) at the centre of a ring of slanted cards; the next
  slide changes only its `rotation` to point at the next card. Morph turns it
  the short way round, so keep the cards less than 180° apart in reading
  order.

## 56. Split icon: four pieces and a badge

An icon cut into four [JR35]: `quarters` (pieces with rounded outer corners, a
gap like a cross, a badge with "+" or an icon in the middle). The pieces fly in
from their own sides, their numbers fade up, the badge pops; the four points sit
beside it with matching numbers. A first-aid kit for "what to do right after a
scam", a shield for four protections, a toolbox for four tools.

## 57. Triangle mosaic

A big shape made of triangles, each a window onto one photo [JR29]: `tiles`
with `shape: "triangle"` and `src`; `region: "chevron"` keeps a band of
`band` triangles per row that follows the grid lines, so the edges come out
straight; `gap` 6-10 leaves thin dark seams. The tiles build in diagonally
(`mode: "in"`). Keep it at four rows and a band of six (24 tiles) to stay under
~25 objects; a title beside it in one text box with two paragraphs.

## 58. Mystery box and the reveal

A hand drops in from the top edge, grabs a box marked "?" and lifts it out,
then the slide shatters into the reveal [JR52]. Hand art is the person's own or
a generic cut-out; without it, lift the box alone: give every piece of the box
the same `path` effect (`points` [[0, -760]], `ease: "in"`, the first on click,
the rest `with`), and let the next slide arrive with `fracture` (or `crush`).
Suits "free gift" scams: the gift goes, the trap shows.

## 59. Colour pop

The active item in colour and big, the others smaller and `grayscale: true`
(`opacity` 0.7) [JR45]; the next slide swaps them and Morph brings the new one
forward while its colour comes back. Works for photos, screenshots and product
shots in a row; pair with a label that turns `$accent` on the active item.

## 60. Pivot: clock hands, a pendulum, limbs

PowerPoint turns a shape about its own centre. The reels move the centre with
a trick [9S4, 9S41, 9S150]: group the hand with an invisible copy mirrored
through the pivot. `pivot` does that for you:
- Clock: hands are `pill` shapes from the hub outwards, `pivot` = the dial
  centre. A slow `spin` loop (`degrees` 360, `ease: "none"`) on the minute
  hand, or change `rotation` on the next slide and Morph turns the hands to the
  new time ("10 phút sau...").
- Pendulum or a hanging sign: `pivot: "top"`, or a `group` (cord, shade, bulb)
  with `pivot` at the hook and `pendulum` (`degrees` 10-16, 2-2.6 s).
- Limbs [9S22, 9S53]: each arm or leg a separate shape with `pivot` at the
  shoulder or hip; `teeter` or `swing` waves it. Draw the body yourself or use
  the person's own SVG converted to shapes.

```json
{"type": "shape", "name": "minute", "shape": "pill", "box": [612, 300, 16, 275], "fill": "$orange", "pivot": [620, 560]},
{"type": "group", "name": "lamp", "pivot": [1420, 0], "elements": [
  {"type": "shape", "name": "cord", "shape": "rect", "box": [1417, 0, 6, 400], "fill": "$muted"},
  {"type": "shape", "name": "bulb", "shape": "circle", "box": [1390, 480, 60, 60], "fill": "FFF3C4"}]}
...
{"target": "minute", "effect": "spin", "degrees": 360, "duration": 8, "loop": true, "ease": "none", "start": "with"},
{"target": "lamp", "effect": "pendulum", "degrees": 14, "duration": 2.4, "start": "with"}
```

## 61. Search-bar opener and the lens into the result

The most reused 9Slide intro [9S91, 9S237, 9S173, 9S199]: a search pill on a
dark slide, the query types itself, a pointer clicks "Tìm kiếm", then a lens
grows into the answer. `search` builds the first part; put a soft `circle`
(`soft_edge`, low `alpha`) behind the bar named `halo`, and give the next slide
the same `halo` scaled past the slide edges with a Morph of 1.4-1.8 s: the glow
swells into the result slide (a title, a profile, the scam check). For a
ChongLuaDao deck the query is the audience's real question ("số này có lừa đảo
không"). Keep the query under ~45 characters; the macro shrinks the size to keep
it on one line. `nineslide_demo` slides 1-2.

## 62. Staircase cover

The 648K-view opener [9S234]: on black, coloured square tiles sweep in as a
diagonal staircase until the whole slide is that colour, while thin rings turn
in the centre; the next slide starts on that colour. `tiles` over the whole
slide (`area` [0, 0, 1920, 1080], `cols` 8-12, `order "diagonal"`,
`effect "appear"` or `"zoom"`, `spread` 0.8-1.2), one `color`, then an `echo`
of two or three `fill: "none"` rings with `line` and a slow `spin`; the next
slide's `background` is the tile colour and arrives with `fade` 0.3 (or no
transition) after `advance` 0.3. Vertical bars rising like steps [9S235]: a row
of tall `rect` shapes with `wipe` from the bottom, staggered 0.08 s. Tile
covers go over ~25 objects on purpose: one slide, a short intro.

## 63. Glowing ring intro and an arc spinner

[9S266, 9S276]: on near-black, a thin ring with a soft glow grows from the
centre, a small dot bounces inside it, the ring collapses into a white dot,
then the logo lands inside an orbit ring. Build it from keyframes with the same
names: a `circle` with `fill: "none"`, `line` teal 3-4 px and `glow`
(slide 1: 40 px wide; slide 2: 520 px, Morph 1.2 s; slide 3: 24 px, white,
filled). The bouncing dot is a small `circle` with `bounce`. A loading spinner
is three `arc` shapes (`adj` [start, end] angles) of different radii in one
`group`, each with its own `spin` loop speed; `orbits` with one ring and one
`dot` adds the travelling dot. Logos are the person's own.

## 64. Paper-cut flower fly-through

The 1M-view opener [9S3]: a giant layered paper-cut flower fills the slide,
the camera flies through its petals and lands on the title. Three `petals`
layers with the same `center` (`count` 8, 12 and 16, `shape "teardrop"`,
radii 260, 420 and 600, fills in three tints of one colour, `shadow` for the
paper depth) and a centre `circle` in a warm accent. The next slide keeps the
names and multiplies every radius by 5-6 and turns `rotate` by 20°: with a
Morph of 1.4-1.8 s the petals rush past the camera. The slide after brings the
title in. Keep the petal count under ~40 in total.

## 65. Red sun and the torn band

[9S2]: a big red `circle` on white (a sun, a stamp) shrinks behind a brush or
display title with Morph, cut-out branches slide in from the corners, the
country or topic outline appears in red. To change topic, a torn-paper band
opens across the middle: two `torn_sheet` props (`art.py props`), the lower
one with `flip: "v"`, meet at the centre line on one slide; on the next they
move up and down off the slide (Morph 1.2 s) and show the new topic behind.
Without the prop, two `path` `torn_right` pieces rotated 90° do the same.

## 66. Chat conversation

An AI assistant, a support thread, or a scam conversation re-enacted [9S65,
9S197, 9S255]: `chat` plays the messages one by one, a typing pill before each
of theirs. Generic names only ("Shop Quà Tặng (giả mạo)", "Ngân hàng X"), no
real logos or numbers; a scam link written with a harmless placeholder domain.
Put the lesson beside it (the red flags as bullets). Four to six messages fit;
keep each under ~80 characters. `nineslide_demo` slide 3.

```json
{"type": "chat", "name": "c", "area": [900, 110, 880, 880], "header": "Shop Quà Tặng (giả mạo)", "avatar_text": "Q",
 "me_fill": "$blue", "bubble_width": 0.8, "messages": [
   {"from": "them", "text": "Chúc mừng! Bạn vừa trúng một chiếc điện thoại 🎁"},
   {"from": "them", "text": "Bấm link để nhận: qua-tang-online.xyz"},
   {"from": "me", "text": "Sao tôi phải đóng phí?"}]}
```

## 67. Jigsaw: a process row, a photo puzzle, a guessing game

`puzzle` cuts interlocking pieces with tabs and blanks [9S48, 9S274, 9S58]:
- Process row: `rows` 1, `cols` 3-5, a fill and a short label per piece; the
  pieces fly in one by one (`mode "build"`). Labels stay clear of the knobs
  and share one size; keep each to two short words a line. "Dừng lại / Kiểm tra / Hỏi người
  thân / Báo cáo" (`nineslide_demo` slide 4).
- Photo puzzle: `src` with a photo; every piece shows its part of it.
- Guessing game ("Đuổi hình bắt chữ"): the photo is an `image` under the
  pieces, `mode "cover"` with `fills`: each click removes `per_click` random
  pieces until someone guesses. A heart of small tiles does the same with
  `tiles` `region "heart"`, `mode "out"`, `order "random"`, `per_click` 4-8.

## 68. Bento grid that reflows

[9S88, 9S251, 9S264]: rounded cards of different sizes in one grid, one hero
card big. `bento` with `items`; the next slide keeps the `name` and changes
`active` (and `layout` `hero_left` → `hero_right` or `hero_top`): Morph slides
and resizes every card and the active one grows into the hero spot. Six to
nine cards; titles of two to four words (the macro balances the lines so no
line is one word). A photo card is an item with `src`. `nineslide_demo`
slides 5-6.

## 69. Bars that grow

A designed column chart [9S67, 9S198, 9S285]: `bars` with capsule bars, a
gradient, value labels and month labels; the bars wipe up from the baseline
one after another (PowerPoint's Wipe › By Category, done per bar). Only real
numbers; a demo deck marks them "Số liệu minh họa [số liệu]". To change the
data, give the next slide new `values` with the same name: Morph grows or
shrinks the bars. A native, editable PowerPoint chart is manual (Insert ›
Chart, then remove gridlines, round the data labels, Animations › Wipe ›
Effect Options › By Category) [9S198]. `nineslide_demo` slide 7.

## 70. Orbits and the atom

[9S94, 9S184]: rings round a hub, each carrying dots or icons, each turning at
its own speed and direction. `orbits` with `radii`, `dots` per ring and `spin`
seconds per ring; `flatten` 0.35 with `tilt` [-25, 0, 25] makes tilted atom
rings. A hub with the product or the key word. Click-advanced slides only
while spinning. `nineslide_demo` slide 2.

## 71. Decode title

Scrambled characters that resolve into the name or the key word [9S171]:
`decode` with `frames` 5-7 and `step` 0.08-0.1 s; `scramble_color` in the
accent. A cyber title, a password, a reveal. `nineslide_demo` slide 2.

## 72. Liquid glass on a mesh gradient

[9S1, 9S26, 9S118]: big colour blobs blurred into a mesh gradient, a frosted
card over them. Blobs are `circle` shapes 600-900 px with `soft_edge` 110-140
in three or four colours of the palette, half overlapping; `hover` or a slow
`drift` loop (`autorev`) keeps them breathing, and moving them on the next
slide (Morph) makes the gradient flow. `glass` makes the card: translucent
white, a rim that fades, a soft shadow; with `src` (a photo backdrop) it adds a
blurred copy of that photo inside the card. Text on the card in `$text`, never
a muted grey over a bright blob. `nineslide_demo` slide 9.

## 73. Circular badge text

Text round a circle that turns slowly [9S28, 9S70, 9S271]: a square text box
with `text_warp: "circle"`, the words repeated with "•" between them so they
close the ring, over a `circle` badge; `spin` 12-20 s, `loop`, `ease "none"`.
A photo or logo in the middle and a `star4` sparkle with `twinkle` finish it.
`arch_up` bends a title over an arch photo. `nineslide_demo` slide 10.

## 74. Retro look

[9S69, 9S120, 9S137, 9S288]: the `retro` preset (cream paper, navy, brick
red, mustard, olive, teal; Alfa Slab One for display, Chonburi for headings),
a full-slide `rect` with `texture` paper, a title with `long_shadow` in navy,
`plaque` or `banner` shapes for labels, a `sunburst` path behind a badge,
mustard circles. A band of `memphis` pattern (`art.py pattern`) along the
bottom adds the 80s note. `nineslide_demo` slide 10.

## 75. Sketched doodles

[9S154, 9S217, 9S283]: `sketch` on shapes gives a hand-drawn outline
(`curved`, `freehand`, `scribble`): a sketched table of contents, doodle
arrows, a scribbled circle round the key word. PowerPoint 365 only; older
versions and the renders show a smooth line, so keep the design working
without it. White line doodles on black (rocket, clock) pop in with `zoom`
[9S71]; the person's own line art or simple `path` drawings.

## 76. Textures, gold foil and patterns

Fill letters and shapes with a tiled texture [9S158, 9S163, 9S287]:
`python $S/art.py texture --kind gold --out art/fx/gold.jpg` (also `silver`,
`rose_gold`, `marble`, `paper`, `kraft`, `linen`, `grain`) and
`python $S/art.py pattern --kind memphis --colors C4452E,E3A531,2F7F7A --bg F2E6CC --out art/fx/memphis.png`
(also `dots`, `halftone`, `grid`, `stripes`, `checker`, `waves`, `zigzag`,
`plus`). Every tile repeats without a seam. `text_texture` on a heavy title
("CHÚC MỪNG NĂM MỚI" in gold on red), `texture` on a shape or a band. Renders
draw textured letters flat; check them in PowerPoint. Two-tone offset digits
on a halftone band [9S206]: a `counter` over a `rect` with `texture` halftone.

## 77. GIF overlays and flipbooks

An animated GIF plays in Normal view and in the slideshow with no effect
[9S16, 9S83, 9S160]: `python $S/art.py fx --kind snow --out art/fx/snow.gif`
(also `rain`, `leaves`, `petals`, `confetti`, `hearts`, `sparkle`, `coins`,
`fireworks`, `lightning`, `bubbles`; `--colors` to recolour, `--density`)
makes a transparent seamless loop at 960 × 540; place it as an `image` over
the scene, stretched to the slide. One GIF replaces dozens of particles, so it also
keeps the slide under ~25 objects. A pose flipbook [9S34, 9S247]: draw or cut
out 2-6 poses of a character on transparent PNGs and
`python $S/art.py gif pose_*.png --fps 6 --pingpong --out wave.gif`: a
waving, talking or exercising character. Office 3D models that turn
(Turntable) are manual; a short turntable GIF or video is the substitute.

## 78. Double exposure

A portrait filled with a landscape [9S244]:
`python $S/art.py double portrait_cutout.png forest.jpg --out art/double.png`
(`--amount` 0.85 blends the face back in; `--bg` fills the outside). Use the
person's own photos or generic stock; never a real public figure.

## 79. Mandala and sunburst backdrops

A slow-turning ornament behind a title [9S212]:
`python $S/art.py mandala --color E9C46A --out art/fx/mandala.png`, placed as an
image at `opacity` 0.4-0.6 with a 40-60 s `spin` loop (Tết, weddings, heritage).
Sunburst rays [9S66, 9S120, 9S256]: a `path` `preset "sunburst"` in a square
box bigger than the slide (e.g. [-240, -660, 2400, 2400]), `rays` 16-24,
`alpha` 0.2-0.35, a 40-60 s `spin` loop: a retro badge, a winner, a coffee break.

## 80. Fireworks and twinkling sparkles

[9S292, 9S192, 9S199]: `firework` bursts (one path of rays each) zoom from
their centres and fade, staggered; colours from the palette or gold, pink and
cream on deep red for Tết. For fireworks that never stop, an `art.py fx --kind
fireworks` GIF. `star4` sparkles (four-point stars) with `twinkle` at different
`duration`s (0.9-1.4 s) and `delay`s sit by the title. `nineslide_demo` slide 12.

## 81. Loading ring and loading bar

A countdown or "Đang quét…" with a ring that draws itself clockwise [9S242]:
a `donut` (`adj` [9000]) in the accent over a grey track, `wheel` entrance
(`spokes` 1, 2 s, `ease "none"`); `wheel_out` removes it the same way. A
loading bar [9S245, 9S213]: a `pill` with `stretch` (grows from its centre
line) or `wipe` from the left over a darker track. `nineslide_demo` slide 11.

## 82. Hover and swing loops

Objects that float in place [9S11, 9S35]: `hover` (up 18 px and back, eased,
looping); stagger the `delay` so cupcakes, icons or a robot don't bob in step.
A sign or charm that sways: `swing` (one swing) or `pendulum` (looping) with
`pivot: "top"` (recipe 60). Click-advanced slides only.

## 83. Word swap and anagram

The title changes one word for another letter by letter [9S10, 9S232]: slide A
"TRÍ TUỆ NHÂN TẠO", slide B "ROBOT", with the same text box `name` and
`"transition": {"type": "morph", "option": "byChar"}`: shared letters slide to
their new places, the rest fade. An anagram thank-you [9S104] does the same
with two phrases that share their letters. Keep the font and size the same on
both slides.

## 84. Swarm into the logo

Many small icons scattered over the slide fly together and become the logo
[9S123, 9S257, 9S167]: slide A has 12-20 small `circle` or icon images, each
with its own name, scattered; slide B has them all at one point, tiny, with
`alpha` 0, and the logo (the person's own) at full size there, so Morph
gathers them as the logo appears. A shapes-only logo intro [9S44, 9S21]: dots
bounce in, a ring and a dot merge (Morph to the same box), the logo lands.

## 85. Line art that draws itself

White line icons on a dark slide drawn stroke by stroke [9S260]: each stroke a
`path` with `fill: "none"` and a `line`, `wipe` from where the stroke starts,
0.3-0.6 s each, `after` one another. It also stands in for PowerPoint's ink
Replay, which writes handwriting stroke by stroke [9S14, 9S130]: Replay itself
is manual (Draw › pen, then Animations › Replay).

## 86. Map route

[9S215]: a route draws itself along a map. The map is a picture or a simple
outline; the route is a `path` curve (`fill: "none"`, `line` in the accent,
`dash` optional) with `wipe` from its start (2-3 s, `ease "none"`); a pin
(`teardrop` rotated 135°, or an icon) drops with `bounce` at the end, an
`echo` ring pulses under it, and a label `pill` fades in. Without CapCut.

## 87. Weave

A snake, a ribbon or a cable passes over some letters and under others
[9S272]: put the title, then the object, then a second copy of the object
on top cropped (`crop`) or masked to only the parts that pass in front. With a
`path` ribbon, draw it twice: the full ribbon under the text and the front
segments as separate paths above it. A depth sandwich (recipe 22) for one line.

## 88. Light burst and slash shards

- Light burst flash [9S100, 9S200]: a white `circle` with `soft_edge` and
  `glow` grows from a point to past the slide edges (`zoom` 0.4 s, then the
  next slide arrives with `fade` 0.4): a flash cut for national days and award
  moments.
- Slash shards [9S102]: three or four thin `parallelogram` or jagged `path`
  shapes in red, black and white sweep across with `fly_in` from opposite
  sides, 0.25 s apart, under a sports or "CHUNG KẾT" title.

## 89. Pill clouds

Oriental cloud motifs from stacked pills [9S110, 9S175]: three to five `pill`
shapes of different widths, left-aligned or centred, overlapping by a third
of their height, in white or pale blue with a navy `line`; group them (a
`group` element) and `hover` them slowly. Mid-Autumn, Tết, heritage decks.

## 90. Device morph

One screen that becomes another [9S12]: a `round` rect named `screen` the
shape of a laptop display, then a phone (tall and narrow), then a tablet, on
three slides; the content inside is an image with `window` set to the screen
box, so Morph reshapes the screen and the picture with it.

## 91. Keynote look

[9S278]: the `keynote` preset: near-black, Be Vietnam Pro throughout, vivid
gradient accents (blue, purple, pink, orange). One big line of text per slide
("Hello everyone"), a ring with a `line_gradient` and `glow`, gradient blobs
for abstract art, lots of space. Pairs with 61, 70 and 72.

## 92. Master watermark and delivery settings

A logo or watermark that the audience cannot click away: deck `master` [9S139].
Before sending a deck: install the fonts (step 7 of SKILL.md), then in
PowerPoint File › Options › Advanced turn on "Do not compress images in file"
so photos stay sharp [9S263]; set AutoRecover to a few minutes. If Morph
stutters on the presenting laptop, set PowerPoint to the high-performance GPU
(Windows Settings › System › Display › Graphics) and close other apps [9S248].
Present from Presenter View (Alt+F5 on Windows, Option+Return on a Mac) so the
notes stay on the laptop [9S77]. For sharp slide images, File › Export › PNG
at a larger size [9S209].

## 93. Pin a ring to one character (the fake domain)

"goog1e", "rnicrosoft", a swapped digit in an account number: the slide puts a
ring, a reticle or an underline on the one wrong character, and a scan bar
sweeps to it. Never place the ring by measuring where the character falls in a
single text box: PowerPoint on a computer without the deck fonts draws the line
in Calibri, which is narrower, the characters move and the ring circles the
wrong ones. `mark` splits the line at the marked part (text before it
right-aligned to end exactly at the mark, the mark on its own spot, the rest
after it), so the mark stays under the ring in any font. Put the URL bar as a
plain `pill` with no text and the `mark` over it with the same `box` and `pad`.
Give the honest row (A) the same split at the same character with no colour
(`mark_color` the text colour, `ring: "none"`), so A and B stay aligned with
each other in any font and the "l" and the "1" sit in one column. A scan bar
drifts from the text start to box x + `pad` + width(text before the mark)
measured in the deck font. Keep the character plain on the slide that asks
"which one is fake?" and colour it only when the ring locks (Morph crossfades
the colour). Check with `check_deck.py --slides N --fallback Carlito`.
`nineslide_demo` slide 13.

```json
{"type": "shape", "name": "bar_b", "shape": "pill", "box": [256, 528, 1180, 120], "fill": "2A0F16", "line": "$pink", "line_width": 3},
{"type": "mark", "name": "url_b", "text": "https://accounts.goog[[1]]e.com", "box": [256, 528, 1180, 120], "pad": 48,
 "font": "body", "size": 30, "color": "$text", "mark_color": "$pink", "ring": "reticle", "ring_color": "$pink",
 "radius": 50, "rotate": 45, "width": 5, "tick": 18, "lock": true, "join_after": true}
```

## Pacing

Intro under 10 s in total. Morph 1.5-3 s (longer for big camera moves). Entrances
0.4-0.8 s. Stagger 0.15-0.25 s. Letter reveals: step 0.05-0.12 s. One idea per slide;
a slide with 4 cards plays in about 2 s.
