#!/usr/bin/env python3
# /// script
# dependencies = ["playwright==1.60.0", "fonttools", "numpy", "pillow>=11.3"]
# ///
"""Compare the carved and printed characters of the Jingde bench with the free font they must be drawn from.

    uv run scripts/check-carved.py chromium

Looks at the pictures (the wheel, the prints, the seal) and at the 3D shapes of the large pieces.
The small characters in the tray and on the book are not compared.
Needs YujiMai-Regular.ttf (https://github.com/google/fonts, folder ofl/yujimai) and LXGWWenKaiTC-Bold.ttf in scripts/.fonts.
"""
import re

import numpy as np
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from playwright.sync_api import sync_playwright

from sitelib import ROOT, Tally, arguments, launch, site

SCENE = ROOT / 'time-travel'
YUJI, WENKAI = (ROOT / 'scripts/.fonts' / name for name in ('YujiMai-Regular.ttf', 'LXGWWenKaiTC-Bold.ttf'))
IN_YUJI = TTFont(YUJI, lazy=True).getBestCmap()
WHEEL = (ROOT / 'scripts/thousand-characters.txt').read_text(encoding='utf-8').strip()
LARGE = re.search("names='(.+?)'", (SCENE / 'wheel.js').read_text(encoding='utf-8'))[1]  # what the scene says its large pieces are
SIZE = 64  # pixels a side in which two drawings are compared
ALIKE = .94  # measured: .95 and more for the right typeface, .80 in the middle for Weibei

# the top of a piece, as corners of triangles, seen from above
TOP = """async names => {
  const { unpak } = await import('/time-travel/pak.js'), out = {}
  for (const [file, name] of names) {
    const bin = await unpak(await (await fetch('/time-travel/' + file)).arrayBuffer())
    const size = new DataView(bin).getUint32(0, true), all = JSON.parse(new TextDecoder().decode(new Uint8Array(bin, 4, size)))
    const { pos, nor, idx } = all[name], at = 4 + size
    const p = new Uint16Array(bin.slice(at + pos[0], at + pos[0] + pos[1] * 2)), n = new Int8Array(bin.slice(at + nor[0], at + nor[0] + nor[1]))
    const i = new Uint32Array(bin.slice(at + idx[0], at + idx[0] + idx[1] * 4))
    let high = 0
    for (let k = 2; k < p.length; k += 4) high = Math.max(high, p[k])
    const corners = []
    for (let k = 0; k < i.length; k += 3) {
      const t = [i[k], i[k + 1], i[k + 2]]
      if (t.every(v => p[v * 4 + 2] > high * .97 && n[v * 4 + 2] > 60)) corners.push(t.map(v => [p[v * 4], p[v * 4 + 1]]))
    }
    out[name] = corners
  }
  return out
}"""


def framed(ink):
    """The drawing cut to its ink, in one size and a little soft: place, scale and thin edges do not count."""
    rows, columns = np.where(ink > .5)
    part = ink[rows.min():rows.max() + 1, columns.min():columns.max() + 1]
    small = Image.fromarray((part * 255).astype(np.uint8)).resize((SIZE, SIZE), Image.Resampling.BOX)
    return np.asarray(Image.fromarray(np.pad(small, SIZE // 8)).filter(ImageFilter.GaussianBlur(2)), np.float32)


def drawn(character):
    font = ImageFont.truetype(YUJI if ord(character) in IN_YUJI else WENKAI, 200)
    image = Image.new('L', (300, 300))
    ImageDraw.Draw(image).text((150, 150), character, font=font, fill=255, anchor='mm')
    return np.asarray(image, np.float32) / 255


def seen_from_above(triangles):
    corners = np.array(triangles, np.float32)
    corners = (corners - corners.min((0, 1))) / np.ptp(corners.reshape(-1, 2), 0).max() * 280 + 10
    image = Image.new('L', (300, 300))
    for triangle in corners:
        ImageDraw.Draw(image).polygon([tuple(corner) for corner in triangle], fill=255)
    return np.asarray(image, np.float32)[::-1, ::-1] / 255  # up is up, and a carved piece is a mirror image


def alike(ink, character):
    return float(np.corrcoef(framed(ink).ravel(), framed(drawn(character)).ravel())[0, 1])


def picture(name):
    return np.asarray(Image.open(SCENE / name).convert('RGB'), np.float32)[..., 0] / 255


def drawings(page, base):
    """Every place where a character stands: (place, character, its ink)."""
    for file in ('glyphs.avif', 'gs-glyphs.avif'):
        sheet = picture(file)
        cell = sheet.shape[0] // 32
        for at, character in enumerate(WHEEL):
            row, column = (n * cell for n in divmod(at, 32))
            yield file, character, sheet[row:row + cell, column:column + cell]
    for at, character in enumerate(LARGE):
        yield f'print{at}.webp', character, picture(f'print{at}.webp')
    yield 'print.webp', LARGE[-1], picture('print.webp')
    yield 'seal.webp', '昱', picture('seal.webp')[70:-70, 70:-70]  # inside its frame
    page.goto(base + '/404.html')
    shapes = [('g-wheel.pak', f'H{at}', character) for at, character in enumerate(LARGE)] + [('g-bench.pak', 'M_hero', LARGE[-1])]
    tops = page.evaluate(TOP, [shape[:2] for shape in shapes])
    for file, name, character in shapes:
        yield f'{file} {name}', character, seen_from_above(tops[name])


def main():
    options, tally = arguments(__doc__.splitlines()[0]), Tally()
    with site(options.base) as base, sync_playwright() as playwright:
        browser = launch(playwright, options.engine)
        places = {}
        for place, character, ink in drawings(browser.new_page(), base):
            places.setdefault(place, []).append((alike(ink, character), character))
        browser.close()
    for place, found in places.items():
        other = [character for score, character in found if score < ALIKE]
        print(f'{place}: {len(found)} drawn, least alike {min(found)[1]} {min(found)[0]:.2f}')
        tally.check(not other, f"{place}: {len(other)} not from the free font, such as {''.join(other[:8])}")
    tally.finish('carved characters')


if __name__ == '__main__':
    main()
