"""Procedural *illustrations* standing in for site photographs (SIMULATION ONLY).

These are NOT real photographs and NOT produced by a generative-AI model. Each image is a deterministic drawing
seeded by `image_key`, so the same key always gives the same picture (which lets us simulate a photo reused on
two works). `variant=1` simulates an edited copy (slight shift + darkening) whose perceptual hash stays close.
"""
from __future__ import annotations
import hashlib, io
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFont

W, H = 640, 400
KIND = {"Road": "road", "Drainage": "drain", "School": "building", "Health": "building", "Community Hall": "building",
        "Drinking Water": "pipe", "Street Light": "lights", "Bus Shelter": "shelter", "Culvert": "culvert", "Sanitation": "toilet"}


def _rng(key: str):
    return np.random.default_rng(int(hashlib.sha256(key.encode()).hexdigest()[:12], 16))


def _col(r, lo, hi):
    return tuple(int(r.uniform(a, b)) for a, b in zip(lo, hi))


def draw_scene(image_key: str, category: str, variant: int = 0, size=(W, H)) -> Image.Image:
    w, h = size
    r = _rng(image_key)
    sx = (0.006 * w if variant else 0.0)           # edited copy: slight horizontal shift
    img = Image.new("RGB", (w, h)); d = ImageDraw.Draw(img)
    horizon = int(h * r.uniform(0.42, 0.55))
    top, bot = _col(r, (90, 140, 190), (140, 190, 235)), _col(r, (200, 220, 240), (240, 245, 250))
    for y in range(horizon):                       # sky gradient
        t = y / horizon; d.line([(0, y), (w, y)], fill=tuple(int(top[i] * (1 - t) + bot[i] * t) for i in range(3)))
    ground = _col(r, (110, 120, 80), (170, 150, 100))
    d.rectangle([0, horizon, w, h], fill=ground)
    for _ in range(3):                             # distant trees / hills
        cx, rad = r.uniform(0, w), r.uniform(0.05, 0.12) * w
        d.ellipse([cx - rad, horizon - rad * 0.6, cx + rad, horizon + rad * 0.3], fill=_col(r, (50, 100, 50), (90, 140, 80)))
    # seeded low-frequency texture (field patches / haze): gives every image its own perceptual signature
    noise = r.integers(-44, 44, (7, 11)).astype(np.int16)
    tex = np.asarray(Image.fromarray(((noise + 128).clip(0, 255)).astype(np.uint8)).resize((w, h), Image.BICUBIC), dtype=np.int16) - 128
    img = Image.fromarray((np.asarray(img, dtype=np.int16) + tex[:, :, None]).clip(0, 255).astype(np.uint8)); d = ImageDraw.Draw(img)
    kind = KIND.get(category, "building")
    X = lambda v: v * w + sx
    Y = lambda v: v * h
    if kind == "road":
        vp = r.uniform(0.42, 0.58)
        d.polygon([(X(vp - 0.03), Y(0.45)), (X(vp + 0.03), Y(0.45)), (X(0.95), h), (X(0.05), h)], fill=_col(r, (70, 70, 72), (110, 110, 115)))
        for i in range(6):
            t0, t1 = i / 6, (i + 0.5) / 6
            d.polygon([(X(vp - 0.004 - 0.012 * t0), Y(0.46 + 0.54 * t0 ** 1.4)), (X(vp + 0.004 + 0.012 * t0), Y(0.46 + 0.54 * t0 ** 1.4)),
                       (X(vp + 0.004 + 0.012 * t1), Y(0.46 + 0.54 * t1 ** 1.4)), (X(vp - 0.004 - 0.012 * t1), Y(0.46 + 0.54 * t1 ** 1.4))], fill=(235, 235, 225))
    elif kind == "drain":
        for i in range(8):
            y0 = Y(0.5 + i * 0.06); d.rectangle([X(0.1), y0, X(0.9), y0 + Y(0.035)], fill=_col(r, (130, 130, 130), (170, 170, 170)))
            d.rectangle([X(0.1), y0 + Y(0.035), X(0.9), y0 + Y(0.05)], fill=(60, 60, 60))
    elif kind == "building":
        bx, bw = r.uniform(0.2, 0.3), r.uniform(0.4, 0.5); by = r.uniform(0.25, 0.35)
        wall = _col(r, (200, 190, 160), (240, 225, 190)); d.rectangle([X(bx), Y(by), X(bx + bw), Y(0.8)], fill=wall)
        d.polygon([(X(bx - 0.02), Y(by)), (X(bx + bw / 2), Y(by - 0.12)), (X(bx + bw + 0.02), Y(by))], fill=_col(r, (140, 60, 50), (180, 90, 70)))
        for i in range(4):
            for j in range(2):
                wx = bx + 0.05 + i * (bw - 0.1) / 4; wy = by + 0.08 + j * 0.2
                d.rectangle([X(wx), Y(wy), X(wx + 0.05), Y(wy + 0.12)], fill=(70, 110, 150))
        d.rectangle([X(bx + bw / 2 - 0.03), Y(0.62), X(bx + bw / 2 + 0.03), Y(0.8)], fill=(90, 60, 40))
        if r.random() < 0.5:                       # scaffolding => work in progress
            for k in range(5): d.line([(X(bx + k * bw / 4), Y(by)), (X(bx + k * bw / 4), Y(0.8))], fill=(150, 110, 60), width=3)
    elif kind == "pipe":
        for i in range(3):
            y0 = Y(0.58 + i * 0.1)
            d.rectangle([X(0.05), y0, X(0.95), y0 + Y(0.05)], fill=_col(r, (30, 60, 130), (60, 100, 180)))
            d.line([(X(0.05), y0 + 4), (X(0.95), y0 + 4)], fill=(160, 190, 230), width=2)
        d.rectangle([X(0.78), Y(0.2), X(0.9), Y(0.34)], fill=(180, 180, 190))
        for x in (0.79, 0.89): d.line([(X(x), Y(0.34)), (X(x), Y(0.55))], fill=(90, 90, 90), width=4)
    elif kind == "lights":
        n = int(r.integers(4, 7))
        for i in range(n):
            t = i / n; px = X(0.1 + 0.8 * t); base = Y(0.78 - 0.1 * t); tall = Y(0.45 - 0.1 * t)
            d.line([(px, base), (px, base - tall)], fill=(70, 70, 75), width=max(2, int(6 * (1 - t))))
            d.ellipse([px - 8, base - tall - 6, px + 14, base - tall + 6], fill=(250, 240, 170))
    elif kind == "shelter":
        d.rectangle([X(0.2), Y(0.3), X(0.8), Y(0.36)], fill=_col(r, (150, 40, 40), (200, 70, 60)))
        for x in (0.22, 0.78): d.rectangle([X(x), Y(0.36), X(x + 0.02), Y(0.78)], fill=(80, 80, 80))
        d.rectangle([X(0.28), Y(0.62), X(0.72), Y(0.67)], fill=(110, 80, 50))
    elif kind == "culvert":
        d.rectangle([0, Y(0.6), w, h], fill=(70, 120, 170))
        d.rectangle([X(0.1), Y(0.45), X(0.9), Y(0.62)], fill=_col(r, (140, 140, 140), (180, 180, 180)))
        d.pieslice([X(0.3), Y(0.45), X(0.7), Y(0.85)], 180, 360, fill=(30, 30, 40))
    else:                                          # toilet block
        d.rectangle([X(0.3), Y(0.4), X(0.7), Y(0.78)], fill=_col(r, (180, 200, 190), (220, 235, 225)))
        for i in range(3): d.rectangle([X(0.34 + i * 0.12), Y(0.5), X(0.42 + i * 0.12), Y(0.78)], fill=_col(r, (40, 100, 150), (70, 140, 190)))
        d.rectangle([X(0.28), Y(0.36), X(0.72), Y(0.4)], fill=(100, 100, 100))
    img = img.crop((0, 0, w, h))
    if variant:
        img = ImageEnhance.Brightness(img).enhance(0.93)
    return img


