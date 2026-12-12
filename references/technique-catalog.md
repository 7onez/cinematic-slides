# Technique catalogue

What the strongest Vietnamese "slide hiệu ứng" decks do, distilled from 168 reels
of the Bí Kíp Slide page (Dec 2026; reel numbers and view counts in brackets, e.g.
[#4 307K]), 20 PowerPoint-trick reels from the John Rey Bastida [JR1-JR10] and
Tricks land [TL1-TL10] Facebook pages (Dec 2026, the 10 reels each page shows
without a login), and the 18 reels of the Alỏd page ("Học làm slide ppt cùng
mình", Dec 2026) [AL1-AL18], four of them step-by-step tutorials [AL11, AL12,
AL17, AL18]. Use it to pick techniques for a storyboard. Each entry says how to
build it here: a **macro** or key (storyboard-spec.md), a **recipe** number
(motion-recipes.md), or **manual** (plain elements; no helper yet).
Learn the technique; never copy a reel's template, artwork or wording.

## What the most-watched reels have in common

- **A story frame, not a list of slides.** Bookends (a gate or doors open the
  deck and close it [#0 1.8M]), a hero that returns on the closing slide [#28,
  #37], a trailer rhythm with fade-to-black between beats [#5, #8].
- **One hero visual per slide** that moves: a wheel, a photo cut into windows, a
  lens. Text sits beside it, short.
- **Real motion between slides** (Morph keyframes) rather than many per-object
  animations; per-object effects only for the text arriving after the move.
- **Culture-matched art**: ink wash and silk for literature and history, red and
  gold for ceremonies, editorial white for reports, dark tech for security.
- **Tutorial hooks**: "0đ → 10đ in 60 s", before/after makeovers [#84, #158].
  For a promo clip, show the plain slide first, then the cinematic one. The
  trick reels do it in the first 2 s: "Please stop doing this", a pasted photo
  with a red ✕, then the fix [JR2 3.3M, JR3 2.6M, JR7]; the result is shown on a
  laptop, monitor or tablet in a real room, and the reel ends on a call to
  action ("Comment link", "Follow for more").
- **Zero animations**: the biggest trick reels use no per-object effects at all
  ("This spinning wheel has ZERO animations" [JR8]). Merge Shapes (union,
  fragment, intersect, subtract) makes the pieces; duplicate the slide, change one
  thing (rotate a wheel, move a hole, grow a card, recolour the background) and
  Morph. Most of the 20 trick reels follow that recipe.
- **Spotlight one item among many**: the active person, card or step grows,
  lights up or sits in a hole while the rest stay small or dim [JR5, JR9, TL2].
- **A series keeps its layout**: destinations, team members, colour themes:
  same names and positions, new photo, title and background tint per slide
  [JR1, JR6, TL2].
- **Depth and a laugh travel furthest** on the Alỏd page: a layered ink-style
  landscape flown through with Morph, a crane crossing and a moon portal into
  the night version [AL2 23K], and a closing slide where a mascot sweeps the
  title in and a setup line gets a punchline [AL1 13K]; the target-lock lineup
  and the colour-wheel menu come next [AL10 1.4K, AL13 1.4K].
- **Tutorials are one trick in 40-75 s**: the result first (2-5 s, filmed on a
  laptop), then the PowerPoint steps with one short caption each ("Ctrl + D tạo
  lớp 2", "Nhân bản slide", "Điều chỉnh vị trí 3 lớp"), a joke aside, and
  "Follow" at the end [AL11, AL12, AL17, AL18]. The tricks are the same ones:
  Merge Shapes › Intersect for a photo card (picture first, then the shape),
  duplicate the slide, move or crop one thing, Morph.

## 1. Openings and section changes

| technique | reels | build |
|---|---|---|
| Gate / doors open (and close as outro) | #0 1.8M, #14, #30, #63 | `split` macro, recipe 13; doors from `art.py props` |
| Fly-through clouds and mountains | #1 533K, #30 | scene kit + camera, recipe 1 |
| Scroll unroll title | #1, #20 | recipe 2 |
| Lens / portal grows to full screen | #12 121K, #45, #115, #156 | image `mask` + `window`, recipe 21 |
| Ink brush, cloud or smoke wipe | #20 71K, #36, #46, #59, #94 | recipe 14 (`brush_wipe`, `cloud_wipe`) |
| Torn-paper reveal | #126, #23 | recipe 14 with `torn_sheet`, or `path` preset `torn_right` |
| Petals or leaves cover then scatter | #75, #125, #25 | `particles` macro; or named sprites Morphing outward |
| Countdown "03-02-01" | #81 | `counter` macro, recipe 18 |
| Zoom into a picture region (camera to a face, a flower) | #54, #105, #16 | scene camera zoom, recipe 3 |
| Pixel dissolve / blur dissolve | #124, #17 | `"transition": {"type": "dissolve"}` |
| Full-screen demo clip, title as a lower third that leaves after ~3 s | (talk decks) | `video` + `round` card, recipe 12; trim the clip to the part the slide is about |
| Small clip beside the text grows to full screen on a click, back on the next | (talk decks) | `video` `fullscreen` (on by default under 1600 × 900) + `caption`, recipe 12; `video_fullscreen.py` for built decks |
| Film reel / clapperboard intro | #57, #144, #160 | `film_strip` prop + `drift` loop |
| Diagonal light streaks over a photo, Ken Burns zoom | #41, #133 | `parallelogram` shapes with white gradient + `drift`; photo `grow` loop |
| Before → after hook (plain slide with a red ✕, then the cinematic one) | JR2 3.3M, JR3 2.6M, JR7 | recipe 30; `tricks_demo` slides 1-2 |
| Photo melting into black (soft edges, bleeding off the slide) | JR2 3.3M | image `soft_edge` 60-120 px, recipe 30 |
| Searchlight / CCTV cone sweeping the dark slide | TL5 179K | `searchlight` macro, recipe 31 |
| Pixel tiles cover the slide and clear diagonally; logo breaks into pixels | AL7, AL3 | `tiles` macro, recipe 38 |
| Glowing eyes in the dark, title drops over them | AL14 | recipe 40 (cut-out or two `ellipse` with `glow`) |
| Zoom chain from space to a country, map outline lights up | AL15 | recipe 41 |
| Zoom from a classroom photo into the board, chalk line art draws itself | AL4 | photo grows about the board (Morph), white line art `wipe` 2-3 s + `particles` `spark` |
| Layered landscape fly-through with a moon portal into its night version | AL2 23K | scene kit + camera (recipe 1), recipe 41 |

## 2. Morph carousels and dials (one object turns, the content changes)

| technique | reels | build |
|---|---|---|
| Segmented wheel of photos rotating | #4 307K, #6 256K, #65, #136 | `wheel` macro with `images`, recipe 16 |
| Pie / pac-man wheel with items in its mouth | #27 59K | `wheel` with `thickness` 1, or a `pie` shape |
| Half-donut dial with icons, active at 3 o'clock | #13 116K, #131 | `wheel` or `orbit` with `center` on the slide edge |
| Curved timeline on a giant arc | #83, #90 | `orbit` macro + `arc` rail, recipe 17 |
| Odometer number rolls | #34 49K | `counter` macro, recipe 18 |
| Cover-flow (centre largest) | #101, #151, #140 | recipe 19 |
| Card queue / character cards (active forward, others dim) | #11 122K, #74, #163, #165 | recipe 19 |
| Thumbnail → full background | #52, #98, #119 | recipe 19 |
| Grid → detail zoom | #99 | recipe 19 |
| Accordion pillars | #9 130K, #141, #92 | recipe 20 |
| Film-strip frames advance | #60 | `film_strip` prop + photos behind, moved one frame per slide |
| 3-D curved carousel / concave screen | #96, #108, #146 | photos with `tilt3d` `lon` ±25-35° at the sides; black `ellipse` cuts top and bottom |
| Circle that travels and resizes between sections | #43, #145 | an `ellipse` or masked image with the same name, new box per slide |
| Half-donut with icons, active icon at 3 o'clock joined to a content card | TL3 3.2M | `wheel` with `center` on the left edge + a card that changes text |
| Wheel with its centre at the top, active item at 6 o'clock over a solid panel | JR8 | `wheel` `center` [960, 200] + a `rect` panel over the lower half |
| Team spotlight: one portrait grows, the others orbit small, background tint shifts | JR5, TL2 2.1M | recipe 33 |
| Journey timeline: a mascot travels, milestones drop in behind it | TL4 214K | recipe 35 |
| Panning timeline (one strip wider than the slide slides left) | TL9 134K | recipe 35 |
| Hanging tags: the active tag extends, the others stay short | TL8 156K | recipe 20 variant (tags hang from a `line`) + rotated side label |
| Travel carousel: next photo waits as a small card, grows into the background, a new card queues | AL11 | recipe 43 variant / recipe 19 |
| Target-lock reticle hops between items, locks, zooms into a profile | AL10 1.4K | `reticle` macro, recipe 39 |
| Colour-wheel menu: rainbow ring with avatars, ring moves to the edge and turns per item, slide floods with the item colour | AL13 1.4K | `wheel` 12-24 segments + `tint` rect, recipe 47 |
| Character-select rail: thumbnails on the left, highlight frame moves down per member | AL14 | recipe 40 |
| Zoomable timeline: camera flies node to node over one photo | AL12 | recipe 46 (Morph or scene camera); Slide Zoom is manual |

## 3. Photo masks and windows (one photo, many shapes)

| technique | reels | build |
|---|---|---|
| Equaliser pill windows | #69, #79, #120, #135, #157 | `photo_strips` `shape pill`, recipe 15 |
| Vertical strips with gaps / skyline / wavy top | #2 428K, #51, #91, #149 | `photo_strips` `heights arch/wave` |
| Skewed slats | #66, #117, #134 | `photo_strips` `shape parallelogram` |
| Triptych panels | #86, #56 | `photo_strips` `count 3`, `shape round` |
| Diamond mosaic / diamond window | #18 82K, #115, #160 | images with `mask diamond` and a shared `window` |
| Circle photo with concentric rings | #7 146K, #35 | `mask circle` + thin `ellipse` rings |
| Diagonal capsule band mask | #10 122K, #113 | `mask pill` + `rotation` ±30°, shared `window` for two or three capsules |
| Giant digits or letters as windows | #33, #128 | text knockout is manual (merge shapes in PowerPoint); a `counter` over a darkened copy of the photo is the quick version |
| Text knocked out of a dark overlay | #142, #88 | manual (PowerPoint: Merge Shapes › Combine); alternative: big text with `text_gradient` sampled from the photo's colours |
| Wavy band holding photos | #21, #103 | `path` preset `wave_band` behind `photo_strips` |
| Arch windows (rounded top) | #119, #162 | `photo_strips` `shape round_top`, or `mask round_top` |
| Slide-background fill (photo shows through shapes) | #167 | images with `window "slide"` |
| Pointed slats (elongated hexagons) of varied heights | JR1 3.4M | `photo_strips` `shape "pointed"`, `heights "arch"` |
| Slices that slide into place (displaced strips assemble into the photo) | JR3 2.6M | `photo_strips` `offset` 150-250 → 0, recipe 34 |
| Donut segments each holding a portrait | JR4, JR8, JR10 | `wheel` with `images` |
| Sliding glass strip: a colour window glides across a gray copy of the photo | AL18 | image `window "slide"`, recipe 43 |
| Mosaic swap: the new photo assembles tile by tile over the old | AL3 | `tiles` with `src`, recipe 38 |
| Parting slanted panels reveal a subject between layers | AL17 | `parallelogram` shapes + Morph, recipe 44 |

## 4. Kinetic typography

| technique | reels | build |
|---|---|---|
| Word-by-word quote, key word in gold | #62, #19 | `word_by_word` + `==accent==` / `text_gradient gold`, recipe 25 |
| Metallic gold or silver title card | #5, #8 | `text_gradient: "gold"` on a dark slide, `text_shadow` |
| Typewriter kicker | #76 | `typewriter` effect |
| Huge outlined word behind a subject | #89, #139 | big text, `text_alpha` 0.2-0.3 or `text_outline` + `hollow` |
| Fade-to-black beats | #5, #8 | `"transition": {"type": "fade_black"}` |
| Letters fly in and assemble (Scrabble tiles) | #112 | manual: one text box per letter, each `fly_in` with a stagger |
| Lyric-video flashing words | #40, #89 | one word per slide, `advance` 0.4-0.8, `fade_black` |
| Title written by a moving object (mascot, comet), later erased by it | AL1 13K, AL6 | `drift` + `wipe` / `erase`, recipe 37 |
| Glitch title (red/cyan split, slice bars) | AL14, AL13 | `glitch` macro, recipe 40 |
| Setup line shrinks aside, punchline pops, mascot peeks from the bottom | AL1 13K | recipe 48 |
| Concentric hearts or rings beating behind a line of lyrics | AL16 | `echo` macro, recipe 47 |
| Typewriter text with flowers blooming one by one and hearts drifting up | AL4 | `typewriter`; flowers `zoom`/`grow_turn` staggered; `particles` with negative `fall` dy |

## 5. Depth and 3-D

| technique | reels | build |
|---|---|---|
| Subject in front of the title (depth sandwich) | #117, #139 | recipe 22 (`art.py cutout`) |
| Pop-out of a frame or screen | #102, #104, #137 | recipe 22 |
| 3-D diorama stage (painting as floor and wall) | #77 | scene layers with `tilt3d` `lat` 60-70° for the floor |
| Exploded layers that assemble | #110 | named cut-outs spread apart, next slide stacked (Morph) |
| Isometric photo wall | #68 | images with `tilt3d` `{"lat": 300, "lon": 45}` in a diagonal grid |
| Receding wall of panels, colour-pop on the active one | #118 | `tilt3d` lon 335; others `opacity` lower or desaturated copies |
| Page curl → flat / card flips in | #76, #50 | `tilt3d` edge-on → flat, recipe 23 |
| Paper-cut wave layers sliding in | #70 | three `path` `wave_top` layers in tints of one colour, `shadow`, `fly_in` from below, staggered |
| Date digits with a cut-out object between the two rows (one behind, one in front) | AL8 | recipe 22 (`behind`) |
| Faint line-art copy of the subject, large, behind the coloured one | AL4 | line-art PNG at `opacity` 0.15-0.25 |

## 6. Infographics that look designed

| technique | reels | build |
|---|---|---|
| Radial hub with numbered dots on an arc | #78, #22, #116 | centre `circle` + `orbit` (no rotation) or manual dots |
| Overlapping-circle cascade (tints of one colour) | #129, #132 | four `circle` shapes, alpha 0.85, numbers inside |
| Hexagon pinwheel / aperture | #107, #159 | six `round` or `parallelogram` shapes rotated 60° apart around a centre; `spin` once |
| Card fan along an arc | #32 | `round` cards each rotated about a far-below centre (same trick as `orbit`) |
| Folded zig-zag ribbon process | #85 | `path` preset `ribbon` + darker fold triangles |
| Slanted numbered bars agenda | #134 | `parallelogram` shapes, `fly_in` from the right, staggered |
| Pricing / tier cards rising | #150 | `round` cards, `float_up` stagger 0.15 |
| Glossy donut / progress rings | #158 | two `donut` or `block_arc` shapes (track + value), `gradient`, `shadow`; only real values |
| VS comparison wheel | #64 | a circle split by a `cross` of two lines, labels left/right |
| Stat chips and big numbers | #22 | `pill` shapes with text; numbers only from sources |
| Neumorphic tiles | #138 | `round` shapes with a light and a dark `shadow` (two copies) |
| Hub → curved lines → numbered badges → cards (lines draw in) | JR6, TL7 | `branches` macro, recipe 32 |
| Spotlight hole: dark overlay, one card left lit, the hole moves | JR9 | `spotlight` macro, recipe 29 |
| Drawer: panel with numbered tabs slides out; tabs emerge from behind a sidebar | JR7, TL6 403K | recipe 36 |
| Dot grid / waffle ("3 of 10") | TL10 | one text box, rows of ● with `==●●●==` in the accent colour; only real numbers |

## 7. Collage and editorial texture

| technique | reels | build |
|---|---|---|
| Tilted photo collage with white borders / polaroids | #0, #16, #47, #71 | `polaroid` macro, recipe 24 |
| Taped cards, sticky notes, scrapbook | #17, #23 | `round` cards + small rotated `rect` tape |
| Hazard tape across a warning slide | #87 | `hazard_tape` prop |
| Headings on brush strokes or paper banners | #3, #26, #36 | `brush_wipe` scaled small behind a heading, or `banner` / `plaque` shapes |
| Red ribbon / silk swooshes | #16, #63 | `path` preset `swoosh`, heritage kit silk layer |
| News-ticker footer | #81 | a `rect` bar + text with a long `drift` loop to the left |
| Neon city / red alert palette for security | #87, #67 | `cyber` preset or a brand with `danger` red |
| Archive photo in black and white with one colour kept, flag-colour bands, film streaks | AL8 | `art.py tone`, recipe 42 |
| Brick wall, coloured light and caution tape for a lineup | AL10 | photo bg + `tint` + `hazard_tape` prop, recipe 39 |

## 8. Structure, navigation and endings

| technique | reels | build |
|---|---|---|
| Bookend (opening returns at the end) | #0, #28, #37 | reuse the opening elements' names on the last slide |
| Big-number agenda 01-04 / Roman-numeral sections | #30, #82, #114 | text, `display` font 100 pt+, `$accent` |
| Slide counter "03/11", progress dots, tab pills | #29, #49, #11 | deck `chrome`, recipe 28 |
| Back / home buttons, clickable menu | #102 | `link`, recipe 9 |
| End credits roll | #55 | recipe 26 |
| Closing on the hero with a thank-you | #26, #37, #154 | hero image + `display` title, `rise` |
| Quarter wheels in two corners turning slowly | JR10 | `wheel` with `center` on a corner + `spin` loop 30-40 s |
| Gallery / conveyor / comb transitions between colour variants | JR6 | `"transition": {"type": "gallery"}` (also `conveyor`, `comb`, `vortex`, ...) |
| Game-show quiz: start screen, loading bar with a rolling mascot, reaction stickers, colour per question | AL5, AL9 | recipe 45 |
| Rapid montage of many items, 0.3-0.6 s each, ending on one symbol | AL3 | recipe 48 |
| Silhouette flash before a character appears | AL13 | `art.py silhouette`, recipe 47 |

## Not reproducible from here (say so if asked)

- Effects that need a merged custom shape across a whole word (true text
  knockout, Merge Shapes › Fragment): describe the manual PowerPoint steps.
- "20,000 animations" particle storms [#8, #40]: keep particles under ~40 per
  slide; heavier storms belong in a video (`premium-film`) placed on the slide.
- Waving flags, rain streaks and fire [#19, #44, #122]: use a short looping
  video element (recipe 12), labelled as illustration where it depicts events.
- Real brands, real people's portraits and copyrighted characters seen in some
  reels [#98, #102, JR4, TL2, TL10, AL7, AL8, AL9, AL10, AL13, AL14]: never
  reproduce; use generic subjects. A remake of a real product's launch intro
  [AL7] keeps only the generic moves (a letter turning into an icon, pixel
  tiles, rings bursting from a point).
- Lyric videos built on a song's words [AL16]: never put lyrics on slides; the
  kinetic moves work with the person's own lines.
- PowerPoint Slide Zoom with Zoom Background [AL12]: describe the steps; recipe
  46 gets the same camera move with Morph.
- A merged shape built with Merge Shapes (slats unioned into one, a panel with
  bumps): the builder approximates with masks, paths and touching shapes; for the
  true merged shape describe the PowerPoint steps.
- A whole website made in PowerPoint [TL1]: out of scope; a clickable menu
  (recipe 9) covers the navigation idea.
