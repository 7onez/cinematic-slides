#!/usr/bin/env python3
"""Turn a deck into a 9:16 promo clip (TikTok, Reels, Facebook, YouTube Shorts).

Real motion (recommended): export the deck from PowerPoint first
(File > Export > Create a Video > Full HD 1080p), then:
    python promo_clip.py --video deck.mp4 --hook "Slide như này được mấy điểm? 😮" -o promo.mp4

Preview without PowerPoint (no Morph, just slow zooms and crossfades over the
LibreOffice renders from check_deck.py):
    python promo_clip.py --renders check/ --hook "..." -o promo_preview.mp4

Options: --handle "chongluadao.vn" (line under the slide), --music track.mp3,
--start/--end (seconds to keep), --speed 1.25, --max 60 (cap length),
--theme dark|light, --per-slide 2.5 (renders mode).
The deck sits in the middle; the hook caption sits above it in large type
(emoji supported); the background is a blurred copy of the video.
"""
import argparse
import glob
import os
import re
import shutil
import subprocess
import sys
import tempfile

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

W, H = 1080, 1920
SLIDE_W = 1000
SLIDE_H = SLIDE_W * 9 // 16
SLIDE_Y = (H - SLIDE_H) // 2 + 40
EMOJI_FONTS = ["/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf",
               "/System/Library/Fonts/Apple Color Emoji.ttc",
               "C:/Windows/Fonts/seguiemj.ttf"]


def is_emoji(ch):
    o = ord(ch)
    return o >= 0x1F000 or 0x2600 <= o <= 0x27BF or 0x2B00 <= o <= 0x2BFF


def font_for(bold=True):
    try:
        import fonts
        p = fonts.font_path("Be Vietnam Pro", bold=bold)
        if p:
            return p
    except Exception:  # noqa: BLE001
        pass
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "C:/Windows/Fonts/arialbd.ttf",
              "/System/Library/Fonts/Supplemental/Arial Bold.ttf"):
        if os.path.exists(p):
            return p
    raise SystemExit("no usable font found; run fonts.py --family 'Be Vietnam Pro'")


class Writer:
    def __init__(self, size, bold=True):
        self.size = size
        self.font = ImageFont.truetype(font_for(bold), size)
        self.emoji = None
        for p in EMOJI_FONTS:
            if os.path.exists(p):
                try:
                    self.emoji = ImageFont.truetype(p, 109)
                    break
                except Exception:  # noqa: BLE001
                    continue

    def runs(self, text):
        text = text.replace("\ufe0f", "").replace("\u200d", "")
        out, cur, cur_e = [], "", None
        for ch in text:
            e = is_emoji(ch)
            if cur and e != cur_e:
                out.append((cur, cur_e))
                cur = ""
            cur += ch
            cur_e = e
        if cur:
            out.append((cur, cur_e))
        return out

    def width(self, text):
        w = 0
        for t, e in self.runs(text):
            w += (len(t) * self.size * 1.15) if (e and self.emoji) else (0 if e else self.font.getlength(t))
        return w

    def wrap(self, text, maxw):
        lines = []
        for para in text.split("\n"):
            cur = ""
            words = []
            for word in para.split(" "):
                if words and word and all(is_emoji(c) or c in "\ufe0f\u200d" for c in word):
                    words[-1] += " " + word      # keep an emoji on the line of the word before it
                else:
                    words.append(word)
            for word in words:
                trial = (cur + " " + word).strip()
                if self.width(trial) <= maxw or not cur:
                    cur = trial
                else:
                    lines.append(cur)
                    cur = word
            lines.append(cur)
        return lines

    def draw(self, img, xy, text, fill, stroke=0, stroke_fill=(0, 0, 0)):
        d = ImageDraw.Draw(img)
        x, y = xy
        for t, e in self.runs(text):
            if e:
                if not self.emoji:
                    continue
                for ch in t:
                    em = Image.new("RGBA", (160, 160), (0, 0, 0, 0))
                    ImageDraw.Draw(em).text((0, 0), ch, font=self.emoji, embedded_color=True)
                    bbox = em.getbbox()
                    if bbox:
                        em = em.crop(bbox)
                    s = int(self.size * 1.05)
                    em = em.resize((s, int(s * em.height / max(em.width, 1))), Image.LANCZOS)
                    img.alpha_composite(em, (int(x), int(y + self.size * 0.12)))
                    x += self.size * 1.15
            else:
                d.text((x, y), t, font=self.font, fill=fill, stroke_width=stroke, stroke_fill=stroke_fill)
                x += self.font.getlength(t)


def overlay(path, hook, handle, theme):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # frame around the slide
    d.rounded_rectangle([(W - SLIDE_W) // 2 - 4, SLIDE_Y - 4, (W + SLIDE_W) // 2 + 3, SLIDE_Y + SLIDE_H + 3],
                        radius=10, outline=(255, 255, 255, 90), width=3)
    if hook:
        size = 76
        while True:
            wr = Writer(size)
            lines = wr.wrap(hook, W - 120)
            if len(lines) <= 3 or size <= 44:
                break
            size -= 6
        lh = int(size * 1.3)
        y = SLIDE_Y - 70 - lh * len(lines)
        col = (255, 225, 77) if theme == "dark" else (28, 36, 52)
        stroke = 6 if theme == "dark" else 0
        for ln in lines:
            x = (W - wr.width(ln)) / 2
            wr.draw(img, (x, y), ln, col + (255,), stroke, (0, 0, 0))
            y += lh
    if handle:
        wr = Writer(40, bold=True)
        x = (W - wr.width(handle)) / 2
        col = (255, 255, 255, 235) if theme == "dark" else (40, 50, 70, 235)
        wr.draw(img, (x, SLIDE_Y + SLIDE_H + 60), handle, col)
    img.save(path)


def has_audio(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index",
                        "-of", "csv=p=0", path], capture_output=True, text=True)
    return bool(r.stdout.strip())


