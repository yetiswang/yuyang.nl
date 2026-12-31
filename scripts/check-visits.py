#!/usr/bin/env python3
# /// script
# dependencies = ["playwright"]
# ///
"""Check the counting of visits (/visits.js): what is sent, and that it stays silent where it should.

    uv run scripts/check-visits.py chromium
    uv run scripts/check-visits.py webkit --base https://yuyang.nl

Nothing is counted by this check: the counter's address is caught in the browser, and so is every other site.
"""
import re
from contextlib import contextmanager
from urllib.parse import parse_qsl, urlsplit

from playwright.sync_api import sync_playwright

from sitelib import BANKS, PLAIN, READY, ROOT, Tally, arguments, launch, site

SITE = 'https://yuyang.nl'
COUNTER = 'https://yuyang-nl.goatcounter.com/count'
RIVER, CANAL = BANKS.values()
# a browser steered by a program is not counted, so the one of this check has to hide that it is
PERSON = "Object.defineProperty(Navigator.prototype, 'webdriver', { get: () => false })"


class Visitor:
    """A new browser at the site's real address, answered from `base`, and what it sent to the counter."""

    def __init__(self, tally, browser, base, person=True, reach=True):
        self.base, self.reach, self.sent = base, reach, []
        self.context = browser.new_context(viewport={'width': 1440, 'height': 900})
        if person:
            self.context.add_init_script(PERSON)
        self.context.route(re.compile('^https?:'), self.answer)  # not the pictures a scene makes in the browser
        self.page = self.context.new_page()
        # a scene that is left while it loads complains too, and that is no fault of the counter
        self.page.on('pageerror', lambda error: (RIVER not in self.page.url or 'visits.js' in (error.stack or ''))
                     and tally.check(False, f'{self.page.url}: {str(error)[:160]}'))

    def answer(self, route):
        url = route.request.url
        if url.startswith(COUNTER):
            self.sent.append({**dict(parse_qsl(urlsplit(url).query)), 'cookie': route.request.all_headers().get('cookie')})
            return route.fulfill(content_type='image/gif', body='') if self.reach else route.abort()
        if self.base != SITE and url.startswith(self.base):
            return route.continue_()
        if not url.startswith(SITE + '/'):
            return route.fulfill(content_type='text/html', body='another site')
        return route.fulfill(response=route.fetch(url=url.replace(SITE, self.base, 1)))

    def open(self, path, wait=700, **options):
        """Open a page and return what was sent since."""
        before = len(self.sent)
        self.page.goto(SITE + path, wait_until='commit' if path.startswith(RIVER) else 'load', **options)
        self.page.wait_for_function('document.readyState !== "loading"')
        self.page.wait_for_timeout(wait)
        return self.sent[before:]

    def kept(self):
        return set(self.page.evaluate('() => [...Object.keys(localStorage), ...Object.keys(sessionStorage)]'))


@contextmanager
def visitor(tally, browser, base, **options):
    someone = Visitor(tally, browser, base, **options)
    try:
        yield someone
    finally:
        someone.context.unroute_all(behavior='ignoreErrors')
        someone.context.close()


def on_every_page(tally, browser, base):
    context = browser.new_context()
    for file in sorted(ROOT.rglob('*.html')):
        path = '/' + file.relative_to(ROOT).as_posix().removesuffix('index.html')
        html = context.request.get(base + path).text()
        tally.check(html.count('<script src="/visits.js" defer></script>') == 1, f'{path} is not counted')
    for home in ('/', '/zh/'):
        tally.check('https://www.goatcounter.com/help/privacy' in context.request.get(base + home).text(), f'{home} does not say that visits are counted')
    context.close()


def plain_pages(tally, browser, base):
    with visitor(tally, browser, base) as someone:
        sent = someone.open('/blog/', referer='https://www.linkedin.com/feed/?who=1')
        tally.check([s.get('p') for s in sent] == ['/blog/'], f'/blog/ is counted as {sent}')
        tally.check(sent and sent[0].get('r') == 'https://www.linkedin.com/', f'of the other site more or less than its name is sent: {sent}')
        tally.check(sent and sent[0].get('t') and 'e' not in sent[0], f'the page has no title: {sent}')
        sent = someone.open('/projects/', referer=SITE + '/blog/')
        tally.check([(s['p'], s.get('r')) for s in sent] == [('/projects/', None)], f'a step inside the site is sent as {sent}')
        sent = someone.open(PLAIN)
        tally.check([s['p'] for s in sent] == ['/'], f'the plain home page is counted as {sent}')
        someone.page.eval_on_selector('.colophon a[href*="threejs.org"]', 'link => { link.target = "_blank"; link.click() }')
        someone.page.wait_for_timeout(300)
        last = (someone.sent or [{}])[-1]
        tally.check((last.get('p'), last.get('e')) == ('out/threejs.org', 'true'), f'a link to another site is sent as {last}')
        tally.check(not someone.context.cookies() and not any(s['cookie'] for s in someone.sent), 'a cookie is set or sent')
        tally.check(someone.kept() <= {'front', 'theme'}, f'the browser keeps {someone.kept()}')
        someone.page.evaluate("sessionStorage.setItem('came', 'android-app://com.linkedin.android/ ')")  # as the home page notes it
        sent = someone.open('/reading/')
        tally.check([s.get('r') for s in sent] == ['android-app://com.linkedin.android/'], f'an app a visitor came from is sent as {sent}')


