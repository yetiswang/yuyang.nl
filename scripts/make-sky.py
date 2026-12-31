# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy", "pillow"]
# ///
"""Makes time-travel/stars.bin and time-travel/milky-way.webp from two of NASA's Deep Star Maps 2020.

Download hiptyc_2020_8k.exr and milkyway_2020_4k.exr from https://science.nasa.gov/svs/deep-star-maps-2020/, install ffmpeg, then:
uv run scripts/make-sky.py hiptyc_2020_8k.exr milkyway_2020_4k.exr

Both maps are for the year 2000: right ascension 0 in the middle, growing to the left, declination +90 at the top.
"""
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

OUT = Path(__file__).resolve().parent.parent / 'time-travel'
# how many stars of the whole sky are brighter than magnitude 1, 2, 3 and so on
COUNTS = [15, 48, 171, 513, 1602, 4800, 14000, 42000, 121000, 340000]
# light in the map against magnitude, for the brightest stars
BRIGHT = [42, 34.7, 30.2, 24.5, 19, 16.8, 13.7, 12.7, 9.2, 5.48], [0, .13, .5, .76, .97, 1.25, 1.58, 1.85, 2.23, 3.31]
SIRIUS, CANOPUS = (101.29, -16.71, -1.46), (95.99, -52.7, -.74)  # these two are too bright for the map
FAINTEST = 6.6
TO_GALAXY = np.array([[-.0548755604, -.8734370902, -.4838350155], [.4941094279, -.4448296300, .7469822445], [-.8676661490, -.1980763734, .4559837762]])


def read(path, width, height):
    """A map as red, green and blue, each a table of 32-bit numbers."""
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-pix_fmt', 'gbrpf32le', '-f', 'rawvideo', '-'], check=True, capture_output=True).stdout
    green, blue, red = np.frombuffer(raw, '<f4').reshape(3, height, width)
    return np.stack([red, green, blue])


def bell(width, reach):
    weights = np.exp(-.5 * (np.arange(-reach, reach + 1) / width) ** 2)
    return weights / weights.sum()


def soften(table, weights):
    """Blurs a map, which goes round from left to right and ends at top and bottom."""
    reach, height = len(weights) // 2, len(table)
    table = sum(w * np.roll(table, i - reach, 1) for i, w in enumerate(weights))
    edge = [(reach, reach)] + [(0, 0)] * (table.ndim - 1)
    padded = np.pad(table, edge, 'edge')
    return sum(w * padded[i:i + height] for i, w in enumerate(weights))


