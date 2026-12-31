#!/usr/bin/env python3
# /// script
# dependencies = ["playwright", "fonttools", "brotli", "pillow>=11.3"]
# ///
"""Check every plain page in a real browser: links, layout, type, theme, menu, the way to the scenes.

    uv run scripts/check-site.py chromium
    uv run scripts/check-site.py webkit --base https://yuyang.nl
"""
import json
import re
from io import BytesIO

from fontTools.ttLib import TTFont
from PIL import Image
from playwright.sync_api import sync_playwright

from sitelib import (BANKS, PLAIN, ROOT, Tally, arguments, characters, fingerprint, is_chinese, launch, loaded_fonts, site,
                     without_weibei)

SITE = 'https://yuyang.nl'
SCENES = ('index.html', 'ubench.js', 'ucellar.js')
WIDTHS = (1440, 390, 320)

READ_PAGE = """() => {
  const all = [...document.querySelectorAll('body *')], style = getComputedStyle;
  return {
    h1: document.querySelectorAll('h1').length,
    travel: document.querySelectorAll('nav a.travel[href="/time-travel/"]').length,
    ids: [...document.querySelectorAll('[id]')].map(e => e.id),
    links: [...document.querySelectorAll('a[href]')].map(a => a.href),
    capitals: all.filter(e => style(e).textTransform === 'uppercase').length,
    bars: all.filter(e => e.tagName !== 'BUTTON' && parseFloat(style(e).borderLeftWidth) > 1).length,
    lang: document.documentElement.lang,
  }
}"""

CONTRAST = """selector => {
  const light = colour => {
    const [r, g, b] = colour.match(/[\\d.]+/g).slice(0, 3)
      .map(v => (v /= 255) <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4)
    return .2126 * r + .7152 * g + .0722 * b
  }
  const text = document.querySelector(selector)
  let behind = text
  while (behind && getComputedStyle(behind).backgroundColor.endsWith(', 0)')) behind = behind.parentElement
  const a = light(getComputedStyle(text).color)
  const b = light(getComputedStyle(behind || document.body).backgroundColor)
  return (Math.max(a, b) + .05) / (Math.min(a, b) + .05)
}"""

THEME = '() => document.documentElement.dataset.theme'


def page_paths():
    files = (p.relative_to(ROOT).as_posix() for p in ROOT.rglob('*.html'))
    return sorted('/' + f.removesuffix('index.html') for f in files if not f.startswith('time-travel/'))


def sources(tally, context, base):
    """What every page must carry in its source, as the server sends it.

    The version of the stylesheet is its fingerprint, so a forgotten stamp shows. The line that
    drops the page fade on the way to a scene keeps Chrome 149 from freezing there.
    """
    sheets = {}
    for path in page_paths():
        html = context.request.get(base + path).text()
        version = (re.findall(r'href="/shared\.css\?v=(\w+)"', html) or ['none'])[0]
        if version not in sheets:
            sheets[version] = fingerprint(context.request.get(f'{base}/shared.css?v={version}').body())
        tally.check(sheets[version] == version, f'{path} does not ask for the present shared.css: run stamp-css.py')
        tally.check("addEventListener('pageswap'" in html, f'{path} fades into the scenes, which freezes Chrome 149')


def public_paths():
    return {*page_paths(), *BANKS.values()} - {'/404.html'}


def share_picture(path):
    """The picture that belongs to a page: posts and scenes have their own, the others use that of the home page."""
    chinese = path.startswith('/zh/')
    for year, scene in BANKS.items():
        if path == scene:
            return f'{SITE}/assets/og/time-{year}.jpg'
    if post := re.fullmatch(r'(?:/zh)?/blog/(.+)/', path):
        return f'{SITE}/assets/og/{post[1]}{"-zh" if chinese else ""}.jpg'
    return SITE + ('/assets/og/home-zh.jpg' if chinese else '/og-image.jpg')


