#!/usr/bin/env python3
# /// script
# dependencies = ["fonttools", "brotli"]
# ///
"""Make the small font files in /assets/fonts from the full ones.

    uv run scripts/make-fonts.py

Run it when check-site.py says that a font lacks a character. The full fonts belong in scripts/.fonts, which git ignores.
They come from https://github.com/google/fonts, folder ofl:

    unifrakturmaguntia/UnifrakturMaguntia-Book.ttf
    alegreya/Alegreya[wght].ttf
    alegreya/Alegreya-Italic[wght].ttf
    lxgwwenkaitc/LXGWWenKaiTC-Bold.ttf
"""
from fontTools import subset
from fontTools.ttLib import TTFont

from sitelib import ROOT, characters, is_chinese

FULL = ROOT / 'scripts/.fonts'
SMALL = ROOT / 'assets/fonts'
# English, the languages around it, and their punctuation; main() adds what else the site uses
LATIN = {*range(0x20, 0x7F), *range(0xA0, 0x180), *range(0x2010, 0x2028), 0x2030, 0x2032, 0x2033, 0x2039, 0x203A, 0x20AC, 0x2122, 0x2212}


def cut(source, target, codes):
    options = subset.Options(flavor='woff2')
    options.drop_tables += ['meta']
    font = subset.load_font(FULL / source, options)
    cutter = subset.Subsetter(options)
    cutter.populate(unicodes=codes)
    cutter.subset(font)
    subset.save_font(font, SMALL / target, options)


def pack(source, target):
    """Whole, only packed: its licence keeps the name UnifrakturMaguntia for the unchanged font."""
    font = TTFont(FULL / source, recalcTimestamp=False)
    font.flavor = 'woff2'
    font.save(SMALL / target)


def main():
    SMALL.mkdir(parents=True, exist_ok=True)
    latin = LATIN | {ord(c) for c in characters() if not is_chinese(c)}
    # the English pages and the scenes need few Chinese characters; only the Chinese pages load the rest
    few = {ord(c) for c in characters(chinese_pages=False) if is_chinese(c)}
    rest = {ord(c) for c in characters() if is_chinese(c)} - few
    pack('UnifrakturMaguntia-Book.ttf', 'unifraktur.woff2')
    cut('Alegreya[wght].ttf', 'alegreya.woff2', latin)
    cut('Alegreya-Italic[wght].ttf', 'alegreya-italic.woff2', latin)
    cut('LXGWWenKaiTC-Bold.ttf', 'wenkai.woff2', few | latin)
    cut('LXGWWenKaiTC-Bold.ttf', 'wenkai-rest.woff2', rest)
    for file in sorted(SMALL.glob('*.woff2')):
        print(f'{file.name}: {file.stat().st_size:,} bytes')


if __name__ == '__main__':
    main()
