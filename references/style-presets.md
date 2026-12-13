# Style presets

Set `"preset"` in the storyboard (`ink`, `cyber`, `edu`, `heritage`, `editorial`,
`retro`, `keynote`),
or a `brand` block for a client's look. Colours are used as `"$name"`. All fonts are
SIL OFL Google Fonts with full Vietnamese support and static weights (PowerPoint
handles static fonts reliably; variable fonts can fall back to Calibri).

## ink: Vietnamese ink-wash painting (thủy mặc, cổ trang)

For literature, history, culture and storytelling decks, or any topic told as a
"secret manual" (bí kíp). Calm and elegant.

- Fonts: display `Great Vibes` (script titles only, 80 pt and up, short words),
  heading/body `Taviraj`, label `Be Vietnam Pro` (small caps-style kickers with
  `tracking` 4-8). Alternative display: `Charmonman` (brush feel, has bold).
- Colours: `paper` F3EAD7, `paper_dark` E6D6B8, `ink` 1F2A2E, `ink_soft` 4A5A60,
  `seal` B23A2E (accent), `gold` B8893C, `jade` 3E7A6B, `text` 2A2522,
  `muted` 6B5F55, `card` FBF6EA, `on_accent` FFF7EA.
- Kit layers (depth): paper (0.05), sun (0.12), far mountains (0.25), cloud_a
  (0.35), mist (0.45), mid mountains (0.6), cloud_b (0.7), near mountains with
  pines (1.0), plum branch (1.35). Props: scroll_paper, scroll_rod.
- Cameras: wide `zoom 1`; fly-in `zoom 1.9, y 560`; content `y 300`; sky/section
  `y -420`.
- Layout: ink text on paper; seal-red for numbers, kickers and buttons; cards in
  `card` with a thin seal or `paper_dark` border; one seal stamp per title slide.

## cyber: dark threat-intel look

For security, scam warnings, investigations and briefings for technical audiences.

- Fonts: display/heading/label `Chakra Petch` (bold for titles), body `Be Vietnam Pro`.
- Colours: `bg` 060B18, `bg2` 0B1F3A, `panel` 0D1A30, `card` 0F2140, `line` 1F3B66,
  `cyan` 27E1F5 (accent), `magenta` FF3D8B, `lime` 9DFF5C, `amber` FFB020,
  `danger` FF4D5E, `text` E8F1FF, `muted` 8BA3C7, `on_accent` 04121F.
- Kit layers: bg (0.05), orb_magenta (0.15), orb_cyan (0.2), network (0.4),
  grid floor (0.9), particles (1.2). Prop: hud_ring (spin it slowly behind titles).
- Cameras: boot `zoom 1.7, y 700` → reveal `zoom 1`; content `y 360`; detail `zoom 1.25, y 300`.
- Layout: light text on dark; glow (`glow` radius 8-14, alpha 0.2-0.5) on titles,
  rules and buttons only; cards `card` at alpha 0.86 with a coloured border at
  alpha 0.5, one colour per card for categories.

## edu: bright, friendly education look

For school talks, workshops and young audiences.

- Fonts: display/heading `Mali` (bold), body/label `Be Vietnam Pro`.
- Colours: `sky` CDEBFF, `cream` FFF8EC, `green` 7CC47F, `green_dark` 4E9A55,
  `orange` FF9F43 (accent), `blue` 2E86DE, `pink` FF6B9A, `yellow` FFD43B,
  `purple` 8E6CF0, `good` 2FB36B, `bad` E5484D, `text` 23324A, `muted` 5B6B82,
  `card` FFFFFF, `on_accent` FFFFFF.
- Kit layers: sky gradient (0.05), sun (0.15), cloud_a (0.3), cloud_b (0.35),
  hills_far (0.5), hills_near (1.0), confetti (1.25).
- Cameras: cover `zoom 1`; content `zoom 1.15, y 380`.
- Layout: white cards with a 4 px coloured border, big coloured numbers, pill
  buttons for answers; `zoom` and `fly_in` entrances; spin the sun slowly.

## heritage: lacquer, silk and bronze-drum (cổ phong sang trọng)

For history, culture, ceremonies, tradition and festive decks (Tết, anniversaries,
awards). Warmer and grander than `ink`.

- Fonts: display `Charm` (script-like titles, has bold), heading `Taviraj`, body
  and label `Be Vietnam Pro`.
- Colours: `cream` F7EEDC (background), `paper` EFE2C6, `red` B71C1C (accent),
  `red_dark` 6E0F14, `gold` C8922E, `gold_light` F1CF84, `ink` 2B1A14, `jade`
  2F6B5A, `text` 2B1A14, `muted` 6E5A4A, `card` FFF8EA, `line` E3CFA6,
  `on_accent` FFF4DE.
- Kit layers: paper (0.05), drum (bronze-drum rings, 0.15, opacity 0.35), mist
  (0.4), silk ribbons (0.8), gold dust (1.2). Prop: drum (spin it very slowly).
- Pair with the lacquer doors from `art.py props` for a gate-opening intro, and
  `text_gradient: "gold"` for metallic titles (on `red_dark` or a dark photo).
- Layout: red header pills with cream text, gold thin rules, Roman-numeral
  section titles (`I`, `II`, ...), photos in tilted white frames (`polaroid`).

## editorial: clean magazine / infographic look

For reports, briefings to leadership, product or programme overviews: anything
that should feel modern, airy and data-literate.

