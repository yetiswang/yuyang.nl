#!/usr/bin/env python3
# /// script
# dependencies = ["pillow>=11.3", "numpy>=2"]
# ///
"""Make the grain through which the ink of the titles comes: uv run scripts/make-ink.py

Puts it into shared.css, a tile without seams. How much it lets through stands in its transparency.
Run scripts/stamp-css.py after it.
"""
import re
from base64 import b64encode
from io import BytesIO

import numpy
from PIL import Image

from sitelib import ROOT

SIDE = 128


def cloud(dice, size):
    """Random spots of about this many pixels. Made of waves that fit the tile, so its edges meet."""
    along = numpy.fft.fftfreq(SIDE)
    waves = numpy.exp(-2 * (numpy.pi * size / 2.35) ** 2 * (along ** 2 + along[:, None] ** 2))
    spots = numpy.fft.ifft2(numpy.fft.fft2(dice.standard_normal((SIDE, SIDE))) * waves).real
    return spots / spots.std()


def main():
    dice = numpy.random.default_rng(1298)
    grain = cloud(dice, 3) + 0.8 * cloud(dice, 9)
    share = numpy.clip(0.31 + 0.27 * grain, 0, 1)
    tile = Image.new('RGBA', (SIDE, SIDE))
    tile.putalpha(Image.fromarray((share * 255).astype('uint8')))
    file = BytesIO()
    tile.save(file, 'webp', quality=1, alpha_quality=20, method=6)
    css = ROOT / 'shared.css'
    text, found = re.subn(r'(--grain: url\("data:image/webp;base64,)[^"]*', r'\g<1>' + b64encode(file.getvalue()).decode(), css.read_text())
    if found != 1:
        raise SystemExit(f'shared.css has {found} places for the grain')
    css.write_text(text)


if __name__ == '__main__':
    main()
