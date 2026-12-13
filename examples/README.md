# Examples

Nine working decks. Each storyboard expects its art next to it in `art/<preset>/` (and `art/props/`).

```bash
S="$SKILL_DIR/scripts"; mkdir -p work && cd work
cp "$SKILL_DIR"/examples/*.json .
python "$S/art.py" kit --preset ink --out art/ink
python "$S/art.py" kit --preset cyber --out art/cyber
python "$S/art.py" kit --preset edu --out art/edu
python "$S/fonts.py" --all
# the cyber demo plays a short looping video; make a stand-in:
mkdir -p media && ffmpeg -y -loglevel error -f lavfi \
  -i "life=s=480x270:mold=25:r=12:ratio=0.12:death_color=#0B1F3A:life_color=#27E1F5:mold_color=#0F3A5A" \
  -t 6 -vf "scale=960:540:flags=neighbor,format=yuv420p" -c:v libx264 -preset veryfast -crf 28 -an media/feed.mp4
for d in ink cyber edu; do python "$S/build_deck.py" ${d}_demo.json && python "$S/check_deck.py" ${d}_demo.pptx --out check_$d; done
# bilingual showcase (editorial preset + props pack)
python "$S/art.py" kit --preset editorial --out art/editorial
python "$S/art.py" props --out art/props
python "$S/build_deck.py" showcase_demo.json --lang all     # -> showcase_demo_VI.pptx, showcase_demo_EN.pptx
for l in VI EN; do python "$S/check_deck.py" showcase_demo_$l.pptx --out check_show_$l; done
# trick-reel techniques (cyber preset, props pack)
python "$S/build_deck.py" tricks_demo.json && python "$S/check_deck.py" tricks_demo.pptx --out check_tricks
# the newer native effects (edu preset)
python "$S/build_deck.py" effects_demo.json && python "$S/check_deck.py" effects_demo.pptx --out check_fx --morph-map
# Alỏd-reel techniques (cyber preset, props pack + a gray copy of one demo photo)
python "$S/art.py" tone art/props/photo_day.jpg art/props/photo_day_gray.png --mode gray --contrast 1.15 --grain 0.03
python "$S/build_deck.py" alod_demo.json && python "$S/check_deck.py" alod_demo.pptx --out check_alod --morph-map
# John Rey Bastida feed techniques (cyber preset, props pack)
python "$S/build_deck.py" jr_demo.json && python "$S/check_deck.py" jr_demo.pptx --out check_jr --morph-map
# 9Slide-reel techniques (keynote preset, props pack + generated textures, patterns and GIFs)
python "$S/art.py" fx --kind snow --out art/fx/snow.gif
python "$S/art.py" fx --kind coins --out art/fx/coins.gif
python "$S/art.py" texture --kind gold --out art/fx/gold.jpg
python "$S/art.py" texture --kind paper --out art/fx/paper.jpg
python "$S/art.py" pattern --kind memphis --colors C4452E,E3A531,2F7F7A,1F2F4A --bg F2E6CC --out art/fx/memphis.png
python "$S/art.py" mandala --color E9C46A --size 1000 --out art/fx/mandala.png
python "$S/fonts.py" --storyboard nineslide_demo.json
python "$S/build_deck.py" nineslide_demo.json && python "$S/check_deck.py" nineslide_demo.pptx --out check_9s --morph-map --slides 4,13 --fallback Carlito
```

- `ink_demo.json` (8 slides): auto fly-through intro, scroll unroll with a
  letter-by-letter title, clickable menu, dive into the sun as a section divider,
  staggered cards, a click-to-reveal quiz, back-to-menu buttons, a closing slide.
- `cyber_demo.json` (4 slides): pull-back reveal from the grid, a glowing title
  with a spinning HUD ring, "analysing" text that fades out before the cards
  arrive, an autoplay video panel that opens full screen on a click, a pulsing
  link button.
- `edu_demo.json` (4 slides): cover with a spinning sun and drifting clouds,
  zooming rule cards with click-to-emphasise, an A/B/C quiz with feedback per
  answer, a closing slide with pulsing confetti.
- `showcase_demo.json` (18 slides, Vietnamese and English from one file): doors
  bookend (`split`), photo windows that bounce and then close into a full-bleed
  background (`photo_strips`), a rotating photo wheel (`wheel`), a curved dial
  timeline (`orbit`), a rolling odometer (`counter`), a polaroid collage with
  falling petals (`polaroid`, `particles`), a diamond portal (`mask` + `window`),
  a 3-D wall that turns to face the audience (`tilt3d`), a kinetic quote with a
  wandering light (`word_by_word`, `path` effect, `wave_band` path), an ink-brush
  wipe to the closing slide and a QR code (`qr`); page number and progress bar
  through `chrome`; per-language title size.