def duration(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of",
                        "default=nw=1:nk=1", path], capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 0.0


def renders_to_video(folder, out, per=2.5, xf=0.6):
    pngs = sorted(glob.glob(os.path.join(folder, "slide-*.png")),
                  key=lambda p: int(re.findall(r"(\d+)", os.path.basename(p))[-1]))
    if not pngs:
        raise SystemExit("no slide-*.png in %s (run check_deck.py first)" % folder)
    args = ["ffmpeg", "-y", "-loglevel", "error"]
    for p in pngs:
        args += ["-framerate", "30", "-loop", "1", "-t", str(per), "-i", p]
    fc = []
    frames = int(per * 30)
    for i in range(len(pngs)):
        zx = "iw/2-(iw/zoom/2)" if i % 2 == 0 else "iw*0.55-(iw/zoom/2)"
        fc.append("[%d:v]scale=2880:1620,zoompan=z='min(zoom+0.0009,1.1)':d=1:x='%s':y='ih/2-(ih/zoom/2)'"
                  ":s=1920x1080:fps=30,trim=end_frame=%d,setpts=PTS-STARTPTS,format=yuv420p[v%d]"
                  % (i, zx, frames, i))
    last = "v0"
    for i in range(1, len(pngs)):
        off = i * (per - xf)
        fc.append("[%s][v%d]xfade=transition=fade:duration=%s:offset=%.3f[x%d]" % (last, i, xf, off, i))
        last = "x%d" % i
    args += ["-filter_complex", ";".join(fc), "-map", "[%s]" % last, "-c:v", "libx264", "-preset", "veryfast",
             "-crf", "20", "-pix_fmt", "yuv420p", out]
    subprocess.run(args, check=True)
    return out


def make(src, out, hook, handle, music, start, end, speed, maxlen, theme):
    tmp = tempfile.mkdtemp(prefix="promo_")
    try:
        ov = os.path.join(tmp, "overlay.png")
        overlay(ov, hook, handle, theme)
        args = ["ffmpeg", "-y", "-loglevel", "error"]
        if start:
            args += ["-ss", str(start)]
        if end:
            args += ["-to", str(end)]
        args += ["-i", src, "-i", ov]
        if music:
            args += ["-stream_loop", "-1", "-i", music]
        bg = ("[a]scale=%d:%d:force_original_aspect_ratio=increase,crop=%d:%d,gblur=sigma=28,"
              "eq=brightness=-0.22:saturation=1.15[bg]" % (W, H, W, H)) if theme == "dark" else \
             ("color=c=0xF4F6FA:s=%dx%d:r=30[bg0];[a]nullsink;[bg0]null[bg]" % (W, H))
        fc = ("[0:v]setpts=PTS/%s,fps=30,split=2[a][b];%s;[b]scale=%d:-2[fg];"
              "[bg][fg]overlay=(W-w)/2:%d:shortest=1[v1];[v1][1:v]overlay=0:0,format=yuv420p[v]"
              % (speed, bg, SLIDE_W, SLIDE_Y))
        args += ["-filter_complex", fc, "-map", "[v]"]
        total = duration(src)
        if end:
            total = min(total, float(end))
        total = (total - float(start or 0)) / float(speed)
        if maxlen:
            total = min(total, float(maxlen))
        args += ["-t", "%.2f" % total]
        if music:
            args += ["-map", "2:a", "-af", "volume=0.8,afade=t=out:st=%.2f:d=1.5" % max(total - 1.5, 0)]
        elif has_audio(src) and float(speed) == 1.0:
            args += ["-map", "0:a"]
        args += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-r", "30", "-movflags", "+faststart",
                 "-c:a", "aac", "-b:a", "160k", out]
        subprocess.run(args, check=True)
        return out
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--video", help="MP4 exported from PowerPoint")
    src.add_argument("--renders", help="folder with slide-N.png from check_deck.py (preview, no Morph)")
    ap.add_argument("--hook", default="", help="caption above the slide")
    ap.add_argument("--handle", default="", help="line under the slide, e.g. chongluadao.vn")
    ap.add_argument("--music")
    ap.add_argument("--start", type=float)
    ap.add_argument("--end", type=float)
    ap.add_argument("--speed", default="1.0")
    ap.add_argument("--max", type=float, default=90)
    ap.add_argument("--theme", choices=["dark", "light"], default="dark")
    ap.add_argument("--per-slide", type=float, default=2.5)
    ap.add_argument("-o", "--out", default="promo.mp4")
    a = ap.parse_args()
    if a.renders:
        tmpv = os.path.join(tempfile.mkdtemp(prefix="promo_src_"), "slides.mp4")
        source = renders_to_video(a.renders, tmpv, a.per_slide)
    else:
        source = a.video
    make(source, a.out, a.hook, a.handle, a.music, a.start, a.end, a.speed, a.max, a.theme)
    print("promo ->", a.out, "(%.1f s)" % duration(a.out))


if __name__ == "__main__":
    main()
