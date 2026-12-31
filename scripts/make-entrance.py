#!/usr/bin/env python3
# /// script
# dependencies = ["playwright==1.60.0", "pillow>=11.3"]
# ///
"""Photograph a scene at its four hours for the entrance on the home page.

    uv run scripts/make-entrance.py chromium 1298

Run it after a change that shows in the opening view. Writes assets/time/<year>-<hour>.webp and the small -s.webp.
"""
from datetime import datetime
from io import BytesIO

from PIL import Image
from playwright.sync_api import sync_playwright

from sitelib import BANKS, READY, ROOT, arguments, launch, site, without_weibei

EVENING = datetime(2026, 12, 30, 22)  # the stars follow the date, so the pictures keep to one
HOURS = {'dawn': 6.6, 'day': 12, 'dusk': 18, 'night': 22}
# left, top, right, bottom of the part that is used, in a photograph of 2880 x 1720
CUTS = {'1298': (20, 0, 2860, 1596), '1473': (0, 102, 2880, 1720)}
SIZES = {'': (1600, 899), '-s': (860, 483)}
BARE = 'body > *:not(canvas), body *:not(canvas) { visibility: hidden !important }'


def photograph(browser, address, hour):
    page = browser.new_page(viewport={'width': 1440, 'height': 860}, device_scale_factor=2, reduced_motion='reduce')
    page.clock.set_fixed_time(EVENING)
    without_weibei(page, address + '?*')  # letters in the scene come from the site's own fonts
    page.goto(f'{address}?skip&t={hour}')
    page.wait_for_function(READY, timeout=60_000)
    page.add_style_tag(content=BARE)
    page.wait_for_timeout(1500)
    picture = Image.open(BytesIO(page.screenshot())).convert('RGB')
    page.close()
    return picture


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
        browser.close()


if __name__ == '__main__':
    main()
