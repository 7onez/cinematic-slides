---
name: cinematic-slides
description: Builds cinematic, animated PowerPoint (.pptx) decks with Morph transitions - fly-through intros, door openings, ink and cloud wipes, photo wheels, dial timelines, photo windows and masks, photo-filled titles, spotlights, searchlights, reticles, pixel, triangle and jigsaw tiles, glitch and decode titles, depth-of-field lineups, gears, org-chart trees, marquees, page turns, pinwheels, infographics, bento grids, chat bubbles, bar charts, orbits, clocks and pendulums, fireworks, search-bar intros, liquid glass, circular badge text, long shadows, GIF overlays, quizzes, menus and video clips - in ink-painting, heritage, editorial, cyber, education, retro, keynote or the user's own brand style, in Vietnamese, English or both, plus a 9:16 promo clip. Use when someone asks for an animated, cinematic, Morph or interactive PowerPoint, "slide hiệu ứng", slides like Bí Kíp Slide, Alỏd, Tricks land, John Rey Bastida or 9Slide reels, a deck in their brand kit, a TikTok/Reels clip of a deck, or to animate an existing deck.
license: MIT
compatibility: Needs a shell with Python 3.9+ (python-pptx, lxml, Pillow, numpy); LibreOffice and ffmpeg for checks and promo clips. Works in Claude (claude.ai, Claude Code, API) and OpenAI Codex / ChatGPT. Morph plays in PowerPoint 2019, 2021 and 365.
---

# Cinematic slides

Makes a real PowerPoint file whose motion plays in PowerPoint itself: Morph
transitions between keyframe slides, entrance/exit/emphasis animations, motion
paths, looping background drift, click triggers and slide links. Everything stays
editable. Morph needs PowerPoint 2019, 2021 or 365 (Windows or Mac); older
versions and Google Slides show a fade instead.

`SKILL_DIR` below means this skill's base directory; `S="$SKILL_DIR/scripts"`.
Needs Python 3 with the python-pptx, lxml, Pillow and numpy packages (and
`qrcode` for QR codes), plus ffmpeg and LibreOffice for checks and the promo
clip. Add any missing package with the environment's own package manager.

## Workflow

1. **Brief.** Topic, audience, talk length, style (`ink`, `heritage`, `editorial`,
   `cyber`, `edu`, `retro`, `keynote`, or a brand), language (default Vietnamese; "both" = one
   bilingual storyboard, two decks), the person's own images or logos,
   interactive parts (quiz, menu) and whether a promo clip is wanted. Ask once,
   only for what is missing; otherwise pick sensible defaults and say which.
   If the person brings a finished .pptx to animate rather than a new deck,
   follow "Animating a deck they already have" below instead.
2. **Storyboard.** One line per slide: what it says and how it moves. Read
   `references/technique-catalog.md` (what top decks do, and which macro or
   recipe builds it) and `references/motion-recipes.md`. Give the deck a story
   frame: a bookend opening that returns at the close, one hero visual per slide
   that moves (wheel, windows, lens, dial, odometer, spotlight, beam), short text
   beside it. Think like the trick reels: build a keyframe, duplicate it, change
   one thing (rotate, move, grow, recolour), let Morph do the motion; keep
   per-object effects for text arriving afterwards. A run of items (people,
   places, steps) keeps one layout and changes photo, title and background tint
   per slide. A
   typical deck: auto-playing intro (2-3 keyframes), title reveal, agenda or
   clickable menu, a section divider per part, content slides, a quiz, a closing
   slide. Vary techniques: no more than two slides in a row with the same one.
   For more than 10 slides, show the storyboard and wait for a yes.