- Fonts: display/heading/label `Kanit` (bold for titles, `caps` + `tracking` 4
  for kickers), body `Be Vietnam Pro`.
- Colours: `bg` F7F8FB, `navy` 13294B, `blue` 2563EB (accent), `teal` 14B8A6,
  `amber` F59E0B, `rose` E11D48, `text` 101828, `muted` 5B6475, `card` FFFFFF,
  `line` D9DEE8, `on_accent` FFFFFF.
- Kit layers: soft gradient (0.05), blue blob (0.15), teal blob (0.2), dot grid
  (0.6). Use `"background": "$navy"` for dark section slides in the same deck.
- Layout: big numbered kickers ("KỸ THUẬT 1"), one hero visual per slide (strips,
  wheel, dial, odometer), white cards with soft shadows, a progress bar as chrome.

## retro: vintage poster (cổ điển, hoài niệm)

For a warm, nostalgic intro, a culture or history talk, an anniversary, a
friendly team deck: the 9Slide "intro vintage retro" look [9S69, 9S120, 9S137,
9S288].

- Fonts: display `Alfa Slab One` (heavy slab, titles 80 pt and up), heading
  `Chonburi` (Vietnamese display serif), body `Taviraj`, label `Bungee`
  (caps kickers).
- Colours: `cream` F2E6CC (background), `paper` E8D7B4, `navy` 1F2F4A
  (`shadow`), `red` C4452E (accent), `mustard` E3A531 (accent2), `olive`
  6B7A45, `teal` 2F7F7A, `brown` 5A3A22, `text` 2B2118, `muted` 6E5C45,
  `card` FBF3E2, `line` C9B48C, `on_accent` FFF6E5.
- Texture and type: a full-slide `rect` with `texture` paper (`art.py texture
  --kind paper`), titles with `long_shadow` in `$navy`, `plaque` and `banner`
  labels, a turning `sunburst` behind a badge, a `memphis` or `halftone`
  pattern band. Recipe 74.
- Pair with `Pattaya` (bundled) for a loose brush-script word.

## keynote: Apple-keynote dark (tối giản, sang)

For a launch, a keynote talk, an AI or product story: black, huge clean type,
vivid gradient accents [9S278].

- Fonts: every role `Be Vietnam Pro` (bold for titles; one weight change does
  the hierarchy).
- Colours: `bg` 0A0A0C (background), `bg2` 16161A, `card` 1C1C1E, `line`
  2C2C30, `text` F5F5F7, `muted` 8E8E93, `blue` 0A84FF (accent), `purple`
  BF5AF2 (accent2), `pink` FF375F, `teal` 40C8E0, `orange` FF9F0A, `green`
  30D158, `glass` FFFFFF, `on_accent` FFFFFF.
- Layout: one line of text per slide, lots of black, a gradient ring with
  `glow`, blurred gradient blobs (recipe 72), `glass` cards, `orbits`, the
  search-bar opener (recipe 61). `nineslide_demo` uses it.

## Brand presets (a client's or your organisation's own look)

1. Get the brand's real colours: brand book, website CSS, or the logo. The Canva
   connector only returns a brand kit's id and name, not its colours or fonts, so
   ask for the hex codes or the logo file when that is all there is.
2. `python $S/brand.py logo.png --name acme --mode dark --out work/brand`
   (or `--colors 22B36C,FF5A4E` when the hex codes are known; `--fonts
   "display=Bai Jamjuree,body=Be Vietnam Pro"`). It writes `brand.json`, a
   transparent `logo.png`, `logo_white.png`, `logo_dark.png`, a square `icon.png`
   and `palette.png` with contrast ratios. Read `palette.png` before building.
3. Paste the `brand` block into the storyboard. Colour names: `bg`, `bg2`, `card`,
   `line`, `text`, `muted`, `accent`, `accent2`, `glow`, `on_accent`; the base
   preset's other colours stay available.
4. Recolour the cyber kit to match: `art.py kit --preset cyber --accent 22B36C
   --hot FE5A4E --spark 52EAA0 --bg 0E343C,02121A`. Tech doors: `art.py props
   --accent <accent>`.
5. Put the white logo in the chrome (`"chrome"`) so it sits still on every slide.

## Fonts available (static, Vietnamese-capable, SIL OFL)

| feel | families |
|---|---|
| script / calligraphy | Great Vibes, Charmonman, Charm, Pinyon Script, Lobster, Pacifico |
| serif | Taviraj, Philosopher, Chonburi (display) |
| slab / retro display | Alfa Slab One, Bungee (caps), Pattaya (brush) |
| sans, modern | Be Vietnam Pro, Kanit, Prompt, Sarabun, Mitr, Bai Jamjuree, Barlow |
| condensed / impact | Barlow Condensed, Anton |
| tech | Chakra Petch, Play |
| friendly / hand | Mali, Itim, Patrick Hand |

Set a role with `"fonts": {"display": "Anton"}`; `fonts.py --storyboard
story.json --out deck/fonts` installs exactly the families a storyboard uses
(brand fonts included).

## Adding or changing a preset

Edit `scripts/presets.py`: add colours and font roles under `PRESETS`. A new font
must be a static Google Fonts family with the `vietnamese` subset; add it to
`FONT_FILES` (folder name in github.com/google/fonts/ofl and file names), then run
`fonts.py --family "<Family>"`. For a client brand, map its colours into a copy
of the closest preset, and keep text contrast at 4.5:1 or more.
