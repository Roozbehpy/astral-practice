"""Draw the Astral Practice cover art (night sky, moon, mountains, a rising light).

Writes:
  docs/assets/cover.jpg        1280x720, welcome picture and Mini App banner
  docs/assets/cover-thumb.jpg  320x320, cover of the audio files the bot sends

Run: .venv/bin/python scripts/make_cover.py
"""
import math
import os
import random

from PIL import Image, ImageDraw, ImageFilter

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(BASE_DIR, "docs", "assets")


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def draw(width: int, height: int, seed: int = 7) -> Image.Image:
    rng = random.Random(seed)
    sky_top, sky_mid, horizon = (6, 8, 26), (22, 24, 64), (70, 58, 110)
    img = Image.new("RGB", (width, height))
    px = img.load()
    for y in range(height):
        t = y / height
        colour = lerp(sky_top, sky_mid, t / 0.6) if t < 0.6 else lerp(sky_mid, horizon, (t - 0.6) / 0.4)
        for x in range(width):
            px[x, y] = colour

    # Soft glow rising from behind the mountains.
    glow = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse([width * 0.1, height * 0.5, width * 0.9, height * 1.2], fill=(140, 100, 200, 120))
    img = Image.alpha_composite(img.convert("RGBA"), glow.filter(ImageFilter.GaussianBlur(width * 0.09)))

    # Stars.
    stars = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    s = ImageDraw.Draw(stars)
    for _ in range(int(width * height / 1800)):
        x, y = rng.uniform(0, width), rng.uniform(0, height * 0.7)
        r = rng.choice([0.6, 0.8, 1.0, 1.0, 1.4, 1.9])
        a = rng.randint(90, 255)
        s.ellipse([x - r, y - r, x + r, y + r], fill=(255, 250, 235, a))
    img = Image.alpha_composite(img.convert("RGBA"), stars)

    # Crescent moon with a halo.
    mx, my, mr = width * 0.76, height * 0.24, min(width, height) * 0.075
    halo = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    ImageDraw.Draw(halo).ellipse([mx - mr * 3, my - mr * 3, mx + mr * 3, my + mr * 3], fill=(240, 220, 170, 60))
    img = Image.alpha_composite(img, halo.filter(ImageFilter.GaussianBlur(mr * 1.2)))
    moon = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    m = ImageDraw.Draw(moon)
    m.ellipse([mx - mr, my - mr, mx + mr, my + mr], fill=(250, 232, 180, 255))
    m.ellipse([mx - mr * 0.55, my - mr * 1.1, mx + mr * 1.35, my + mr * 0.8], fill=(0, 0, 0, 0))
    img = Image.alpha_composite(img, moon)

    # A column of rising light from the valley: the "astral" ascent.
    beam = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    b = ImageDraw.Draw(beam)
    cx = width * 0.42
    for i in range(40):
        t = i / 40
        w = width * (0.012 + 0.05 * (1 - t))
        b.ellipse([cx - w, height * (0.82 - 0.7 * t) - w, cx + w, height * (0.82 - 0.7 * t) + w],
                  fill=(230, 200, 255, int(46 * (1 - t))))
    img = Image.alpha_composite(img, beam.filter(ImageFilter.GaussianBlur(width * 0.02)))
    orb = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    o = ImageDraw.Draw(orb)
    orad = min(width, height) * 0.03
    o.ellipse([cx - orad, height * 0.38 - orad, cx + orad, height * 0.38 + orad], fill=(255, 245, 255, 220))
    img = Image.alpha_composite(img, orb.filter(ImageFilter.GaussianBlur(orad * 0.6)))

    # Mountain ranges, far to near.
    for layer, (colour, base, amp, alpha) in enumerate([
        ((40, 36, 80), 0.70, 0.12, 255),
        ((24, 22, 52), 0.79, 0.10, 255),
        ((10, 10, 26), 0.88, 0.07, 255),
    ]):
        ridge = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        r = ImageDraw.Draw(ridge)
        points = [(0, height)]
        phase = rng.uniform(0, math.tau)
        for x in range(0, width + 8, 8):
            t = x / width
            y = height * (base - amp * (0.55 * math.sin(t * 5.3 + phase) + 0.3 * math.sin(t * 13.1 + phase * 2)
                                        + 0.15 * math.sin(t * 29 + layer)))
            points.append((x, y))
        points.append((width, height))
        r.polygon(points, fill=colour + (alpha,))
        img = Image.alpha_composite(img, ridge)

    return img.convert("RGB")


def main() -> None:
    os.makedirs(ASSETS, exist_ok=True)
    draw(1280, 720).save(os.path.join(ASSETS, "cover.jpg"), quality=86, optimize=True, progressive=True)
    square = draw(640, 640, seed=11).resize((320, 320), Image.LANCZOS)
    square.save(os.path.join(ASSETS, "cover-thumb.jpg"), quality=85, optimize=True)
    for name in ("cover.jpg", "cover-thumb.jpg"):
        path = os.path.join(ASSETS, name)
        print(f"{path} ({os.path.getsize(path) // 1024} KB)")


if __name__ == "__main__":
    main()
