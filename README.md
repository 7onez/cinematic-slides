<div align="center">

# Cinematic Slides

**Describe your talk. Get a cinematic, animated PowerPoint.**

An open-source AI skill for **Claude** and **ChatGPT / Codex** that builds real, editable `.pptx` decks
with Morph transitions, motion and video clips, in Vietnamese, English or both.

[![Works in Claude](https://img.shields.io/badge/works%20in-Claude-D97757)](#install)
[![Works in ChatGPT / Codex](https://img.shields.io/badge/works%20in-ChatGPT%20%2F%20Codex-10A37F)](#install)
[![PowerPoint Morph](https://img.shields.io/badge/PowerPoint-Morph-B7472A)](#good-to-know)
[![Vietnamese + English](https://img.shields.io/badge/Ti%E1%BA%BFng%20Vi%E1%BB%87t%20%2B%20English-bilingual-22B36C)](#try-it)
[![Agent Skills](https://img.shields.io/badge/format-Agent%20Skills-5A5A5A)](https://agentskills.io)
[![MIT licence](https://img.shields.io/badge/licence-MIT-blue)](LICENSE)

[![A 29-slide cinematic deck made with Cinematic Slides, playing in PowerPoint](docs/intro.webp)](https://github.com/7onez/cinematic-slides/raw/media/intro.mp4)

<sub>A real deck made with this skill, playing in PowerPoint. <a href="https://github.com/7onez/cinematic-slides/raw/media/intro.mp4">Watch the full-quality video</a>.</sub>

</div>

---

## What it does

- **You describe the talk** (topic, audience, length, style) in Claude or ChatGPT.
- **It plans the story**: one line per slide, saying what the slide shows and how it moves.
- **It builds a real PowerPoint file**: every word stays editable, and the animation plays in PowerPoint itself (no video export, no plug-ins).
- **It checks its own work**: every slide is rendered and inspected (also as PowerPoint shows it on a computer without the deck fonts), and a Morph map lists what glides, what fades and which mistakes would quietly break the motion. The builder measures text with the real fonts and flags text that runs past its card or into the text below it, searchlight beams that cut a figure in half, cut-outs with a faint box around them, and titles that end on a single word.
- **Already have a deck?** It can add Morph and staggered entrances to your existing `.pptx` without touching your wording or layout.

> **Tiếng Việt:** Tạo slide hiệu ứng bằng AI: Morph, mở cửa, số chạy, bánh xe ảnh, dòng thời gian vòng cung, lật trang… ra file PowerPoint thật, sửa được, tiếng Việt và tiếng Anh từ một kịch bản.

## How it works

| 1. Ask | 2. Approve the storyboard | 3. Present |
|---|---|---|
| *"Make a 15-minute cinematic deck about our organisation, in our brand colours, Vietnamese and English."* | The skill shows a slide-by-slide plan: the opening, chapters, the moving hero visual on each slide, and the closing. Say yes or ask for changes. | You get `Deck_VI.pptx`, `Deck_EN.pptx` and a `fonts/` folder. Install the fonts, open the deck in PowerPoint and press **F5**. |

## Install

Pick the app you use. Every option uses the same folder.

| App | How to install |
|---|---|
| **Claude** (claude.ai, desktop, mobile) | Download [`cinematic-slides.zip`](#make-the-zip), then go to **Customize › Skills**, click **+ › Create skill › Upload a skill**. Code execution must be turned on. |
| **Claude Code** (plugin) | `/plugin install cinematic-slides --marketplace 7onez/cinematic-slides` (one step on Claude Code 2.1.275 or later). On older versions: `/plugin marketplace add 7onez/cinematic-slides`, then `/plugin install cinematic-slides@cinematic-slides`. |
| **Claude Code** (plain skill) | `git clone https://github.com/7onez/cinematic-slides ~/.claude/skills/cinematic-slides` |
| **OpenAI Codex** (CLI, IDE extension) | `git clone https://github.com/7onez/cinematic-slides ~/.agents/skills/cinematic-slides`, then type `$cinematic-slides` or run `/skills`. Or install it as a plugin: `codex plugin marketplace add 7onez/cinematic-slides`, then `/plugins`. |
| **ChatGPT desktop app** (Mac, Windows) | Add this repo as a plugin marketplace with the Codex CLI: `codex plugin marketplace add 7onez/cinematic-slides`. Restart the app, open **Plugins**, choose the **Cinematic Slides** marketplace and install. In a chat, pick it with **@Cinematic Slides**. |
| **ChatGPT** (web, phone) | Not in the public Plugins directory yet. A workspace admin can add it now: **Admin › Plugins › Add › Import marketplace**, source `https://github.com/7onez/cinematic-slides`. Members then install it from **Plugins** and pick it with **@Cinematic Slides** in Chat or Work. |

<details>
<summary><b>Using the API (Claude or OpenAI)</b></summary>

- **Claude API:** upload the zip through the Skills API (`/v1/skills`) and use it with the code execution tool.
- **OpenAI Responses API:**
  ```bash
  curl -X POST https://api.openai.com/v1/skills \
    -H "Authorization: Bearer YOUR_API_KEY" \
    -F files=@cinematic-slides.zip
  ```
  Then attach the returned skill id under `tools[].environment.skills` of the shell tool.

The `.claude-plugin/` folder makes the repo a Claude Code plugin and marketplace. `.agents/plugins/` (a marketplace and the `cinematic-slides` plugin) does the same for ChatGPT and Codex.
</details>

### Make the zip

The zip must have the `cinematic-slides/` folder at its root:

```bash
git clone https://github.com/7onez/cinematic-slides
cd cinematic-slides
git archive --prefix=cinematic-slides/ -o ../cinematic-slides.zip HEAD SKILL.md LICENSE scripts references examples agents
```

## Try it

Just ask, in either language:

> Make a 10-minute cinematic deck about phishing for high-school students, education style, in Vietnamese and English, with a quiz at the end.

> Làm slide hiệu ứng Morph 15 phút giới thiệu tổ chức của tôi theo brand kit (logo đính kèm), có cửa mở đầu, số chạy và dòng thời gian.

> Turn my report (attached) into a 12-slide editorial deck with rolling numbers and a timeline. Add a 9:16 promo clip for TikTok.

## What's in the toolbox

| Openings | Numbers and time | Photos and depth | Structure |
|---|---|---|---|
| Fly-through camera over a layered scene | Rolling odometer numbers | Photos cut into strips, slats, windows | Page-flip chapter dividers |
| Gate / doors that open and close the deck | Curved dial timeline | Soft-edge photo melting into black | Clickable menu and back buttons |
| Ink, cloud, petal and torn-paper wipes | Rotating wheel and half-dial | Lens and portal that grow to full screen | Click-to-reveal quiz |
| Kinetic quotes, word by word | Hub-and-branch infographic | 3-D tilt walls, polaroid collage | Logo, page numbers, progress bar |
| Searchlight and spotlight focus | Scrolling ticker band | Embedded video loops | QR code, credits roll |
| Letter-by-letter and word-pop titles | Bounce, swivel, grow-and-turn, spinner | Teeter, blink, colour flash | Arc, circle, zigzag, wave, figure-8 paths |
| Pixel-tile cover and glitch titles | Target-lock reticle, echo rings | Sliding glass strip, parting panels, tile mosaic | Game-show quiz, a comet that writes and erases the closing title |
| Titles in letters filled with a photo | Gears that drive each other, org-chart tree from an outline | Depth-of-field lineup (blur), colour pop, triangle mosaic | Notebook page turn, endless marquee, fracture reveal, dart pinwheel, split-icon kit |
| Search-bar opener, staircase tile cover, decode titles | Growing bar charts, clocks and pendulums turning about a pivot, loading ring | Jigsaw puzzles and photo hexagons, liquid glass on gradient blobs, double exposure | Chat bubbles, bento grid that reflows, orbits, fireworks, master watermark |
| Text on a circle, long shadows, sketched outlines | Hover, swing, pendulum and twinkle loops | Gold-foil and pattern fills, snow, rain and confetti GIF overlays | Picture-guessing game, a reticle that locks onto the one fake character of a domain (and stays on it without the fonts) |

**Styles:** `ink` (Vietnamese ink-wash), `heritage` (lacquer, silk, bronze drum), `editorial` (clean magazine), `cyber` (dark threat-intel), `edu` (bright, for schools), `retro` (vintage poster), `keynote` (dark, vivid gradients), or **your own brand** from a logo or hex codes.

The full catalogue, with what popular "slide hiệu ứng" and PowerPoint-trick reels do and how each effect is built here, is in [`references/technique-catalog.md`](references/technique-catalog.md).

![Nine slides from a deck built with Cinematic Slides](docs/preview.png)

## Good to know

- **PowerPoint 2019, 2021 or 365** (Windows or Mac) plays Morph. Keynote, Google Slides and older versions show a simple fade.
- **Fonts:** decks use free SIL OFL fonts with full Vietnamese support. Install the `fonts/` folder before presenting, or embed fonts when you save.
- **What the AI needs:** a shell with Python 3.9+ (`python-pptx`, `lxml`, `pillow`, `numpy`), plus LibreOffice and ffmpeg for the checks and promo clips. Check that your agent's environment has them: with Codex that is your own computer, and in ChatGPT on the web or phone it is a cloud container. `pip` and the font download need internet.
- **Facts stay honest:** the skill never invents statistics; numbers come from your sources or are marked as placeholders.
- **Video clips are optional:** silent 1080p loops can sit on any slide. Make them with a video skill if you have one, or with ffmpeg.
- **Check it in your own PowerPoint (Windows):** `scripts/powerpoint_check.ps1` opens the deck in PowerPoint, confirms every transition and effect loaded with no Repair prompt, and can export the MP4 for the promo clip:
  ```powershell
  powershell -ExecutionPolicy Bypass -File scripts\powerpoint_check.ps1 -Deck Deck.pptx -Manifest check\manifest.json -Video Deck.mp4
  ```

## What it runs and what it reaches

- **Python scripts in your agent's sandbox.** They need `python-pptx`, `lxml`, `Pillow` and `numpy` (`qrcode` only for QR slides), and write the deck and its check files into your work folder.
- **Local tools when they're installed.** LibreOffice (`soffice`) and `pdftoppm` render the preview pictures; `ffmpeg` and `ffprobe` make video posters and the promo clip; `fc-cache` refreshes fonts after they're installed.
- **One network download.** `scripts/fonts.py` fetches open-licence (OFL) fonts from Google Fonts' GitHub repository (`raw.githubusercontent.com/google/fonts`). Nothing else is downloaded, nothing is uploaded, and there's no telemetry.
- **Your own PowerPoint, only when you run it.** `scripts/powerpoint_check.ps1` runs on your Windows PC when you start it, opens the deck read-only in your installed PowerPoint, and writes the video and PDF next to it.

## FAQ

**Is the result a video?** No. It is a PowerPoint file you can open, edit and present. A separate step can turn PowerPoint's own video export (made for you by `powerpoint_check.ps1 -Video` on Windows) into a 9:16 promo clip.

**Can it animate a deck I already made?** Yes. `scripts/retrofit.py` finds the same picture, title or shape on neighbouring slides and links them so Morph moves them, then gives new objects a staggered entrance. Slides you already animated are left alone.

**Videos on a slide keep playing but the text waits?** Decks built before 1.2.1 (or edited by hand) can have effects set to "After Previous" behind a video, which PowerPoint can hold until the clip ends. `check_deck.py` points them out and `scripts/fix_video_timing.py Deck.pptx -o Deck_fixed.pptx` turns them into "With Previous" with the same start times.

**A video on the slide is too small to see?** Clips smaller than about 1600 × 900 px get a full-screen view: click once and the clip fills the screen, playing from the start; click again to go back. For a deck you already have: `scripts/video_fullscreen.py Deck.pptx -o Deck_fs.pptx`.

**Can I use my own photos and logo?** Yes. Photos go into masks, windows, wheels and collages; your logo sets the colour palette.

**Can I edit the deck afterwards?** Yes. Text, shapes, photos and timings are normal PowerPoint objects.

**How does it decide the layout?** It plans a story first: an opening that returns at the end, one moving hero visual per slide, short text beside it, and a different technique every slide or two.

## For developers

```
cinematic-slides/
├── SKILL.md            what the AI follows
├── agents/openai.yaml  name and colour in ChatGPT / Codex
├── .claude-plugin/     plugin.json, marketplace.json and the listing icon (Claude Code plugin)
├── .agents/plugins/    ChatGPT / Codex marketplace.json and the cinematic-slides plugin
│                       (plugin.json, icons and a generated copy of the skill)
├── tools/build_chatgpt_plugin.py  syncs that copy, checks the plugin and writes the upload zip
├── scripts/            build_deck, check_deck, retrofit, fix_video_timing, video_fullscreen, brand,
│                       art, fx (GIF overlays, patterns, textures), fonts, promo_clip, clean_alpha,
│                       powerpoint_check.ps1 (Windows read-back and video export)
├── references/         storyboard spec, technique catalogue, motion recipes, styles
└── examples/           nine working storyboards
```

Build a deck by hand from a storyboard (each example needs its art kit first, and the cyber demo a short stand-in video; the steps are in [`examples/README.md`](examples/README.md)):

```bash
python scripts/art.py kit --preset cyber --out art/cyber      # scene art for the cyber style
python scripts/fonts.py --preset cyber --out fonts            # Vietnamese-ready fonts
python scripts/build_deck.py examples/cyber_demo.json -o Deck.pptx
python scripts/check_deck.py Deck.pptx --out check --slides 2-4   # must print OK; see check/morph_map.md and check/zoom/
python scripts/retrofit.py Existing.pptx -o Existing_motion.pptx   # animate a deck you already have
python scripts/fix_video_timing.py Existing.pptx -o Existing_fixed.pptx   # effects no longer wait behind a video
python scripts/video_fullscreen.py Existing.pptx -o Existing_fs.pptx      # small clips open full screen on a click
```

The storyboard format is in [`references/storyboard-spec.md`](references/storyboard-spec.md).

### The ChatGPT plugin

`.agents/plugins/cinematic-slides/skills/cinematic-slides/` is a copy of the skill, because a ChatGPT plugin keeps its skills under `skills/`. It sits in a hidden folder so a plain `git clone` into `~/.agents/skills` doesn't show the skill twice in Codex. Edit the files at the repo root, never the copy. After any change to the skill, and after bumping the version in `.claude-plugin/plugin.json`, run:

```bash
python tools/build_chatgpt_plugin.py          # syncs the copy and version, checks, writes dist/cinematic-slides-chatgpt-plugin-<version>.zip
python tools/build_chatgpt_plugin.py --check  # what CI runs: fails if the copy or version is stale
```

To list it in the public ChatGPT Plugins directory (web, desktop and phone), upload that zip at [platform.openai.com/plugins](https://platform.openai.com/plugins) under a verified developer identity, fix any automated findings and submit it for review. Updates to the skill need a new zip with a higher version. Details: OpenAI's [Upload and submit your plugin](https://developers.openai.com/plugins/deploy/submission).

## Credits and licence

Made by **Hieu Minh Ngo (Hieupc)** and the [ChongLuaDao](https://chongluadao.vn) team. The techniques were learned from public PowerPoint-trick reels; no reel's templates or artwork are copied.

Released under the [MIT licence](LICENSE). If it helps you, a star helps others find it.
