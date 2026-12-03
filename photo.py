import sys
import numpy as np
from PIL import Image, ImageOps

src = sys.argv[1] if len(sys.argv) > 1 else "maa.png"

# crop box: (left, top, right, bottom) in pixels - made for the 1450x2576 photo.
# For another photo, change these 4 numbers so the box covers head and shoulders.
img = Image.open(src)
W, H = img.size
BOX = (int(W * 0.2276), int(H * 0.2096), int(W * 0.6414), int(H * 0.4814))   # same area, any photo size
im = img.convert("L").crop(BOX)
eq = ImageOps.equalize(im)
a = 0.35 * np.asarray(im) / 255 + 0.65 * np.asarray(eq) / 255   # more contrast, still natural
a = a ** 1.5                                                    # darker mid-tones = more range

h, w = a.shape
y, x = np.mgrid[0:h, 0:w]
d = np.sqrt(((x - w * 0.47) / (w * 0.40)) ** 2 + ((y - h * 0.45) / (h * 0.50)) ** 2)
mask = np.clip(1.2 - d, 0, 1) ** 0.9                            # fade edges to black
a = np.clip(a * mask * 1.15, 0, 1)
Image.fromarray((a * 255).astype("uint8")).save("portrait.png")
print("Saved portrait.png")