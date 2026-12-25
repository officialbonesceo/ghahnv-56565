#!/usr/bin/env python3
"""Self-contained Mike Christmas video for GitHub Actions. No external asset files."""
from __future__ import annotations
import math, os, random, subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path(os.environ.get("OUT_DIR", "out"))
W, H, FPS, DUR = 720, 1280, 20, 22
N = FPS * DUR

SCRIPT = (
    "Hey everyone! Merry Christmas! This is Mike. "
    "I know I have not been posting for a while. "
    "I have been getting some big updates, and I am almost ready. "
    "Thank you so much for sticking with me and for all the love. "
    "I will be back very soon with fresh lessons and more fun. "
    "Wishing you and your family a warm, joyful Christmas. "
    "You are the best. See you real soon!"
)

CAPS = [
    (0.0, 3.0, "Merry Christmas!"),
    (3.0, 6.5, "It's Mike"),
    (6.5, 12.0, "Been offline updating"),
    (12.0, 16.5, "Thanks for waiting"),
    (16.5, 20.0, "Back very soon"),
    (20.0, 22.5, "Happy holidays!"),
]


def run(cmd):
    print("+", " ".join(cmd), flush=True)
    subprocess.run(cmd, check=True)


def make_voice(path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = path.with_suffix(".mp3")
    run(["python3", "-m", "edge_tts", "--voice", "en-US-AnaNeural", "--rate=+12%", "--pitch=+6Hz",
         "--text", SCRIPT, "--write-media", str(raw)])
    run(["ffmpeg", "-y", "-i", str(raw), "-af", "asetrate=24000*1.06,aresample=24000", str(path)])


def font(size):
    for p in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ):
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def draw_mike(arm_up=True) -> Image.Image:
    s = 512
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([190, 360, 250, 470], radius=12, fill=(55, 65, 100, 255))
    d.rounded_rectangle([270, 360, 330, 470], radius=12, fill=(55, 65, 100, 255))
    d.rounded_rectangle([175, 455, 255, 490], radius=10, fill=(25, 25, 30, 255))
    d.rounded_rectangle([265, 455, 345, 490], radius=10, fill=(25, 25, 30, 255))
    d.rounded_rectangle([160, 210, 360, 380], radius=28, fill=(255, 200, 50, 255))
    d.rounded_rectangle([210, 300, 310, 355], radius=10, fill=(240, 180, 40, 255))
    d.arc([170, 195, 350, 280], 200, 340, fill=(230, 170, 40, 255), width=8)
    d.rounded_rectangle([195, 70, 330, 220], radius=30, fill=(220, 170, 125, 255))
    d.rounded_rectangle([185, 55, 340, 110], radius=18, fill=(70, 45, 30, 255))
    d.rectangle([300, 90, 345, 150], fill=(70, 45, 30, 255))
    d.ellipse([220, 120, 245, 145], fill=(30, 20, 15, 255))
    d.ellipse([275, 120, 300, 145], fill=(30, 20, 15, 255))
    d.ellipse([226, 126, 236, 136], fill=(255, 255, 255, 255))
    d.ellipse([281, 126, 291, 136], fill=(255, 255, 255, 255))
    d.arc([235, 155, 295, 195], 20, 160, fill=(140, 60, 50, 255), width=4)
    if arm_up:
        d.rounded_rectangle([90, 100, 170, 180], radius=20, fill=(255, 200, 50, 255))
        d.ellipse([85, 80, 145, 140], fill=(220, 170, 125, 255))
        d.rounded_rectangle([340, 230, 400, 340], radius=18, fill=(255, 200, 50, 255))
        d.ellipse([345, 320, 405, 380], fill=(220, 170, 125, 255))
    else:
        d.rounded_rectangle([100, 230, 160, 340], radius=18, fill=(255, 200, 50, 255))
        d.ellipse([95, 320, 155, 380], fill=(220, 170, 125, 255))
        d.rounded_rectangle([360, 230, 420, 340], radius=18, fill=(255, 200, 50, 255))
        d.ellipse([365, 320, 425, 380], fill=(220, 170, 125, 255))
    return im