def stars(rgb):
    """Right ascension, declination, light and colour of every spot in the map, the brightest first."""
    height, width = rgb[0].shape
    light = .2126 * rgb[0] + .7152 * rgb[1] + .0722 * rgb[2]
    soft = soften(light, bell(1, 3).astype('f4'))
    y, x = np.nonzero(soft > .002)
    number = np.full((height, width), -1, np.int32)
    number[y, x] = np.arange(len(y))
    best, to = soft[y, x], np.arange(len(y))  # each point leads uphill to its brightest neighbour, and so to the top of its spot
    for down in (-1, 0, 1):
        for right in (-1, 0, 1):
            row, column = np.clip(y + down, 0, height - 1), (x + right) % width
            brighter = soft[row, column] > best
            best[brighter], to[brighter] = soft[row, column][brighter], number[row[brighter], column[brighter]]
    while (to[to] != to).any():
        to = to[to]
    top, spot = np.unique(to, return_inverse=True)
    total = lambda values: np.bincount(spot, values, len(top))
    here = light[y, x]
    flux = np.maximum(total(here), 1e-9)
    aside = (x - x[top][spot] + width // 2) % width - width // 2
    column, row = (x[top] + total(here * aside) / flux) % width, total(here * y) / flux
    declination, ascension = 90 - (row + .5) / height * 180, (.5 - (column + .5) / width) * 360 % 360
    found = np.stack([ascension, declination, flux * np.cos(np.radians(np.clip(declination, -89.5, 89.5))), *(total(c[y, x]) / flux for c in rgb)], 1)[flux > .004]
    return found[np.argsort(-found[:, 2])]


def magnitudes(found):
    order = np.arange(1, len(found) + 1)
    by_count = np.interp(np.log10(order), np.log10(COUNTS), range(1, len(COUNTS) + 1))
    by_light = np.interp(-np.log10(found[:, 2]), -np.log10(BRIGHT[0]), BRIGHT[1])
    result = np.where(order <= COUNTS[2], by_light, np.maximum(by_count, 3))
    for ascension, declination, magnitude in (SIRIUS, CANOPUS):
        result[np.hypot(found[:, 0] - ascension, found[:, 1] - declination).argmin()] = magnitude
    return result


def write_stars(found, magnitude):
    """Six bytes for each star the eye can see: right ascension, declination, magnitude, and colour from blue to red."""
    seen = np.argsort(magnitude, kind='stable')[:(magnitude < FAINTEST).sum()]  # the brightest first
    colour = np.clip((np.log2(found[seen, 3] / found[seen, 5]) + 1.1) / 2.9, 0, 1)
    table = np.zeros(len(seen), [('ascension', '<u2'), ('declination', '<u2'), ('magnitude', 'u1'), ('colour', 'u1')])
    table['ascension'], table['declination'] = np.round(found[seen, 0] / 360 * 65535), np.round((found[seen, 1] + 90) / 180 * 65535)
    table['magnitude'], table['colour'] = np.round((magnitude[seen] + 1.5) / 8.1 * 255), np.round(colour * 255)
    table.tofile(OUT / 'stars.bin')
    print('stars.bin', len(table), 'stars')


def write_milky_way(rgb, width=1536, height=384, reach=np.radians(45), fine=4):
    """The Milky Way laid out along itself: its middle in the middle, growing to the left, 45 degrees on both sides of it.
    A point is the square root of the light, less the even glow of the dark sky."""
    light = np.moveaxis(rgb, 0, -1)
    high, wide = light.shape[:2]
    brightest = np.percentile(light.reshape(high // 2, 2, wide // 2, 2, 3).mean((1, 3)), 99.95)
    along, across = np.meshgrid((.5 - (np.arange(width * fine) + .5) / (width * fine)) * 2 * np.pi, (.5 - (np.arange(height * fine) + .5) / (height * fine)) * 2 * reach)
    way = np.stack([np.cos(across) * np.cos(along), np.cos(across) * np.sin(along), np.sin(across)], -1) @ TO_GALAXY
    x = (.5 - np.arctan2(way[..., 1], way[..., 0]) / (2 * np.pi)) * wide - .5
    y = (.5 - np.arcsin(np.clip(way[..., 2], -1, 1)) / np.pi) * high - .5
    left, upper = np.floor(x).astype(int), np.floor(y).astype(int)
    right, down = (x - left)[..., None], (y - upper)[..., None]
    at = lambda row, column: light[np.clip(row, 0, high - 1), column % wide]
    band = (at(upper, left) * (1 - right) + at(upper, left + 1) * right) * (1 - down) + (at(upper + 1, left) * (1 - right) + at(upper + 1, left + 1) * right) * down
    band = soften(band.reshape(height, fine, width, fine, 3).mean((1, 3)), bell(1.2, 4))
    band = np.maximum(np.clip(band / brightest, 0, 1) - .022, 0)
    latitude = np.degrees(np.abs((.5 - (np.arange(height) + .5) / height) * 2 * reach))
    band *= np.clip((44 - latitude) / 6, 0, 1)[:, None, None] ** 2  # dark at both edges, or light there becomes rays towards the poles
    Image.fromarray((np.sqrt(band) * 255 + .5).astype('u1')).save(OUT / 'milky-way.webp', quality=88, method=6)
    print('milky-way.webp', (OUT / 'milky-way.webp').stat().st_size, 'bytes')


if __name__ == '__main__':
    found = stars(read(sys.argv[1], 8192, 4096))
    write_stars(found, magnitudes(found))
    write_milky_way(read(sys.argv[2], 4096, 2048))
