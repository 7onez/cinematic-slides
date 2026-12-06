---
name: cinematic-slides
description: Builds cinematic, animated PowerPoint (.pptx) decks with Morph transitions - fly-through intros, gate/door openings, ink and cloud wipes, rotating photo wheels, curved dial timelines, rolling odometer numbers, photos cut into windows, slats and masks, soft-edge photos melting into black, spotlight and searchlight focus, hub-and-branch infographics, team spotlights, drawers and journey timelines, 3-D tilts, polaroid collages, falling petals, kinetic quotes, staggered reveals, click-to-reveal quizzes, clickable menus and embedded video clips - in ink-painting, heritage, editorial, cyber, education or the user's own brand style, in Vietnamese, English or both from one storyboard, plus a 9:16 promo clip. Use when someone asks for an animated, cinematic, Morph or interactive PowerPoint, "slide hiệu ứng", slides like Bí Kíp Slide, Tricks land or John Rey Bastida reels, a deck in their brand kit, or a TikTok/Reels clip of a deck.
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
Needs Python 3 with python-pptx, lxml, pillow, numpy (`pip install python-pptx lxml
pillow numpy`; `qrcode` for QR codes), plus ffmpeg and LibreOffice for checks
and the promo clip.

## Workflow

1. **Brief.** Topic, audience, talk length, style (`ink`, `heritage`, `editorial`,
   `cyber`, `edu`, or a brand), language (default Vietnamese; "both" = one
   bilingual storyboard, two decks), the person's own images or logos,
   interactive parts (quiz, menu) and whether a promo clip is wanted. Ask once,
   only for what is missing; otherwise pick sensible defaults and say which.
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
     (modes: flood, ink, glow, chroma).
   - Hero art (characters, landmarks, props): generate with whatever image tool
     the session has (a connector in Claude, image generation in ChatGPT/Codex),
     one subject per image on a flat background, then cut out.
     Confirm before generating more than 6 images, and say what it cost.
4. **Fonts.** `python $S/fonts.py --storyboard work/storyboard.json --out work/deck/fonts`
   once the storyboard exists (or `--preset ink`). Vietnamese OFL fonts; also
   installs them here so checks render correctly.
5. **Build.** Write `work/storyboard.json` per `references/storyboard-spec.md`
   (macros: `photo_strips`, `wheel`, `orbit`, `counter`, `particles`, `polaroid`,
   `split`, `qr`, `spotlight`, `searchlight`, `branches`; `path` shapes;
   `soft_edge` on photos; arrowheads with `line_end`; `chrome` for page numbers;
   `languages` for two languages), then `python $S/build_deck.py work/storyboard.json -o work/deck/<Name>.pptx`
   (`--lang all` for every language). Fix every text-fit warning (shorten,
   shrink or enlarge the box; boxes need about size × 2.4 px per line plus 15)
   and rebuild.
6. **Check.** `python $S/check_deck.py work/deck/<Name>.pptx --out work/check`
   for each language. It must print OK. Then open `work/check/contact.png` with
   your image-viewing tool and go through the QA list below. Renders show each slide's end state (all animated
   objects visible, Morph not played); LibreOffice draws `tilt3d` flat and text
   outlines filled, so judge those from the XML settings, not the render.
6b. **Film clips (optional).** For effects PowerPoint can't draw (particle
   storms, light, 3-D fly-throughs), place short silent videos with the `video`
   element: H.264 .mp4, yuv420p, 1080p, 30 fps, 5-15 s, muted, seamless loops for
   backgrounds, no words baked in (all text stays PowerPoint text, so one clip
   serves every language). If the session has a video skill (for example a
   Remotion-based film skill), render the clips with it; otherwise build simple
   loops with ffmpeg. Label simulations ("Motion illustration"). Use the clip's
   real layout (gate positions, safe areas) to place labels over it.
7. **Deliver.** Zip the .pptx with its `fonts/` folder and send it. Tell the person:
   install the fonts first (or, on Windows, File › Options › Save › Embed fonts
   before sharing the file); start the slideshow from slide 1 because the intro
   auto-advances; Morph needs PowerPoint 2019 or later.
