"""Turns the renders into small transparent images for the website: python art/export.py renders frontend/src/assets"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

source, target = map(Path, sys.argv[1:3])
for file in sorted(source.glob("*.png")):
    image = Image.open(file).convert("RGBA").resize((900, 900), Image.LANCZOS)
    pixels = np.asarray(image).astype(float)
    # The soft floor shadow runs to the edge of the picture. Fade it out so no straight cut shows.
    y, x = np.mgrid[0:900, 0:900]
    edge = np.minimum.reduce([x, 899 - x, y, 899 - y]) / 130
    pixels[..., 3] *= np.clip(edge, 0, 1) ** 1.2 * (pixels[..., 3] < 250) + (pixels[..., 3] >= 250)
    Image.fromarray(pixels.astype("uint8")).resize((720, 720), Image.LANCZOS).save(target / f"mitra-{file.stem}.webp", quality=86, method=6)
    print(file.stem, (target / f"mitra-{file.stem}.webp").stat().st_size // 1024, "KB")
