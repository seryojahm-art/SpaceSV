#!/usr/bin/env python3
"""Render an original SpaceSV vertical promo video using Pillow + FFmpeg.

No paid APIs, AI credits, or downloaded copyrighted media are used.
The artwork, motion graphics, and ambient soundtrack are generated locally
inside the GitHub Actions runner for each submitted brief.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import subprocess
import tempfile
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

WIDTH, HEIGHT, FPS, DURATION = 720, 1280, 24, 40.0
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_REGULAR = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
CYAN = (91, 225, 255)
VIOLET = (155, 135, 255)
WHITE = (244, 248, 255)
MUTED = (171, 190, 218)


def clamp(value: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, value))


def smooth(value: float) -> float:
    value = clamp(value)
    return value * value * (3.0 - 2.0 * value)


def font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(FONT_BOLD if bold else FONT_REGULAR, size=size)


def make_background() -> Image.Image:
    y = np.linspace(0.0, 1.0, HEIGHT, dtype=np.float32)[:, None]
    x = np.linspace(0.0, 1.0, WIDTH, dtype=np.float32)[None, :]
    arr = np.zeros((HEIGHT, WIDTH, 3), dtype=np.float32)
    arr[:, :, 0] = 4 + 5 * (1 - y)
    arr[:, :, 1] = 7 + 9 * (1 - y)
    arr[:, :, 2] = 19 + 23 * (1 - y)
    glow1 = np.exp(-(((x - 0.22) / 0.42) ** 2 + ((y - 0.32) / 0.28) ** 2)) * 24
    glow2 = np.exp(-(((x - 0.82) / 0.38) ** 2 + ((y - 0.72) / 0.34) ** 2)) * 17
    arr[:, :, 0] += glow1 * 0.35 + glow2 * 0.55
    arr[:, :, 1] += glow1 * 0.75 + glow2 * 0.32
    arr[:, :, 2] += glow1 * 1.55 + glow2 * 1.8
    rng = np.random.default_rng(7001)
    arr += rng.normal(0, 0.65, (HEIGHT, WIDTH, 1))
    return Image.fromarray(np.uint8(np.clip(arr, 0, 255)), "RGB")


def make_planet(size: int = 500) -> Image.Image:
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    nx = (xx - size * 0.5) / (size * 0.5)
    ny = (yy - size * 0.5) / (size * 0.5)
    r = np.sqrt(nx * nx + ny * ny)
    light = np.clip(1.12 - 0.52 * r + 0.17 * (-nx - ny), 0.22, 1.0)
    bands = 0.92 + 0.08 * np.sin((ny + 1.0) * 27.0 + np.sin(nx * 5) * 1.5)
    arr = np.zeros((size, size, 4), dtype=np.uint8)
    arr[:, :, 0] = np.uint8(np.clip(58 * light * bands + 15, 0, 255))
    arr[:, :, 1] = np.uint8(np.clip(107 * light * bands + 18, 0, 255))
    arr[:, :, 2] = np.uint8(np.clip(186 * light * bands + 26, 0, 255))
    arr[:, :, 3] = np.uint8(np.where(r <= 1, 255, 0))
    return Image.fromarray(arr, "RGBA")


def draw_planet(frame: Image.Image, cx: int, cy: int, radius: int, t: float, planet: Image.Image) -> None:
    d = ImageDraw.Draw(frame, "RGBA")
    rx, ry = radius * 1.72, radius * 0.39
    d.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), outline=(86, 211, 255, 70), width=3)
    d.ellipse((cx - rx * 0.92, cy - ry * 0.88, cx + rx * 0.92, cy + ry * 0.88),
              outline=(169, 151, 255, 95), width=2)
    size = radius * 2
    sphere = planet.resize((size, size), Image.Resampling.LANCZOS)
    frame.alpha_composite(sphere, (int(cx - radius), int(cy - radius)))
    d = ImageDraw.Draw(frame, "RGBA")
    # The foreground half of the rings gives the planet a layered, dimensional look.
    d.arc((cx - rx, cy - ry, cx + rx, cy + ry), start=8, end=172,
          fill=(178, 227, 255, 185), width=max(3, radius // 42))
    d.arc((cx - rx * 0.92, cy - ry * 0.82, cx + rx * 0.92, cy + ry * 0.82),
          start=10, end=168, fill=(103, 180, 255, 120), width=2)
    moon_angle = t * 0.75
    mx = cx + int(math.cos(moon_angle) * rx * 1.14)
    my = cy + int(math.sin(moon_angle) * ry * 1.18)
    d.ellipse((mx - 7, my - 7, mx + 7, my + 7), fill=(220, 241, 255, 230))


def draw_stars(frame: Image.Image, t: float, seed: int = 19) -> None:
    d = ImageDraw.Draw(frame, "RGBA")
    # Reproducible star positions with subtle parallax and twinkle.
    import random
    rng = random.Random(seed)
    for i in range(155):
        x0 = rng.random() * WIDTH
        y0 = rng.random() * HEIGHT
        speed = 2.0 + (i % 7) * 1.25
        x = (x0 + speed * t * (1 if i % 2 else -1)) % WIDTH
        y = (y0 + math.sin(t * 0.22 + i) * (2 + i % 4)) % HEIGHT
        radius = 1 if i % 8 else 2
        alpha = int(90 + 95 * (0.5 + 0.5 * math.sin(t * 1.7 + i * 2)))
        color = (151 + i % 70, 190 + i % 55, 255, alpha)
        d.ellipse((x - radius, y - radius, x + radius, y + radius), fill=color)
    # Occasional slow-moving meteor streak.
    for start in (2.0, 10.3, 18.2, 27.0, 35.1):
        local = t - start
        if 0 <= local <= 0.65:
            x = 80 + local * 430
            y = 220 + local * 240
            d.line((x - 80, y - 42, x, y), fill=(120, 216, 255, int(180 * (1 - local / 0.65))), width=3)


def draw_logo(frame: Image.Image, alpha: int = 220) -> None:
    d = ImageDraw.Draw(frame, "RGBA")
    d.ellipse((37, 42, 72, 77), outline=(104, 226, 255, alpha), width=3)
    d.ellipse((31, 53, 78, 68), outline=(174, 155, 255, alpha), width=2)
    d.ellipse((48, 53, 61, 66), fill=(220, 242, 255, alpha))
    d.text((91, 42), "SpaceSV", font=font(29), fill=(242, 247, 255, alpha))
    d.text((92, 76), "ASTRONOMY PROJECT", font=font(11), fill=(143, 190, 224, alpha))


def draw_centered(frame: Image.Image, text: str, y: int, size: int,
                  color=WHITE, alpha: int = 255, max_width: int = 650,
                  bold: bool = True, spacing: int = 12) -> None:
    lines = text.split("\n")
    f = font(size, bold)
    wrapped: list[str] = []
    for line in lines:
        words = line.split()
        current = ""
        for word in words:
            candidate = (current + " " + word).strip()
            if f.getlength(candidate) > max_width and current:
                wrapped.append(current)
                current = word
            else:
                current = candidate
        if current:
            wrapped.append(current)
    line_heights = [f.getbbox(line)[3] - f.getbbox(line)[1] for line in wrapped]
    total_h = sum(line_heights) + spacing * max(0, len(wrapped) - 1)
    top = y - total_h // 2
    layer = Image.new("RGBA", frame.size, (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    yy = top
    for line, line_h in zip(wrapped, line_heights):
        bbox = ld.textbbox((0, 0), line, font=f, stroke_width=1)
        width = bbox[2] - bbox[0]
        x = (WIDTH - width) // 2
        ld.text((x, yy), line, font=f, fill=(*color, alpha),
                stroke_width=1, stroke_fill=(45, 132, 205, int(alpha * 0.55)))
        yy += line_h + spacing
    glow = layer.getchannel("A").filter(ImageFilter.GaussianBlur(13))
    glow_layer = Image.new("RGBA", frame.size, (62, 161, 255, 0))
    glow_layer.putalpha(glow.point(lambda v: int(v * 0.19)))
    frame.alpha_composite(glow_layer)
    frame.alpha_composite(layer)


def draw_constellation(frame: Image.Image, t: float) -> None:
    d = ImageDraw.Draw(frame, "RGBA")
    pts = [(120, 335), (245, 220), (355, 330), (500, 190), (605, 340),
           (520, 485), (335, 510), (185, 470)]
    edges = [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (6, 7), (7, 0), (2, 6)]
    for a, b in edges:
        d.line((*pts[a], *pts[b]), fill=(89, 193, 255, 78), width=2)
    for i, (x, y) in enumerate(pts):
        pulse = 3 + 2 * (0.5 + 0.5 * math.sin(t * 2.4 + i))
        d.ellipse((x - pulse - 6, y - pulse - 6, x + pulse + 6, y + pulse + 6),
                  outline=(111, 191, 255, 35), width=2)
        d.ellipse((x - pulse, y - pulse, x + pulse, y + pulse),
                  fill=(222, 243, 255, 225))


def draw_scene(frame: Image.Image, t: float, job: dict, planet: Image.Image) -> None:
    draw_stars(frame, t)
    draw_logo(frame)
    d = ImageDraw.Draw(frame, "RGBA")

    if t < 6.2:
        p = clamp(t / 6.2)
        draw_planet(frame, 360, 445, int(205 + 30 * smooth(p)), t, planet)
        draw_centered(frame, job.get("hook", "КОСМОС БЛИЖЕ, ЧЕМ КАЖЕТСЯ"),
                      835, 51, alpha=int(255 * smooth(min(1, t / 0.7))))
        draw_centered(frame, job.get("opening_line", "Открой для себя мир астрономии"),
                      965, 25, color=MUTED, bold=False, alpha=int(225 * smooth(min(1, t / 1.2))))
    elif t < 12.8:
        p = t - 6.2
        draw_planet(frame, 360, 480, int(220 + 12 * math.sin(p * 0.6)), t, planet)
        draw_centered(frame, "SpaceSV", 900, 73, color=WHITE)
        draw_centered(frame, "ИССЛЕДУЙ. ИЗУЧАЙ. ОТКРЫВАЙ.", 1003, 21, color=CYAN)
    elif t < 19.5:
        draw_constellation(frame, t)
        draw_centered(frame, "СМОТРИ ВВЕРХ", 760, 55)
        draw_centered(frame, "Звёзды • созвездия • ночное небо", 870, 25, color=MUTED, bold=False)
        draw_centered(frame, "Любопытство — начало любого открытия.", 1035, 21, color=CYAN, bold=False)
    elif t < 26.2:
        p = t - 19.5
        draw_planet(frame, 360, 425, 205, t * 1.1, planet)
        draw_centered(frame, "ПЛАНЕТЫ", 820, 65)
        draw_centered(frame, "И миры, которые ждут изучения", 930, 24, color=MUTED, bold=False)
        d.text((60, 1115), "SPACE  •  SCIENCE  •  CURIOSITY", font=font(15),
               fill=(123, 167, 210, 170))
    elif t < 33.1:
        draw_constellation(frame, t * 1.15)
        draw_centered(frame, "ТВОЯ ВСЕЛЕННАЯ\nДЛЯ ОТКРЫТИЙ", 760, 47)
        draw_centered(frame, "SpaceSV — независимый астрономический проект",
                      920, 22, color=CYAN, bold=False)
        draw_centered(frame, "Публичный сайт и новости развития проекта",
                      1010, 20, color=MUTED, bold=False)
    else:
        # Quiet, uncluttered end card; both official destinations remain readable.
        d.rounded_rectangle((45, 300, 675, 1090), radius=34,
                            fill=(8, 16, 37, 218), outline=(79, 156, 231, 105), width=2)
        draw_centered(frame, "ОТКРОЙ SPACE SV", 465, 48)
        draw_centered(frame, "Начни исследовать космос сегодня.", 560, 22, color=MUTED, bold=False)
        d.rounded_rectangle((87, 675, 633, 785), radius=24,
                            fill=(32, 96, 145, 180), outline=(101, 221, 255, 220), width=2)
        draw_centered(frame, "spacesv.pages.dev", 731, 32, color=WHITE)
        draw_centered(frame, "ОФИЦИАЛЬНЫЙ САЙТ ПРОЕКТА", 835, 15, color=CYAN)
        draw_centered(frame, "Новости: spacesvai.pages.dev", 925, 20, color=MUTED, bold=False)
        draw_centered(frame, "ИССЛЕДУЙ • ПОНИМАЙ • ОТКРЫВАЙ", 1020, 16, color=(147, 178, 220))

    # Thin progress line provides a polished short-form-video finish.
    progress = clamp(t / DURATION)
    d.rounded_rectangle((42, 1219, 678, 1224), radius=3, fill=(74, 105, 149, 100))
    d.rounded_rectangle((42, 1219, 42 + int(636 * progress), 1224), radius=3,
                        fill=(91, 225, 255, 220))


def make_soundtrack(path: Path) -> None:
    sr = 44100
    count = int(sr * DURATION)
    t = np.arange(count, dtype=np.float32) / sr
    mix = np.zeros(count, dtype=np.float32)
    chords = [
        (130.81, 155.56, 196.00, 233.08),
        (110.00, 130.81, 164.81, 196.00),
        (123.47, 146.83, 185.00, 220.00),
        (98.00, 123.47, 146.83, 196.00),
        (116.54, 146.83, 174.61, 220.00),
    ]
    for block, start in enumerate(np.arange(0, DURATION, 8.0)):
        end = min(DURATION, start + 8.0)
        a, b = int(start * sr), int(end * sr)
        local = t[a:b] - start
        env = np.minimum(1.0, local / 1.4) * np.minimum(1.0, (end - start - local) / 1.8)
        for j, hz in enumerate(chords[block % len(chords)]):
            tone = np.sin(2 * np.pi * hz * local + j * 0.21)
            overtone = 0.28 * np.sin(2 * np.pi * hz * 2.003 * local + j)
            mix[a:b] += (tone + overtone) * env * (0.027 / (j + 1) ** 0.28)
    # A gentle low-frequency pulse and bright notes add forward motion without vocals.
    for beat, start in enumerate(np.arange(0.0, DURATION, 2.0)):
        a = int(start * sr)
        n = min(int(0.8 * sr), count - a)
        local = np.arange(n, dtype=np.float32) / sr
        pulse = np.sin(2 * np.pi * (52 - 5 * local) * local) * np.exp(-local * 6.5)
        mix[a:a+n] += pulse * (0.055 if beat % 2 == 0 else 0.032)
    notes = [392.0, 493.88, 587.33, 440.0, 523.25, 659.25]
    for i, start in enumerate(np.arange(1.0, DURATION - 0.4, 1.0)):
        a = int(start * sr)
        n = min(int(0.42 * sr), count - a)
        local = np.arange(n, dtype=np.float32) / sr
        tone = np.sin(2 * np.pi * notes[i % len(notes)] * local)
        mix[a:a+n] += tone * np.exp(-local * 9.0) * 0.018
    fade = np.minimum(1.0, t / 1.2) * np.minimum(1.0, (DURATION - t) / 1.8)
    mix *= fade
    peak = float(np.max(np.abs(mix))) or 1.0
    mix = np.clip(mix / peak * 0.42, -0.95, 0.95)
    # Slight stereo width, still mono-compatible.
    left = mix
    right = np.roll(mix, 160) * 0.96
    stereo = np.column_stack((left, right))
    pcm = (stereo * 32767).astype("<i2")
    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(2)
        wav.setsampwidth(2)
        wav.setframerate(sr)
        wav.writeframes(pcm.tobytes())


def write_caption(output: Path, job: dict) -> None:
    title = job.get("caption_title", "Космос ближе, чем кажется — знакомься с SpaceSV.")
    text = (
        f"{title}\n\n"
        "SpaceSV — независимый астрономический проект.\n"
        "Главный сайт: https://spacesv.pages.dev\n"
        "Новости проекта: https://spacesvai.pages.dev\n\n"
        "#SpaceSV #астрономия #космос #shorts"
    )
    (output / "caption.txt").write_text(text, encoding="utf-8")
    (output / "video-info.json").write_text(json.dumps({
        "title": title,
        "duration_seconds": DURATION,
        "resolution": "1080x1920",
        "fps": FPS,
        "format": "MP4 / H.264 / AAC",
        "music": "Original generated ambient soundtrack",
        "main_site": "https://spacesv.pages.dev",
        "news_site": "https://spacesvai.pages.dev",
    }, ensure_ascii=False, indent=2), encoding="utf-8")


def render(job_path: Path, output_dir: Path) -> Path:
    job = json.loads(job_path.read_text(encoding="utf-8"))
    output_dir.mkdir(parents=True, exist_ok=True)
    slug = re.sub(r"[^a-z0-9-]+", "-", str(job.get("slug", "spacesv-promo")).lower()).strip("-") or "spacesv-promo"
    mp4 = output_dir / f"{slug}.mp4"
    base = make_background()
    planet = make_planet(500)

    with tempfile.TemporaryDirectory() as tmp:
        audio = Path(tmp) / "soundtrack.wav"
        make_soundtrack(audio)
        command = [
            "ffmpeg", "-y", "-loglevel", "error",
            "-f", "rawvideo", "-vcodec", "rawvideo", "-pix_fmt", "rgb24",
            "-s", f"{WIDTH}x{HEIGHT}", "-r", str(FPS), "-i", "pipe:0",
            "-i", str(audio),
            "-vf", "scale=1080:1920:flags=lanczos,setsar=1,format=yuv420p",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
            "-c:a", "aac", "-b:a", "160k", "-ar", "44100",
            "-t", str(DURATION), "-shortest", "-movflags", "+faststart",
            str(mp4),
        ]
        proc = subprocess.Popen(command, stdin=subprocess.PIPE)
        try:
            total = int(FPS * DURATION)
            for frame_no in range(total):
                t = frame_no / FPS
                frame = base.copy().convert("RGBA")
                draw_scene(frame, t, job, planet)
                proc.stdin.write(frame.convert("RGB").tobytes())
            proc.stdin.close()
            code = proc.wait()
            if code != 0:
                raise RuntimeError(f"FFmpeg exited with status {code}")
        except Exception:
            if proc.stdin and not proc.stdin.closed:
                proc.stdin.close()
            proc.kill()
            proc.wait()
            raise

    write_caption(output_dir, job)
    return mp4


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("brief", type=Path)
    parser.add_argument("--output", type=Path, default=Path("output"))
    args = parser.parse_args()
    mp4 = render(args.brief, args.output)
    print(f"Rendered {mp4} ({mp4.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