3. **Brand and art.** Read `references/style-presets.md` and `references/art-prompts.md`.
   - Brand: when the person names a brand kit, use its real colours and fonts.
     A brand-kit connector (for example Canva's) may return only a kit's id and
     name, not its colours, so ask for the hex codes or the logo file if nothing
     else has them, then run
     `python $S/brand.py logo.png --name <brand> --out work/brand` and look at
     `palette.png` (style-presets.md, "Brand presets").
   - Base scene for free: `python $S/art.py kit --preset ink --out work/art/ink`
     (also `heritage`, `editorial`, `cyber` with `--accent/--hot/--bg` brand
     colours, `edu`). Check camera framings with
     `python $S/art.py preview work/art/ink/kit.json --zoom 1.6 --y 500 -o cam.png`.
   - Props: `python $S/art.py props --out work/art/props` (tech and lacquer doors,
     brush and cloud wipes, torn sheet, film strip, hazard tape, petal, leaf,
     spark, four demo photos for placeholders).
   - The person's images: cut out with `python $S/art.py cutout in.png out.png --mode flood --trim`
     (modes: flood, ink, glow, chroma). Archive looks: `art.py tone in.jpg
     out.png --mode gray|sepia|duotone|keep` (keep = black and white except one
     colour); a white glowing copy of a cut-out for a silhouette flash:
     `art.py silhouette in.png out.png --glow 24`. Cut-outs from any tool often keep a
     faint, nearly transparent background: invisible on black, a visible box on
     a lit beam, a card or a photo. `python $S/clean_alpha.py out.png` removes
     it (the builder names the files that need it).
   - Hero art (characters, landmarks, props): generate with whatever image tool
     the session has (a connector in Claude, image generation in ChatGPT/Codex),
     one subject per image on a flat background, then cut out.
     Confirm before generating more than 6 images, and say what it cost.
   - Made here without an image model (art-prompts.md, "Made here"): looping
     transparent GIF overlays `art.py fx --kind snow` (rain, leaves, petals,
     confetti, hearts, sparkle, coins, fireworks, lightning, bubbles), a
     character GIF from poses `art.py gif pose_*.png --pingpong`, seamless
     `art.py pattern --kind memphis` (dots, halftone, stripes, ...) and
     `art.py texture --kind gold` (silver, marble, paper, kraft, linen, grain)
     tiles for `texture` and `text_texture`, `art.py double` (double exposure)
     and `art.py mandala`.
4. **Fonts.** `python $S/fonts.py --storyboard work/storyboard.json --out work/deck/fonts`
   once the storyboard exists (or `--preset ink`): the preset's fonts plus any
   family the storyboard names on an element. Vietnamese OFL fonts; also
   installs them here so checks render correctly.
5. **Build.** Write `work/storyboard.json` per `references/storyboard-spec.md`
   (macros: `photo_strips`, `wheel`, `orbit`, `counter`, `particles`, `polaroid`,
   `split`, `qr`, `spotlight`, `searchlight`, `branches`, `tiles` (also
   triangle mosaics in a `region`), `reticle`, `glitch`, `echo`, `gears`,
   `tree`, `marquee`, `notebook`, `petals`, `quarters`, and from the 9Slide
   reels `search` (search-bar opener), `chat`, `puzzle` (jigsaw), `bento`,
   `bars`, `orbits`, `decode`, `glass`, `firework`, `mark` (a ring, reticle or
   underline pinned to characters, in any font); `path` shapes and presets
   such as `sunburst`; `group` elements; `pivot` (clock hands, pendulums,
   limbs turn about a point); `text_warp` (text on a circle or an arch),
   `long_shadow`, `sketch` outlines, tiled `texture` / `text_texture` fills
   and shared-window `photo` fills; a deck `master` for a watermark;
   `soft_edge`, `blur`, `grayscale` and `brightness` on photos; photo-filled
   letters with `text_image`; `line_gradient`; arrowheads with `line_end`;
   `chrome` for page numbers; transitions incl. `page_curl` and `fracture`;
   `languages` for two languages; effects such as `bounce`, `swivel`,
   `grow_turn`, `letter_rise`, `teeter`, `blink`, `flash_color`, `erase`,
   `wheel` (a ring drawing itself clockwise), `stretch`, `swing`, `pendulum`,
   `hover`, `twinkle` and the motion
   paths `arc`, `circle_path`, `zigzag`, `wave`, `figure8` are in the spec's
   Animations table), then `python $S/build_deck.py work/storyboard.json -o work/deck/<Name>.pptx`
   (`--lang all` for every language). Fix every warning and rebuild. The
   builder measures text with the real fonts (bullet indents included; lines
   are about size × 2.4 px apart, more for fonts with tall diacritics: Be
   Vietnam Pro 2.55, Chakra Petch 2.6) and warns when text runs past the card
   it sits on or into the text laid out under it, when a `searchlight` beam lights only part of a cut-out figure
   under it, and when a cut-out has a faint box around it. It then lists
   paragraphs that end on a one-word line: reword those in titles, headers,
   labels and chips (a Vietnamese word split from its pair, such as "phân /
   loại", reads badly); body text may keep them.
6. **Check.** `python $S/check_deck.py work/deck/<Name>.pptx --out work/check --slides <every new or changed slide, e.g. 1-3,22-23>`
   for each language. It must print OK. Fix every WARNING too, or say why it is
   meant: read `work/check/morph_map.md`, which lists for each Morph slide what
   moves, what fades out and what fades in, and flags entrances on objects that
   should glide, loops on auto-advancing slides, macro pieces whose count changes
   between keyframes, duplicate `!!` names and slides over ~25 objects. Then
   open `work/check/contact.png` with
   your image-viewing tool and go through the QA list below. The contact sheet is
   too small to show text running past a card, a one-word last line, a figure
   half outside a beam or a faint box around a cut-out, so also open every
   render in `work/check/zoom/` (the `--slides` list, at 110 dpi) before saying
   the deck is done; "no warnings" from the builder is not enough on its own.
   Renders show each slide's end state: entrances shown, Morph not played,
   and objects whose last effect is an exit (typing dots, scramble frames,
   tiles that clear, a caption that leaves) hidden; `--show-exits` draws them.
   LibreOffice draws `tilt3d` and `long_shadow` flat, `sketch` outlines
   smooth, text outlines filled and photo- or texture-filled text
   (`text_image`, `text_texture`) white, and plays
   `page_curl`, `fracture` and the other PowerPoint 2013+ transitions as
   nothing, so judge those from the XML settings and check_deck's notes, not
   the render. On a slide where something is aimed at text (a ring or reticle
   on a character, a scan bar to the end of a URL) or text sits in a tight shape
   (jigsaw pieces, chips, badges), add `--fallback Carlito`: `work/check/fallback/`
   then shows those slides as PowerPoint draws them on a computer without the
   deck fonts (Calibri widths). Every mark must still sit on its characters and
   every label inside its shape.
6b. **Film clips (optional).** For effects PowerPoint can't draw (particle
   storms, light, 3-D fly-throughs), place short silent videos with the `video`
   element: H.264 .mp4, yuv420p, 1080p, 30 fps, 5-15 s, muted, seamless loops for
   backgrounds, no words baked in (all text stays PowerPoint text, so one clip
   serves every language). If the session has a video skill (for example a
   Remotion-based film skill), render the clips with it; otherwise build simple
   loops with ffmpeg. Label simulations ("Motion illustration"). Use the clip's
   real layout (gate positions, safe areas) to place labels over it.
   A demo clip over the whole slide (a screen recording, a deepfake demo) shows
   only the part the slide is about: look at a frame sheet, trim it with ffmpeg
   and use its first frame as the poster. Its title is a lower third that leaves
   after about 3 s, never a band over the top of the video (motion-recipes.md,
   recipe 12). A clip smaller than about 1600 × 900 px (a phone recording beside
   the bullets, a quiz clip) is hard to see: the builder gives it a full-screen
   view by default, opened by a click after the slide's own effects and closed
   by the next (`fullscreen`, `caption` in the spec). Set `fullscreen: false`
   only on decorative loops.
7. **Deliver.** Zip the .pptx with its `fonts/` folder and send it. Tell the person:
   install the fonts first, on their own computer and on the one that will
   present (a venue's or organiser's machine), then turn on embedding before
   sending the file on (Windows: File › Options › Save › Embed fonts in the
   file; Mac: PowerPoint › Preferences › Save). If a screenshot they send shows
   a different typeface from the renders, the fonts are not installed there.
   Also tell them: start the slideshow from slide 1 because the intro
   auto-advances; Morph needs PowerPoint 2019 or later. For a deck that matters
   (a keynote, a client) and a person on Windows, also send
   `scripts/powerpoint_check.ps1` and `work/check/manifest.json` and ask them to
   run, in that folder: `powershell -ExecutionPolicy Bypass -File
   powerpoint_check.ps1 -Deck <Name>.pptx -Manifest manifest.json`. It opens the
   deck in their own PowerPoint, fails if PowerPoint would ask to repair it, and
   confirms every transition, auto-advance and effect loaded.
   When it fits, add the 9Slide delivery tips (motion-recipes.md, recipe 92):
   present from Presenter View (Alt+F5 on Windows, Option+Return on a Mac);
   turn on File › Options › Advanced › "Do not compress images in file"; if
   Morph stutters on the presenting laptop, set PowerPoint to the
   high-performance GPU (Windows Settings › System › Display › Graphics).
8. **Promo clip** (when asked). Real motion needs PowerPoint's own export. On
   Windows the same script makes it: add `-Video <Name>.mp4` to that command
   (1080p, 30 fps, 4 s for slides without their own timing; `-SecondsPerSlide`
   changes that). On a Mac, ask for File › Export › Create a Video › Full HD
   (3-5 s per slide). Then
   `python $S/promo_clip.py --video deck.mp4 --hook "<hook>" --handle "<your-site-or-handle>" -o promo.mp4`.
   The reels that travel open with 1-2 s of the plain "before" slide (red ✕,
   "Đừng làm thế này"), cut to the cinematic version, and end on a call to
   action; add a "before" slide at the front of the export for that.
   A how-it's-made reel (the tutorial format of the Alỏd page) shows the
   result for 3-5 s, then the PowerPoint steps with one short caption each
   ("Nhân bản slide", "Ctrl + D tạo lớp 2"); offer the captions as a list the
   person can record against.
   Without that export, render at `--dpi 144` with check_deck.py and run
   `promo_clip.py --renders work/check_hi ...`. Say plainly that this preview has
   no Morph. Suggest adding trending audio in the TikTok or Facebook app itself.

## Running it in Claude and in ChatGPT / Codex

The skill follows the open Agent Skills format (`SKILL.md` + `scripts/` +
`references/`), so the same folder works in both:

- **Claude**: claude.ai (upload the zipped folder as a skill), Claude Code
  (`~/.claude/skills/cinematic-slides/`), or the Claude API skills endpoint.
- **OpenAI**: the Cinematic Slides plugin in ChatGPT (web, desktop and phone, in
  Chat or Work, picked with an @ mention), Codex CLI and IDE extension
  (`~/.agents/skills/cinematic-slides/`, call it with `$cinematic-slides`), or the
  Responses API shell tool. `agents/openai.yaml` sets its name in ChatGPT and Codex.
- Everywhere: the scripts need a shell with Python; `fonts.py` and `pip` need
  internet (allow it in the sandbox or install beforehand). The schema check in
  `check_deck.py` is optional: pass `--xsd` with the path of an ECMA-376 `pml.xsd` to turn it on.
- In ChatGPT on the web or phone the scripts run in a cloud container, not on the
  person's computer. If `pip` or the font download is blocked, ask them to turn on
  Settings › Data controls › Work network access › Allow public internet access
  (a workspace admin may control it). Check `soffice` and `ffmpeg` with `which`
  first: if LibreOffice is missing and can't be installed, run `check_deck.py`
  with `--no-render`, say plainly that the render check was skipped, and ask them
  to look at every slide in PowerPoint before presenting.
- `scripts/powerpoint_check.ps1` runs on the person's own Windows PC with
  PowerPoint installed, not in the agent's sandbox: give them the command.

## Animating a deck they already have

1. Work on a copy: `python $S/retrofit.py in.pptx -o work/deck/<Name>_motion.pptx --report work/retrofit.md`.
   It pairs the same picture, title, text or shape (or same-named shapes from
   Duplicate Slide) across neighbouring slides and names them `!!` so Morph moves
   them, puts Morph on slides that share something, and gives objects that
   arrive fresh a staggered entrance (title wipe, text rise, photo fade) that
   plays by itself after the slide arrives. Slides that already have animations
   keep them, objects already named `!!` stay as designed, and backgrounds,
   footers and slide numbers stay still. Options: `--on-click` (the presenter
   clicks each entrance in), `--effect rise` (one entrance for everything),
   `--morph all|none`, `--keep-transitions`, `--replace-animations`.
2. Run check_deck with `--morph-map`, open the contact sheet and the morph map,
   and tell the person in plain words what now glides and which slides got
   entrances.
3. Where Morph should do more than the pairing can see (a photo that should grow
   into the background, a title that should fly to a corner), change that
   object's position or size on the later slide with python-pptx, keeping its
   `!!` name, or rebuild that stretch from a storyboard.
4. Videos: run `fix_video_timing.py` when check_deck warns about effects
   waiting behind a clip, and `video_fullscreen.py` when a clip is too small to
   see from the room (it fixes the timing of the slides it touches too).
Keep their wording, layout and brand; the deck stays theirs.

## QA list (every deck, every language)

- Text: nothing clipped or overlapping, diacritics intact, the English version
  not wrapping where the Vietnamese did not (use per-language sizes or boxes).
- Contrast: body text 4.5:1 on its background; no text on a busy photo without a
  shade (`rect` black at alpha 0.3-0.45) or a card.
- Morph pairs: the morph map shows objects moving on every Morph slide and no
  WARNING is left unexplained; macros keep the same `name` and the same counts on
  both keyframes (`count`, `segments`, `pad`), or pieces fade instead of moving.
- Variety and pacing: one hero visual per slide, intro under 10 s, no slide with
  more than ~25 objects (particles count).
- Covers: `spotlight` and `searchlight` reach past every slide edge on every
  keyframe (no lit corner); keep the hole size or the beam `spread` the same on
  paired slides so Morph slides or turns them instead of reshaping them.
- Beams: every cut-out figure under a `searchlight` is lit whole or left dark
  on every keyframe, never cut by the beam's edge (the builder warns with the
  share lit). A low apex beside the figures cuts them diagonally; put the apex
  high above them (y about -350), widen the `spread` (30-40) and aim at each
  figure's centre, keeping figures about 500 px apart so the beam lights one
  at a time.
