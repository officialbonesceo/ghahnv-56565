#!/usr/bin/env python3
"""Self-contained Block-Buddy style Mike Christmas video. Lipsync + gestures. No external assets."""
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


def draw_mike(mouth=0.0, arm_pose="wave", lean=0):
    s = 512
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    ox = int(lean * 12)
    hoodie = (255, 205, 40, 255)
    hoodie_d = (240, 175, 25, 255)
    skin = (240, 185, 140, 255)
    pant = (50, 58, 95, 255)
    shoe = (22, 22, 28, 255)
    hair = (55, 32, 18, 255)
    outline = (30, 22, 15, 255)

    def rr(box, r, fill, ol=True):
        d.rounded_rectangle(box, radius=r, fill=fill, outline=outline if ol else None, width=3 if ol else 0)

    rr([188 + ox, 355, 248 + ox, 455], 10, pant)
    rr([268 + ox, 355, 328 + ox, 455], 10, pant)
    rr([175 + ox, 445, 255 + ox, 485], 8, shoe)
    rr([265 + ox, 445, 345 + ox, 485], 8, shoe)
    rr([155 + ox, 200, 365 + ox, 370], 22, hoodie)
    rr([205 + ox, 285, 315 + ox, 345], 10, hoodie_d, ol=False)
    d.arc([165 + ox, 185, 355 + ox, 270], 200, 340, fill=hoodie_d, width=10)
    rr([190 + ox, 55, 340 + ox, 210], 18, skin)
    rr([180 + ox, 40, 350 + ox, 100], 14, hair)
    d.rectangle([310 + ox, 85, 355 + ox, 150], fill=hair)
    d.ellipse([215 + ox, 110, 250 + ox, 148], fill=(20, 15, 10, 255))
    d.ellipse([280 + ox, 110, 315 + ox, 148], fill=(20, 15, 10, 255))
    d.ellipse([222 + ox, 118, 236 + ox, 134], fill=(255, 255, 255, 255))
    d.ellipse([287 + ox, 118, 301 + ox, 134], fill=(255, 255, 255, 255))
    d.arc([210 + ox, 98, 255 + ox, 120], 200, 340, fill=(40, 25, 12, 255), width=4)
    d.arc([275 + ox, 98, 320 + ox, 120], 200, 340, fill=(40, 25, 12, 255), width=4)
    if mouth < 0.25:
        d.arc([225 + ox, 150, 305 + ox, 195], 20, 160, fill=(130, 50, 40, 255), width=5)
    elif mouth < 0.55:
        d.ellipse([235 + ox, 162, 295 + ox, 185], fill=(140, 55, 45, 255))
        d.ellipse([245 + ox, 168, 285 + ox, 180], fill=(70, 25, 25, 255))
    else:
        d.ellipse([232 + ox, 158, 298 + ox, 198], fill=(150, 55, 50, 255))
        d.ellipse([245 + ox, 168, 285 + ox, 192], fill=(60, 20, 20, 255))
        d.rectangle([248 + ox, 168, 282 + ox, 175], fill=(255, 245, 230, 255))
    if arm_pose == "wave":
        rr([85 + ox, 90, 165 + ox, 175], 18, hoodie)
        d.ellipse([78 + ox, 70, 145 + ox, 135], fill=skin)
        rr([340 + ox, 225, 405 + ox, 340], 16, hoodie)
        d.ellipse([345 + ox, 320, 410 + ox, 385], fill=skin)
    elif arm_pose == "talk":
        rr([95 + ox, 210, 165 + ox, 320], 16, hoodie)
        d.ellipse([90 + ox, 300, 155 + ox, 365], fill=skin)
        rr([350 + ox, 195, 420 + ox, 300], 16, hoodie)
        d.ellipse([355 + ox, 280, 425 + ox, 350], fill=skin)
    else:
        rr([100 + ox, 225, 165 + ox, 340], 16, hoodie)
        d.ellipse([95 + ox, 320, 160 + ox, 385], fill=skin)
        rr([355 + ox, 225, 420 + ox, 340], 16, hoodie)
        d.ellipse([360 + ox, 320, 425 + ox, 385], fill=skin)
    return im