def share_pictures(tally, context, base):
    """The picture that messengers show beside a link."""
    for path in sorted(public_paths()):
        html, wanted = context.request.get(base + path).text(), share_picture(path)
        tally.check(re.findall(r'<meta property="og:image" content="([^"]*)"', html) == [wanted], f'{path} does not show {wanted}')
        others = set(re.findall(r'<meta name="twitter:image" content="([^"]*)"', html)) - {wanted}
        tally.check(not others, f'{path} shows {others} on Twitter')
        tally.check('content="summary_large_image"' in html, f'{path} asks for a small share picture')
    for picture in sorted(set(map(share_picture, public_paths()))):
        reply = context.request.get(picture.replace(SITE, base))
        if reply.status != 200:
            tally.check(False, f'share picture {picture} is missing')
            continue
        size, weight = Image.open(BytesIO(reply.body())).size, len(reply.body())
        tally.check(size == (1200, 630) and weight < 300_000, f'share picture {picture} is {size}, {weight:,} bytes')


def sitemap_complete(tally, context, base):
    listed = re.findall(r'<loc>([^<]*)</loc>', context.request.get(base + '/sitemap.xml').text())
    wanted = {SITE + path for path in public_paths()}
    tally.check(len(listed) == len(set(listed)), 'the sitemap lists a page twice')
    tally.check(set(listed) == wanted, f'the sitemap lacks {sorted(wanted - set(listed))}, has too many {sorted(set(listed) - wanted)}')


def pages(tally, page, base):
    """Every page at three widths; returns the links inside the site."""
    links, others = set(), set()
    page.on('request', lambda request: request.url.startswith(base) or others.add(request.url))
    for path in page_paths():
        page.goto(base + path)
        for width in WIDTHS:
            page.set_viewport_size({'width': width, 'height': 900})
            over = page.evaluate('() => document.documentElement.scrollWidth - innerWidth')
            tally.check(over <= 0, f'{path} is {over}px too wide at {width}px')
        page.set_viewport_size({'width': 1440, 'height': 900})
        seen = page.evaluate(READ_PAGE)
        tally.check(seen['h1'] == 1, f'{path} has {seen["h1"]} main headings')
        tally.check(seen['travel'] == 1, f'{path} has no link to the time travels')
        tally.check(len(seen['ids']) == len(set(seen['ids'])), f'{path} uses an id twice')
        tally.check(seen['capitals'] == 0, f'{path} sets text in capitals')
        tally.check(seen['bars'] == 0, f'{path} has a side bar')
        tally.check(seen['lang'].startswith('zh') == path.startswith('/zh/'), f'{path} has the wrong language')
        early = page.eval_on_selector_all('link[as=font]', "links => links.map(l => l.href.match(/(\\w+)\\.woff2/)[1])")
        for name in early:
            tally.check(any(family.lower().startswith(name) for family in loaded_fonts(page)), f'{path} loads {name} for nothing')
        links |= {link.split('#')[0] for link in seen['links'] if link.startswith(base)}
    tally.check(not others, f'the pages ask other sites for {sorted(others)}')
    return links


def scene_links(tally, context, base):
    """Links the scenes build in script, as paths on this site.

    A post stands before its date, as a path or as a bare slug; a project is the last word of P() or PJ().
    """
    found = set()
    for name in SCENES:
        code = context.request.get(f'{base}/time-travel/{name}').text()
        posts = re.findall(r"'(?:blog/)?([a-z0-9-]+)/?','\d{1,2} [A-Z][a-z]+ 20\d\d'", code)
        dates = re.findall(r"'\d{1,2} [A-Z][a-z]+ 20\d\d'", code)
        tally.check(len(posts) == len(dates) > 0, f'{name}: {len(dates)} dated posts, {len(posts)} links found')
        found |= {f'blog/{slug}/' for slug in posts}
        projects = re.findall(r"\bPJ?\([^()]*?'([a-z-]+)'[,)]", code)
        found |= {f'{language}projects/{slug}/' for slug in projects for language in ('', 'zh/')}
        found |= set(re.findall(r"[WY]\+'([^']*[/#][^']*)'", code))
    return sorted(found - {'projects/', 'zh/projects/', 'blog/'})  # beginnings of longer links


