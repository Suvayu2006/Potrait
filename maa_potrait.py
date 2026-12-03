
import argparse
import math
import os
import random
import sys
import time

from PIL import Image, ImageDraw, ImageFont, ImageOps

PHRASE = "I LOVE YOU MAA"
LETTERS = PHRASE.replace(" ", "")        # skip spaces so every lit cell gets a letter
CELL_ASPECT = 0.6                         # cell width / cell height
MIN_BRIGHTNESS = 0.1                     # darker than this stays black


def load_brightness(path, cols):
    """Return (grid, rows) where grid[y][x] is brightness 0..1."""
    img = Image.open(path).convert("L")
    rows = max(1, round(cols * img.height / img.width * CELL_ASPECT))
    small = img.resize((cols, rows), Image.LANCZOS)
    px = small.load()
    grid = []
    for y in range(rows):
        row = []
        for x in range(cols):
            v = px[x, y] / 255
            row.append(v)
        grid.append(row)
    return grid, rows


def find_font(size):
    candidates = [
        "courbd.ttf",                                        # Windows Courier New Bold
        "C:/Windows/Fonts/courbd.ttf",
        "DejaVuSansMono-Bold.ttf",                           # Linux
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
        "/System/Library/Fonts/Menlo.ttc",                   # macOS
    ]
    for name in candidates:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def make_image(grid, rows, cols, out_path, cell_h=14):
    cell_w = round(cell_h * CELL_ASPECT)
    W, H = cols * cell_w, rows * cell_h
    canvas = Image.new("RGB", (W, H), (0, 0, 0))
    draw = ImageDraw.Draw(canvas)
    fonts = {}                                               # cache one font per size

    for y in range(rows):
        for x in range(cols):
            v = grid[y][x]
            if v < MIN_BRIGHTNESS:
                continue
            letter = LETTERS[(y * cols + x) % len(LETTERS)]
            size = max(6, round(cell_h * (0.6 + 0.4 * v)))   # brighter = bigger letters
            if size not in fonts:
                fonts[size] = find_font(size)
            gray = int(255 * min(1.0, 0.3 + 0.7 * v ** 0.8))
            draw.text(((x + 0.5) * cell_w, (y + 0.5) * cell_h), letter,
                      font=fonts[size], fill=(gray, gray, gray), anchor="mm")
    canvas.save(out_path)
    print(f"Saved {out_path} ({W}x{H})")


def live(grid, rows, cols, fps=20):
    """Animated version in the terminal: flowing letters + shimmer."""
    if os.name == "nt":
        os.system("")                                        # enable ANSI colours on Windows
    sys.stdout.write("\x1b[2J\x1b[?25l")                     # clear screen, hide cursor
    t0 = time.time()
    try:
        while True:
            t = time.time() - t0
            shift = int(t * 8)
            lines = []
            for y in range(rows):
                parts = []
                for x in range(cols):
                    v = grid[y][x] + math.sin(x * 0.15 + y * 0.1 + t * 2) * 0.04
                    if v < MIN_BRIGHTNESS:
                        parts.append(" ")
                        continue
                    if random.random() < 0.05:
                        v *= 0.6 + random.random() * 0.5
                    g = 232 + int(min(1.0, max(0.0, v)) * 23)          # 232..255 grayscale
                    letter = LETTERS[(y * cols + x + shift) % len(LETTERS)]
                    parts.append(f"\x1b[38;5;{g}m{letter}")
                lines.append("".join(parts))
            sys.stdout.write("\x1b[H" + "\x1b[0m\n".join(lines) + "\x1b[0m")
            sys.stdout.flush()
            time.sleep(1 / fps)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write("\x1b[0m\x1b[?25h\n")


def main():
    ap = argparse.ArgumentParser(description="Portrait made from the letters of a sentence")
    ap.add_argument("image", nargs="?", default="portrait.png", help="input photo")
    ap.add_argument("--cols", type=int, default=150, help="letters per row (default 150)")
    ap.add_argument("--out", default="maa_portrait.png", help="output PNG")
    ap.add_argument("--live", action="store_true", help="animate in the terminal instead")
    args = ap.parse_args()

    if args.live:
        cols = min(args.cols, 110)                           # keep it terminal-sized
        grid, rows = load_brightness(args.image, cols)
        live(grid, rows, cols)
    else:
        grid, rows = load_brightness(args.image, args.cols)
        make_image(grid, rows, args.cols, args.out)


if __name__ == "__main__":
    main()