- Cut-outs: no faint box around a figure on a lit, coloured or photo area
  (`clean_alpha.py`).
- Text: nothing runs past its card or touches its border; no one-word last
  line in a title, header, label or chip; the boxes in one row break their
  titles into the same number of lines.
- Videos: a full-screen clip shows only the part the slide is about, its
  title is a lower third that leaves after about 3 s, every clip the room must
  watch is either full screen or has a full-screen view, and check_deck reports
  no "After Previous" effect waiting behind a video.
- Photo-filled text and preset transitions: the renders cannot show them, so
  tell the person which slides use `text_image`, `page_curl`, `fracture` and the
  like, and ask them to look at those slides in PowerPoint (2013 or later for
  the transitions; older versions fade). Photo-filled letters need a heavy font
  and a photo with contrast against the slide behind them.
- Depth of field: blurred items stay behind and smaller than the sharp one;
  never blur text or the item the slide is about.
- Facts: every number is sourced or marked as a demo/placeholder.
- Missing fonts: a ring, reticle, underline or scan bar aimed at characters
  uses `mark` (recipe 93), never a position measured inside one text box, and
  the `--fallback Carlito` renders show it on its characters; jigsaw labels stay
  clear of the knobs there too. Screenshots in Calibri from the person mean the
  fonts are not installed on that computer: remind them (step 7).