def scene_words(tally, context, base):
    """The source of the scenes speaks of no trial and no work folder, and two captions say what is imagined."""
    texts = {}
    for file in sorted((ROOT / 'time-travel').iterdir()):
        if file.suffix in ('.html', '.js', '.css') and not file.name.startswith('three.'):
            reply = context.request.get(f'{base}/time-travel/{file.name}')
            tally.check(reply.status == 200, f'{file.name} is missing')
            texts[file.name] = reply.text()
            found = re.findall(r'(?i)throw-?\s?away|quality[\s-]+test|this test|for now|not production|prototype|/Users/|\w+\.py\b', texts[file.name])
            tally.check(not found, f'{file.name} speaks of a trial or a work folder: {found}')
    for name, words in (('index.html', 'The river bank is imagined.'), ('ucellar.js', 'A print shop in a wharf cellar is imagined')):
        tally.check(words in texts[name], f'{name} no longer says "{words}"')


def credits(tally, context, base):
    """Both home pages name the makers whose terms ask for it."""
    makers = ('unsplash.com/photos', 'Domtoren', 'Oudaen', 'creativecommons.org/licenses/by-sa/4.0', 'Pei_Lan.ogg', 'quant_ce_vendra.ogg', 'deep-star-maps-2020',
              'Hipparcos', 'AllWeatherJS')
    for home in ('/', '/zh/'):
        page = context.request.get(base + home).text()
        missing = [maker for maker in makers if maker not in page]
        tally.check(not missing, f'{home} does not name {missing}')


def fetched_ahead(tally, context, base):
    """The list that the crossing fetches ahead has every script a scene imports and every `.bin` it names, and none that is gone."""
    banks = json.loads((ROOT / 'time-travel/banks.json').read_text(encoding='utf-8'))
    for year, files in {'1298': ('index.html', 'wheel.js'), '1473': ('utrecht.html', 'ubench.js', 'ucellar.js')}.items():
        source = ''.join((ROOT / 'time-travel' / file).read_text(encoding='utf-8') for file in files)
        needed = set(re.findall(r"import\s*\{[^}]*\}\s*from\s*'\./([\w-]+\.js)'|import\('\./([\w-]+\.js)'\)|'([\w-]+\.bin)'", source))
        needed = {file for names in needed for file in names if file}
        for kind, lists in banks[year].items():
            missing = needed - set(lists['all'])
            tally.check(needed and not missing, f'banks.json, {year} {kind}: missing {sorted(missing)}')
            gone = [file for files in lists.values() for file in files if not (ROOT / 'time-travel' / file).exists()]
            tally.check(not gone, f'banks.json, {year} {kind}: no such file {gone}')


def links_work(tally, context, base, links):
    for link in sorted(links):
        tally.check(context.request.get(link).status == 200, f'dead link {link}')
    for link in scene_links(tally, context, base):
        path, _, anchor = link.partition('#')
        reply = context.request.get(f'{base}/{path}')
        tally.check(reply.status == 200, f'dead link in a scene: /{link}')
        tally.check(not anchor or f'id="{anchor}"' in reply.text(), f'a scene links to a missing part: /{link}')


def fonts_load(tally, page, base):
    page.goto(base + '/')
    for family in ('UnifrakturMaguntia', 'Alegreya'):
        tally.check(family in loaded_fonts(page), f'the home page did not load {family}')


def fonts_cover_the_site(tally, page, base):
    """Alegreya and WenKai are cut to what the site needs: a new post can need more."""
    latin = {c for c in characters() if c.isprintable() and not is_chinese(c)}
    few = {c for c in characters(chinese_pages=False) if is_chinese(c)}
    rest = {c for c in characters() if is_chinese(c)} - few
    total = 0
    for name, wanted in {'unifraktur': set(), 'alegreya': latin, 'alegreya-italic': latin,
                         'wenkai': few, 'wenkai-rest': rest}.items():
        reply = page.request.get(f'{base}/assets/fonts/{name}.woff2')
        if reply.status != 200:
            tally.check(False, f'{name}.woff2 is missing')
            continue
        total += len(reply.body())
        missing = wanted - set(map(chr, TTFont(BytesIO(reply.body())).getBestCmap()))
        tally.check(not missing, f'{name}.woff2 lacks {"".join(sorted(missing))}: run make-fonts.py')
    tally.check(total < 600_000, f'the fonts weigh {total:,} bytes together')


