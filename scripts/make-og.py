#!/usr/bin/env python3
# /// script
# dependencies = ["playwright==1.60.0", "pillow>=11.3"]
# ///
"""Make the pictures that messengers and social sites show beside a link.

    uv run scripts/make-og.py chromium

A post's picture carries its own title and date, above the bench in Utrecht for English and in Jingde for Chinese.
Run it after a new post, a changed title, or new entrance pictures (make-entrance.py). Type and colours are those of shared.css.
"""
from io import BytesIO

from PIL import Image
from playwright.sync_api import sync_playwright

from sitelib import ROOT, arguments, launch, site, without_weibei

STYLE = """
  body { width: 1200px; height: 630px; overflow: hidden; position: relative; }
  p:lang(zh-Hant) { font-family: Alegreya, var(--han); }  /* no fonts of this computer in a picture */
  h1 { line-height: 1.06; }
  h1:lang(zh-Hant) { line-height: 1.25; word-break: keep-all; }
  .card { padding: 54px 72px 0; }
  .card p { font-size: 36px; margin-top: 16px; color: var(--text-secondary); }
  img { position: absolute; left: 0; bottom: 0; width: 1200px; height: 630px; object-fit: cover; }
  .card + img { height: 206px; object-position: 50% 100%; }
  img.half { width: 600px; } img.half + img.half { left: 600px; }
  .over { position: absolute; inset: auto 0 0; padding: 190px 64px 44px; color: var(--paper);
          background: linear-gradient(rgb(var(--shade) / 0), rgb(var(--shade) / .82) 72%); }
  .over h1 { font-size: 132px; line-height: 1; }
  .over .han { font-size: .5em; margin-left: .35em; }
  .over p { font-size: 38px; margin-top: 14px; }
"""
SET = r"""async ([language, style, body]) => {
  document.documentElement.lang = language; document.documentElement.dataset.theme = 'light'
  document.head.insertAdjacentHTML('beforeend', `<style>${style}</style>`)
  document.body.className = ''; document.body.innerHTML = body
  document.body.offsetHeight  // starts the fonts
  await document.fonts.ready; await Promise.all([...document.images].map(image => image.decode()))
  const title = document.querySelector('.card h1')
  if (!title) return
  const texts = document.createTreeWalker(title, NodeFilter.SHOW_TEXT), words = new Intl.Segmenter(language, { granularity: 'word' })
  while (texts.nextNode()) {  // a line ends between words, also in Chinese, and never inside Self-Driving
    const text = texts.currentNode
    text.data = [...words.segment(text.data)].map(w => (w.isWordLike ? '\u200b' : '') + w.segment).join('').replaceAll('-\u200b', '-\u2060')
  }
  for (let size = 144; size === 144 || title.offsetHeight > 262 || title.scrollWidth > title.clientWidth; size -= 2) title.style.fontSize = `${size}px`
}"""
BOTH = '<img class="half" src="/assets/time/1298-day.webp"><img class="half" src="/assets/time/1473-day.webp">'
VIEWS = {  # file: (language, pictures, heading, words)
    'og-image.jpg': ('en', BOTH, 'Yuyang Wang', 'Managing science at a Dutch university'),
    'assets/og/home-zh.jpg': ('zh-Hant', BOTH, '王昱揚', '瞻彼闋者，虛室生白，吉祥止止'),
    'assets/og/time-1298.jpg': ('en', '<img src="/assets/time/1298-dawn.webp">', '1298<span class="han" lang="zh-Hant">大德二年</span>',
                                'Wooden type on a river bank in Jingde'),
    'assets/og/time-1473.jpg': ('en', '<img src="/assets/time/1473-dusk.webp">', '1473', 'A printer’s bench on the Oudegracht in Utrecht'),
}


def photograph(page, base, file, language, body):
    page.goto(base + '/404.html')
    page.evaluate(SET, [language, STYLE, body])
    Image.open(BytesIO(page.screenshot())).convert('RGB').save(ROOT / file, quality=86, optimize=True, progressive=True)
    print(f'{file}: {(ROOT / file).stat().st_size:,} bytes')


def post(page, address, chinese):
    page.goto(address)
    title, date = page.inner_html('.post-header h1'), page.inner_text('.post-header .date').split(' · ')[0]
    writer, bank = ('王昱揚，', 1298) if chinese else ('Yuyang Wang, ', 1473)
    return f'<div class="card"><h1>{title}</h1><p>{writer}{date}</p></div><img src="/assets/time/{bank}-day.webp">'


def main():
    options = arguments(__doc__.splitlines()[0])
    with site(options.base) as base, sync_playwright() as playwright:
        browser = launch(playwright, options.engine)
        page = browser.new_page(viewport={'width': 1200, 'height': 630})
        without_weibei(page, '**/shared.css*')
        for file, (language, pictures, heading, words) in VIEWS.items():
            photograph(page, base, file, language, f'{pictures}<div class="over"><h1>{heading}</h1><p>{words}</p></div>')
        for slug in sorted(file.parent.name for file in ROOT.glob('blog/*/index.html')):
            for start, language, ending in (('', 'en', ''), ('/zh', 'zh-Hant', '-zh')):
                body = post(page, f'{base}{start}/blog/{slug}/', bool(start))
                photograph(page, base, f'assets/og/{slug}{ending}.jpg', language, body)
        browser.close()


if __name__ == '__main__':
    main()