- Design rules from the 9Slide reels [9S105, 9S112, 9S129, 9S136, 9S142,
  9S187, 9S261]: two font families at most, a clear size step between title and
  body, body text left-aligned (never justified), line spacing 1.1-1.3 and no
  more than about 12 words a line; colours from the palette only, no pair
  without contrast, red kept for danger, gradients between neighbouring hues
  (not red to blue through grey); text on a photo gets one of a shade, a soft
  dark fade, a card, a glow or a shadow; a play triangle or arrow inside a
  circle is nudged toward its point (optical centre); pictures never stretched
  (`fit: "cover"`); one illustration style per deck; align to a grid and leave
  space.

## Rules that keep the motion working

- **Same `name` on consecutive slides = the same object.** The builder prefixes
  names with `!!` so Morph pairs them by name. Scene layers are named by layer id.
- A Morph slide must share named objects with the slide before it; check_deck
  reports how many are shared per slide.
- Entrance animations play after the Morph; objects with an entrance effect start hidden.
- Use `loop: true` (drift, spin, pulse) only on slides advanced by a click, never
  on auto-advancing intro slides.
- A video's play cue lasts the whole clip, and PowerPoint times "After Previous"
  from the end of the step before. The builder therefore writes every effect on a
  slide that plays a video as "With Previous" with a delay from the slide's start.
  check_deck warns when an older or hand-edited deck still has an "After
  Previous" effect behind a video; `fix_video_timing.py` rewrites those.
