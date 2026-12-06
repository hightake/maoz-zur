"""Generates a light, warm paper texture (1920x1080) - projector friendly, no vignette."""
import sys, numpy as np
from PIL import Image, ImageFilter
rng = np.random.default_rng(7)
W, H = 1920, 1080
def noise(scale):
    small = rng.standard_normal((H // scale + 2, W // scale + 2)).astype(np.float32)
    im = Image.fromarray(small).resize((W + 2 * scale, H + 2 * scale), Image.BICUBIC)
    return np.asarray(im)[scale:scale + H, scale:scale + W]
base = np.array([241, 233, 216], np.float32)          # warm off-white
lum = 3.2 * noise(240) + 2.0 * noise(60) + 1.2 * noise(12) + 1.6 * rng.standard_normal((H, W))
# faint fibres
fib = np.zeros((H, W), np.float32)
for _ in range(900):
    x, y = rng.integers(0, W), rng.integers(0, H)
    L = rng.integers(8, 40); a = rng.uniform(0, np.pi)
    for t in range(L):
        xx = int(x + t * np.cos(a)); yy = int(y + t * np.sin(a))
        if 0 <= xx < W and 0 <= yy < H: fib[yy, xx] -= rng.uniform(2, 5)
import cv2
fib = cv2.GaussianBlur(fib, (0, 0), 0.7)
img = base[None, None, :] + (lum + fib)[..., None] * np.array([1.0, 1.0, 1.08])
# very slight warm unevenness (aged)
img[..., 2] -= 2.5 * (noise(400) + 1)
Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).save(sys.argv[1], quality=95)