def draw_tree():
    im = Image.new("RGBA", (500, 580), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle([225, 440, 275, 560], fill=(90, 50, 25, 255))
    for y, w, col in [
        (390, 210, (16, 90, 35)), (300, 175, (20, 110, 40)),
        (210, 140, (26, 130, 46)), (125, 100, (30, 148, 50)), (55, 70, (36, 165, 55)),
    ]:
        d.polygon([(250, y - 55), (250 - w, y + 75), (250 + w, y + 75)], fill=(*col, 255))
    d.ellipse([228, 12, 272, 56], fill=(255, 220, 40, 255))
    d.ellipse([238, 22, 262, 46], fill=(255, 245, 120, 255))
    for x, y, c in [
        (140, 330, (220, 40, 40)), (330, 350, (40, 120, 220)),
        (155, 240, (240, 200, 40)), (310, 220, (220, 40, 40)),
        (235, 290, (255, 255, 255)), (195, 165, (40, 180, 220)),
        (280, 155, (255, 120, 40)), (250, 380, (255, 80, 80)),
    ]:
        d.ellipse([x, y, x + 22, y + 22], fill=(*c, 255))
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

    tree = draw_tree()
    g1 = draw_gift()
    g2 = draw_gift(90, 80, (40, 100, 180), (255, 200, 50))
    heart = draw_heart(56)
    heart2 = draw_heart(40, (255, 120, 150, 210))
    fl, fm = font(38), font(24)

    bg = Image.new("RGB", (W, H))
    d0 = ImageDraw.Draw(bg)
    for y in range(H):
        k = y / H
        d0.line([(0, y), (W, y)], fill=(int(6 + 14 * k), int(10 + 12 * k), int(28 + 28 * k)))
    d0.ellipse([-90, H - 190, W + 90, H + 60], fill=(228, 236, 248))
    d0.rectangle([0, H - 115, W, H], fill=(238, 244, 252))

    rnd = random.Random(17)
    snow = [(rnd.randint(0, W), rnd.randint(0, H), rnd.randint(2, 4), rnd.uniform(0.6, 2.0)) for _ in range(55)]

    cache = {}

    def get_char(mouth_bin, pose, lean_bin):
        key = (mouth_bin, pose, lean_bin)
        if key not in cache:
            m = [0.0, 0.45, 1.0][mouth_bin]
            cache[key] = draw_mike(mouth=m, arm_pose=pose, lean=lean_bin).resize((400, 400), Image.LANCZOS)
        return cache[key]

    for i in range(N):
        t = i / FPS
        c = bg.convert("RGBA").copy()
        dr = ImageDraw.Draw(c)
        c.alpha_composite(tree, (0, H - 600))
        c.alpha_composite(g1, (30, H - 175))
        c.alpha_composite(g2, (140, H - 165))
        c.alpha_composite(g1.transpose(Image.FLIP_LEFT_RIGHT), (W - 140, H - 180))
        if t < 5 or 12 <= t < 18:
            for k in range(3):
                hx = int(W * 0.62 + 60 * math.sin(t * 1.2 + k * 2) + k * 30)
                hy = int(150 + 50 * k + 16 * math.sin(t * 2 + k))
                c.alpha_composite(heart if k % 2 == 0 else heart2, (hx % (W - 60), hy))
        mouth = abs(math.sin(t * 11)) ** 0.65
        pose = "wave" if (t < 7 or t > 16) else "talk"
        lean = math.sin(t * 1.6)
        lean_bin = max(-1, min(1, int(round(lean))))
        mouth_bin = 0 if mouth < 0.3 else (1 if mouth < 0.65 else 2)
        char = get_char(mouth_bin, pose, lean_bin)
        bob = int(3 * math.sin(t * 5))
        bx = max(20, min(W - char.width - 10, W // 2 - char.width // 2 + int(lean * 18) + 35))
        by = max(70, H - 105 - char.height + bob)
        c.alpha_composite(char, (bx, by))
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
        c.convert("RGB").save(frames / f"f_{i:04d}.jpg", quality=88)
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
