# Storyboard JSON

One JSON file describes the whole deck. Positions and sizes are **px on a
1920×1080 grid**; font sizes are **pt** (the slide is 960 pt wide, so 1 px = 0.5 pt:
a 48 pt title is about 96 px tall). Keep content inside 128 px margins. Colours are
`"$name"` from the preset (see style-presets.md) or hex (`"#1F2A2E"` or `"1F2A2E"`).
Paths are relative to the storyboard file.

```json
{
  "title": "Bí kíp phòng chống lừa đảo",
  "author": "ChongLuaDao",
  "preset": "ink",
  "fonts": {"display": "Charmonman"},
  "scenes": {"valley": {"kit": "art/ink/kit.json"}},
  "slides": [ { "id": "open", "scene": "valley", "camera": {"zoom": 1.0}, "...": "..." } ]
}
```

`fonts` (optional) overrides a role with another family from `presets.FONT_FILES`.

## Deck-level options

**Two languages from one file.** List the languages and write any value as
`{"vi": ..., "en": ...}`: text, but also sizes, boxes or whole elements, so a
longer English line can get a smaller size or a wider box.

```json
"languages": ["vi", "en"],
"title": {"vi": "Kỹ thuật slide", "en": "Slide techniques"},
... {"type": "text", "text": {"vi": "Xin chào", "en": "Hello"}, "size": {"vi": 58, "en": 52}} ...
```

`build_deck.py story.json --lang en` builds one language; `--lang all` builds
`story_VI.pptx` and `story_EN.pptx`. A slide with `"langs": ["en"]` is built only
for those languages. Proofing language follows the build (vi-VN, en-US, ...).

**Brand.** A `brand` block makes a preset on the fly from a base preset. Get one
from a logo with `scripts/brand.py` (see style-presets.md):

```json
"brand": {"name": "acme", "base": "cyber", "background": "bg",
          "colors": {"bg": "07150E", "accent": "22B46D", "accent2": "FE5A4E", "text": "EFF5F2"},
          "fonts": {"display": "Bai Jamjuree", "body": "Be Vietnam Pro"}}
```

**Chrome** repeats elements on every slide (page number, logo, progress bar).
Names stay the same on every slide, so Morph keeps them still. Text tokens:
`{n}`, `{total}`, `{n2}`/`{total2}` (two digits), `{pct}`, `{title}`, `{id}`.
An element with `"progress": true` gets its width scaled by n/total.

```json
"chrome": {"skip": ["cover", "end"], "count": "all", "back": false,
  "elements": [
    {"type": "text", "name": "_page", "text": "{n2} / {total2}", "box": [1660, 1000, 200, 40], "size": 14, "align": "right"},
    {"type": "shape", "name": "_bar", "shape": "pill", "box": [60, 1018, 400, 6], "fill": "$accent", "progress": true}]}
```

`skip` lists slide ids (a slide can also say `"chrome": false`); `count: "chrome"`
numbers only the slides that show chrome; `back: true` draws chrome under the
slide's own elements.

## Scenes and the camera

A scene is a stack of image layers, each with a `box` and a `depth`:
0 = infinitely far (never moves), 1 = the screen plane (moves exactly with the
camera), above 1 = foreground (moves faster than the camera, rushes past).

```json
"scenes": {
  "valley": {
    "kit": "art/ink/kit.json",
    "layers": [{"id": "temple", "src": "art/temple.png", "box": [1180, 420, 420, 0], "depth": 0.7, "before": "mist"}],
    "exclude": ["cloud_b"]
  }
}
```

`layers` adds layers (or overrides a kit layer with the same id); `before` puts a
new layer under another one; `only` / `exclude` filter the kit. A box height of 0
keeps the image's aspect ratio.

On a slide, `"camera": {"zoom": Z, "x": X, "y": Y}` points the camera at grid point
(X, Y) with zoom Z (defaults 1, 960, 540). Each layer is scaled by
`1 + (Z-1)*depth` and shifted by `(X-960, Y-540)*depth`, so two slides with
different cameras and a Morph between them give a parallax camera move. Moving
`y` up (smaller) tilts the camera to the sky and leaves room for content; zooming
toward a point flies into the scene. Preview a framing with
`art.py preview kit.json --zoom Z --x X --y Y`.