def dhash(img: Image.Image) -> str:
    """256-bit difference hash (17x16 grid) as 64 hex chars."""
    g = np.asarray(img.convert("L").resize((17, 16), Image.LANCZOS), dtype=np.int16)
    bits = (g[:, 1:] > g[:, :-1]).flatten()
    return f"{int(''.join('1' if b else '0' for b in bits), 2):064x}"


def phash_of(image_key: str, category: str, variant: int = 0) -> str:
    return dhash(draw_scene(image_key, category, variant, size=(136, 85)))


def render_png(image_key: str, category: str, variant: int = 0, captured_at: str = "", lat=None, lng=None, width: int = W) -> bytes:
    img = draw_scene(image_key, category, variant); d = ImageDraw.Draw(img)
    f = ImageFont.load_default(size=13); fb = ImageFont.load_default(size=12)
    d.rectangle([0, H - 34, W, H], fill=(0, 0, 0)); gps = f"{lat:.5f}, {lng:.5f}" if lat is not None and lng is not None else "GPS n/a"
    d.text((8, H - 30), f"{category} | {captured_at[:16]} | {gps}", fill=(255, 255, 255), font=f)
    d.text((8, H - 15), "Simulated illustration - not a real photograph", fill=(255, 200, 120), font=fb)
    if width != W: img = img.resize((width, int(H * width / W)), Image.LANCZOS)
    buf = io.BytesIO(); img.save(buf, "PNG", optimize=True); return buf.getvalue()


def hamming(a: str, b: str) -> int:
    return bin(int(a, 16) ^ int(b, 16)).count("1")
