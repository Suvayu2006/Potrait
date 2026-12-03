import argparse
import random
from collections import defaultdict

from PIL import Image, ImageDraw

import maa_potrait as mp


def render_frames(grid, rows, cols, cell_h, seconds, fps, fade, hold):
    """Yield one grayscale PIL image per video frame."""
    cell_w = round(cell_h * mp.CELL_ASPECT)
    W, H = cols * cell_w, rows * cell_h
    canvas = Image.new("L", (W, H), 0)
    draw = ImageDraw.Draw(canvas)
    fonts = {}
    rng = random.Random(7)
    reveal = int(seconds * fps)

    # plan every lit cell: when it starts, how big, how bright, which letter
    schedule = defaultdict(list)
    for y in range(rows):
        for x in range(cols):
            v = grid[y][x]
            if v < mp.MIN_BRIGHTNESS:
                continue
            size = max(6, round(cell_h * (0.6 + 0.4 * v)))
            final = int(255 * min(1.0, 0.3 + 0.7 * v ** 0.8))
            letter = mp.LETTERS[(y * cols + x) % len(mp.LETTERS)]
            start = int(((y / rows) * 0.8 + rng.random() * 0.2) * reveal)   # sweep + jitter
            for f in range(fade):
                schedule[start + f].append((x, y, size, final, letter, f))

    last_frame = reveal + fade
    total = last_frame + int(hold * fps)
    for fi in range(total):
        for x, y, size, final, letter, f in schedule.get(fi, []):
            if size not in fonts:
                fonts[size] = mp.find_font(size)
            gray = int(final + (255 - final) * (1 - f / (fade - 1)) ** 2)   # white flash -> settle
            x0, y0 = x * cell_w, y * cell_h
            draw.rectangle([x0, y0, x0 + cell_w - 1, y0 + cell_h - 1], fill=0)
            draw.text((x0 + cell_w / 2, y0 + cell_h / 2), letter,
                      font=fonts[size], fill=gray, anchor="mm")
        yield canvas.copy() if fi % 1 == 0 else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("image", nargs="?", default="portrait.png")
    ap.add_argument("--cols", type=int, default=150)
    ap.add_argument("--seconds", type=float, default=20, help="how long the writing takes")
    ap.add_argument("--fps", type=int, default=20)
    ap.add_argument("--hold", type=float, default=3, help="seconds to show the finished portrait")
    ap.add_argument("--fade", type=int, default=8, help="frames each letter takes to settle")
    ap.add_argument("--gif", action="store_true", help="make a GIF instead of MP4")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    grid, rows = mp.load_brightness(args.image, args.cols)
    cell_h = 9 if args.gif else 12            # GIFs get smaller to stay a sane file size

    use_mp4 = not args.gif
    if use_mp4:
        try:
            import imageio.v2 as imageio
            import numpy as np
        except ImportError:
            print("imageio/numpy not installed -> making a GIF instead.")
            print("For MP4 run:  pip install imageio imageio-ffmpeg numpy")
            use_mp4 = False

    frames = render_frames(grid, rows, args.cols, cell_h, args.seconds, args.fps, args.fade, args.hold)

    if use_mp4:
        out = args.out or "maa_video.mp4"
        writer = imageio.get_writer(out, fps=args.fps, codec="libx264",
                                    quality=8, macro_block_size=1)
        n = 0
        for im in frames:
            a = np.asarray(im)
            a = a[: a.shape[0] // 2 * 2, : a.shape[1] // 2 * 2]          # even size for H.264
            writer.append_data(np.stack([a, a, a], axis=-1))
            n += 1
            if n % 50 == 0:
                print(f"  {n} frames...")
        writer.close()
    else:
        out = args.out or "maa_video.gif"
        imgs = list(frames)
        imgs[0].save(out, save_all=True, append_images=imgs[1:],
                     duration=int(1000 / args.fps), loop=0, optimize=True)
        n = len(imgs)

    print(f"Saved {out} ({n} frames, {n / args.fps:.1f} seconds)")


if __name__ == "__main__":
    main()