- `tricks_demo.json` (18 slides, Vietnamese, cyber preset; techniques from the
  John Rey Bastida and Tricks land PowerPoint-trick reels): a before/after hook
  (red ✕ → soft-edge photo melting into black), pointed slats that assemble while
  the title slides in (`photo_strips` `shape pointed` + `offset`), a CCTV
  searchlight sweeping three warning signs (`searchlight`), a hub-and-branch
  process with drawn lines (`branches`, `gallery` transition), a spotlight hole
  moving across four scam-type cards (`spotlight`), a team spotlight with a
  background tint, tabs sliding out from behind a sidebar, a journey timeline
  with a moving mascot, a dot grid made of text rows (`comb` transition), and
  corner wheels turning on the closing slide.
- `effects_demo.json` (5 slides, Vietnamese, edu preset): the newer native
  effects in one place: letter-by-letter and word-by-word titles
  (`letter_rise`, `word_pop`), entrances that bounce, swivel, grow while
  turning and spin in, click-to-play emphasis (`teeter`, `blink` three times,
  `flash_color`), the five motion-path presets (`arc`, `circle_path`, `zigzag`,
  `wave`, `figure8`) playing together, and exits (`swivel_out`, `shrink_turn`).
  A "MỚI" badge morphs between corners across all five slides.
- `alod_demo.json` (18 slides, Vietnamese, cyber preset; techniques from the
  Alỏd reels): a pixel-tile cover that clears diagonally over a glitch title
  (`tiles`, `glitch`), a target-lock reticle hopping across four trace tokens
  and locking on one (`reticle`), the locked token growing into a profile card
  with hazard tape and a red tint, a sliding glass strip of colour over a gray
  photo that widens into the background (`window "slide"`, `art.py tone`),
  parting slanted panels revealing a phone between layers, beating radar rings
  (`echo`), a photo mosaic assembling from the centre (`tiles` with `src`), a
  game-show loading bar and a quiz with dim-and-react feedback per answer, a
  comet that writes the closing title and a second one that erases it
  (`erase`), and a setup-punchline ending with a peeking mascot. check_deck
  reports slide 1 over ~25 objects (the 40-tile cover) and the tokens that fade
  on slide 6: both are meant.

## Retrofit a deck that already exists

```bash
python "$S/retrofit.py" their_deck.pptx -o their_deck_motion.pptx --report retrofit.md
python "$S/check_deck.py" their_deck_motion.pptx --out check_retro --morph-map
```
- `jr_demo.json` (18 slides, Vietnamese, cyber preset; techniques from 42 more
  videos of the John Rey Bastida page): a title in letters filled with the
  photo of a shaded panel (`text_image`), a depth-of-field lineup with a tint per
  role (image `blur`, Morph), meshed gears that spin in turn (`gears`), a fraud
  ring drawn from an indented outline level by level (`tree`), an endless row of
  scam tags (`marquee`), two notebook spreads joined by a page turn (`notebook`,
  `page_curl`), a dart pinwheel that turns one step per slide (`petals`), a
  first-aid kit split into four (`quarters`), a triangle mosaic chevron
  (`tiles` `shape triangle`), a gift box lifted out before a `fracture` reveal
  over a blurred photo extension, a colour pop with grayscale neighbours
  (`grayscale`) and a photo-filled closing title. The renders show the
  photo-filled letters white and skip the page curl and fracture: check those
  slides in PowerPoint.
- `nineslide_demo.json` (13 slides, Vietnamese, keynote preset; techniques from
  the 300 reels of the 9Slide page): a search-bar opener whose glow grows into
  the next slide (`search`), a decode title beside spinning orbits (`decode`,
  `orbits`), a scam conversation that plays message by message (`chat`), a
  jigsaw process row (`puzzle`), a bento grid that reflows with Morph
  (`bento`), capsule bars marked as illustrative figures (`bars`), a clock and
  a pendulum lamp turning about their pivots (`pivot`, `group`, `pendulum`),
  liquid glass on mesh-gradient blobs (`glass`, `hover`), a retro slide with
  paper and Memphis textures, a long-shadow title, sketched outlines and
  circular badge text (`retro` fonts, `texture`, `long_shadow`, `sketch`,
  `text_warp`), a loading ring and bar over a snow GIF (`wheel`, `stretch`,
  `art.py fx`), and a gold-foil thank-you with fireworks, coins, sparkles and a
  turning mandala (`text_texture`, `firework`, `star4` + `twinkle`), and a fake
  domain whose "1" stays under a reticle in any font (`mark`); a master
  watermark on every slide. `check_deck.py ... --slides 4,13 --fallback Carlito`
  shows slides 4 and 13 as PowerPoint draws them without the deck fonts. The renders draw the gold letters white, the long
  shadow flat and the sketched outline smooth: check slides 10 and 12 in
  PowerPoint.