Per slide: `"hide": ["sun"]` removes layers (they fade out during the Morph);
`"layers": {"sun": {"box": [...], "depth": 0, "opacity": 0.5}}` overrides a layer on
that slide only (depth 0 pins it in place).

## Slide keys

| key | meaning |
|---|---|
| `id` | name used by links (`"link": "quiz"`) |
| `background` | colour behind everything (default: the preset's background) |
| `scene`, `camera`, `hide`, `layers` | see above |
| `elements` | text, shapes, images, videos, drawn in order above the scene |
| `animations` | list of effects, played in order |
| `transition` | how this slide arrives (see below) |
| `notes` | speaker notes |

## Elements

Common keys: `type` (`text`, `shape`, `image`, `video`, `path`, or a macro
below), `name` (same name on the
next slide = the same object for Morph, and the handle for animations, triggers
and links), `box` [x, y, w, h], `rotation` (degrees), `link`, `depth` (put the
element in the parallax camera), `behind` (draw it under that layer or element,
e.g. a title rising from behind the near mountains), `tilt3d` (shapes, images,
text, paths: `{"lat": 8, "lon": 335, "rev": 0, "fov": 45}` degrees, a 3-D camera
on the object; Morph eases between two tilts; optional `depth` px extrusion and
`side_color`). LibreOffice previews draw tilted objects flat: judge tilt in
PowerPoint.

`link`: a slide `id`, `next`, `prev`, `first`, `last`, `end`, or an https URL.

### text
`text` ("\n" starts a paragraph; `**bold**`; `==accent colour==`) or `paragraphs`
(list of objects with their own `text`, `size`, `bold`, `italic`, `color`, `font`,
`align`, `line_spacing`, `space_after`, `bullet`, `tracking`).
Keys: `font` (role `display`, `heading`, `body`, `label`, or a family name), `size`
(pt), `bold`, `italic`, `color`, `align` (left, center, right, justify), `valign`
(top, middle, bottom), `line_spacing` (1.0 = single), `space_after` (pt),
`tracking` (letter spacing, pt), `caps` (upper-cases the text), `bullet` (a
character, e.g. "•" or "▸"), `bullet_color`, `accent_color` (for `==…==`, default
`$accent`), `glow` {color, radius px, alpha}, `text_shadow` {blur, dist, angle,
color, alpha}, `text_alpha`, `text_gradient` (`"gold"`, `"silver"`, `"chrome"`,
`"rose_gold"`, or `["$gold_light", "$gold", 90]`: metallic and gradient lettering),
`text_outline` (`{"color": "$accent", "width": 2, "alpha": 0.5, "hollow": true}`;
hollow = outline only; LibreOffice previews show outlines filled), `inset` (inner
margin px), `check_fit` (false to skip the warning), `orphans` (true to leave a
one-word last line out of the build's list, for text where it is meant). `accent_color`,
`bullet_color`, `text_gradient`, `text_outline`, `caps` and `alpha` also work per
paragraph. Avoid `text_alpha` together with `tracking` on short labels: LibreOffice
previews drop their last word (PowerPoint is fine).

`text_image` fills the letters with a photo, as PowerPoint's Text Fill › Picture
does: `"text_image": {"src": "photo.jpg", "window": "slide"}` (or just the path).
PowerPoint stretches the picture over the whole text box; the builder crops it
so the photo covers `window` ([x, y, w, h], `"slide"`, default the box itself),
so a text box and a photo panel with the same `window` show the same part of the
photo and the letters line up with the panel behind them (recipe 49). `blur`
inside it blurs the fill. Big, heavy lettering works best. The text stays
editable. LibreOffice previews draw picture-filled text flat (white), and
check_deck notes the slide: judge it in PowerPoint.

### shape
`shape`: `rect`, `round`, `pill`, `ellipse`, `circle`, `hexagon`, `chevron`,
`diamond`, `star`, `arrow`, `triangle`, `pentagon`, `banner`, `seal`, `line`
(box = start point and offset), and also `block_arc`, `pie`, `donut`, `arc`,
`chord`, `parallelogram`, `trapezoid`, `octagon`, `teardrop`, `frame`, `wave`,
`double_wave`, `cloud`, `heart`, `plaque`, `round_top`, `snip`, `moon`, `sun`,
`lightning`, `cube`, `can`, `star6`, `star8`, `star12`, `starburst`, `callout`,
`speech`, `cross`, `half_frame`, `corner`, `stripe`, `gear` (9 teeth), `gear6`,
`triangle_down`, or any DrawingML preset as
`"prst:name"`. `adj` sets the shape's handles in its own units: most are
1/100000 of the short side (`parallelogram` [25000] = skew, `donut` [12000] =
ring thickness); angles are 60000ths of a degree, clockwise from 3 o'clock
(`block_arc` [start, end, thickness], `pie`/`arc`/`chord` [start, end]).
Keys: `fill` (colour or "none"), `alpha`, `gradient` ([colour1, colour2, angle],
more colours for more stops, or a name like `"gold"`), `line`, `line_width` (px), `line_alpha`,
`dash` ("dash", "sysDot", "lgDash"…), `line_gradient` (a gradient outline,
same forms as `gradient`: rings and frames that shift from one colour to
another), `radius` (0-0.5 for `round`/`seal`),
`flip`, `shadow` (true or {blur, dist, angle, color, alpha}), `glow`, `soft_edge`
(px, feathered edges), `line_start` / `line_end` (`arrow`, `open`, `stealth`,
`diamond`, `oval`) with `line_end_size` (`sm`, `med`, `lg`) for arrowheads on
`line` shapes and stroked paths. Any text
keys put text inside the shape (centred by default): cards, buttons, badges,
seals; `text_glow` lights the text, `glow` the shape.

### image
`src`, `box` (h 0 keeps aspect), `fit: "cover"` (crop to fill the box), `crop`
[left, top, right, bottom] fractions (Morph animates crop changes: scroll
unrolls, reveals), `opacity`, `flip` ("h" or "v"), `shadow`, `glow`, `line` +
`line_width` (a frame), `soft_edge` (px: feathered edges, the photo melts into
the background; 60-120 for a big photo on black), `blur` (px at the placed size,
a Gaussian blur baked into a copy of the picture: depth of field for the items
behind the active one, a blurred enlarged copy behind a small photo; cut-outs
keep their transparency and get soft edges; 8-16 for a lineup, 30-50 for a
backdrop), `grayscale` (true: PowerPoint's own Grayscale recolour, still
editable; inactive items in a colour-pop row), `brightness` and `contrast`
(-100..100, PowerPoint's own picture corrections; -30 darkens a backdrop under
text). The same name with and without `blur` or `grayscale` on the next slide
crossfades during the Morph while the picture moves.

- `mask`: clip the picture to a shape, any name from the shape list (`circle`,
  `pill`, `round`, `hexagon`, `diamond`, `parallelogram`, `block_arc`, `pie`,
  `teardrop`, `round_top`, `heart`, ...) with `adj` for its handles. Lens, portal,
  arch window, diamond tile, photo arc.
- `window`: [x, y, w, h] or `"slide"`. The photo is laid out to cover that area
  and the box shows only its own part of it, so several boxes with the same
  `window` show one continuous photo (strips, tiles, digits, triptychs). Change
  the boxes between slides and Morph animates the windows; the photo stays put.

### video
`src` (.mp4, H.264), `poster` (optional; otherwise a frame at 1 s), `autoplay`
(default true), `loop` (true), `mute` (true), `volume` (0-100). Autoplay videos
start with the slide and never hold up the slide's `after` effects: text or
images set to `after` appear on time while the video plays. PowerPoint times
"After Previous" from the end of the step before, and a play cue lasts the whole
clip, so on a slide that plays a video the builder writes every effect as "With
Previous" with its start counted from the slide's start (the same timing; the
Animation Pane shows "With Previous" and a delay). To show something only once a
clip has ended, give that effect a `delay` of the clip's length. A demo clip
over the whole slide gets its title as a lower third that leaves after about
3 s (motion-recipes.md, recipe 12), never a band across the top of the video.

`fullscreen` (`"auto"` by default, `true`, `false`): a clip smaller than
1600 × 900 px on the grid is hard to see from the room, so the builder gives it
a full-screen view on top of the slide: after the slide's own effects, a click
fades in a black backdrop and grows the same clip to fill the slide (its own
shape, centred: a phone clip stands upright in the middle), playing from the
start; the next click goes back to the slide. The small clip stays as the
preview, a line is added to the speaker notes and the builder lists these
slides. `caption` {`kicker`, `title`} shows a lower third for about 3 s when the
view opens. Set `fullscreen: false` on decorative loops (a texture, a moving
background). Its pieces are named NAME_fs_bg, NAME_fs, NAME_fs_card and
NAME_fs_bar; check_deck leaves them out of its renders.

### path
A freeform shape. `commands` are relative to the box, in px:
`[["M", x, y], ["L", x, y], ["C", x1, y1, x2, y2, x, y], ["Q", x1, y1, x, y], ["Z"]]`.
Or a `preset` that writes the commands: `wave_top` (a wavy top edge, `amp`
fraction of the height, `waves`, `phase`), `wave_band`, `torn_right` (jagged
paper edge, `seed`), `blob` (`wobble`, `seed`), `swoosh`, `ribbon` (`folds`).
Fill, gradient, line and shadow keys work as for shapes; `"fill": "none"` with a
`line` draws an open stroke. Two paths with the same name and the same number of
points Morph smoothly (change `phase` for a rolling wave).

## Macros

A macro element expands into plain elements before the build. The names it
makes are listed; animate them like any other element. Change a macro's numbers
on the next slide and Morph animates the change.

| type | makes | keys |
|---|---|---|
| `photo_strips` | NAME_1..n | `src`, `area` [x,y,w,h], `count` (6), `gap` px (16), `heights` (`even`, `arch`, `valley`, `wave`, `rise`, `equalizer` + `seed`, or a list of 0-1 fractions), `align` (`bottom`, `center`, `top`), `shape` (`round`, `pill`, `rect`, `parallelogram`, `round_top`, `pointed` + `point` 0-0.5, or any mask name), `radius`, `skew`, `window` (default the area), `offset` (px: strips displaced up/down with their slice of the photo; a list = per strip) |
| `wheel` | NAME_1..n, NAME_label_1.. | `center` [x,y], `radius`, `segments` (4), `thickness` (fraction of radius; 1 = pie), `gap` (degrees), `rotate` (degrees), `fills` (colours, cycled) or `images` (photos, cycled), `labels`, `label_size`, `label_color` |
| `orbit` | NAME_1..n | `center`, `radius`, `items` (labels), `step` (degrees between items), `start` (angle of item 1, 0 = 12 o'clock), `active` (index drawn big), `size`, `active_size`, `color`, `active_color`, `width`, `dot` (`top`, `bottom`, false), `fade_beyond` (degrees: labels further round turn transparent) |
| `counter` | NAME_1..k (one per character) | `value` (string, e.g. "2026" or "1,250"), `pad` (zero-pad to a fixed number of digits: keep it the same on every slide), `box`, `font`, `size`, `bold`, `color`, `align` |
| `particles` | NAME_1..n + their animations | `src` (sprite: petal, leaf, spark) or `shape` + `color`, `count`, `area`, `size` [min,max], `fall` [dx,dy], `duration` [min,max] s, `opacity` [min,max], `spin` (true), `seed` |
| `polaroid` | NAME (frame), NAME_img, NAME_cap | `src`, `box`, `rotation`, `caption`, `border`, `bottom`, `frame` colour, `caption_font`, `caption_size`, `caption_color`, `shadow` |
| `split` | NAME_a, NAME_b | `src` (one image cut in two) or `src_a` + `src_b` (two leaves), `box` (default the slide), `axis` (`h` = left/right doors, `v` = top/bottom), `open` (0 closed .. 1 off-slide), `margin` |
| `qr` | NAME | `data` (a URL), `box`, `color`, `bg` ("none" = transparent), `border` (needs the `qrcode` Python package) |
| `spotlight` | NAME | `hole` [x,y,w,h], `shape` (`round`, `pill`, `ellipse`, `rect`), `radius` (0.12), `color` ("000000"), `alpha` (0.62), `margin` ([2100, 1300] px of cover around the hole), `line`, `line_width`, `soft_edge` |
| `searchlight` | NAME, NAME_beam | `apex` [x,y], `angle` (beam direction, degrees clockwise from 3 o'clock; 180 = left), `spread` (28), `radius` (2600), `color`, `alpha` (1), `beam` (tint colour for the lit wedge), `beam_alpha` (0.14), `soft_edge`. The builder warns when the beam lights only part of a cut-out image placed before it |
| `branches` | NAME_hub, NAME_ring, NAME_line_i, NAME_badge_i, NAME_card_i (+ build animations) | `hub` [x,y], `hub_radius` (150), `title`, `hub_fill`, `hub_color`, `hub_size`, `items` (strings or {title, text}), `area` [x,y,w,h] for badges and cards, `colors`, `curve` (`smooth`, `elbow`), `fan` (degrees the lines spread at the hub, 55), `line_width`, `line_end`, `badge` (76), `card_height`, `card_shape` (`pill`), `card_fill` (`$card`), `title_size`, `text_size`, `ring` (true), `animate` (false) |
| `tiles` | NAME_1..n in play order (+ their animations) | `area` [x,y,w,h], `cols` (8; tiles are square, `rows` follows), `gap` (0; touching tiles overlap by `bleed` 1.5 px), `colors` + `pick` (`cycle`, `random`) or `src` (a photo seen through every tile: mosaic), `radius`, `alpha`, `keep` (fraction of tiles kept, for a scattered cluster), `order` (`diagonal`, `anti`, `center`, `edges`, `left`, `right`, `top`, `bottom`, `random`), `jitter` (0.06), `mode` (`in` = tiles build, `out` = slide arrives covered and they clear, `inout`, `none`), `effect` (`zoom`, `fade`, `appear`, `grow_turn`, `swivel`, `wipe`), `exit`, `spread` (s from first to last tile, 0.9), `duration` (0.3), `hold` (0.25, inout), `start`, `delay`, `last` (true = play after the slide's own effects), `shape` (`triangle`: rows of equilateral triangles pointing up and down, each a window onto `src` or a coloured shape; `rows`), `region` (keep only the tiles inside an outline: `chevron`, `arrow`, `diamond`, `triangle`, `circle`, or a list of [x, y] points; with triangles, `chevron` follows the grid lines exactly, `band` triangles per row (6), `shift`) |
| `reticle` | NAME (ring), NAME_tick_1..4, NAME_h, NAME_v, NAME_inner, NAME_label | `center` [x,y], `radius` (110), `rotate` (degrees: swings the ticks), `color`, `width` (6), `alpha`, `ticks` (true), `tick` size, `cross` (true), `cross_size`, `inner` (dotted inner ring), `label`, `label_box`, `label_align`, `label_size`, `lock` (true: ring pulses twice, label types in) |
| `glitch` | NAME (the text), NAME_r, NAME_c, NAME_bar_1..n | any text keys, `offset` (px, 10), `colors` (red, cyan), `copy_alpha` (0.25), `bars` (5), `bar_height` [4, 14], `seed`, `animate` (true: copies and bars flicker away after the slide arrives), `last` |
| `gears` | NAME_1..n (gears), NAME_hub_1..n (+ spin loops) | `center` of the first gear [x,y] and `angles` (degrees from 3 o'clock for each link, cycled; [-25, 25]) or `centers` [[x,y], ...], `radii` ([150, 110, 90]), `mesh` (centre distance as a share of r1 + r2, 0.94), `teeth` (9 or 6), `fills`, `rotate` (degrees; neighbours turn the opposite way, so change it between slides and Morph drives the chain), `hub` (hub size as a share of the radius, 0.5; 0 = none), `hub_fill`, `labels` (text in each hub), `label_size`, `label_color`, `spin` (seconds per turn: looping Spin effects in alternating directions; click-advanced slides only), `speed_by_size` |
| `tree` | NAME_node_1..n (outline order), NAME_link_i (into node i) (+ build) | `outline` (indented text, one node per line; 2 spaces or a tab per level) or `items` ([{text, children}]), `area` [x,y,w,h], `orient` (`down`, `right`), `node_size` [max w, h] (each node is as wide as the room to its neighbours allows), `shape` (`round`), `radius`, `fills` and `colors` per level (the last repeats), `size`, `root_size`, `font`, `link_color`, `link_width`, `line`, `shadow`, `reveal` (`levels`: root, then each level's links wipe in and its nodes rise; `none`), `stagger` (0.45 s per level), `start` |
| `marquee` | NAME_1..k (+ drift loops) | `items` (strings, or {text, fill, color, width} or {src}), `y`, `height` (90), `gap` (28), `size`, `item_width` (default from the text length), `speed` (70 px/s), `direction` (`left`, `right`), `x`, `shape` (`pill`), `fill`, `line`, `line_width`, `color`, `font`, `mask` (pictures). The set repeats until it covers the slide plus one set; every piece drifts one set width, linear, looping, so the row never shows a seam. Click-advanced slides only; it counts toward the ~25 objects (items × copies) |
| `notebook` | NAME_board, NAME_left, NAME_right, NAME_ring_1..n | `box` [x,y,w,h] of the two pages, `gap` (40, the spine), `pad` (board margin, 14), `radius`, `page`, `board`, `rings` (9), `ring_color`, `ring_width`, `ring_height`, `shadow`. Put the content on top; keep the names on the next spread and use the `page_curl` transition |
| `petals` | NAME_1..n | `center`, `radius` (tip distance), `count` (4), `shape` (`teardrop`: point in, round end out; `dart`: tip out, notched base; `leaf`), `inner` (base distance as a share of the radius, 0.25), `width` (share of the petal length), `rotate`, `fills`, `active` (0-based index) + `active_fill` (drawn on top), `line`, `shadow`, `gradient`. Each petal is drawn in a box centred on the hub, so a change of `rotate` turns the whole flower about the hub with Morph |
| `quarters` | NAME_1..4 (tl, tr, bl, br), NAME_t1..t4, NAME_badge (+ build) | `center`, `size` (520, the whole square), `gap` (18), `radius` (outer-corner rounding, 0.32 of a piece), `fills`, `texts` (numbers or short labels), `text_size`, `text_color`, `badge` ("+"; null = none), `badge_fill`, `badge_color`, `badge_size`, `animate` (true: pieces fly in from their own sides, labels fade up, the badge pops), `start` |
| `echo` | NAME_1 (innermost)..NAME_n | `center`, `size` [w,h] of the innermost, `count` (4), `scale` (1.35 per ring), `shape` (`circle`, `heart`, `hexagon`, ...) or `src`, `fill` / `fills`, `fill "none"` + `line`, `line_width`, `alpha` [inner, outer], text keys go in the innermost, `pulse` (true: staggered heartbeat; click-advanced slides only), `beat` (1.06) |

Particles get looping drift and spin animations that start with the slide;
`branches` with `animate` adds its build (lines wipe, badges zoom, cards fly in)
after the slide's own animations. `tiles` and `glitch` play first, as soon as
the slide arrives (or after the slide's own effects with `last: true`). Renders
show every tile and glitch bar, even ones that exit: judge a tile cover or a
glitch from the storyboard, not the render. A tile cover goes over the ~25
object guideline on purpose; say so when check_deck reports it.
Wheel labels turn with their segments, so labels in the bottom half read upside
down: label only the top half, or name the active item in a side panel.
`gears` and `marquee` loops start with the slide; `tree` and `quarters` add their
build after the slide arrives (`start`).

## Animations

```json
{"target": "title", "effect": "fade", "start": "after", "delay": 0, "duration": 0.8, "by": "letter", "step": 0.08}
{"targets": ["c1", "c2", "c3"], "effect": "float_up", "start": "after", "duration": 0.6, "stagger": 0.2}
{"target": "answer_ok", "effect": "zoom", "duration": 0.4, "trigger": "btn_c"}
```

`start`: `click` (default; waits for the presenter), `with` (with the previous
effect), `after` (when the previous one ends). The first effect with `with` or
`after` plays as soon as the slide (and its Morph) has arrived. `targets` +
`stagger` plays the targets one after another, `stagger` seconds apart.

| effect | kind | options |
|---|---|---|
| `appear`, `fade` | entrance | |
| `fly_in` | entrance | `direction`: side it comes from (`down` = bottom, `up`, `left`, `right`) |
| `float_up`, `float_down`, `rise` | entrance (fade + short travel) | `distance` (fraction of slide, default 0.1; rise 0.04) |
| `wipe` | entrance | `direction`: side the reveal starts from |
| `split` | entrance from a centre line | `orient`: `horizontal` (opens left/right) or `vertical` |
| `zoom` | entrance (grows from the centre) | |
| `fade_out`, `fly_out`, `zoom_out` | exit | `direction` for fly_out |
| `wipe_out` (alias `erase`) | exit: wipes the object away starting from `direction` (`left` default) | pair with a moving object for an eraser pass (recipe 37) |
| `grow`, `pulse` | emphasis (scale) | `scale` (1.1); pulse returns automatically |
| `spin` | emphasis | `degrees` (360) |
| `drift` | motion path | `dx`, `dy` (px) |
| `path` | motion path through points | `points` [[dx, dy], ...] px from the start, `curve` (true = smooth) |
| `bounce` | entrance: drops in from above and bounces to rest | `drop` (fraction of slide, 0.3), `bounces` (3); about 1-1.2 s |
| `swivel` | entrance: turns in like a card on its vertical axis | |
| `grow_turn` | entrance: grows from nothing while turning a quarter | `degrees` (90) |
| `spinner` | entrance: grows while spinning | `degrees` (360) |
| `swivel_out`, `shrink_turn` | exit (reverse of swivel, grow_turn) | `degrees` (90) for shrink_turn |
| `teeter` | emphasis: rocks side to side and settles | `degrees` (4) |
| `blink` | emphasis: disappears for half the duration | `repeat` for several blinks |
| `flash_color` | emphasis: fill colour goes to `color` and back (shapes, not pictures or plain text boxes) | `color` (`$accent` or hex) |
| `arc` | motion path: travels `dx`/`dy` px along a curve | `height` (180 px bulge), `direction` `up`/`down` |
| `circle_path` | motion path: one loop and back to the start | `radius` (140 px), `clockwise` (true) |
| `zigzag`, `wave` | motion path along `dx`/`dy` px | `height` (80 / 60 px), `count` (teeth 4 / waves 2) |
| `figure8` | motion path: a sideways 8, back to the start | `width` (320 px), `height` (160 px) |
| `typewriter` | `appear` letter by letter | `step` (0.045) |
| `word_by_word` | `fade` word by word | `step` (0.16) |
| `letter_rise`, `letter_drop` | `rise` / `float_down` letter by letter | `step` (0.04) |
| `word_pop` | `zoom` word by word | `step` (0.12) |
| `drop_in` | `bounce` | |
| `heartbeat` | looping `pulse` (scale 1.08); click-advanced slides only | `scale` |
| `pop`, `sweep` | `zoom`; `wipe` from the left | |

More options: `loop` (repeat until the slide ends), `repeat` (play this many
times), `autorev` (play forward then back), `ease` (`out`, `in`, `in_out`,
`none`), `by` (`letter` or `word`, text only) with `step` (seconds between
letters or words), `trigger` (name of a shape: the effect plays when that shape
is clicked; build quizzes and hotspots with it). Looping effects and videos
never hold up the next `after` effect. The motion-path presets are written as PowerPoint
custom paths, so the presenter can still drag their points in the Animation
Pane. Morph moves objects between slides; these effects move them within one.

## Transitions

```json
"transition": {"type": "morph", "duration": 2.0, "advance": 0.5, "option": "byObject"}
```

`type`: `morph` (option `byObject`, `byWord`, `byChar`), `fade`, `fade_black`,
`push`, `wipe`, `cover`, `pull` (with `direction` left, right, up, down), `split`,
`zoom`, `dissolve`, `circle`, `comb`, `blinds` (`direction` left/right = horizontal,
up/down = vertical), `none`; PowerPoint 2010+ only (older readers fade):
`gallery`, `conveyor`, `switch`, `flip`, `ferris` (left or right), `vortex`,
`pan` (any side), `ripple`, `honeycomb`, `shred`; PowerPoint 2013+ only, the
"Exciting" set (older readers fade): `page_curl` (a double page turn, for
notebook and book spreads), `page_curl_single`, `peel_off`, `fracture` (the slide
shatters into the next: the reveal after a mystery box), `crush`, `curtains`,
`wind`, `airplane`, `origami`, `fall_over`, `drape`, `prestige`; `direction:
"right"` mirrors them. `duration` in seconds. `advance`: move on
automatically this many seconds after the slide's animations end (for intros).
`click: false` stops a click from advancing (with `advance` set).