- Keep each slide under about 25 objects and layer images at 2600 px or less.
- Pacing: Morph 1.5-3 s, entrances 0.4-0.8 s, stagger 0.15-0.25 s, whole intro under 10 s.

## Content rules

- All words are PowerPoint text (editable, correct diacritics), never baked into images.
- No invented statistics, quotes or case numbers. Use the person's sourced figures,
  or keep claims qualitative and mark placeholders like `[số liệu]`.
- No real people's likenesses, copyrighted characters, mascots or real brand logos
  in generated art; use generic names in examples ("Ngân hàng X"). Learn from
  reference decks' techniques; never copy their templates or artwork.
- Write organisation and product names exactly as the brand writes them.

## Files

- `scripts/build_deck.py`: storyboard JSON → .pptx (parallax camera, languages,
  brand, chrome, masks and windows, 3-D tilt, freeform paths, text-fit warnings)
- `scripts/clean_alpha.py`: removes the faint, nearly transparent background
  that cut-outs keep, which shows as a box on a beam, card or photo
- `scripts/macros.py`: photo_strips, wheel, orbit, counter, particles, polaroid,
  split, qr, spotlight, searchlight, branches, tiles, reticle, glitch, echo,
  gears, tree, marquee, notebook, petals, quarters, search, chat, puzzle, bento,
  bars, orbits, decode, glass, firework and path presets (expanded by the
  builder)