def draw_tree() -> Image.Image:
    im = Image.new("RGBA", (420, 500), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle([190, 380, 230, 490], fill=(100, 60, 30, 255))
    for y, w, col in [(320, 180, (20, 100, 40)), (240, 150, (25, 120, 45)), (160, 120, (30, 140, 50)), (90, 90, (35, 155, 55))]:
        d.polygon([(210, y - 40), (210 - w, y + 60), (210 + w, y + 60)], fill=(*col, 255))
    d.ellipse([195, 40, 225, 70], fill=(255, 220, 60, 255))
    for x, y, c in [(140, 280, (220, 40, 40)), (270, 300, (40, 120, 220)), (160, 200, (240, 200, 40)), (250, 180, (220, 40, 40)), (200, 250, (255, 255, 255))]:
        d.ellipse([x, y, x + 18, y + 18], fill=(*c, 255))
    return im


def draw_gift(w=100, h=90, body=(200, 40, 50), ribbon=(255, 220, 60)):
    im = Image.new("RGBA", (w + 10, h + 20), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([5, 20, w + 5, h + 15], radius=6, fill=(*body, 255))
    d.rectangle([5, 20, w + 5, 40], fill=tuple(min(255, c + 20) for c in body) + (255,))
    mid = w // 2 + 5
    d.rectangle([mid - 8, 20, mid + 8, h + 15], fill=(*ribbon, 255))
    d.rectangle([5, 45, w + 5, 58], fill=(*ribbon, 255))
    d.ellipse([mid - 22, 5, mid - 2, 28], fill=(*ribbon, 255))
    d.ellipse([mid + 2, 5, mid + 22, 28], fill=(*ribbon, 255))
    return im


def draw_heart(size=48, color=(255, 90, 120, 230)):
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    s = size
    d.ellipse([s * 0.05, s * 0.15, s * 0.55, s * 0.65], fill=color)
    d.ellipse([s * 0.45, s * 0.15, s * 0.95, s * 0.65], fill=color)
    d.polygon([(s * 0.1, s * 0.45), (s * 0.5, s * 0.95), (s * 0.9, s * 0.45)], fill=color)
    return im


def cap_at(t):
    for a, b, x in CAPS:
        if a <= t < b:
            return x
    return None


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    frames = OUT / "frames"
    frames.mkdir(exist_ok=True)
    voice = OUT / "voice.wav"
    if not voice.exists():
        make_voice(voice)
    mike_wave = draw_mike(arm_up=True).resize((360, 360), Image.LANCZOS)
    mike_idle = draw_mike(arm_up=False).resize((360, 360), Image.LANCZOS)
    tree = draw_tree()
    g1, g2 = draw_gift(), draw_gift(90, 80, (40, 100, 180), (255, 200, 50))
    heart, heart2 = draw_heart(56), draw_heart(40, (255, 120, 150, 210))
    fl, fm = font(38), font(24)
    bg = Image.new("RGB", (W, H))
    d0 = ImageDraw.Draw(bg)
    for y in range(H):
        k = y / H
        d0.line([(0, y), (W, y)], fill=(int(6 + 14 * k), int(10 + 12 * k), int(28 + 28 * k)))
    d0.ellipse([-90, H - 190, W + 90, H + 60], fill=(228, 236, 248))
    d0.rectangle([0, H - 115, W, H], fill=(238, 244, 252))
    rnd = random.Random(17)
    snow = [(rnd.randint(0, W), rnd.randint(0, H), rnd.randint(2, 4), rnd.uniform(0.6, 2.0)) for _ in range(50)]
    for i in range(N):
        t = i / FPS
        c = bg.convert("RGBA").copy()
        dr = ImageDraw.Draw(c)
        c.alpha_composite(tree, (10, H - 520))
        c.alpha_composite(g1, (40, H - 170))
        c.alpha_composite(g2, (150, H - 160))
        c.alpha_composite(g1.transpose(Image.FLIP_LEFT_RIGHT), (W - 150, H - 175))
        if t < 5 or 12 <= t < 18:
            for k in range(3):
                hx = int(W * 0.62 + 60 * math.sin(t * 1.2 + k * 2) + k * 30)
                hy = int(160 + 50 * k + 16 * math.sin(t * 2 + k))
                c.alpha_composite(heart if k % 2 == 0 else heart2, (hx % (W - 60), hy))
        use_wave = t < 8 or t > 18
        char = mike_wave if use_wave else mike_idle
        lean = int(8 * math.sin(t * 2.0))
        bob = int(3 * math.sin(t * 5))
        pulse = 1.0 + 0.02 * math.sin(t * 6)
        im2 = char.resize((max(1, int(char.width * pulse)), max(1, int(char.height * pulse))), Image.LANCZOS)
        bx = max(40, min(W - im2.width - 20, W // 2 - im2.width // 2 + lean + 50))
        by = max(90, H - 120 - im2.height + bob)
        c.alpha_composite(im2, (bx, by))
        for sx, sy, ss, spd in snow:
            yy = int((sy + t * spd * 50) % (H + 8)) - 4
            xx = int(sx + 8 * math.sin(t + sx * 0.01)) % W
            dr.ellipse([xx, yy, xx + ss, yy + ss], fill=(255, 255, 255, 220))
        dr.rounded_rectangle([28, 20, W - 28, 80], radius=14, fill=(8, 14, 32, 230))
        dr.text((48, 34), "Mike says Merry Christmas", font=fm, fill=(255, 220, 90, 255))
        txt = cap_at(t)
        if txt:
            bb = dr.textbbox((0, 0), txt, font=fl)
            tw = bb[2] - bb[0]
            cx = (W - tw) / 2
            cy = H * 0.70
            for ox, oy in [(-2, 0), (2, 0), (0, -2), (0, 2)]:
                dr.text((cx + ox, cy + oy), txt, font=fl, fill=(0, 0, 0, 255))
            dr.text((cx, cy), txt, font=fl, fill=(255, 255, 255, 255))
        c.convert("RGB").save(frames / f"f_{i:04d}.jpg", quality=90)
        if i % 100 == 0:
            print(f"frame {i}/{N}", flush=True)
    mp4 = OUT / "mike_christmas_talk.mp4"
    run([
        "ffmpeg", "-y", "-framerate", str(FPS),
        "-i", str(frames / "f_%04d.jpg"),
        "-i", str(voice),
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-r", str(FPS),
        "-c:a", "aac", "-b:a", "128k", "-shortest",
        "-movflags", "+faststart", str(mp4),
    ])
    print("Wrote", mp4, flush=True)


if __name__ == "__main__":
    main()
