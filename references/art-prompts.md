# Artwork: AI images and the person's own images

Scenes are stacks of separate transparent layers, so the camera can move through
them. The procedural kits (`art.py kit`) give a full base scene for free. Add
hero images on top: a character, a landmark, an object that carries the topic.

## Which tool

Use whatever image generator this session has; check before promising one:
- Composio: search its tools for "generate image" (Gemini/Imagen or GPT Image
  models, billed to the person's Composio wallet).
- Canva: `generate-image`, and `remove-background` for difficult cut-outs.
- Gamma: `generate_image`.
Confirm before generating more than 6 images, then say what the run cost.

## Rules for every prompt

- One subject per image, on a **flat plain background** (white for ink and edu,
  pure black for glows, #00FF00 when the subject itself is white).
- **No text, letters, numbers, logos or watermarks** in the image: all words go
  in PowerPoint. Add "no text, no lettering, no watermark" to every prompt.
- Ask for 16:9 or 3:2 and at least 1536 px wide for backgrounds; square for props.
- Keep one style suffix for the whole deck (below) so images match.
- Never: real people's faces or likenesses, copyrighted characters or mascots,
  real brands' logos or products, imitation of a named living artist, or a copy of
  a reference deck's artwork. Generic, original subjects only.

## Style suffixes

- ink: "traditional Vietnamese ink-wash painting (thủy mặc) style, soft grey-blue
  ink washes, delicate brush strokes, muted colours with a touch of vermilion red,
  plenty of empty space"
- cyber: "dark futuristic digital illustration, neon cyan and magenta glow,
  clean vector-like shapes, high contrast"
- edu: "flat vector illustration for children, rounded friendly shapes, bright
  pastel palette, soft shading"
- retro: "vintage 1970s poster illustration, limited palette of navy, brick red,
  mustard and olive on cream paper, subtle halftone grain, flat shapes"
- keynote: "abstract 3D render of smooth glossy gradient shapes, vivid blue,
  purple and pink light on pure black, soft glow, minimal"

## Templates (English prompts work best; keep Vietnamese names as nouns)

| need | prompt (+ style suffix + "no text") | cut-out |
|---|---|---|
| character | "full-body [character, e.g. a young scholar in áo dài holding a scroll], facing slightly left, isolated on a plain white background, no ground shadow" | `--mode flood --trim` |
| landmark | "[a small mountain temple with curved roofs] seen from a distance, isolated on a plain white background" | `--mode flood --trim` (or `ink` for monochrome brushwork) |
| ink mountains | "distant misty mountain ridges, monochrome ink wash on plain white paper, wide panoramic" | `--mode ink` |
| prop | "[an old paper lantern / a bamboo scroll / a padlock with a shield], centred, isolated on a plain white background" | `--mode flood --trim` |
| neon object | "[a glowing shield icon / a phone with a warning symbol] made of neon light lines, on a pure black background" | `--mode glow --trim` |
| white object | "[a white cloud / a white envelope] on a pure #00FF00 green background" | `--mode chroma --key 00ff00 --trim` |
| full background plate | "[a calm river valley at dawn], wide 16:9 landscape, empty sky in the upper half for text" | none; use as an opaque layer with depth 0.05 |

## Made here, no image model needed

`art.py` draws these itself (seamless or looping, transparent where it helps):

| need | command | recipe |
|---|---|---|
| weather and party overlays (snow, rain, leaves, petals, confetti, hearts, sparkle, coins, fireworks, lightning, bubbles) | `art.py fx --kind snow --out art/fx/snow.gif` | 77 |
| a looping character from 2-6 poses | `art.py gif pose_*.png --fps 6 --pingpong --out art/fx/wave.gif` | 77 |
| seamless pattern tiles (dots, halftone, grid, stripes, checker, waves, zigzag, plus, memphis) | `art.py pattern --kind memphis --colors C4452E,E3A531,2F7F7A --bg F2E6CC --out art/fx/memphis.png` | 74, 76 |
| textures (gold, silver, rose_gold, marble, paper, kraft, linen, grain) | `art.py texture --kind gold --out art/fx/gold.jpg` | 76 |
| double exposure (a cut-out filled with a landscape) | `art.py double portrait.png forest.jpg --out art/double.png` | 78 |
| mandala ornament | `art.py mandala --color E9C46A --out art/fx/mandala.png` | 79 |

GIFs keep 1-bit transparency (hard edges), so they read best as small bright
particles over a darker scene. The default 960 × 540, stretched over the slide,
is 150-400 KB a loop; full HD is about four times that for little gain.

## Placing generated images

1. Cut out, then check the result on the deck's background colour
   (`art.py preview` with a temporary kit, or build one slide and render it).
2. Add it as a scene layer (`scenes.<name>.layers` with a `depth`) when it should
   take part in camera moves, or as an `image` element when it is slide content.
3. Give it a `name` and reuse the name on the next slide for Morph moves
   (enter from off-slide, grow, slide into a corner).

## The person's own images

Photos of events, screenshots, logos: use as given (no cut-out) inside a framed
card, or cut out with `--mode flood` when the background is plain. Screenshots of
scam messages or sites: blur personal data before use.
