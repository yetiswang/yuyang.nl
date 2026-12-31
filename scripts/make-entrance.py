#!/usr/bin/env python3
# /// script
# dependencies = ["playwright==1.60.0", "pillow>=11.3", "numpy>=2"]
# ///
"""Photograph a scene at its four hours for the entrance on the home page.

    uv run scripts/make-entrance.py chromium 1298

Run it after a change that shows in the opening view. Writes assets/time/<year>-<hour>.webp and the small -s.webp,
and <year>-map.webp, which tells living.js where the water is and where the light of the flame falls.
"""
import re
from datetime import datetime
from io import BytesIO

import numpy
from PIL import Image, ImageFilter
from playwright.sync_api import sync_playwright

from sitelib import BANKS, READY, ROOT, arguments, launch, site, without_weibei

EVENING = datetime(2026, 12, 30, 22)  # the stars follow the date, so the pictures keep to one
HOURS = {'dawn': 6.6, 'day': 12, 'dusk': 18, 'night': 22}
# left, top, right, bottom of the part that is used, in a photograph of 2880 x 1720
CUTS = {'1298': (20, 0, 2860, 1596), '1473': (0, 102, 2880, 1720)}
SIZES = {'': (1600, 899), '-s': (860, 483)}
# where each scene gives its water a colour, and the same line with a colour of our own
WATER = {'1298': ('c+=streaks(u,s)*(1.-uMist*.75);}', 'c=vec3(%s);}'),
         '1473': ('c=d.z>-.0004?heaven(d):water(d);', 'c=d.z>-.0004?heaven(d):vec3(%s);')}
BARE = 'body > *:not(canvas), body *:not(canvas) { visibility: hidden !important }'


def photograph(browser, address, hour, water=None, flame=True):
    page = browser.new_page(viewport={'width': 1440, 'height': 860}, device_scale_factor=2, reduced_motion='reduce')
    page.clock.set_fixed_time(EVENING)
    without_weibei(page, address + '?*')  # letters in the scene come from the site's own fonts
    if water:
        page.route(address + '?*', lambda route: route.fulfill(
            response=(reply := route.fetch()), body=replace_once(reply.text(), *water)))
    page.goto(f'{address}?skip&t={hour}')
    page.wait_for_function(READY, timeout=60_000)
    if not flame:
        page.locator('#keys button').filter(has_text=re.compile('the (lamp|candle)$')).first.dispatch_event('click')
        page.wait_for_timeout(4000)  # until the smoke is gone
    page.add_style_tag(content=BARE)
    page.wait_for_timeout(1500)
    picture = Image.open(BytesIO(page.screenshot())).convert('RGB')
    page.close()
    return picture


def replace_once(text, old, new):
    if text.count(old) != 1:
        raise SystemExit(f'WATER: this line of the scene has changed: {old}')
    return text.replace(old, new)


def make_map(shoot, year):
    """Above, the share of water in every spot: black water against white water shows it, reeds and all.
    Below, the share of the light that comes from the flame: the night with it against the night without it."""
    def values(picture):
        return numpy.asarray(picture.resize(SIZES[''], Image.Resampling.LANCZOS), float)

    line, painted = WATER[year]
    black, white = (values(shoot(HOURS['day'], water=(line, painted % shade))) for shade in ('0.', '1.2'))
    wet = (white - black).min(2)
    wet /= numpy.percentile(wet, 97)
    lit, dark = (values(shoot(HOURS['night'], flame=flame)).sum(2) for flame in (True, False))
    glow = (lit - dark) / (lit + 12)
    both = Image.new('L', (800, 900))
    for top, share, soft in ((0, wet, None), (450, glow, ImageFilter.MedianFilter(5))):
        layer = Image.fromarray((share.clip(0, 1) * 255).astype('uint8'))
        layer = layer.filter(soft) if soft else layer  # a leaf in the air differs between two photographs
        both.paste(layer.resize((800, 450), Image.Resampling.LANCZOS), (0, top))
    return both


def main():
    options = arguments(__doc__.splitlines()[0], *CUTS)
    with site(options.base) as base, sync_playwright() as playwright:
        browser = launch(playwright, options.engine)
        for name, hour in HOURS.items():
            picture = photograph(browser, base + BANKS[options.scene], hour).crop(CUTS[options.scene])
            for ending, size in SIZES.items():
                file = ROOT / f'assets/time/{options.scene}-{name}{ending}.webp'
                picture.resize(size, Image.Resampling.LANCZOS).save(file, quality=80, method=6)
                print(f'{file.name}: {file.stat().st_size:,} bytes')
        make_map(lambda hour, **changes: photograph(browser, base + BANKS[options.scene], hour, **changes)
                 .crop(CUTS[options.scene]), options.scene).save(ROOT / f'assets/time/{options.scene}-map.webp',
                                                                quality=55, method=6)
        browser.close()


if __name__ == '__main__':
    main()