def chinese_without_weibei(tally, page, base):
    """Without Weibei the headings are in WenKai, and English pages load little of it."""
    without_weibei(page, '**/shared.css*')
    for path, files in (('/', {'wenkai'}), ('/zh/', {'wenkai', 'wenkai-rest'})):
        asked = set()
        page.on('request', lambda request: asked.update(re.findall(r'/fonts/(wenkai[a-z-]*)', request.url)))
        page.goto(base + path)
        page.wait_for_timeout(700)
        tally.check(asked == files, f'{path} without Weibei loads {sorted(asked)}')
    page.unroute('**/shared.css*')


def theme_is_kept(tally, page, base):
    page.goto(base + '/')
    before = page.evaluate(THEME)
    page.click('#theme-toggle')
    after = page.evaluate(THEME)
    tally.check(before != after, 'the theme button does nothing')
    page.goto(base + '/blog/')
    tally.check(page.evaluate(THEME) == after, 'the next page forgets the theme')


def phone_menu(tally, page, base):
    page.goto(base + '/blog/')
    page.set_viewport_size({'width': 390, 'height': 844})
    tally.check(not page.is_visible('nav .links'), 'the phone menu starts open')
    page.click('.nav-hamburger')
    tally.check(page.is_visible('nav a.travel'), 'the phone menu does not open')
    page.mouse.click(200, 700)
    tally.check(not page.is_visible('nav .links'), 'the phone menu does not close')
    page.set_viewport_size({'width': 1440, 'height': 900})


def contrast(tally, page, base):
    for theme in ('light', 'dark'):
        page.evaluate("theme => localStorage.setItem('theme', theme)", theme)
        page.goto(base + '/blog/building-plaudio/')
        for part in ('.date', '.post-body p', '.post-body a', '.category', '.share-label', 'pre code', 'nav a.travel'):
            ratio = page.evaluate(CONTRAST, part)
            tally.check(ratio >= 4.5, f'{part} in {theme}: contrast {ratio:.2f}')


def entrance(tally, page, base):
    """Into each scene with the keyboard, and back by its own link.

    In a tab of its own: leaving a scene while it loads breaks off its downloads, which is no error.
    """
    page = page.context.new_page()
    for number, (year, path) in enumerate(BANKS.items()):
        page.goto(base + '/')
        page.locator('.travel-spread .bank').nth(number).focus()
        page.keyboard.press('Enter')
        page.wait_for_url('**' + path)
        page.wait_for_selector('#stamp', state='attached')
        tally.check(year in page.text_content('#stamp'), f'the entrance to {year} leads elsewhere')
        back = page.locator('a:has-text("Plain site")').first
        tally.check(back.get_attribute('href') == PLAIN, f'{year} has no way back to the plain site')
        back.dispatch_event('click')
        page.wait_for_url(base + '/')
        tally.check(page.is_visible('.travel-spread'), f'the way back from {year} does not reach the home page')


def entrance_without_script(tally, page, base):
    page = page.context.browser.new_context(java_script_enabled=False).new_page()
    page.goto(base + '/')
    shown = page.locator('.travel-spread img[src]').count()
    tally.check(shown == 2, f'without JavaScript the entrance shows {shown} pictures')
    hrefs = [bank.get_attribute('href') for bank in page.locator('.travel-spread .bank').all()]
    tally.check(hrefs == list(BANKS.values()), f'without JavaScript the entrance leads to {hrefs}')


def main():
    args, tally = arguments(__doc__), Tally()
    with site(args.base) as base, sync_playwright() as playwright:
        browser = launch(playwright, args.engine)
        context = browser.new_context(viewport={'width': 1440, 'height': 900}, reduced_motion='reduce')
        page = context.new_page()
        tally.listen(page)
        page.goto(base + PLAIN)  # remembered from here on: `/` stays the plain home page
        for check in (sources, share_pictures, sitemap_complete, scene_words, credits, fetched_ahead):
            check(tally, context, base)
        links_work(tally, context, base, pages(tally, page, base))
        for check in (fonts_load, fonts_cover_the_site, chinese_without_weibei, theme_is_kept, phone_menu, contrast, entrance, entrance_without_script):
            check(tally, page, base)
        browser.close()
    tally.finish(f'site, {args.engine}')


if __name__ == '__main__':
    main()