- `scripts/motion.py`: Morph/transition and animation XML: 36 native effects
  (entrance, exit, emphasis, motion paths) plus aliases (used by the builder)
- `scripts/retrofit.py`: adds Morph pairs and staggered entrances to an
  existing .pptx
- `scripts/fix_video_timing.py`: in an existing .pptx, turns effects that wait
  behind a video ("After Previous" after its play cue) into "With Previous" with
  the same start times
- `scripts/video_fullscreen.py`: in an existing .pptx, gives every small clip a
  full-screen view (click to open, click to close), with optional captions
- `scripts/art.py`: procedural kits (ink, heritage, editorial, cyber, edu), props,
  camera preview, cut-outs, tone (gray, sepia, duotone, one colour kept) and
  silhouettes; with `scripts/fx.py`: looping GIF overlays, GIFs from frames,
  seamless patterns and textures, double exposure and mandalas
- `scripts/brand.py`: brand preset, clean logos and an icon from a logo or colours
- `scripts/fonts.py`: fetches and installs preset or storyboard fonts
- `scripts/check_deck.py`: structure, schema, Morph-map audit (also effects
  waiting behind a video) and end-state render check; writes `morph_map.md`
  and `manifest.json`
- `scripts/powerpoint_check.ps1`: Windows + PowerPoint: opens the deck in real
  PowerPoint, compares what loaded with `manifest.json`, exports the MP4 and PDF
- `scripts/promo_clip.py`: 9:16 promo from a PowerPoint export or from renders
- `scripts/presets.py`: palettes and fonts per style
- `references/`: storyboard spec, technique catalogue (548 reference reels),
  motion recipes, style presets, art prompts
- `examples/`: nine working storyboards (ink, cyber, edu, a bilingual showcase,
  `tricks_demo` with the trick-reel techniques, `effects_demo` with the newer
  native effects, `alod_demo` with tiles, reticle, glitch, echo, the sliding
  strip, parting panels, a game-show quiz and a led-wipe ending, and `jr_demo`
  with photo-filled titles, a depth-of-field lineup, gears, a tree, a marquee,
  notebook page turns, a dart pinwheel, a split-icon kit, a triangle mosaic, a
  fracture reveal and a colour pop, and `nineslide_demo` with a search-bar
  opener, a decode title with orbits, a scam chat, a jigsaw process row, a
  bento grid that reflows, growing bars, a clock and a pendulum lamp, liquid
  glass, a retro slide with circular badge text, a loading ring over a snow
  GIF, and a gold-foil thank-you with fireworks and a mandala); see
  `examples/README.md`