8. **Promo clip** (when asked). Real motion needs PowerPoint's own export: ask the
   person for File › Export › Create a Video › Full HD (3-5 s per slide), then
   `python $S/promo_clip.py --video deck.mp4 --hook "<hook>" --handle "<your-site-or-handle>" -o promo.mp4`.
   The reels that travel open with 1-2 s of the plain "before" slide (red ✕,
   "Đừng làm thế này"), cut to the cinematic version, and end on a call to
   action; add a "before" slide at the front of the export for that.
   Without that export, render at `--dpi 144` with check_deck.py and run
   `promo_clip.py --renders work/check_hi ...`. Say plainly that this preview has
   no Morph. Suggest adding trending audio in the TikTok or Facebook app itself.

## Running it in Claude and in ChatGPT / Codex

The skill follows the open Agent Skills format (`SKILL.md` + `scripts/` +
`references/`), so the same folder works in both:

- **Claude**: claude.ai (upload the zipped folder as a skill), Claude Code
  (`~/.claude/skills/cinematic-slides/`), or the Claude API skills endpoint.
- **OpenAI**: Codex CLI, IDE extension and the ChatGPT desktop app
  (`~/.agents/skills/cinematic-slides/`, call it with `$cinematic-slides`), or the
  Responses API shell tool. `agents/openai.yaml` sets its name in the ChatGPT app.
- Everywhere: the scripts need a shell with Python; `fonts.py` and `pip` need
  internet (allow it in the sandbox or install beforehand). The schema check in
  `check_deck.py` is optional: set `PML_XSD` to an ECMA-376 `pml.xsd` to turn it on.

## QA list (every deck, every language)

- Text: nothing clipped or overlapping, diacritics intact, the English version
  not wrapping where the Vietnamese did not (use per-language sizes or boxes).
- Contrast: body text 4.5:1 on its background; no text on a busy photo without a
  shade (`rect` black at alpha 0.3-0.45) or a card.
- Morph pairs: check_deck's "named objects shared" count is above 0 on every
  Morph slide; macros keep the same `name` and the same counts on both keyframes
  (`count`, `segments`, `pad`), or pieces fade instead of moving.
- Variety and pacing: one hero visual per slide, intro under 10 s, no slide with
  more than ~25 objects (particles count).
- Covers: `spotlight` and `searchlight` reach past every slide edge on every
  keyframe (no lit corner); keep the hole size or the beam `spread` the same on
  paired slides so Morph slides or turns them instead of reshaping them.
- Facts: every number is sourced or marked as a demo/placeholder.

## Rules that keep the motion working

- **Same `name` on consecutive slides = the same object.** The builder prefixes
  names with `!!` so Morph pairs them by name. Scene layers are named by layer id.
- A Morph slide must share named objects with the slide before it; check_deck
  reports how many are shared per slide.
- Entrance animations play after the Morph; objects with an entrance effect start hidden.
- Use `loop: true` (drift, spin, pulse) only on slides advanced by a click, never
  on auto-advancing intro slides.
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
- `scripts/macros.py`: photo_strips, wheel, orbit, counter, particles, polaroid,
  split, qr, spotlight, searchlight, branches and path presets (expanded by the
  builder)
- `scripts/motion.py`: Morph/transition and animation XML (used by the builder)
- `scripts/art.py`: procedural kits (ink, heritage, editorial, cyber, edu), props,
  camera preview and cut-outs
- `scripts/brand.py`: brand preset, clean logos and an icon from a logo or colours
- `scripts/fonts.py`: fetches and installs preset or storyboard fonts
- `scripts/check_deck.py`: structure, schema and render check
- `scripts/promo_clip.py`: 9:16 promo from a PowerPoint export or from renders
- `scripts/presets.py`: palettes and fonts per style
- `references/`: storyboard spec, technique catalogue (188 reference reels),
  motion recipes, style presets, art prompts
- `examples/`: five working storyboards (ink, cyber, edu, a bilingual showcase,
  and `tricks_demo` with the trick-reel techniques); see `examples/README.md`