def by_way_of_the_front_door(tally, browser, base):
    """`/` sends a new visitor to the river: one visit, and what brought them is not lost on the way."""
    with visitor(tally, browser, base) as someone:
        sent = someone.open('/?utm_source=card&who=1', wait=2500, referer='https://www.linkedin.com/feed/')
        tally.check(urlsplit(someone.page.url).path == RIVER, f'the front door leads to {someone.page.url}')
        tally.check([s['p'] for s in sent] == [RIVER], f'the front door is counted as {[s["p"] for s in sent]}')
        tally.check(sent and sent[-1].get('r') == 'https://www.linkedin.com/', f'the site a visitor came from is lost: {sent}')
        tally.check(sent and sent[-1].get('q') == '?utm_source=card', f'the mark in the address is lost, or more is sent: {sent}')
        tally.check('came' not in someone.kept(), 'the note of the home page is left in the browser')
        sent = someone.open(CANAL, referer=SITE + RIVER)
        tally.check([(s['p'], s.get('r')) for s in sent] == [(CANAL, None)], f'Utrecht after Jingde is sent as {sent}')
        sent = someone.open(RIVER + 'index.html', referer=SITE + CANAL)
        tally.check([s['p'] for s in sent] == [RIVER], f'Jingde has a second name: {sent}')
        # Chrome and Safari never run the counter on a home page that is being left; other browsers may
        someone.open(PLAIN)
        before = len(someone.sent)
        someone.page.evaluate("document.documentElement.classList.add('away')")
        someone.page.add_script_tag(url='/visits.js')
        someone.page.wait_for_timeout(300)
        tally.check(len(someone.sent) == before, 'the home page counts a visitor it sends on to the river')


def links_on_a_printed_sheet(tally, browser, base):
    """They are drawn, and a click on the drawing counts like any other. Research has one that leads to another site."""
    with visitor(tally, browser, base) as reader:
        reader.page.goto(SITE + RIVER + '?skip')
        reader.page.wait_for_function(READY, timeout=60_000)
        reader.page.locator('#pick button').last.click()
        reader.page.wait_for_function("window.__q.mode() === 'open'", timeout=20_000)
        name = reader.page.locator('#links a[href^="https://zhiyanatlas"]').text_content()
        out = []
        for y in range(250, 750, 24):  # down the left edge of the titles
            reader.page.mouse.move(340, y)
            if not out and reader.page.evaluate("document.querySelector('canvas').classList.contains('hit')"):
                with reader.context.expect_page():  # left open: WebKit answers no more clicks here once it is closed
                    reader.page.mouse.click(340, y)
                reader.page.wait_for_timeout(300)
                out = [s for s in reader.sent if s['p'].startswith('out/')]
        tally.check([(s['p'], s['t']) for s in out] == [('out/zhiyanatlas.com', name)], f'a click on "{name}" is sent as {out}')


def left_out(tally, browser, base):
    for door in ('/?count=off', '/blog/?count=off'):
        with visitor(tally, browser, base) as owner:
            sent = owner.open(door, wait=2000) + owner.open('/projects/')
            tally.check(not sent, f'after {door} there is still counted: {sent}')
            sent = owner.open('/blog/?count=on')
            tally.check(len(sent) == 1, f'after ?count=on is sent {sent}')
    if base != SITE:
        with visitor(tally, browser, base) as builder:
            builder.page.goto(base + '/blog/')
            builder.page.wait_for_timeout(700)
            tally.check(not builder.sent, 'the site on a local server is counted')
    with visitor(tally, browser, base, person=False) as program:
        tally.check(not program.open('/blog/'), 'a browser steered by a program is counted')


def without_the_counter(tally, browser, base):
    with visitor(tally, browser, base, reach=False) as someone:
        tally.check(len(someone.open('/blog/')) == 1, 'the page does not try to count')
        tally.check(someone.page.locator('h1').is_visible(), 'the page minds that the counter is away')


def main():
    args, tally = arguments(__doc__), Tally()
    with site(args.base) as base, sync_playwright() as playwright:
        browser = launch(playwright, args.engine)
        for check in (on_every_page, plain_pages, by_way_of_the_front_door, links_on_a_printed_sheet, left_out, without_the_counter):
            check(tally, browser, base)
        browser.close()
    tally.finish(f'visits, {args.engine}')


if __name__ == '__main__':
    main()
