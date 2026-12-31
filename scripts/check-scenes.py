#!/usr/bin/env python3
# /// script
# dependencies = ["playwright", "pillow>=11.3"]
# ///
"""Check the two time-travel scenes, and the crossing between them, in a real browser.

    uv run scripts/check-scenes.py chromium 1298
    uv run scripts/check-scenes.py webkit 1473
    uv run scripts/check-scenes.py webkit 1473-fails    the scene cannot start, or loses its memory
    uv run scripts/check-scenes.py webkit 1473-use      small screens, a hidden tab
    uv run scripts/check-scenes.py webkit 1473-flame    lighting the lamp or the candle, and blowing it out
    uv run scripts/check-scenes.py webkit 1473-sound    what the first click on a page makes heard
    uv run scripts/check-scenes.py webkit 1473-water    the music that comes with watching the river or the canal
    uv run scripts/check-scenes.py webkit 1473-view     what is on the screen then, and the way back
    uv run scripts/check-scenes.py webkit 1473-trees    the trees and the bridge at Utrecht, and both in the water
    uv run scripts/check-scenes.py webkit 1473-sky      the stars of that year, and looking up at them
    uv run scripts/check-scenes.py webkit 1473-hours    changing the hour, also when its pictures do not come
    uv run scripts/check-scenes.py webkit 1473-leaving  the start of a crossing goes wrong
    uv run scripts/check-scenes.py webkit 1473-back     turning back, and the browser's own Back and Forward
    uv run scripts/check-scenes.py webkit front         yuyang.nl opens on the river
    uv run scripts/check-scenes.py webkit plain         who gets the plain page instead
    uv run scripts/check-scenes.py webkit paper         the way between the plain site and a scene
    uv run scripts/check-scenes.py webkit cross

The scenes show their state in `window.__q`; `?skip` leaves out the opening, `?t=12` sets the hour.
"""
import math
import re
import time
from datetime import datetime
from io import BytesIO
from statistics import mean, median
from zoneinfo import ZoneInfo

from PIL import Image, ImageChops, ImageStat
from playwright.sync_api import TimeoutError, sync_playwright

from sitelib import BANKS, PLAIN, READY, ROOT, Tally, arguments, launch, loaded_fonts, site

TITLES = {'1298': 'Jingde, 1298 · Yuyang Wang', '1473': 'Utrecht, 1473 · Yuyang Wang'}
OPEN = "() => window.__q && (window.__q.open || document.querySelector('#intro')?.classList.contains('off'))"
MODE = "() => typeof window.__q.mode === 'function' ? window.__q.mode() : window.__q.BE.mode"
VEIL = "() => { const o = document.querySelector('#over'); return getComputedStyle(o).visibility + o.className }"
VEIL_ON = "() => document.querySelector('#over').classList.contains('on')"
CAN_SKIP = """() => { const c = document.querySelector('#over')?.classList  // none while the next page is still arriving
  return !!c && c.contains('on') && !c.contains('last') }"""
LEFTOVERS = """() => ({
  body: document.body.classList.contains('cross'),
  pictures: document.querySelectorAll('#over img').length,
  arriving: document.documentElement.classList.contains('came'),
  hiddenStamp: getComputedStyle(document.querySelector('#stamp')).visibility !== 'visible',
  message: !!sessionStorage.getItem('cross'),
})"""
RAFT_ON_SCREEN = """() => {
  const {CX, cam} = window.__q, v = cam.position.clone().copy(CX.home.p)
  v.z += .05; v.project(cam)
  return [(v.x * .5 + .5) * innerWidth, (.5 - v.y * .5) * innerHeight]
}"""


def settle(page):
    page.wait_for_function(READY, timeout=45000)
    page.wait_for_timeout(700)


def quiet_page(browser, **options):
    options = {'viewport': {'width': 1280, 'height': 800}, 'reduced_motion': 'reduce', **options}
    return browser.new_context(**options).new_page()


def opens(tally, browser, base, year):
    """From the entrance on the home page to a scene that is ready to use."""
    page = quiet_page(browser)
    tally.listen(page)
    asked = []
    page.on('request', lambda request: asked.append(request.url))
    page.goto(base + PLAIN)
    page.locator(f'.bank[href="{BANKS[year]}"]').click()
    page.wait_for_url('**' + BANKS[year])
    page.wait_for_function(OPEN, timeout=50000)
    tally.check(year in page.text_content('#stamp'), f'{year}: the stamp shows another year')
    hrefs = page.evaluate("() => [...document.querySelectorAll('a[href]')].map(a => a.getAttribute('href'))")
    tally.check(not [h for h in hrefs if 'yuyang.nl' in h], f'{year}: links leave for the live site')
    fonts = {'UnifrakturMaguntia', 'Alegreya'} | ({'LXGW WenKai TC'} if year == '1298' else set())
    tally.check(fonts <= loaded_fonts(page), f'{year}: did not load {fonts - loaded_fonts(page)}')
    others = {url for url in asked if url.startswith('http') and not url.startswith(base)}
    tally.check(not others, f'{year}: asks other sites for {others}')


def opens_when_unpacking_is_refused(tally, browser, base, year):
    """Chrome 149 and older turn down decode() when many large pictures ask at once."""
    page = quiet_page(browser)
    page.add_init_script("""HTMLImageElement.prototype.decode = function () {
      return new Promise((_, no) => {
        const refuse = () => no(new DOMException('The source image cannot be decoded.', 'EncodingError'))
        this.complete ? refuse() : this.addEventListener('load', refuse)
      })
    }""")
    page.goto(base + BANKS[year] + '?skip&dpr=1')
    try:
        page.wait_for_function(OPEN, timeout=25000)
        tally.check(True, '')
    except TimeoutError:
        tally.check(False, f'{year} never opens when the browser refuses to unpack pictures ahead')


def message(tally, page, name, words, again):
    """The loading screen must say what happened, take the focus and offer a way out."""
    try:
        page.wait_for_selector('#out', timeout=12000)
    except TimeoutError:
        tally.check(False, f'{name}: nothing is said')
        return
    said = page.inner_text('#out')
    tally.check(words in said, f'{name}: it says "{said}"')
    tally.check(page.is_visible(f'#out a[href="{PLAIN}"]'), f'{name}: no link to the plain site')
    tally.check(page.is_visible('#out button') == again, f'{name}: "Try again" should {"" if again else "not "}be there')
    tally.check(page.evaluate("() => document.activeElement.closest('#out') !== null"), f'{name}: the focus stays behind')


def old_browser(tally, browser, base, year):
    """Chrome before 103 can unpack files, but not in the form the scenes use."""
    page = quiet_page(browser)
    page.add_init_script("""window.DecompressionStream = class {
      constructor(form) { throw new TypeError(`Unsupported compression format: '${form}'`) }
    }""")
    page.goto(base + BANKS[year])
    message(tally, page, f'{year} in an old browser', 'This scene needs 3D graphics', again=False)


def no_graphics(tally, browser, base, year):
    page = quiet_page(browser)
    page.add_init_script("""const real = HTMLCanvasElement.prototype.getContext
      HTMLCanvasElement.prototype.getContext = function (kind, ...rest) {
        return /webgl/.test(kind) ? null : real.call(this, kind, ...rest)
      }""")
    page.goto(base + BANKS[year])
    message(tally, page, f'{year} without 3D graphics', 'This scene needs 3D graphics', again=False)


def file_missing(tally, browser, base, year):
    page = quiet_page(browser)
    page.route('**/*.pak', lambda route: route.abort('connectionreset'))
    page.goto(base + BANKS[year])
    message(tally, page, f'{year} with a file missing', 'did not arrive', again=True)
    page.unroute('**/*.pak')
    if page.is_visible('#out button'):
        page.click('#out button')
        page.wait_for_function(OPEN, timeout=30000)
        tally.check(not page.is_visible('#out'), f'{year}: "Try again" does not open the scene')


def sounds_missing(tally, browser, base, year):
    page = quiet_page(browser)
    page.route('**/*.mp3', lambda route: route.abort('connectionreset'))
    page.goto(base + BANKS[year])
    page.wait_for_function(OPEN, timeout=30000)
    tally.check(not page.query_selector('#out'), f'{year}: a missing sound stops the scene')


def memory_taken(tally, browser, base, year):
    """Phones take the graphics memory away from a page after switching apps."""
    page = quiet_page(browser)
    page.goto(base + BANKS[year] + '?skip&dpr=1')
    settle(page)
    page.evaluate("() => document.querySelector('#c').getContext('webgl2').getExtension('WEBGL_lose_context').loseContext()")
    message(tally, page, f'{year} after losing its memory', 'closed to free memory', again=True)
    tally.check(page.get_attribute('#snd', 'aria-pressed') == 'false', f'{year}: the sound plays on without a scene')


def arrival_fails(tally, browser, base, year):
    """The last picture of the crossing lies over everything when the other bank does not start."""
    page = quiet_page(browser)
    page.goto(base + '/robots.txt')
    page.evaluate("""to => sessionStorage.setItem('cross', JSON.stringify({
      to, t: Date.now(), pic: [], words: [to, '', 'here', '', '', ''], first: true }))""", int(year))
    page.route('**/*.pak', lambda route: route.abort('connectionreset'))
    page.goto(base + BANKS[year])
    message(tally, page, f'{year}, arriving with a file missing', 'did not arrive', again=True)


def strangers_error(tally, browser, base, year):
    """Browser extensions and in-app browsers fail in the same window; the scene goes on."""
    page = quiet_page(browser)
    page.add_init_script("""addEventListener('DOMContentLoaded', () => {
      setTimeout(() => { throw Error('not ours') }, 200)
      const script = document.createElement('script')
      script.src = 'http://127.0.0.1:9/not-ours.js'
      document.head.append(script)
    })""")
    page.goto(base + BANKS[year] + '?skip&dpr=1')
    settle(page)
    page.wait_for_timeout(1500)
    tally.check(not page.query_selector('#out'), f"{year}: a stranger's error covers a scene that works")
    tally.check(not page.query_selector('[inert]'), f"{year}: a stranger's error locks a scene that works")


def download_stalls(tally, browser, base, year):
    """A file that neither comes nor fails; when it comes after all, the scene opens."""
    page, held = quiet_page(browser), []
    page.add_init_script("""const real = setInterval
      window.setInterval = (work, wait) => real(work, wait === 1000 ? 150 : wait)  // seconds pass faster""")
    page.route('**/*.pak', lambda route: held.append(route))
    page.goto(base + BANKS[year])
    message(tally, page, f'{year} with a download that stalls', 'did not arrive', again=True)
    for route in held:
        route.continue_()
    page.unroute('**/*.pak')
    page.wait_for_function(OPEN, timeout=30000)
    page.wait_for_timeout(400)
    tally.check(not page.query_selector('#out') and not page.query_selector('[inert]'),
                f'{year}: the message stays when the file arrives after all')


def head(tally, browser, base, year):
    """What search engines, shared links and the browser tab show, and a page without JavaScript."""
    page = quiet_page(browser, java_script_enabled=False)
    page.goto(base + BANKS[year])
    get = lambda selector, name: (page.locator(selector).first.get_attribute(name) or '') if page.locator(selector).count() else ''
    tally.check(page.title() == TITLES[year], f'{year}: the title is "{page.title()}"')
    tally.check(get('link[rel=canonical]', 'href') == 'https://yuyang.nl' + BANKS[year], f'{year}: wrong canonical address')
    tally.check(get('link[rel=icon]', 'href') == '/favicon.svg', f'{year}: no icon')
    for name in ('meta[name=description]', 'meta[property="og:title"]', 'meta[property="og:image"]'):
        tally.check(get(name, 'content'), f'{year}: {name} is empty')
    tally.check(page.is_visible(f'#out a[href="{PLAIN}"]'), f'{year}: no way out without JavaScript')


def across(page, target, skip):
    """Wait until the crossing has reached `target`; returns the seconds it took."""
    start = time.time()
    page.wait_for_function(VEIL_ON, timeout=20000)
    while target not in page.url and time.time() - start < 70:
        if skip:
            try:
                if page.evaluate(CAN_SKIP):
                    page.keyboard.press('ArrowRight')
            except Exception as gone:  # the page can leave between the question and the key
                if 'context was destroyed' not in str(gone) and 'navigat' not in str(gone).lower():
                    raise
        page.wait_for_timeout(200)
    page.wait_for_url(f'**/{target}*', timeout=30000, wait_until='commit')
    page.wait_for_function('() => window.__q && window.__q.open', timeout=60000)
    page.wait_for_timeout(500)
    return time.time() - start


def free_again(tally, page, year):
    mode, veil, left = page.evaluate(MODE), page.evaluate(VEIL), page.evaluate(LEFTOVERS)
    tally.check(mode == 'idle' and veil.startswith('hidden') and not any(left.values()),
                f'{year} is not free to use after the crossing: {mode}, {veil}, {left}')


def crossing(tally, browser, base):
    """Over with the raft, back by the stamp, and the browser's Back button."""
    page = browser.new_context(viewport={'width': 1100, 'height': 720}).new_page()
    tally.listen(page)
    page.goto(base + '/time-travel/utrecht.html?skip&dpr=1&t=12')
    settle(page)
    page.click('#sky')
    tally.check(soon(page, f"() => ({HOUR})() === 'Dusk'"), 'one click does not lead from day to dusk')
    hour = page.inner_text('#sky')
    page.click('#snd')

    x, y = page.evaluate(RAFT_ON_SCREEN)
    page.mouse.move(x - 4, y)
    page.mouse.move(x, y)
    page.wait_for_timeout(350)
    tally.check(page.inner_text('#tag') == 'Cross to 1298', f'the raft says "{page.inner_text("#tag")}"')
    page.mouse.click(x, y)
    across(page, 'index.html', skip=True)
    free_again(tally, page, '1298')
    tally.check(hour in page.inner_text('#sky'), f'the hour {hour} did not come along: {page.inner_text("#sky")}')
    tally.check('off' in page.inner_text('#snd'), 'the sound came back on')
    header = page.evaluate("() => getComputedStyle(document.querySelector('header')).animationName")
    tally.check(header == 'none', f'the header plays the opening of the loading screen after a crossing: {header}')

    page.click('#stamp')
    seconds = across(page, 'utrecht.html', skip=False)
    tally.check(seconds < 24, f'the second crossing took {seconds:.0f}s')
    free_again(tally, page, '1473')
    tally.check(page.inner_text('#sky') == hour, 'the hour changed on the way back')

    page.go_back(wait_until='commit')
    page.wait_for_timeout(800)
    settle(page)
    page.wait_for_timeout(2500)
    tally.check('index.html' in page.url, f'Back leads to {page.url}')
    free_again(tally, page, '1298')


SIZES = ((320, 568), (360, 740), (390, 844), (701, 900), (740, 360), (768, 1024), (820, 1180), (844, 390), (980, 700),
         (1024, 768), (1110, 760), (1194, 834), (1250, 800), (1440, 860))
COVERED = """() => [...document.querySelectorAll('header a, header button, #pick button, #stamp, #down, #tune a')].filter(control => {
  const box = control.getBoundingClientRect()
  if (!box.width || !control.checkVisibility({checkOpacity: true, checkVisibilityCSS: true})) return false
  const inside = [[.5, .5], [.08, .2], [.92, .2], [.08, .8], [.92, .8]]
  return inside.some(([x, y]) => {
    const top = document.elementFromPoint(box.left + x * box.width, box.top + y * box.height)
    return !top || top.closest('a, button') !== control
  })
}).map(control => control.innerText.replace(/\\s+/g, ' '))"""
TOGETHER = """() => {
  const lines = ['header', '#pick', '#hint', '#stamp'].flatMap(name => {
    const texts = document.createTreeWalker(document.querySelector(name) || new Text(), NodeFilter.SHOW_TEXT), found = []
    while (texts.nextNode()) {
      if (!texts.currentNode.parentElement.checkVisibility({checkOpacity: true, checkVisibilityCSS: true})) continue
      const range = document.createRange()
      range.selectNodeContents(texts.currentNode)
      for (const box of range.getClientRects()) found.push({name, box, words: texts.currentNode.data.trim()})
    }
    return found
  })
  return lines.flatMap((one, i) => lines.slice(i + 1).filter(other => other.name !== one.name && one.box.left < other.box.right
    && other.box.left < one.box.right && one.box.top < other.box.bottom && other.box.top < one.box.bottom).map(other => one.words + ' / ' + other.words))
}"""
ONE_LINE = """() => { const name = document.querySelector('h1'), size = parseFloat(getComputedStyle(name).fontSize)
  return name.getBoundingClientRect().height < size * 1.5 && document.querySelector('header nav').getBoundingClientRect().right <= innerWidth }"""
ROW = """() => {
  const words = [...document.querySelectorAll('#pick span')].filter(word => word.checkVisibility({checkOpacity: true, checkVisibilityCSS: true}))
  return {seen: words.map(word => word.textContent), ends: Math.max(...words.map(word => word.getBoundingClientRect().bottom)),
    pale: parseFloat(getComputedStyle(document.querySelector('header'), '::before').height)}
}"""
PRINT = """async place => {  // the large character on the sheet is the one in print<place>.webp
  const file = new Image()
  file.src = `print${place}.webp`
  await file.decode()
  const [shown, asked] = [window.__q.sheet.material.uniforms.tP.value.image, file].map(picture => {
    const small = new OffscreenCanvas(64, 64).getContext('2d')
    small.drawImage(picture, 0, 0, 64, 64)
    return small.getImageData(0, 0, 64, 64).data
  })
  return shown.every((value, i) => Math.abs(value - asked[i]) < 4)
}"""
LETTERS = """window.letters = []  // every piece of text that is drawn on a canvas
  const draw = CanvasRenderingContext2D.prototype.fillText
  CanvasRenderingContext2D.prototype.fillText = function (text, ...place) { window.letters.push(text); return draw.call(this, text, ...place) }"""
WORDS = {'People': '同舟', 'Tools': '利器', 'Ideas': '新知', 'Funding': '共濟', 'Research': '求索'}
HOUR = "() => (document.querySelector('#sky b') || document.querySelector('#sky')).textContent"
DUSK = {'1298': '**/dusk.webp', '1473': '**/u-*_dusk.avif'}
NIGHT = {'1298': '**/dawn.webp', '1473': '**/u-*_night.avif'}  # the crossing goes by night
DARK = {'1298': '() => window.__q.U.uNt.value', '1473': '() => window.__q.U.uN.value'}
AUDIO = {'1298': '() => (window.__q.ac() || [])[0]', '1473': '() => window.__q.BE.sound()[0]'}


def noon(browser, base, year, hour=12, **options):
    page = quiet_page(browser, **options)
    page.goto(base + BANKS[year] + f'?skip&dpr=1&t={hour}')
    settle(page)
    return page


HURRY = """const real = setTimeout  // window.hurry makes the long limits ten times shorter, once the scene is open
  window.setTimeout = (work, wait, ...rest) => real(work, window.hurry && wait >= 9000 ? wait / 10 : wait, ...rest)"""


def in_a_hurry(browser, base, year):
    page = quiet_page(browser)
    page.add_init_script(HURRY)
    page.goto(base + BANKS[year] + '?skip&dpr=1&t=12')
    settle(page)
    page.evaluate('() => { window.hurry = true }')
    return page


class Held:
    """Requests that neither come nor fail, also not when later ones are let through."""
    def __init__(self, page, pattern):
        self.waiting, self.through = [], False
        page.route(pattern, self.meet)

    def meet(self, route):
        if self.through:
            route.continue_()
        else:
            self.waiting.append(route)

    def end(self):
        for route in self.waiting:
            route.abort()


def soon(page, condition, argument=None, timeout=8000):
    try:
        page.wait_for_function(condition, arg=argument, timeout=timeout)
        return True
    except TimeoutError:
        return False


def told(page, words):
    return soon(page, """words => { const told = document.querySelector('#told')
      return !!told && told.checkVisibility({checkOpacity: true, checkVisibilityCSS: true}) && told.innerText.includes(words) }""", words)


def words_and_pieces(tally, browser, base, year):
    """In Jingde every theme has its Chinese word, and the piece on the type table is one character of that word."""
    if year != '1298':
        return
    page = noon(browser, base, year)
    row = page.locator('#pick button').evaluate_all("all => all.map(one => [one.querySelector('b').textContent, one.querySelector('span').textContent])")
    tally.check(dict(row) == WORDS, f'{year}: below the table stands {dict(row)}')
    named = page.evaluate("() => window.__q.PK.filter(thing => /^w[0-9]$/.test(thing.k)).map(thing => thing.label)")
    tally.check({theme: word for word, theme in named} == WORDS, f'{year}: the pieces on the table are called {named}')
    pieces = page.evaluate('() => window.__q.WH().heroes.map(piece => piece.c)')
    tally.check(len(pieces) == 5 and all(piece in word for piece, word in zip(pieces, WORDS.values())), f'{year}: the pieces are {pieces}')


# how far the window reaches to the left and down, in radians
EDGES = """() => { const {lk, cam} = window.__q, half = cam.fov * Math.PI / 360; return [lk[0] - Math.atan(Math.tan(half) * cam.aspect), lk[1] - half] }"""


def beer_and_wharf(tally, browser, base, year):
    """The beer and the wharf can be pointed at in the picture. They say what they are and link to where that is written. The bare bench says nothing."""
    if year != '1473':
        return
    page = quiet_page(browser)
    page.goto(base + BANKS[year] + '?skip&dpr=1&t=12')
    settle(page)
    page.wait_for_timeout(1200)
    spots = page.evaluate("""() => { const {cam, BE} = window.__q, seen = v => { v.project(cam); return [(v.x + 1) / 2 * innerWidth, (1 - v.y) / 2 * innerHeight] }
      return {Beer: seen(BE.W(-.398, -.05, .06)), Wharf: [innerWidth * .146, innerHeight * .625], '': seen(BE.W(-.58, -.16, 0))} }""")
    for name, spot in spots.items():
        page.mouse.move(*spot)
        page.wait_for_timeout(300)
        said = page.evaluate("() => { const tag = document.querySelector('#tag'); return tag.classList.contains('on') ? tag.textContent : '' }")
        tally.check(said == name, f'{year}: pointing at {name or "the bare bench"} says "{said}"')
        if not name:
            continue
        page.mouse.click(*spot)
        page.wait_for_timeout(900)
        head = page.inner_text('#cap h2') if page.is_visible('#cap') else ''
        links = page.locator('#cap small a').evaluate_all('all => all.map(a => a.href)')
        tally.check(head == name, f'{year}: a click on {name} opens "{head}"')
        tally.check(len(links) == {'Beer': 2, 'Wharf': 3}[name] and all(link.startswith('https://') for link in links), f'{year}: sources of {name}: {links}')
        page.keyboard.press('Escape')
        page.wait_for_timeout(2000)
        tally.check(not page.is_visible('#cap'), f'{year}: {name} does not close')
    for width, height in (1280, 800), (2560, 1080), (844, 390), (390, 844):
        page.set_viewport_size({'width': width, 'height': height})
        page.evaluate("() => [...document.querySelectorAll('#keys button')].find(b => b.textContent === 'Wharf').click()")
        page.wait_for_timeout(1500)
        opened, _ = page.evaluate(EDGES)
        page.evaluate('() => window.__q.look(-3, -1, true)')
        left, low = page.evaluate(EDGES)
        # the picture ends at 1.26 to the left; the corners of the window reach a little further than its middle
        tally.check(min(opened, left) > -1.14 and low > -.71, f'{year}: at the wharf a window of {width}x{height} opens at {opened:.2f} and can look left to {left:.2f}, down to {low:.2f}')
        page.keyboard.press('Escape')
        page.wait_for_timeout(1500)
    page.context.close()


def every_word_prints(tally, browser, base, year):
    """Each of the five words prints a sheet of its own: the theme, the Chinese word, and the large character that belongs to it."""
    if year != '1298':
        return
    page = quiet_page(browser)
    page.add_init_script(LETTERS)
    page.goto(base + BANKS[year] + '?skip&dpr=1&t=12')
    settle(page)
    for place, (theme, word) in enumerate(WORDS.items()):
        page.evaluate('() => { window.letters = [] }')
        page.locator('#pick button').nth(place).click()
        tally.check(soon(page, "() => window.__q.mode() === 'open'", timeout=20000), f'{year}: {theme} does not print')
        letters = page.evaluate('() => window.letters')
        tally.check(theme in letters and word in ''.join(letters), f'{year}: the sheet of {theme} says {letters}')
        tally.check(page.evaluate(PRINT, place), f'{year}: the sheet of {theme} carries another large character')
        page.click('#x')
        soon(page, "() => window.__q.mode() === 'idle'")


def controls_apart(tally, browser, base, year):
    """No control lies on another one, from a small phone to a desktop."""
    small = [size for size in SIZES if min(size) < 700]  # these get the lighter models for phones
    for sizes in (small, [size for size in SIZES if size not in small]):
        page = noon(browser, base, year, viewport={'width': sizes[0][0], 'height': sizes[0][1]})
        fit(tally, page, year, sizes, words=year == '1298')
        page.context.close()


def far_right(browser, base, hour):
    """The river scene without its words, turned to the right and up as far as it goes, in shades of grey."""
    page = quiet_page(browser, viewport={'width': 1440, 'height': 860})
    page.goto(f'{base}{BANKS["1298"]}?skip&dpr=1&t={hour}')
    settle(page)
    page.add_style_tag(content='header, #stamp, #hint, #pick, #over, #told { opacity: 0 !important }')
    page.click('#gaze', force=True)
    page.wait_for_timeout(900)
    for _ in range(4):
        page.mouse.move(1100, 200)
        page.mouse.down()
        page.mouse.move(700, 420, steps=4)
        page.mouse.move(250, 700, steps=4)
        page.mouse.up()
        page.wait_for_timeout(200)
    page.wait_for_timeout(1200)
    return Image.open(BytesIO(page.screenshot())).convert('L')


def photo_goes_on(tally, browser, base, year):
    """Past its sides the photo of the mountains goes on with another part of itself, without a knife-edge or stripes."""
    if year != '1298':
        return
    day = far_right(browser, base, 12)
    light = lambda box: median(day.crop(box).getdata())
    half = (light((840, 430, 880, 470)) + light((940, 230, 980, 270))) / 2  # between the last mountain and the sky
    skyline = [next((y for y in range(100, 560) if all(day.getpixel((x, y + i)) < half for i in range(4))), 560) for x in range(790, 980)]
    knife = max(min(skyline[i - 14], skyline[i + 14]) - skyline[i] for i in range(14, len(skyline) - 14))
    tally.check(min(skyline) < 400 and knife < 12, f'the last mountain on the right ends in a knife-edge, {knife} points sharp')
    ledge = max([skyline[i + 5] - skyline[i] for i in range(70, 130) if abs(skyline[i] - skyline[i - 7]) < 3], default=0)
    tally.check(ledge < 12, f'the last mountain on the right is cut off, {ledge} points straight down after a level top')
    row = list(far_right(browser, base, 6.4).crop((0, 0, 1440, 120)).resize((1440, 1), Image.Resampling.BOX).convert('F').getdata())
    stripe = max(abs(row[i] - (row[i - 8] + row[i + 8]) / 2) for i in range(8, 1432))
    tally.check(stripe < 1.8, f'stripes above the photo, {stripe:.1f} strong')


def fit(tally, page, year, sizes, words=False):
    for width, height in sizes:
        page.set_viewport_size({'width': width, 'height': height})
        page.wait_for_timeout(900)
        covered = page.evaluate(COVERED)
        tally.check(not covered, f'{year} at {width}x{height}: covered are {covered}')
        together = page.evaluate(TOGETHER)
        tally.check(not together, f'{year} at {width}x{height}: these run into each other: {together}')
        tally.check(page.evaluate(ONE_LINE), f'{year} at {width}x{height}: the name breaks, or the menu runs off the page')
        if words:
            row = page.evaluate(ROW)
            tally.check(row['seen'] == list(WORDS.values()), f'{year} at {width}x{height}: of the words to choose from only {row["seen"]} are there')
            tally.check(row['ends'] > 200 or width <= 700 or row['pale'] - row['ends'] > 25, f'{year} at {width}x{height}: the words end at {row["ends"]:.0f}, the pale band behind them at {row["pale"]}')


def hour_missing(tally, browser, base, year):
    """An hour whose pictures do not come is undone and said; the next try fetches them again."""
    page = noon(browser, base, year)
    page.route(DUSK[year], lambda route: route.abort('connectionreset'))
    page.click('#sky')
    tally.check(told(page, 'Dusk did not load'), f'{year}: an hour that does not load is not said')
    tally.check(page.evaluate(HOUR) == 'Daylight', f'{year}: the button says {page.evaluate(HOUR)} over a daylight picture')
    page.unroute(DUSK[year])
    fetched = []
    page.on('requestfinished', lambda request: fetched.append(request.url))
    page.click('#sky')
    tally.check(soon(page, f"() => ({HOUR})() === 'Dusk'"), f'{year}: the second try does not turn to dusk')
    tally.check(any('dusk' in url for url in fetched), f'{year}: the second try fetches nothing')


def hour_hangs(tally, browser, base, year):
    """Pictures that neither come nor fail: the visitor waits a while, is told, and can try again."""
    page = in_a_hurry(browser, base, year)
    held = Held(page, DUSK[year])
    page.click('#sky')
    tally.check(soon(page, f"() => ({HOUR})() === 'One moment'", timeout=2500), f'{year}: the button does not say that it is waiting')
    tally.check(told(page, 'Dusk did not load'), f'{year}: an hour that hangs is not said')
    tally.check(page.evaluate(HOUR) == 'Daylight', f'{year}: after a hanging hour the button says {page.evaluate(HOUR)}')
    held.through = True
    page.click('#sky')
    tally.check(soon(page, f"() => ({HOUR})() === 'Dusk'"), f'{year}: after a hanging hour the second try does not turn to dusk')
    held.end()


def clock_alone(tally, browser, base, year):
    """It becomes evening while nobody touches anything, and the connection is away."""
    page = quiet_page(browser)
    page.add_init_script("""const every = setInterval
      window.setInterval = (work, wait, ...rest) => every(work, wait >= 60000 ? 400 : wait, ...rest)  // minutes go by fast
      window.hour = 12
      Date.prototype.getHours = () => window.hour
      Date.prototype.getMinutes = () => 0""")
    page.goto(base + BANKS[year] + '?skip&dpr=1')
    settle(page)
    page.route(DUSK[year], lambda route: route.abort('connectionreset'))
    with page.expect_event('requestfailed', lambda request: 'dusk' in request.url, timeout=8000):
        page.evaluate('() => { window.hour = 18 }')
    page.wait_for_timeout(1000)
    said = page.evaluate(HOUR), page.inner_text('#when'), page.evaluate("() => document.body.classList.contains('day')")
    tally.check(said[0] == 'Daylight' and 'Daylight' in said[1] and said[2], f'{year}: over a daylight picture it says {said}')
    tally.check(not page.evaluate("() => document.querySelector('#told')?.classList.contains('on')"), f'{year}: bothers a visitor who asked nothing')
    page.unroute(DUSK[year])
    tally.check(soon(page, f"() => ({HOUR})() === 'Dusk'"), f'{year}: the evening does not come by itself')


def last_hour_wins(tally, browser, base, year):
    page = noon(browser, base, year)
    held = Held(page, DUSK[year])
    page.click('#sky')
    page.wait_for_timeout(300)
    tally.check(page.evaluate(HOUR) != 'Dusk', f'{year}: the button says Dusk before its pictures are here')
    page.click('#sky')
    tally.check(soon(page, f"() => ({HOUR})() === 'Night'"), f'{year}: two clicks do not lead to night')
    for route in held.waiting:
        route.continue_()
    page.wait_for_timeout(1500)
    tally.check(page.evaluate(HOUR) == 'Night', f'{year}: a late picture turns night back to {page.evaluate(HOUR)}')
    tally.check(page.evaluate(DARK[year]) > .5, f'{year}: the button says Night, the sky is not dark')


def departure_fails(tally, browser, base, year):
    """The night of the crossing does not come: the visitor stays, is told, and can try again."""
    page = noon(browser, base, year)
    page.route(NIGHT[year], lambda route: route.abort('connectionreset'))
    page.click('#stamp')
    tally.check(told(page, 'did not load'), f'{year}: a failed departure is not said')
    tally.check(soon(page, f'() => ({MODE})() === "idle"'), f'{year}: not free to use after a failed departure')
    tally.check(page.is_visible('#stamp') and page.is_visible('#sky'), f'{year}: no controls after a failed departure')
    page.unroute(NIGHT[year])
    if page.is_visible('#stamp'):
        page.click('#stamp')
        tally.check(soon(page, VEIL_ON, timeout=15000), f'{year}: the second try does not leave')


def departure_hangs(tally, browser, base, year):
    page = in_a_hurry(browser, base, year)
    held = Held(page, NIGHT[year])
    page.click('#stamp')
    tally.check(told(page, 'One moment'), f'{year}: the raft waits and nobody says why')
    tally.check(told(page, 'did not load'), f'{year}: a departure that hangs is not said')
    tally.check(soon(page, f'() => ({MODE})() === "idle"'), f'{year}: not free to use after a departure that hangs')
    held.through = True
    if page.is_visible('#stamp'):
        page.click('#stamp')
        tally.check(soon(page, VEIL_ON, timeout=15000), f'{year}: the second try does not leave')
        tally.check(not page.evaluate("() => document.querySelector('#told').classList.contains('on')"), f'{year}: the slip stays over the crossing')
    held.end()


def turning_back(tally, browser, base, year):
    """Escape on the way brings the visitor back for good. Only Jingde listens to Escape here."""
    if year != '1298':
        return
    page = quiet_page(browser, reduced_motion='no-preference')
    page.add_init_script("""const real = setTimeout
      window.setTimeout = (work, wait, ...rest) => real(work, wait > 400 ? wait / 6 : wait, ...rest)  // stops are shorter""")
    page.goto(base + BANKS[year] + '?skip&dpr=1&t=12')
    settle(page)
    page.click('#stamp')
    page.wait_for_function(f'() => ({MODE})() === "away"', timeout=20000)
    page.keyboard.press('Escape')
    page.wait_for_timeout(11000)
    tally.check('utrecht.html' not in page.url, f'{year}: carried off to {page.url} after turning back')
    tally.check(soon(page, f'() => ({MODE})() === "idle"', timeout=3000), f'{year}: not free to use after turning back')


def turning_back_at_the_far_side(tally, browser, base, year):
    """Escape in the very moment the years are over and the other bank is still loading."""
    if year != '1298':
        return
    page = noon(browser, base, year)
    held, cancelled = Held(page, '**/ubench.js'), []
    page.on('requestfailed', lambda request: cancelled.append(request.url))
    for moment in ('press()', 'setTimeout(press, 0)'):
        page.evaluate("""moment => { const over = document.querySelector('#over'),
          press = () => document.body.dispatchEvent(new KeyboardEvent('keydown', {key: 'Escape', bubbles: true})),
          eye = new MutationObserver(() => { if (over.classList.contains('last')) { eye.disconnect(); window.pressed = moment; moment === 'press()' ? press() : setTimeout(press, 0) } })
          eye.observe(over, {attributes: true, attributeFilter: ['class']}) }""", moment)
        page.click('#stamp')
        page.wait_for_function('moment => window.pressed === moment', arg=moment, timeout=15000)
        tally.check(soon(page, f'() => ({MODE})() === "idle"', timeout=15000), f'{year}: not free to use after {moment}')
        page.wait_for_timeout(600)
        left = page.evaluate("() => document.querySelector('#over').className")
        tally.check('slow' not in left and 'on' not in left.split(), f'{year}: after {moment} the crossing keeps "{left}"')
    tally.check(not cancelled, f'{year}: turning back cancels files that are still loading: {cancelled}')
    held.end()


def stopped_at_the_door(tally, browser, base, year):
    """The browser stops opening the other page, for example because of Escape: the visitor can go back."""
    if year != '1298':
        return
    page, asked = noon(browser, base, year), []

    def answer(route):
        if route.request.is_navigation_request():
            asked.append(route.request.url)
            route.fulfill(status=204)  # no content: the browser stays where it is
        else:
            route.continue_()

    page.route('**/utrecht.html*', answer)
    page.click('#stamp')
    for _ in range(200):
        if asked:
            break
        page.wait_for_timeout(100)
    tally.check(asked, f'{year}: the other page is never asked for')
    page.wait_for_timeout(300)
    page.keyboard.press('Escape')
    tally.check(soon(page, f'() => ({MODE})() === "idle"'), f'{year}: Escape at the last step leaves the visitor under way')
    free_again(tally, page, year)
    drawn, shown = page.evaluate("""() => { let shown = 0, on = true
      requestAnimationFrame(function count() { shown++; if (on) requestAnimationFrame(count) })
      return window.__q.fps().then(drawn => { on = false; return [drawn, shown / 2] }) }""")
    tally.check(drawn < shown * 1.5, f'{year}: after turning back it draws {drawn:.0f} pictures a second for {shown:.0f} on the screen')


def page_restored(tally, browser, base, year):
    """Back in the page while the crossing was about to leave: the old crossing does not go on."""
    page = noon(browser, base, year)
    held = Held(page, NIGHT[year])
    page.click('#stamp')
    page.wait_for_timeout(3000)
    page.evaluate("() => dispatchEvent(new PageTransitionEvent('pageshow', {persisted: true}))")
    for route in held.waiting:
        route.continue_()
    tally.check(held.waiting and not soon(page, VEIL_ON, timeout=5000), f'{year}: the crossing goes on in a page that was restored')
    tally.check(page.evaluate(MODE) == 'idle' and page.is_visible('#stamp'), f'{year}: not free to use in a page that was restored')


LOOK_AWAY = """away => { Object.defineProperty(document, 'hidden', {value: away, configurable: true})
  document.dispatchEvent(new Event('visibilitychange')) }"""


def hidden_tab(tally, browser, base, year):
    """The river does not go on behind an article that opened in another tab."""
    page = noon(browser, base, year)
    page.mouse.click(640, 60)
    if not soon(page, f"() => ({AUDIO[year]})() === 'running'"):
        tally.check(False, f'{year}: the sound does not start')
        return
    page.evaluate(LOOK_AWAY, True)
    tally.check(soon(page, f"() => ({AUDIO[year]})() === 'suspended'", timeout=2500), f'{year}: the sound plays on in a hidden tab')
    page.evaluate(LOOK_AWAY, False)
    tally.check(soon(page, f"() => ({AUDIO[year]})() === 'running'", timeout=2500), f'{year}: the sound does not come back')


def back_shortcut(tally, browser, base, year):
    """Alt or Cmd with an arrow belongs to the browser, also during the crossing."""
    page = noon(browser, base, year)
    for arrow in ('ArrowLeft', 'ArrowRight'):
        if arrow == 'ArrowRight':
            page.evaluate("() => document.querySelector('#over').classList.add('on')")
        for key in ('altKey', 'metaKey'):
            free = page.evaluate("""([arrow, key]) => document.body.dispatchEvent(new KeyboardEvent('keydown',
              {key: arrow, [key]: true, bubbles: true, cancelable: true}))""", [arrow, key])
            tally.check(free, f'{year}: takes {key} + {arrow} away from the browser')


def site_data_blocked(tally, browser, base, year):
    page = quiet_page(browser)
    page.add_init_script("""Object.defineProperty(window, 'sessionStorage', {
      get() { throw new DOMException('The operation is insecure.', 'SecurityError') } })""")
    page.goto(base + BANKS[year] + '?skip&dpr=1&t=12')
    settle(page)
    page.click('#stamp')
    other = '**/utrecht.html*' if year == '1298' else '**/index.html*'
    try:
        page.wait_for_url(other, timeout=25000, wait_until='commit')
        tally.check(True, '')
    except TimeoutError:
        tally.check(False, f'{year}: the crossing stops when site data is blocked')


MUSIC = {'1298': 'pei-lan.mp3', '1473': 'quant-ce-vendra.mp3'}
# keeps the player at hand, listens in front of the loudspeaker, counts the sounds that start, and can let time pass
CATCH_AUDIO = """const Real = Audio, connect = AudioNode.prototype.connect, start = AudioBufferSourceNode.prototype.start
  const now = performance.now.bind(performance)
  window.Audio = function (...given) { return window.player = new Real(...given) }
  AudioNode.prototype.connect = function (to, ...rest) {
    if (to instanceof AudioDestinationNode) connect.call(this, window.ear ||= this.context.createAnalyser())
    return connect.call(this, to, ...rest)
  }
  window.started = window.passed = 0
  AudioBufferSourceNode.prototype.start = function (...when) { window.started++; return start.apply(this, when) }
  performance.now = () => now() + window.passed"""
HEARD = """() => { const wave = new Float32Array(ear.fftSize); ear.getFloatTimeDomainData(wave)
  return Math.max(...wave.map(Math.abs)) > .0005 }"""
PLAYS = "() => window.player && !player.paused && player.currentTime > 0 && (window.__q.tune || window.__q.BE.tune)()[0] > .5"
RESTS = "() => window.player.paused && player.currentTime === 0 && (window.__q.tune || window.__q.BE.tune)()[0] < .05"
WATER_LEVEL = '() => (window.__q.tune || window.__q.BE.tune)()[1]'
LOUD = {'1298': (.45, .5), '1473': (.22, .24)}  # the water: at most this under the music, at least this without it


def with_music(browser, base, year):
    page, asked = quiet_page(browser), []
    page.add_init_script(CATCH_AUDIO)
    page.on('request', lambda request: asked.append(request.url) if request.url.endswith(MUSIC[year]) else None)
    page.goto(base + BANKS[year] + '?skip&dpr=1&t=12')
    settle(page)
    return page, asked


def music_over_the_water(tally, browser, base, year):
    """Watching the water brings a piece of music, fetched only then. It goes when the visitor turns back or leaves."""
    page, asked = with_music(browser, base, year)
    page.click('#snd')
    page.click('#gaze', timeout=5000)
    page.wait_for_timeout(1500)
    tally.check(asked == [], f'{year}: the music is fetched with the sound off')
    page.click('#snd')
    tally.check(soon(page, PLAYS), f'{year}: no music over the water')
    page.wait_for_timeout(1000)
    tally.check(page.locator('#tune a').count() == 2 and page.is_visible('#tune'), f'{year}: nobody says who plays')
    tally.check(page.evaluate("() => getComputedStyle(document.querySelector('#tune a')).color === getComputedStyle(document.querySelector('#tune')).color"), f'{year}: the credit links have another colour')
    tally.check(not page.is_visible('#hint') and not page.is_visible('#down'), f'{year}: words about the bench over the water')
    page.wait_for_timeout(3000)
    tally.check(page.evaluate(WATER_LEVEL) < LOUD[year][0], f'{year}: the water is as loud as before')
    tally.check(soon(page, HEARD), f'{year}: nothing reaches the loudspeaker')
    page.click('#snd')
    page.wait_for_timeout(1500)
    tally.check(not page.evaluate(HEARD), f'{year}: the sound button does not silence the music')
    page.click('#snd')
    fit(tally, page, year, [(360, 640), (760, 900), (1280, 800)])
    page.evaluate(LOOK_AWAY, True)
    tally.check(soon(page, '() => player.paused', timeout=2000), f'{year}: the music goes on in a hidden tab')
    page.evaluate(LOOK_AWAY, False)
    tally.check(soon(page, PLAYS), f'{year}: no music after looking away')
    page.click('#gaze')
    tally.check(soon(page, RESTS), f'{year}: the music goes on at the bench')
    tally.check(not page.is_visible('#tune'), f'{year}: the player is still named at the bench')
    page.evaluate(LOOK_AWAY, True)
    page.evaluate(LOOK_AWAY, False)
    page.wait_for_timeout(1500)
    tally.check(page.evaluate('() => player.paused'), f'{year}: looking away at the bench starts the music')
    tally.check(page.evaluate(WATER_LEVEL) > LOUD[year][1], f'{year}: the water stays low at the bench')
    page.click('#gaze')
    tally.check(soon(page, PLAYS), f'{year}: no music the second time')
    page.click('#gaze')
    page.wait_for_timeout(300)
    page.click('#gaze')
    page.wait_for_timeout(1500)
    tally.check(page.evaluate(PLAYS) and page.is_visible('#tune'), f'{year}: a quick look back and forth leaves the player without a name')
    held = Held(page, NIGHT[year])
    page.click('#stamp')
    tally.check(soon(page, "() => document.body.classList.contains('cross')", timeout=3000), f'{year}: no way to the other bank while watching')
    tally.check(soon(page, RESTS), f'{year}: the music goes on during the crossing')
    held.end()


def music_ends(tally, browser, base, year):
    """The piece plays once. The sound button does not start it again, a new look does."""
    page, asked = with_music(browser, base, year)
    page.click('#gaze', timeout=5000)
    tally.check(soon(page, PLAYS), f'{year}: no music on a first click')
    page.evaluate('() => { player.currentTime = player.duration - .4 }')
    tally.check(soon(page, '() => player.ended'), f'{year}: the piece does not end')
    page.click('#snd')
    page.click('#snd')
    page.wait_for_timeout(1000)
    tally.check(page.evaluate('() => player.ended'), f'{year}: the sound button starts the piece again')
    tally.check(not page.is_visible('#tune'), f'{year}: the player is named after the end')
    page.click('#gaze')
    page.wait_for_timeout(300)
    page.click('#gaze')
    tally.check(soon(page, PLAYS), f'{year}: no music for a new look')


def music_missing(tally, browser, base, year):
    """A piece that does not come leaves the view as it is; the next look asks again."""
    page, asked = with_music(browser, base, year)
    page.route('**/' + MUSIC[year], lambda route: route.abort('connectionreset'))
    page.click('#gaze', timeout=5000)
    page.wait_for_timeout(2000)
    tally.check(asked and not page.is_visible('#tune'), f'{year}: a piece that does not come is credited')
    page.unroute('**/' + MUSIC[year])
    page.click('#gaze')
    page.wait_for_timeout(3000)
    page.click('#gaze')
    tally.check(soon(page, PLAYS), f'{year}: a piece that failed once stays away')
    page.context.close()

    page, asked = with_music(browser, base, year)
    held = Held(page, '**/' + MUSIC[year])
    page.click('#gaze')
    page.wait_for_timeout(500)
    page.click('#gaze')
    held.through = True
    for route in held.waiting:
        route.continue_()
    page.wait_for_timeout(1500)
    tally.check(not page.is_visible('#tune'), f'{year}: a piece that comes too late is credited at the bench')
    page.wait_for_timeout(1500)
    tally.check(page.evaluate('() => player.paused'), f'{year}: a piece that comes too late plays at the bench')


def credit_can_be_read(tally, browser, base, year):
    """At every hour the line about the player stands out from the water behind it."""
    page, asked = with_music(browser, base, year)
    page.click('#gaze')
    tally.check(soon(page, PLAYS), f'{year}: no music to credit')
    for turn in range(4):
        page.wait_for_timeout(2500)
        ink = page.evaluate("() => getComputedStyle(document.querySelector('#tune')).color.match(/\\d+/g).slice(0, 3).map(Number)")
        box = page.locator('#tune').bounding_box()
        page.add_style_tag(content='#tune.bare,#tune.bare a{color:transparent!important;text-decoration:none!important;transition:none!important}')
        page.evaluate("() => document.querySelector('#tune').classList.add('bare')")
        behind = Image.open(BytesIO(page.screenshot(clip=box))).convert('RGB')
        page.evaluate("() => document.querySelector('#tune').classList.remove('bare')")
        shades = sorted(brightness(pixel) for pixel in behind.getdata())
        light, dark = sorted((brightness(ink), shades[len(shades) // 2]), reverse=True)
        contrast = (light + .05) / (dark + .05)
        tally.check(contrast >= 4.5, f'{year}, {page.evaluate(HOUR)}: the credit has a contrast of {contrast:.1f}')
        before = page.evaluate(HOUR)
        page.click('#sky')
        soon(page, f"was => ({HOUR})() !== was && ({HOUR})() !== 'One moment'", before)


def brightness(pixel):
    """As the accessibility rules count it."""
    red, green, blue = (c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in (part / 255 for part in pixel))
    return .2126 * red + .7152 * green + .0722 * blue


WATER_AT = {'1298': (250, 232, 450, 70), '1473': (450, 290, 340, 95)}  # open water in a window of 960 by 574: left, top, width, height


# the clock of water and wind stands still, and the check sets it
CLOCK_BY_HAND = "() => { window.clock = 0; Object.defineProperty(window.__q.U.uT, 'value', {get: () => clock, set() {}}) }"
CLOCK_AT = 'at => { clock = at; return new Promise(go => requestAnimationFrame(() => requestAnimationFrame(go))) }'


def water_runs(tally, browser, base, year):
    """Ripples run: half a second later the mirror image is another one. In Jingde the river takes them to the right,
    slower along the bank. The clock of the water stands still here, and the check sets it. The canal is looked at by day:
    at night lamps and stars in the water flicker by themselves."""
    page = quiet_page(browser, viewport={'width': 960, 'height': 574})
    page.goto(base + BANKS[year] + f"?skip&dpr=1&t={22 if year == '1298' else 12}")
    settle(page)
    page.wait_for_timeout(1500)
    page.add_style_tag(content='body > *:not(canvas) { visibility: hidden !important }')
    page.evaluate(CLOCK_BY_HAND)
    left, top, width, height = WATER_AT[year]

    def water(at):
        page.evaluate(CLOCK_AT, at)
        return Image.open(BytesIO(page.screenshot(clip={'x': left, 'y': top, 'width': width, 'height': height}))).convert('L')

    changed = lambda one, other: ImageStat.Stat(ImageChops.difference(one, other)).mean[0]
    seen = {start: [water(start + after) for after in (0, .25, .5, 30)] for start in (40, 90, 140, 190)}
    share = sum(changed(now, soon) for now, _, soon, _ in seen.values()) / sum(changed(now, late) for now, _, _, late in seen.values())
    tally.check(.55 < share < .95, f'{year}: after half a second {share:.0%} of the mirror image has changed')
    if year == '1473':
        return

    def pace(row):  # how far the ripples on this row go in a second, in metres
        def misses(shift):
            return sum(changed(now.crop((40, row, width - 40, row + 2)), soon.crop((40 + shift, row, width - 40 + shift, row + 2)))
                       for now, soon, *_ in seen.values())
        metres = page.evaluate("""([x, y]) => { const {cam, U} = window.__q
          const on = x => { const d = cam.position.clone().set(x / innerWidth * 2 - 1, 1 - y / innerHeight * 2, .5).unproject(cam).sub(cam.position); return -d.x / d.z * .93 }
          return on(x + 1) - on(x) }""", [left + width / 2, top + row + 1])
        return min(range(-30, 31), key=misses) * metres * 4

    middle, bank = median(map(pace, range(4, 30, 4))), median(map(pace, range(56, 68, 3)))
    tally.check(.08 < middle < .5, f'{year}: the river runs at {middle:.2f} metres per second to the right')
    tally.check(0 < bank < .7 * middle, f'{year}: along the bank it runs at {bank:.2f}, in the middle at {middle:.2f} metres per second')


def nothing_dead_over_the_water(tally, browser, base, year):
    """What does nothing in the view is not offered there, and the bench catches up quietly afterwards."""
    page, asked = with_music(browser, base, year)
    page.click('#gaze')
    tally.check(soon(page, PLAYS), f'{year}: no music')
    tally.check(not page.is_visible('#keys button'), f'{year}: the keyboard reaches things on the bench')
    if year == '1298':
        words = page.inner_text('#ver')
        page.click('#ver')
        tally.check(soon(page, "was => document.querySelector('#ver').innerText !== was", words), f'{year}: the button beside the river does nothing')
        tally.check(page.evaluate(MODE) == 'idle', f'{year}: still at the river with another bench')
        return
    page.wait_for_timeout(1500)
    page.evaluate('() => { window.passed = 200000; window.started = 0 }')
    page.wait_for_timeout(300)
    page.click('#gaze')
    page.wait_for_timeout(1500)
    tally.check(page.evaluate('() => window.started') <= 1, f'{year}: {page.evaluate("() => window.started")} sounds at once after a long look')
    page.evaluate("() => { document.querySelector('#down').click(); document.querySelector('#gaze').click() }")
    tally.check(soon(page, "() => document.body.classList.contains('cellar')", timeout=20000), f'{year}: no way into the cellar')
    tally.check(soon(page, RESTS), f'{year}: the music goes on in the cellar')
    tally.check(page.is_visible('#down') and not page.is_visible('#tune'), f'{year}: no way out of the cellar')


def back_to_the_bench(tally, browser, base, year):
    page = noon(browser, base, year)
    if year == '1473':
        page.evaluate("() => window.__q.BE.act('Dom Tower')")
        page.wait_for_timeout(600)
    words = page.inner_text('#gaze', timeout=5000)
    for way, go in {'Escape': lambda: page.keyboard.press('Escape'), 'a click on the water': lambda: page.mouse.click(700, 520)}.items():
        page.click('#gaze')
        tally.check(page.evaluate(MODE) != 'idle' and page.inner_text('#gaze') != words, f'{year}: the button does not turn to the water')
        page.wait_for_timeout(500)
        go()
        tally.check(soon(page, f"() => ({MODE})() === 'idle'", timeout=3000) and page.inner_text('#gaze') == words, f'{year}: {way} does not lead back to the bench')


FLAMES = {  # where a flame burns: the part of the page that has it, the shared values with its place, its strength
    '1298': {'': ('window.__q', 'U', 'uFl')},
    '1473': {'': ('window.__q.BE', 'B', 'uK'), '&cellar': ('window.__q.CE', 'B', 'uK')},
}
DRAWN = {'1298': {'': 'window.__q.flame'}, '1473': {'': 'window.__q.BE.kit.Fm', '&cellar': 'window.__q.CE.Fm'}}


def flame_page(browser, base, year, place, hour, prepare=lambda page: None):
    page = quiet_page(browser, reduced_motion='no-preference')  # with less motion the flame changes at once
    prepare(page)
    page.add_init_script("""const start = AudioBufferSourceNode.prototype.start
      window.heard = []
      addEventListener('pointerup', () => window.clicked ??= performance.now(), true)
      AudioBufferSourceNode.prototype.start = function (...when) {
        heard.push({length: this.buffer.duration, after: performance.now() - window.clicked})
        return start.apply(this, when)
      }""")
    page.goto(base + BANKS[year] + f'?skip&dpr=1&t={hour}{place}')
    settle(page)
    page.wait_for_timeout(1500)
    flame, before = FLAMES[year][place], None
    for _ in range(20):  # the seat comes to rest
        page.wait_for_timeout(400)
        now = flame_at(page, flame)
        if before and max(abs(a - b) for a, b in zip(now, before)) < 3:
            break
        before = now
    return page


def flame_at(page, flame):
    part, shared, _ = flame
    return page.evaluate(f"""() => {{ const v = {part}.{shared}.uL.value.clone().project(window.__q.cam)
      return [(v.x * .5 + .5) * innerWidth, (.5 - v.y * .5) * innerHeight] }}""")


def burning(flame):
    part, shared, strength = flame
    return f'() => {part}.{shared}.{strength}.value > .5'


def offered(page, flame):
    """What the scene says a click on the flame will do: Light or Blow."""
    return page.evaluate(f"""() => {flame[0]}.PK.map(thing => [typeof thing.label === 'function' ? thing.label() : thing.label].flat().at(-1))
      .find(words => /the (lamp|candle)$/.test(words)).split(' ')[0]""")


def flame_obeys(tally, browser, base, year):
    """A click on the flame does what the scene says it will do, however fast the clicks come."""
    for place, flame in FLAMES[year].items():
        page, where = flame_page(browser, base, year, place, 22), year + place

        def rests(burns, after):
            page.wait_for_timeout(3000)
            now = page.evaluate(burning(flame)), offered(page, flame)
            tally.check(now == (burns, 'Blow' if burns else 'Light'), f'{where}: after {after} it burns: {now[0]}, and a click would: {now[1]}')

        page.mouse.click(*flame_at(page, flame))
        rests(False, 'blowing it out')
        page.mouse.click(*flame_at(page, flame))
        tally.check(soon(page, burning(flame).replace('.5', '.1')), f'{where}: it does not light')
        page.mouse.click(*flame_at(page, flame))
        rests(False, 'blowing it out while it catches')
        page.mouse.click(*flame_at(page, flame))
        rests(True, 'lighting it')
        page.mouse.dblclick(*flame_at(page, flame), delay=40)
        rests(False, 'a double click on the flame')
        page.mouse.dblclick(*flame_at(page, flame), delay=40)
        rests(True, 'a double click on the dark wick')


def first_breath_is_heard(tally, browser, base, year):
    """The first click on a page wakes the sound. The blow that goes with that click must not be lost."""
    page, flame = flame_page(browser, base, year, '', 22), FLAMES[year]['']
    page.mouse.click(*flame_at(page, flame), delay=60)
    page.wait_for_timeout(1500)
    blow = [sound['after'] for sound in page.evaluate('() => heard') if sound['length'] < 1]
    tally.check(blow and blow[0] < 500, f'{year}: the first blow is silent or late: {blow}')


def one_sound_hangs(tally, browser, base, year):
    """A recording that never arrives takes no other sound with it."""
    held = []
    page = flame_page(browser, base, year, '', 22, lambda page: held.append(Held(page, '**/page.mp3')))
    flame = FLAMES[year]['']
    page.mouse.click(*flame_at(page, flame), delay=60)
    page.wait_for_timeout(2500)
    lengths = page.evaluate('() => heard.map(sound => sound.length)')
    tally.check(any(length < 1 for length in lengths), f'{year}: one missing sound silences the blow')
    tally.check(any(length > 40 for length in lengths), f'{year}: one missing sound silences the water')
    tally.check(held[0].waiting, f'{year}: no recording was held back')
    held[0].end()


def buttons_know_the_flame(tally, browser, base, year):
    """The button for the keyboard says what it will do now, by day too and after each press."""
    for place, flame in FLAMES[year].items():
        page = flame_page(browser, base, year, place, 12)
        button = page.locator('#keys2 button' if place else '#keys button').filter(has_text=re.compile('the (lamp|candle)$'))
        button.focus()
        for press in ('no', 'one', 'two'):
            if press != 'no':
                before = offered(page, flame)
                page.keyboard.press('Enter')
                page.wait_for_timeout(600)
                tally.check(offered(page, flame) != before, f'{year}{place}: the button does nothing')
            tally.check(offered(page, flame) in button.inner_text(), f'{year}{place}: after {press} press the button says "{button.inner_text()}"')


def flame_looks_like_a_flame(tally, browser, base, year):
    """Soot glows in the upper part only. Around the wick you look through the flame, and its foot has a thin blue edge."""
    for place in FLAMES[year]:
        page, where = quiet_page(browser, viewport={'width': 960, 'height': 720}, device_scale_factor=4), year + place  # below 700 it is a phone
        page.goto(base + BANKS[year] + f'?skip&dpr=4&t=22{place}')
        settle(page)
        sharp = page.evaluate('() => window.__q.R.domElement.height / innerHeight')
        tally.check(sharp == 4, f'{where}: drawn at {sharp} dots per point, too coarse to see the edge of a flame')
        page.wait_for_timeout(2500)
        page.add_style_tag(content='body > *:not(canvas) { visibility: hidden !important }')
        page.evaluate(f"""() => {{ const flame = {DRAWN[year][place]}  // alone in the dark: a bright wall behind it would hide its faults
          let all = flame; while (all.parent) all = all.parent
          all.traverse(thing => {{ if (thing.isMesh && thing !== flame) thing.layers.disableAll() }}) }}""")
        page.wait_for_timeout(500)
        at = f"""up => {{ const flame = {DRAWN[year][place]}, v = flame.getWorldPosition(flame.position.clone())  // the end of the wick
          v.z += up / 1000; v.project(window.__q.cam)
          return [(v.x * .5 + .5) * innerWidth, (.5 - v.y * .5) * innerHeight] }}"""
        (x, top), (_, bottom) = page.evaluate(at, 38), page.evaluate(at, -4)
        high = bottom - top
        light = Image.open(BytesIO(page.screenshot(clip={'x': x - high * .35, 'y': top, 'width': high * .7, 'height': high}))).convert('RGB')
        brightest = [max(sum(light.getpixel((i, j))) for i in range(light.width)) for j in range(light.height)]
        part = lambda a, b: brightest[int(light.height * a):int(light.height * b)]
        glow, foot = max(part(.2, .6)), median(part(.80, .97))
        tally.check(glow > 450 and foot < .8 * glow, f'{where}: the foot of the flame is {foot / max(glow, 1):.0%} as bright as its middle')
        blue = max(b - r for r, _, b in light.crop((0, int(light.height * .72), light.width, light.height)).getdata())
        tally.check(blue > 12, f'{where}: the foot of the flame has no blue edge ({blue})')


def flame_rests_and_flutters(tally, browser, base, year):
    """A flame in still air stands almost still, and now and then it flutters for a moment. The light in the scene follows
    the drawn flame, and stays within a few millimetres of it. (In Jingde both take one shared value.)"""
    pages = [(place, flame, flame_page(browser, base, year, place, 22)) for place, flame in FLAMES[year].items()]
    for place, (part, shared, strength), page in pages:
        page.evaluate(f"""() => {{ window.path = []; const clock = window.__q.U.uT, start = clock.value  // the scene's own seconds
          const look = () => {{ const {{uL, {strength}}} = {part}.{shared}
            path.push([clock.value - start, {strength}.value, {DRAWN[year][place]}.material.uniforms.uFl.value, ...uL.value.toArray()])
            if (clock.value < start + 14) requestAnimationFrame(look); else window.seen = true }}
          requestAnimationFrame(look) }}""")
    for place, _, page in pages:
        page.wait_for_function('() => window.seen', timeout=60000)
        path, where = page.evaluate('() => path'), year + place
        apart = max(abs(light - drawn) for _, light, drawn, *_ in path)
        tally.check(apart < .01, f'{where}: the light and the drawn flame differ by {apart:.2f}')
        halves = {}
        for now, light, *_ in path:
            halves.setdefault(int(now * 2), []).append(light)
        swings = [max(part) - min(part) for part in halves.values()]
        still = sum(swing < .06 for swing in swings) / len(swings)
        tally.check(still > .4, f'{where}: the flame stands still {still:.0%} of the time')
        tally.check(max(swings) > .12, f'{where}: in 14 seconds the flame does not flutter once ({max(swings):.2f})')
        reach = max(max(axis) - min(axis) for axis in zip(*(place for _, _, _, *place in path)))
        tally.check(0 < reach < .012, f'{where}: the light wanders over {reach * 1000:.0f} mm')


def lamp_follows_the_hour(tally, browser, base, year):
    """In Jingde the lamp is lit when it gets dark. Blown out at that moment, it stays out."""
    if year != '1298':
        return
    page, flame = flame_page(browser, base, year, '', 12), FLAMES[year]['']
    page.click('#sky')
    tally.check(soon(page, burning(flame).replace('.5', '.1')), f'{year}: the lamp is not lit at dusk')
    page.mouse.click(*flame_at(page, flame))
    page.wait_for_timeout(3000)
    now = page.evaluate(burning(flame)), offered(page, flame)
    tally.check(now == (False, 'Light'), f'{year}: blown out at dusk it burns: {now[0]}, and a click would: {now[1]}')


STARS = {  # right ascension and declination in degrees, as the catalogues give them for the year 2000
    'Sirius': (101.287, -16.716), 'Rigel': (78.634, -8.202), 'Mirzam': (95.675, -17.956), 'Saiph': (86.939, -9.670),
    'Alnitak': (85.190, -1.943), 'Alnilam': (84.053, -1.202), 'Mintaka': (83.002, -.299),  # the belt of Orion
    'Adhara': (104.656, -28.972), 'Wezen': (107.098, -26.393), 'Aludra': (111.024, -29.303),
    'Antares': (247.352, -26.432), 'Shaula': (263.402, -37.104), 'Lesath': (262.691, -37.296), 'Nunki': (283.816, -26.297), 'Kaus Australis': (276.043, -34.385),
    'Girtab': (265.622, -39.030), 'Xamidimura': (252.967, -38.047),
    'Dubhe': (165.932, 61.751), 'Merak': (165.460, 56.382), 'Phecda': (178.458, 53.695), 'Megrez': (183.857, 57.033),
    'Alioth': (193.507, 55.960), 'Mizar': (200.981, 54.925), 'Alkaid': (206.885, 49.313),
    'Pole star': (37.955, 89.264), 'Kochab': (222.676, 74.156), 'Caph': (2.295, 59.150), 'Schedar': (10.127, 56.537), 'Navi': (14.177, 60.717),
    'North of the Milky Way': (192.859, 27.128), 'South of the Milky Way': (12.859, -27.128),  # no stars: its two poles
}
DIPPER = ('Dubhe', 'Merak', 'Phecda', 'Megrez', 'Alioth', 'Mizar', 'Alkaid')
SEAT = {'1298': (30.3, 180), '1473': (52.09, 15)}  # latitude, and the way the visitor faces: degrees from north by east
AMSTERDAM = ZoneInfo('Europe/Amsterdam')


def star_place(name, year, when, latitude, facing):
    """Where a star stood: right, ahead and up from the seat. Worked out here along the ecliptic, not as sky.js does it."""
    rad, (ra, dec) = math.radians, STARS[name]
    sphere = lambda a, b: (math.cos(b) * math.cos(a), math.cos(b) * math.sin(a), math.sin(b))
    tip = lambda v, t: (v[0], v[1] * math.cos(t) + v[2] * math.sin(t), v[2] * math.cos(t) - v[1] * math.sin(t))
    x, y, z = tip(sphere(rad(ra), rad(dec)), rad(23.4393))
    along = math.atan2(y, x) + rad((year - 2000) * 50.29 / 3600)
    x, y, z = tip(sphere(along, math.asin(z)), -rad(23.4393))
    noon_sun = 280.46 + .9856474 * (when - datetime(2000, 1, 1, 12)).total_seconds() / 86400
    turn = rad(noon_sun + 180 + 15 * (when.hour + when.minute / 60)) - math.atan2(y, x)  # how far it is past the south
    height, flat = z, math.hypot(x, y)
    north = height * math.cos(rad(latitude)) - flat * math.cos(turn) * math.sin(rad(latitude))
    east, up = -flat * math.sin(turn), height * math.sin(rad(latitude)) + flat * math.cos(turn) * math.cos(rad(latitude))
    return [east * math.cos(rad(facing)) - north * math.sin(rad(facing)), east * math.sin(rad(facing)) + north * math.cos(rad(facing)), up]


def cloud_strip(page):
    """The sky over the roofs at noon, without the buttons, and when it was seen."""
    when = page.evaluate('() => performance.now()')
    return Image.open(BytesIO(page.screenshot())).convert('L').crop((330, 20, 830, 140)), when


def clouds_drift(tally, browser, base, year):
    """The clouds over Utrecht sail to the right, the way the smoke leans, slowly and without a jump. For who asked for less movement they rest."""
    if year != '1473':
        return
    for motion in ('no-preference', 'reduce'):
        page = noon(browser, base, year, reduced_motion=motion, viewport={'width': 1100, 'height': 700})
        page.evaluate('() => window.__q.look(0, .2, true)')
        page.add_style_tag(content='body > *:not(canvas) { visibility: hidden !important }')
        page.wait_for_timeout(3000)
        strips = [cloud_strip(page)]
        for _ in range(4):
            page.wait_for_timeout(1500)
            strips.append(cloud_strip(page))
        speeds, likeness = [], []
        for (before, then), (after, now) in zip(strips, strips[1:]):
            fault = {shift: ImageStat.Stat(ImageChops.difference(before.crop((60 - shift, 0, 440 - shift, 120)), after.crop((60, 0, 440, 120)))).mean[0]
                     for shift in range(-30, 31)}
            shift = min(fault, key=fault.get)
            speeds.append(shift / (now - then) * 1000)
            likeness.append(fault[shift])
        tally.check(ImageStat.Stat(strips[0][0]).stddev[0] > 4, f'{year}: no clouds over Utrecht at noon')
        said = f"{[round(v, 1) for v in speeds]} points a second, {max(likeness):.1f} from the picture before"
        if motion == 'reduce':
            tally.check(max(map(abs, speeds)) == 0, f'{year}: the clouds do not rest for who asked for less movement: {said}')
        else:
            tally.check(min(speeds) > 1 and max(speeds) < 12 and max(likeness) < 6, f'{year}: the clouds do not drift to the right: {said}')
        page.context.close()


def reeds_live(tally, browser, base, year):
    """The reeds and the grass at Jingde are green by day and sway in the wind. For who asked for less movement they rest."""
    if year != '1298':
        return
    for (width, height), motion in (((1100, 700), 'no-preference'), ((1100, 700), 'reduce'), ((844, 390), 'no-preference'), ((390, 844), 'no-preference')):  # the last two are phones
        page = noon(browser, base, year, reduced_motion=motion, viewport={'width': width, 'height': height})
        page.add_style_tag(content='body > *:not(canvas) { visibility: hidden !important }')
        page.wait_for_timeout(1500)
        shots = []
        if motion != 'reduce':
            page.evaluate(CLOCK_BY_HAND)
        for second in (40, 42, 44, 46):
            if motion == 'reduce':
                page.wait_for_timeout(700)
            else:  # the wind goes on for two seconds at once, so the slow breathing of the camera adds next to nothing
                page.evaluate(CLOCK_AT, second)
            shots.append(Image.open(BytesIO(page.screenshot())).convert('RGB'))
        reeds, grass = (0, height * 40 // 700, width // 5, height * 160 // 700), (380, 455, 640, 535)
        # from the seat a flat phone sees no grass, and an upright one sees no reeds
        spots = {(844, 390): {'reeds': reeds}, (390, 844): {'grass': (60, 535, 160, 575)}}.get((width, height), {'reeds': reeds, 'grass': grass})
        for name, spot in spots.items():
            crops = [shot.crop(spot) for shot in shots]
            points = list(crops[0].getdata())
            green = sum(g > b + 12 for _, g, b in points) / len(points)
            crops = [crop.reduce(4) for crop in crops]  # the film grain of the picture moves too, and is gone at a quarter of the size
            moved = max(sum(ImageStat.Stat(ImageChops.difference(one, other)).mean) / 3 for one, other in zip(crops, crops[1:]))
            tally.check(green > (.05 if name == 'reeds' else .5), f'{year}, {width} wide: the {name}: not green by day, {green:.1%} of the picture')
            if motion == 'reduce':
                tally.check(moved < .2, f'{year}: the {name}: no rest for who asked for less movement: {moved:.2f}')
            else:
                # measured in both engines: 5.8 and 2.5 with wind, 0.4 and 0.8 at most without
                tally.check(moved > (2.5 if name == 'reeds' else 1.4), f'{year}, {width} wide: the {name}: no sway: {moved:.2f}')
        page.context.close()


def bank_as_fine_as_reeds(tally, browser, base, year):
    """The bank at Jingde is a picture, the plants on it are shapes. It holds about a point for each point of a sharp screen, so it looks as fine as they do."""
    if year != '1298':
        return
    for width, height, sharp in ((1600, 1000, 2), (390, 844, 3)):  # a large window, a phone
        page = quiet_page(browser, viewport={'width': width, 'height': height}, device_scale_factor=sharp)
        page.goto(base + BANKS[year] + '?skip&t=12')  # as sharp as a visitor sees it
        settle(page)
        # the picture as the scene holds it, which may be smaller than the file. It goes 160 degrees round the seat
        degree = page.evaluate('() => window.__q.pictures.bks.image.width') / 160
        screen = page.evaluate('() => document.querySelector("canvas").height / window.__q.cam.fov')
        tally.check(degree > .85 * screen, f'{year}, {width} wide: the bank has {degree:.0f} points a degree, the screen {screen:.0f}')
        page.context.close()


def boat_in_the_canal(tally, browser, base, year):
    """The boat moored across the canal is mirrored under its own hull: grey there, where the brick wall would be red."""
    if year != '1473':
        return
    page = noon(browser, base, year, viewport={'width': 1100, 'height': 700})
    page.add_style_tag(content='body > *:not(canvas) { visibility: hidden !important }')
    view = Image.open(BytesIO(page.screenshot())).convert('RGB')
    red = {name: (lambda mean: mean[0] - mean[1])(ImageStat.Stat(view.crop(spot)).mean) for name, spot in
           {'wall': (960, 240, 1040, 255), 'hull': (860, 350, 960, 362), 'water': (955, 384, 995, 396)}.items()}
    # measured: hull .31, water .22, and water .64 with the boat left out of the mirror image
    tally.check(red['hull'] < .4 * red['wall'], f'{year}: no boat across the canal: {red}')
    tally.check(red['water'] < .4 * red['wall'], f'{year}: the boat is not mirrored in the water: {red}')
    page.context.close()


# the trees at Utrecht: where to look for each, in degrees right of the middle and up, and the colour its leaves have by day
TREES = {'willow': (-35, 9, lambda r, g, b: g > b + 8 and g > .9 * r), 'limes': (-27, 9, lambda r, g, b: r > b + 40 and r > g), 'yard': (-6, 2, lambda r, g, b: max(r, g) > b + 12)}
LOOK_AT = "([right, up]) => window.__q.look(right * Math.PI / 180, up * Math.PI / 180, true)"
SHOW_TREE = """([name, part, there]) => { const tree = window.__q.trees?.[name]; if (!tree) return false
  for (const mesh of tree[part]) mesh.visible = there; return true }"""


def tree_points(page, name, part, clip, at, least=14):
    """The screen with one tree and without it, at the same moment: what differs, by more than `least`, is the tree. Gives its points at each moment of `at`."""
    def picture(there, moment):
        page.evaluate(SHOW_TREE, [name, part, there])
        page.evaluate(CLOCK_AT, moment)
        return list(Image.open(BytesIO(page.screenshot(clip=clip))).convert('RGB').getdata())

    shots = []
    for moment in at:
        there, gone = picture(True, moment), picture(False, moment)
        shots.append([one if max(abs(a - b) for a, b in zip(one, other)) > least else None for one, other in zip(there, gone)])
    page.evaluate(SHOW_TREE, [name, part, True])
    return shots


def trees_live(tally, browser, base):
    """The willow, the limes, and the elder and vine in the yard across the canal have the colours of autumn and move in the wind. For who asked for less movement they rest.
    The wind is looked at on such a page too, with the clock set by hand: there the camera does not breathe, so what moves is the tree."""
    for width, height in ((1100, 700), (390, 844)):  # the last is a phone
        page = noon(browser, base, '1473', viewport={'width': width, 'height': height})
        page.add_style_tag(content='body > *:not(canvas) { visibility: hidden !important }')
        page.evaluate(CLOCK_BY_HAND)
        for name, (right, up, coloured) in TREES.items():
            where = f'1473, {width} wide: the {name}'
            if not page.evaluate(SHOW_TREE, [name, 'meshes', True]):
                tally.check(False, f'{where}: not there as a tree that can move')
                continue
            page.evaluate(LOOK_AT, [right, up])
            page.wait_for_timeout(500)
            half = min(width // 2, 200)
            clip = {'x': width // 2 - half, 'y': height // 2 - 200, 'width': 2 * half, 'height': 400}
            now, still, later = tree_points(page, name, 'meshes', clip, (40, 40, 42))
            leaves = [point for point in now if point]
            share, right_colour = len(leaves) / len(now), sum(coloured(*point) for point in leaves) / max(len(leaves), 1)
            rest, moved = (sum((a is None) != (b is None) or bool(a and max(abs(p - q) for p, q in zip(a, b)) > 24) for a, b in zip(now, then)) / max(len(leaves), 1)
                           for then in (still, later))
            tally.check(share > .01, f'{where}: hardly to be seen: {share:.1%} of the picture')
            tally.check(right_colour > .5, f'{where}: only {right_colour:.0%} of it has its autumn colour')
            tally.check(rest < .02, f'{where}: moves while the clock stands still: {rest:.0%}')
            tally.check(moved > .15, f'{where}: no wind in it: {moved:.0%} moved')
        page.context.close()
    for motion, runs in (('reduce', False), ('no-preference', True)):
        page = noon(browser, base, '1473', reduced_motion=motion)
        before = page.evaluate('() => window.__q.U.uT.value')
        page.wait_for_timeout(500)
        tally.check((page.evaluate('() => window.__q.U.uT.value') > before) == runs, f'1473: the clock of the wind {"stands still" if runs else "runs for who asked for less movement"}')
        page.context.close()


def trees_at_every_hour(tally, browser, base):
    """Each tree has its own light at first light, by day, at dusk and at night: a tree without it would be a black shape."""
    for hour, least in ((6.6, 25), (12, 50), (18, 18), (22, 8)):  # well under the darkest of the three, and above a tree without light: 10, -, 8 and 5
        page = noon(browser, base, '1473', hour, viewport={'width': 1100, 'height': 700})
        page.add_style_tag(content='body > *:not(canvas) { visibility: hidden !important }')
        page.evaluate(CLOCK_BY_HAND)
        for name, (right, up, _) in TREES.items():
            page.evaluate(LOOK_AT, [right, up])
            page.wait_for_timeout(500)
            [seen] = tree_points(page, name, 'meshes', {'x': 350, 'y': 150, 'width': 400, 'height': 400}, (40,), least=3)
            light = mean(max(point) for point in seen if point) if any(seen) else 0
            tally.check(light > least, f'1473, {name} at {hour}: a black shape: light {light:.0f} of 255')
        page.context.close()


def trees_in_the_canal(tally, browser, base):
    """The limes, the elder and the vine have their mirror image in the water, right under them. That of the willow would be hidden by our own wharf."""
    page = noon(browser, base, '1473', viewport={'width': 1100, 'height': 700})
    page.add_style_tag(content='body > *:not(canvas) { visibility: hidden !important }')
    page.evaluate(CLOCK_BY_HAND)
    for name in ('limes', 'yard'):
        right, _, _ = TREES[name]
        if not page.evaluate(SHOW_TREE, [name, 'twins', True]):
            tally.check(False, f'1473: the {name}: no mirror image')
            continue
        columns = {}
        for part, up in (('meshes', 9), ('twins', -9)):
            page.evaluate(LOOK_AT, [right, up])
            page.wait_for_timeout(500)
            [seen] = tree_points(page, name, part, {'x': 250, 'y': 150, 'width': 600, 'height': 400}, (40,))
            columns[part] = [sum(point is not None for point in seen[x::600]) for x in range(600)]
        mirrored = sum(columns['twins'])
        under = sum(count for x, count in enumerate(columns['twins']) if any(columns['meshes'][max(0, x - 20):x + 21]))
        tally.check(mirrored > .003 * 600 * 400, f'1473: the {name}: not mirrored in the canal: {mirrored / 600 / 400:.2%} of the picture')
        tally.check(under > .9 * mirrored, f'1473: the {name}: only {under / max(mirrored, 1):.0%} of the mirror image is under the tree')
    page.context.close()


# points on the face of the bridge, n metres across the canal and z metres above the eye, and the same points upside down under the water, on the screen
BRIDGE = """([ns, zs]) => { const {cam} = window.__q, at = (n, z) => { const p = cam.position.clone().set(-.5 * 48.7 + .866 * n, .866 * 48.7 + .5 * n, z).project(cam)
  return [(p.x + 1) / 2 * innerWidth, (1 - p.y) / 2 * innerHeight] }
  return ns.flatMap(n => zs.map(z => [at(n, z), at(n, -3.2 - z)])) }"""


def bridge_in_the_canal(tally, browser, base):
    """The water shows the bridge upside down right under it: the pier, the dark arch across the canal, the wall on the bank. Our own bank hides the mirror image of the rest."""
    page = noon(browser, base, '1473', viewport={'width': 1100, 'height': 700})
    page.add_style_tag(content='body > *:not(canvas) { visibility: hidden !important }')
    page.evaluate(LOOK_AT, [-23, -1])
    page.wait_for_timeout(500)
    page.evaluate(CLOCK_BY_HAND)
    places = page.evaluate(BRIDGE, [[5.4 + .3 * i for i in range(24)], [-.9 + .25 * i for i in range(11)]])
    above, below = [0] * len(places), [0] * len(places)
    for moment in range(40, 52, 2):  # the ripples even out over several moments
        page.evaluate(CLOCK_AT, moment)
        view = Image.open(BytesIO(page.screenshot())).convert('L')
        for i, (stone, water) in enumerate(places):
            above[i] += view.getpixel(tuple(map(round, stone)))
            below[i] += view.getpixel(tuple(map(round, water)))
    above, below = ([light - mean(half) for light in half] for half in (above, below))
    alike = sum(a * b for a, b in zip(above, below)) / math.hypot(*above) / math.hypot(*below)  # 1: the same picture, 0: nothing in common
    # measured in both engines: 0.81, and 0.28 with the plane of the mirrored bridge seven metres off
    tally.check(alike > .72, f'1473: the canal does not mirror the bridge above it: {alike:.2f} alike')
    page.context.close()


# sets the birds' clock back to the start: a pair of egrets crosses the view then, and later there are gaps
BIRDS_AGAIN = """() => { const {birds} = window.__q; if (!birds) return
  const {frame} = birds; let start; birds.frame = (t, seen) => frame.call(birds, t - (start ??= t), seen) }"""


def birds_seen(page, spot, bright):
    """The share of a piece of the view that a bird covers in one of twelve pictures: lighter than what is behind it, or dark before the sky.
    Seen in red light: there a falling leaf is hardly darker than the sky."""
    shots = []
    for _ in range(12):
        shots.append(Image.open(BytesIO(page.screenshot())).convert('RGB').getchannel('R').crop(spot))
        page.wait_for_timeout(500)
    points = [sorted(seen) for seen in zip(*(shot.getdata() for shot in shots))]
    return sum(seen[-1] - seen[6] > 22 if bright else seen[6] - seen[0] > 70 for seen in points) / len(points)


def birds_fly(tally, browser, base, year):
    """White egrets pass over the river at Jingde, jackdaws wheel over the canal at Utrecht: by day, not by night, and not for who asked for less movement."""
    bright = year == '1298'
    for (width, height), motion in (((1100, 700), 'no-preference'), ((1100, 700), 'reduce'), ((844, 390), 'no-preference')):  # the last is a phone
        page = noon(browser, base, year, reduced_motion=motion, viewport={'width': width, 'height': height})
        page.add_style_tag(content='body > *:not(canvas) { visibility: hidden !important }')
        page.evaluate(BIRDS_AGAIN)
        page.wait_for_timeout(700)  # the words fade out
        left, top, right, bottom = (.26, 0, .74, .24) if bright else (.435, 0, .495, .13)  # the mountains, and the sky beside the tower
        share = birds_seen(page, [int(part * whole) for part, whole in zip((left, top, right, bottom), (width, height) * 2)], bright)
        if motion == 'reduce':
            tally.check(share == 0, f'{year}: birds fly for who asked for less movement: {share:.3%} of the sky')
        else:
            tally.check(share > .0005, f'{year}, {width} wide: no birds in six seconds: {share:.3%} of the sky')
        page.context.close()
    page = noon(browser, base, year, 22, reduced_motion='no-preference')
    tally.check(page.evaluate('() => window.__q.birds?.flying') is False, f'{year}: birds fly by night')
    page.context.close()


def far_egrets(tally, browser, base, year):
    """Now and then a line of seven egrets passes before the mountains at Jingde, 85 metres away or more."""
    if year != '1298':
        return
    page = noon(browser, base, year, reduced_motion='no-preference', viewport={'width': 1100, 'height': 700})
    page.add_style_tag(content='body > *:not(canvas) { visibility: hidden !important }')
    page.evaluate('() => { const {birds} = window.__q, {frame} = birds; birds.frame = (t, seen) => frame.call(birds, window.moment, seen) }')
    shots = {}
    for name, moment in (('empty', 551), ('line', 544)):  # seconds at which no egret flies, and at which only the line does
        page.evaluate('moment => { window.moment = moment }', moment)
        page.wait_for_timeout(700)
        shots[name] = Image.open(BytesIO(page.screenshot())).convert('L').crop((290, 0, 810, 170))
    seen = sum(change > 6 for change in ImageChops.difference(*shots.values()).getdata())
    tally.check(seen > 45, f'{year}: no line of egrets before the mountains: {seen} points')
    page.context.close()


def egrets_in_the_river(tally, browser, base, year):
    """The ripples break the mirror image of the egrets: half a second later most of it is another one, though the birds hold still."""
    if year != '1298':
        return
    page = quiet_page(browser, viewport={'width': 1100, 'height': 700})
    page.goto(base + BANKS[year] + '?skip&dpr=1&t=12')
    settle(page)
    page.add_style_tag(content='body > *:not(canvas) { visibility: hidden !important }')
    page.evaluate('''() => { const {birds, river} = window.__q, {frame} = birds; window.moment = 551
      birds.frame = () => frame.call(birds, moment, 1); river(true) }''')
    page.wait_for_timeout(6000)  # until the view and the wind have come to rest
    page.evaluate(CLOCK_BY_HAND)

    def river(moment, at):
        page.evaluate('moment => { window.moment = moment }', moment)
        page.evaluate(CLOCK_AT, at)
        return Image.open(BytesIO(page.screenshot(clip={'x': 0, 'y': 400, 'width': 1100, 'height': 240}))).convert('L').getdata()

    now, soon = ([bird - empty if abs(bird - empty) > 3 else 0 for bird, empty in zip(river(7, at), river(551, at))] for at in (40, 40.5))  # two egrets, and none
    seen = sum(map(abs, now)) + sum(map(abs, soon))
    changed = sum(abs(a - b) for a, b in zip(now, soon)) / max(seen, 1)
    tally.check(seen > 3000, f'{year}: the river hardly mirrors the egrets: {seen}')
    tally.check(changed > .6, f'{year}: the ripples do not break the egrets in the river: half a second later {changed:.0%} of them has changed')
    page.context.close()


# the raft under way: its length and how deep it lies in metres, and where hull and water meet on the screen
RAFT = """river => { const {MV, CX, cam} = window.__q, raft = MV ? MV.raft.g : CX.raft, mesh = MV ? MV.raft.m : raft, box = mesh.geometry.boundingBox || (mesh.geometry.computeBoundingBox(), mesh.geometry.boundingBox)
  window.hull = mesh.geometry
  const at = raft.position.clone().setZ(river).project(cam), size = raft.scale.x
  return {long: (box.max.x - box.min.x) * size, deep: river - raft.position.z - box.min.z * size, x: (at.x + 1) / 2 * innerWidth, y: (1 - at.y) / 2 * innerHeight} }"""
RIVER_SURFACE = {'1298': -.60, '1473': -1.60}  # where the water lies in each scene, in metres


def raft_on_the_river(tally, browser, base, year):
    """Under way the raft is big enough for a man, lies in the water of the river itself, and the ripples break its mirror image."""
    page = quiet_page(browser, viewport={'width': 1100, 'height': 700})
    page.route('**/banks.json', lambda route: None)  # the other bank never comes, so the raft stays on the river
    page.goto(base + BANKS[year] + '?skip&dpr=1&t=12')
    settle(page)
    page.add_style_tag(content='body > *:not(canvas) { visibility: hidden !important }')
    page.evaluate("() => ([...document.querySelectorAll('#keys button')].find(b => /^Cross/.test(b.textContent)) || document.querySelector('#stamp')).click()")
    page.wait_for_timeout(6000)
    raft = page.evaluate(RAFT, RIVER_SURFACE[year])
    tally.check(2 < raft['long'] < 3.5, f'{year}: the raft is {raft["long"]:.2f} m long')
    tally.check(.05 < raft['deep'] < .4, f'{year}: the raft lies {raft["deep"]:.2f} m deep in the river')
    if raft['long'] < 2:  # a toy above the river: no use looking for it in the water
        page.context.close()
        return
    page.evaluate(CLOCK_BY_HAND)
    clip = {'x': raft['x'] - 150, 'y': raft['y'] + 12, 'width': 300, 'height': 90}

    def river(there, at):
        page.evaluate('there => hull.setDrawRange(0, there ? Infinity : 0)', there)
        page.evaluate(CLOCK_AT, at)
        return Image.open(BytesIO(page.screenshot(clip=clip))).convert('L').getdata()

    now, soon = ([with_it - empty if abs(with_it - empty) > 3 else 0 for with_it, empty in zip(river(True, at), river(False, at))] for at in (40, 42))
    seen = sum(map(abs, now)) + sum(map(abs, soon))
    changed = sum(abs(a - b) for a, b in zip(now, soon)) / max(seen, 1)
    tally.check(seen > 20000, f'{year}: the river hardly mirrors the raft: {seen}')
    # without ripples 10 to 13% changes, because the water around it moves; with them 21% on the canal and 41% on the river
    tally.check(changed > .16, f'{year}: the ripples do not break the raft in the river: two seconds later {changed:.0%} of it has changed')
    page.context.close()


# puts the cloud clock ahead; the clouds are drawn on the way, as they would be in that time
LATER = """seconds => { const {clouds, U} = window.__q; for (let s = 0; s < seconds; s += .02) clouds.frame(.02, U.uSu.value, U.uCv.value) }"""


def light_under_clouds(page, spots, seconds):
    """How light each spot is while the clouds of so many seconds sail over."""
    page.add_style_tag(content='body > *:not(canvas) { visibility: hidden !important }')
    light = {name: [] for name in spots}
    for _ in range(0, seconds, 2):
        shot = Image.open(BytesIO(page.screenshot())).convert('L')
        for name, spot in spots.items():
            light[name].append(ImageStat.Stat(shot.crop(spot)).mean[0])
        page.evaluate(LATER, 2)
    return light


def cloud_shadow(tally, browser, base, year):
    """By day a cloud takes the light from the houses and from the bench, softly, and gives it back."""
    if year != '1473':
        return
    for (width, height), spots in {(1100, 700): {'wall': (720, 160, 800, 240), 'table': (420, 650, 560, 690)},
                                   (390, 844): {'wall': (200, 190, 255, 230), 'table': (150, 780, 230, 800)}}.items():
        page = noon(browser, base, year, reduced_motion='no-preference', viewport={'width': width, 'height': height})
        for (name, seen), least in zip(light_under_clouds(page, spots, 100).items(), (1.3, 1.08)):
            dark, bright, step = seen.index(min(seen)), .9 * max(seen), max(abs(a - b) for a, b in zip(seen, seen[1:]))
            comes, goes = max(seen[:dark], default=0) > bright, max(seen[dark:]) > bright
            tally.check(max(seen) > least * min(seen) and comes and goes and step < .5 * max(seen),
                        f'{year}, {width} wide: no cloud shadow comes and goes over the {name}: {[round(v) for v in seen]}')
        page.context.close()


def bench_without_sun(tally, browser, base, year):
    """At dusk and by night no sun reaches the bench, so no cloud can darken it."""
    if year != '1473':
        return
    for hour, seconds in ((18, 100), (22, 180)):
        page = noon(browser, base, year, hour, reduced_motion='no-preference', viewport={'width': 1100, 'height': 700})
        seen = light_under_clouds(page, {'table': (420, 650, 560, 690)}, seconds)['table']
        tally.check(min(seen) > .85 * max(seen), f'{year}: at {hour} hours a cloud darkens the bench: {[round(v) for v in seen]}')
        page.context.close()


def night_page(browser, base, year, when, size=(1100, 700)):
    """The scene on a night of the visitor's own calendar, without the buttons; clouds and water stand still."""
    page = quiet_page(browser, viewport=dict(zip(('width', 'height'), size)), timezone_id='Europe/Amsterdam', reduced_motion='reduce')
    page.clock.set_fixed_time(when.replace(tzinfo=AMSTERDAM))
    page.goto(base + BANKS[year] + '?skip&dpr=1')
    settle(page)
    return page


ON_SCREEN = """places => Object.entries(places).map(([name, place]) => {
  const {cam} = window.__q, way = cam.position.clone().fromArray(place), ahead = way.dot(cam.getWorldDirection(way.clone())) > 0
  const at = way.add(cam.position).project(cam)
  return [name, (at.x * .5 + .5) * innerWidth, (.5 - at.y * .5) * innerHeight, ahead] })"""


def missing_stars(page, places):
    """The stars that do not shine where they should: name, how far off the brightest point there is, how much it stands out."""
    style = page.add_style_tag(content='body > *:not(canvas) { visibility: hidden !important }')
    page.wait_for_timeout(1200)
    picture = Image.open(BytesIO(page.screenshot())).convert('L')
    style.evaluate('one => one.remove()')
    seen = page.evaluate(ON_SCREEN, places)
    missing = []
    for name, x, y, ahead in seen:
        if not (ahead and 12 < x < 1088 and 12 < y < 688):
            missing.append(f'{name} is outside the view ({x:.0f}, {y:.0f})')
            continue
        left, top = round(x) - 9, round(y) - 9
        around = picture.crop((left, top, left + 19, top + 19))
        lights = list(around.getdata())
        near = [k for k in range(len(lights)) if max(abs(k % 19 - 9), abs(k // 19 - 9)) <= 4]  # its neighbour may be brighter
        best = max(near, key=lights.__getitem__)
        off, out = math.hypot(left + best % 19 + .5 - x, top + best // 19 + .5 - y), lights[best] - median(lights)
        if off > 2.5 or out < 35:
            missing.append(f'{name} at {x:.0f}, {y:.0f}: brightest point {off:.1f} away, {out:.0f} above the sky')
    return missing


def look_up(page):
    for _ in range(25):
        page.keyboard.press('ArrowUp')
    page.wait_for_timeout(1800)


TOP = """() => { const {cam} = window.__q  // how high the middle of the upper edge looks, in degrees
  return Math.asin(cam.getWorldDirection(cam.position.clone()).z) * 180 / Math.PI + cam.fov / 2 }"""


def stars_of_that_year(tally, browser, base, year):
    """The night sky is the real one: of 1298 or 1473, on the visitor's own day, at the hour of the scene."""
    latitude, facing = SEAT[year]
    nights = {
        '1298': {datetime(2026, 12, 30, 22): ('Sirius', 'Rigel', 'Mirzam', 'Saiph', 'Alnitak', 'Alnilam', 'Mintaka', 'Adhara', 'Wezen', 'Aludra'),
                 datetime(2026, 7, 20, 22): ('Antares', 'Shaula', 'Lesath', 'Nunki', 'Kaus Australis')},
        '1473': {datetime(2026, 10, 30, 21): (*DIPPER, 'Pole star', 'Kochab'), datetime(2026, 6, 1, 23): ('Pole star', 'Caph', 'Schedar', 'Navi')},
    }[year]
    page = night_page(browser, base, year, next(iter(nights)))
    if year == '1473':
        page.evaluate('() => window.__q.look(-.16, .2, true)')
        when = next(iter(nights))
        gone = missing_stars(page, {name: star_place(name, 1473, when, latitude, facing) for name in DIPPER})
        tally.check(not gone, f'{year}: the Big Dipper beside the tower: {gone}')
    look_up(page)
    for when, names in nights.items():
        page.clock.set_fixed_time(when.replace(tzinfo=AMSTERDAM))
        gone = missing_stars(page, {name: star_place(name, int(year), when, latitude, facing) for name in names})
        tally.check(not gone, f'{year}, {when:%-d %B}: {gone}')


def same_stars_on_the_way(tally, browser, base):
    """Under way both banks show the sky of Jingde on the seventh evening of the seventh month of 1298, on whatever day one
    comes, with every star at the same place on the screen."""
    evening = datetime(1298, 8, 21, 19, 30)
    latitude, facing = SEAT['1298']
    on_screen = {}
    for year, sail in {'1298': "() => document.querySelector('#stamp').click()", '1473': '() => window.__q.CX.test()'}.items():
        page = night_page(browser, base, year, datetime(2026, 3, 1, 22))
        held = Held(page, '**/utrecht.html')  # the raft of Jingde waits under way for the other bank
        page.evaluate(sail)
        tally.check(soon(page, "() => typeof window.__q.mode !== 'function' || window.__q.mode() === 'away'", timeout=20000), f'{year}: the raft does not leave')
        page.wait_for_timeout(1000)
        turned = facing + (math.degrees(.16) if year == '1473' else 0)  # the raft sails a little to the left in Utrecht
        places = {name: star_place(name, 1298, evening, latitude, turned) for name in ('Girtab', 'Xamidimura')}
        gone = missing_stars(page, places)
        tally.check(not gone, f'under way, seen from {year}: {gone}')
        on_screen[year] = page.evaluate(ON_SCREEN, places)
        held.end()
        page.context.close()
    apart = [math.dist(here[1:3], there[1:3]) for here, there in zip(*on_screen.values())]
    tally.check(max(apart) < 2, f'under way the stars of the two banks stand {max(apart):.1f} points apart')


def dark_at_the_poles(tally, browser, base, year):
    """The columns of the map of the Milky Way meet in one point at each of its poles. Any light there becomes rays in the sky."""
    pole, strength, when = {'1298': ('South of the Milky Way', 'uOwn', datetime(2026, 11, 15, 20)),
                            '1473': ('North of the Milky Way', 'uN', datetime(2027, 2, 15, 22))}[year]
    page = night_page(browser, base, year, when)
    look_up(page)
    if year == '1473':
        for _ in range(60):  # it stands over the houses on the right
            page.keyboard.press('ArrowRight')
        page.wait_for_timeout(1500)
    _, x, y, ahead = page.evaluate(ON_SCREEN, {pole: star_place(pole, int(year), when, *SEAT[year])})[0]
    tally.check(ahead and 60 < x < 1040 and 60 < y < 640, f'{year}: the pole of the Milky Way is not in view ({x:.0f}, {y:.0f})')
    page.add_style_tag(content='body > *:not(canvas) { visibility: hidden !important }')
    light = []
    for value in (1, 40):  # as it is, then forty times too strong
        page.evaluate("""([name, value]) => { const {U} = window.__q
          for (const [one, fixed] of [[name, value], ['uCv', 0]]) if (U[one]) Object.defineProperty(U[one], 'value', {configurable: true, get: () => fixed, set() {}}) }""", [strength, value])
        page.wait_for_timeout(700)
        picture = Image.open(BytesIO(page.screenshot())).convert('L')
        light.append(ImageStat.Stat(picture.crop((x - 45, y - 45, x + 45, y + 45))).median[0])
    tally.check(light[1] - light[0] <= 3, f'{year}: the sky shines at the pole of the Milky Way, {light[1]} against {light[0]}')
    page.context.close()


def home_from_the_stars(tally, browser, base, year):
    """Whoever looked up at the stars over the water sees the bench again after turning back."""
    page = night_page(browser, base, year, datetime(2026, 12, 30, 22))
    before = page.evaluate(TOP)
    page.click('#gaze')
    page.wait_for_timeout(1500)
    look_up(page)
    tally.check(page.evaluate(TOP) > before + 15, f'{year}: over the water one cannot look up to the stars')
    page.keyboard.press('Escape')
    tally.check(soon(page, f'was => Math.abs(({TOP})() - was) < 3', before), f'{year}: back at the bench the view reaches {page.evaluate(TOP):.0f} degrees, before it was {before:.0f}')
    page.context.close()


def higher_by_night(tally, browser, base, year):
    """By night one can look up to about sixty degrees. When the day comes, the view comes down again."""
    page = night_page(browser, base, year, datetime(2026, 12, 30, 22))
    look_up(page)
    top = page.evaluate(TOP)
    tally.check(57 < top < 63, f'{year}: by night the view reaches {top:.0f} degrees')
    page.click('#sky')
    page.wait_for_timeout(500)
    tally.check(soon(page, f'() => ({TOP})() < 40'), f'{year}: at first light the view still reaches {page.evaluate(TOP):.0f} degrees')
    look_up(page)
    top = page.evaluate(TOP)
    tally.check(top < 40, f'{year}: at first light one can look up to {top:.0f} degrees')
    phone = night_page(browser, base, year, datetime(2026, 12, 30, 22), (390, 844))
    look_up(phone)
    top = phone.evaluate(TOP)
    tally.check(57 < top < 63, f'{year}: on a phone the view by night reaches {top:.0f} degrees')


WORKS = (head, opens, words_and_pieces, opens_when_unpacking_is_refused, sounds_missing, strangers_error, photo_goes_on)
FAILS = (no_graphics, old_browser, file_missing, download_stalls, arrival_fails, memory_taken)
USE = (controls_apart, hidden_tab, beer_and_wharf, every_word_prints)
FLAME = (flame_obeys, flame_looks_like_a_flame, flame_rests_and_flutters, lamp_follows_the_hour, buttons_know_the_flame)
SOUND = (first_breath_is_heard, one_sound_hangs)
HOURS = (hour_missing, hour_hangs, last_hour_wins, clock_alone)
LEAVING = (departure_fails, departure_hangs, site_data_blocked)
BACK = (turning_back, turning_back_at_the_far_side, stopped_at_the_door, page_restored, back_shortcut)
WATER = (music_over_the_water, music_ends, music_missing)
VIEW = (water_runs, boat_in_the_canal, reeds_live, bank_as_fine_as_reeds, birds_fly, far_egrets, egrets_in_the_river, raft_on_the_river, clouds_drift, cloud_shadow, bench_without_sun, credit_can_be_read, nothing_dead_over_the_water, back_to_the_bench)
SKY = (stars_of_that_year, dark_at_the_poles, higher_by_night, home_from_the_stars)
PARTS = {'': WORKS, 'sky': SKY, 'water': WATER, 'view': VIEW, 'fails': FAILS, 'use': USE, 'flame': FLAME, 'sound': SOUND, 'hours': HOURS, 'leaving': LEAVING, 'back': BACK}


NO_3D = "HTMLCanvasElement.prototype.getContext = () => null"
SOFTWARE_3D = """const real = HTMLCanvasElement.prototype.getContext
HTMLCanvasElement.prototype.getContext = function(kind, options) { return options?.failIfMajorPerformanceCaveat ? null : real.call(this, kind, options) }"""
NO_UNPACKING = "delete window.DecompressionStream"
SAVING = "Object.defineProperty(navigator, 'connection', {value: {saveData: true, effectiveType: '4g'}})"
SLOW = "Object.defineProperty(navigator, 'connection', {value: {saveData: false, effectiveType: '3g'}})"
NO_SITE_DATA = """for (const name of ['localStorage', 'sessionStorage'])
  Object.defineProperty(window, name, {get() { throw new DOMException('The operation is insecure.', 'SecurityError') }})"""
RIVER = '**/time-travel/'


def visit(page, address):
    page.goto(address, wait_until='commit')
    try:
        page.wait_for_url(RIVER, timeout=2500, wait_until='commit')
        return 'river'
    except TimeoutError:
        return 'plain' if page.is_visible('.hero h1') and page.is_visible('.travel-spread') else 'nothing'


def opens_on_the_river(tally, browser, base):
    page = quiet_page(browser)
    page.goto(base + '/robots.txt')
    if visit(page, base + '/') != 'river':
        tally.check(False, 'a first visit does not open on the river')
        return
    page.wait_for_function(OPEN, timeout=50000)
    page.go_back()
    tally.check(page.url.endswith('/robots.txt'), f'Back from the river leads to {page.url}')


def past_the_scene(tally, browser, base):
    """The loading screen has the name and a way past the scene, and the choice is remembered."""
    for size in ((1440, 900), (390, 844), (320, 568), (568, 320), (667, 375), (844, 340)):
        page = quiet_page(browser, viewport={'width': size[0], 'height': size[1]})
        page.goto(base + '/robots.txt')
        held = Held(page, '**/*.pak')
        if visit(page, base + '/') != 'river':
            tally.check(False, f'{size}: a first visit does not open on the river')
            continue
        page.wait_for_selector('#intro')
        page.wait_for_timeout(500)
        seen = page.evaluate("""() => ['h1', '#past'].map(name => { const box = document.querySelector(name)?.getBoundingClientRect()
          return !!box && box.left >= 0 && box.right <= innerWidth && box.bottom <= innerHeight &&
            getComputedStyle(document.querySelector(name)).visibility === 'visible' })""")
        tally.check(seen == [True, True], f'{size}: name and way past the scene on the loading screen: {seen}')
        apart = page.evaluate("""() => { const [a, b] = ['header h1', '#intro .yr'].map(name => document.querySelector(name).getBoundingClientRect())
          return a.right <= b.left || a.bottom <= b.top }""")
        tally.check(apart, f'{size}: the name lies over the year')
        tally.check(not page.locator('#hint').is_visible(), f'{size}: the hint shows before there is anything to drag')
        if page.locator('#past').count():
            page.click('#past')
            page.wait_for_url(base + '/', timeout=5000)
            tally.check(page.is_visible('.travel-spread'), f'{size}: the way past the scene does not reach the plain page')
            later = page.context.new_page()
            tally.check(visit(later, base + '/') == 'plain', f'{size}: the plain site is forgotten at the next visit')
            page.go_back()
            tally.check(page.url.endswith('/robots.txt'), f'{size}: Back after the way past the scene leads to {page.url}')
        held.end()
        page.context.close()


ON_TOP = """async () => { document.querySelector('LINK').click()
  await new Promise(done => setTimeout(done, 150))
  return document.elementFromPoint(innerWidth / 2, innerHeight / 2) === document.documentElement }"""  # the sheet belongs to the root


def past_a_scene_that_fails(tally, browser, base):
    page = quiet_page(browser, reduced_motion='no-preference')
    page.add_init_script(NO_3D)
    page.goto(base + '/robots.txt')
    page.goto(base + BANKS['1298'])
    page.wait_for_selector('#out a')
    tally.check(page.evaluate(ON_TOP.replace('LINK', '#out a')), 'the sheet settles behind the words that the scene cannot run')
    page.wait_for_url(base + '/', timeout=5000)
    page.go_back()
    tally.check(page.url.endswith('/robots.txt'), f'Back after leaving a scene that fails leads to {page.url}')


TAB_STOPS = """[...document.querySelectorAll('a[href], button, input, [tabindex]')]
  .filter(e => e.id !== 'past' && e.checkVisibility({checkVisibilityCSS: true})).map(e => e.id || e.textContent)"""


def tab_key_while_loading(tally, browser, base):
    """The first Tab reaches the way past the scene, also when all is loaded and the words are not finished."""
    for year, address in BANKS.items():
        page = quiet_page(browser, reduced_motion='no-preference')
        held = Held(page, '**/*.pak')
        page.goto(base + address, wait_until='commit')
        page.wait_for_selector('#past')
        page.wait_for_timeout(500)
        stops = page.evaluate('() => ' + TAB_STOPS)
        tally.check(stops == [], f'{year}: the Tab key reaches {stops} behind the loading screen')
        held.through = True
        for route in held.waiting:
            route.continue_()
        stops = page.wait_for_function("""() => document.querySelector('#intro').classList.contains('off') ? ['too late to see'] :
          document.querySelector('#keys button') && """ + TAB_STOPS, timeout=50000).json_value()
        tally.check(stops == [], f'{year}: the Tab key reaches {stops} behind the finished loading screen')
        page.context.close()


def links_stay_plain(tally, browser, base):
    """Who reads a post and clicks the name of the site wants the plain home page."""
    page = quiet_page(browser)
    page.goto(base + '/blog/')
    page.click('nav a.logo')
    page.wait_for_timeout(1500)
    tally.check(page.url == base + '/' and page.is_visible('.travel-spread'), f'from the blog home leads to {page.url}')
    tally.check(visit(page, base + '/zh/') == 'plain', 'the Chinese home page opens on the river')


def back_to_the_plain_page(tally, browser, base):
    """Kept on the plain page once, by a slow line for example: Back and a reload show it again, whatever the line does now."""
    page = quiet_page(browser)
    page.add_init_script("if (!sessionStorage.better) { " + NO_3D + " }")
    tally.check(visit(page, base + '/') == 'plain', 'the plain page does not come first without 3D graphics')
    page.evaluate("() => sessionStorage.better = 1")
    page.reload()
    page.wait_for_timeout(1000)
    tally.check(page.url == base + '/', f'a reload of the plain page leads to {page.url}')
    page.goto(base + '/robots.txt')
    page.go_back()
    page.wait_for_timeout(1000)
    tally.check(page.url == base + '/', f'Back to the plain page leads to {page.url}')


def plain_for(tally, browser, base):
    reasons = [('no 3D graphics', NO_3D), ('3D drawn by the processor', SOFTWARE_3D), ('a browser too old for the scene', NO_UNPACKING)]
    if browser.browser_type.name == 'chromium':  # Safari and Firefox do not tell a page about the line
        reasons += [('data saving', SAVING), ('a slow line', SLOW)]
    for name, script in reasons:
        page = quiet_page(browser)
        page.add_init_script(script)
        tally.check(visit(page, base + '/') == 'plain', f'with {name} the site does not open on the plain page')
        page.context.close()
    page = quiet_page(browser, java_script_enabled=False)
    tally.check(visit(page, base + '/') == 'plain', 'without JavaScript the site does not open on the plain page')


SHEET = """(() => { const seen = window.__seen = []; (function look() {
  const sheet = document.documentElement && getComputedStyle(document.documentElement, '::after')
  if (sheet && sheet.content !== 'none' && sheet.position === 'fixed') {
    seen.push(+sheet.opacity)
    sessionStorage.sheet = JSON.stringify({color: sheet.backgroundColor, seen, sound: (window.__q?.ac?.() || window.__q?.BE?.sound())?.[2]})
  }
  requestAnimationFrame(look)
})() })()"""


def the_sheet(page, where):
    """What the sheet of paper did on the way to `where`: its colour, how opaque it was in each frame, and the sound."""
    page.wait_for_url(where, timeout=8000, wait_until='commit')
    page.wait_for_timeout(1800)
    sheet = page.evaluate("() => { const sheet = sessionStorage.sheet; delete sessionStorage.sheet; window.__seen.length = 0; return sheet && JSON.parse(sheet) }")
    return sheet or {'color': 'none', 'seen': [0], 'sound': None}


def paper_between(tally, browser, base):
    """From the plain site to a scene a sheet of paper lifts off it, and on the way back it settles over the scene."""
    for theme, color in (('light', 'rgb(239, 231, 216)'), ('dark', 'rgb(11, 14, 21)')):
        page = quiet_page(browser, reduced_motion='no-preference', color_scheme=theme)
        page.add_init_script(SHEET)
        page.goto(base + PLAIN)
        for year in BANKS if theme == 'light' else ['1298']:
            page.click(f'.travel-spread .bank:has([data-bank="{year}"])')
            sheet = the_sheet(page, '**/time-travel/**')
            seen = sheet['seen']
            tally.check(sheet['color'] == color and seen[0] > .7 and seen[-1] < .2 and len(seen) > 8, f'{theme}: no sheet lifts off {year}: {sheet}')
            page.wait_for_function("() => window.__q && document.querySelector('#intro').classList.contains('off')", timeout=40000)
            page.wait_for_timeout(1200)
            tally.check(page.evaluate("() => getComputedStyle(document.documentElement, '::after').content") == 'none', f'{theme}: the sheet stays on {year}')
            page.click('#snd')
            page.click('#snd')
            page.wait_for_timeout(900)
            page.click('header nav a')
            sheet = the_sheet(page, base + '/')
            seen = sheet['seen']
            tally.check(sheet['color'] == color and seen[0] < .3 and seen[-1] > .9, f'{theme}: no sheet settles over {year}: {sheet}')
            rises = page.evaluate("() => getComputedStyle(document.body).animationName")
            tally.check(rises == 'rise', f'{theme}: the plain page after {year} is there in one blow')
            tally.check(sheet['sound'] is not None and sheet['sound'] < .2, f'{theme}: the sound of {year} stops in one blow at {sheet["sound"]}')
        page.context.close()


def no_paper(tally, browser, base):
    """Nobody waits for the sheet who did not come from the plain site, wants less motion, or comes Back."""
    page = quiet_page(browser, reduced_motion='no-preference')
    page.add_init_script(SHEET)
    page.goto(base + '/robots.txt')
    tally.check(visit(page, base + '/') == 'river' and the_sheet(page, RIVER)['seen'] == [0], 'a sheet of paper lies over the first visit')
    page.wait_for_function("() => window.__q && document.querySelector('#intro').classList.contains('off')", timeout=40000)
    page.wait_for_timeout(1200)
    page.click('header nav a')
    the_sheet(page, base + '/')
    page.go_back(wait_until='commit')
    page.wait_for_timeout(1500)
    page.wait_for_function('() => window.__q')
    tally.check('time-travel' in page.url and the_sheet(page, RIVER)['seen'] == [0], 'the scene lies under the sheet after Back')
    page.context.close()

    page = quiet_page(browser)
    page.add_init_script(SHEET)
    page.goto(base + PLAIN)
    page.click('.travel-spread .bank')
    tally.check(the_sheet(page, '**/time-travel/**')['seen'] == [0], 'a sheet of paper for who asked for less motion')
    page.wait_for_function("() => window.__q && document.querySelector('#intro').classList.contains('off')", timeout=40000)
    page.click('header nav a')
    tally.check(the_sheet(page, base + '/')['seen'] == [0], 'a sheet of paper on the way back for who asked for less motion')
    page.context.close()

    page = quiet_page(browser, reduced_motion='no-preference')
    sheets = (ROOT / 'time-travel/cross.css').read_text()
    page.route('**/cross.css', lambda route: route.fulfill(body=sheets + 'html::after{animation:none!important}', content_type='text/css'))
    page.goto(base + PLAIN)
    page.click('.travel-spread .bank')
    page.wait_for_url('**/time-travel/**', wait_until='commit')
    page.wait_for_timeout(500)
    tally.check(page.evaluate("() => getComputedStyle(document.documentElement, '::after').opacity") == '0', 'the sheet never lifts where animations are switched off')
    page.goto(base + '/blog/')
    page.click('nav a.logo')
    page.wait_for_timeout(900)
    tally.check(page.evaluate("() => getComputedStyle(document.body).animationName") == 'none', 'the home page also rises on the way from a post')
    page.context.close()


def paper_in_hand(tally, browser, base):
    """Clicks with a key, two clicks, and Back before the sheet lies flat, in a page that the browser kept in memory."""
    for year, address in BANKS.items():
        page, asked = quiet_page(browser, reduced_motion='no-preference'), []
        page.goto(base + address)
        page.wait_for_function("() => window.__q && document.querySelector('#intro').classList.contains('off')", timeout=40000)
        page.wait_for_timeout(1200)
        page.click('#snd')
        page.click('#snd')
        page.wait_for_timeout(500)
        page.route(base + '/', lambda route: (asked.append(route), route.fulfill(status=204)))  # the browser stays where it is
        taken = page.evaluate("""() => { let taken
          addEventListener('click', event => { taken = event.defaultPrevented; event.preventDefault() }, {capture: true, once: true})
          document.querySelector('header nav a').dispatchEvent(new MouseEvent('click', {bubbles: true, cancelable: true, metaKey: true}))
          return taken || document.documentElement.classList.contains('to-plain') }""")
        tally.check(not taken, f'{year}: a click for a new tab leaves this one')
        page.evaluate("() => { window.__told = 0; addEventListener('paper', () => window.__told++) }")
        tally.check(page.evaluate(ON_TOP.replace("'LINK').click()", "'header nav a').click(), document.querySelector('header nav a').click()")), f'{year}: a click goes through the sheet')
        after = page.evaluate("""async () => { const told = window.__told
          dispatchEvent(new PageTransitionEvent('pageshow', {persisted: true}))
          await new Promise(done => setTimeout(done, 1000))
          return [told, document.documentElement.classList.contains('to-plain'), (window.__q.ac?.() || window.__q.BE.sound())[2] > .8] }""")
        tally.check(after[0] == 1, f'{year}: two clicks leave {after[0]} times')
        tally.check(after[1:] == [False, True], f'{year}: under the sheet and with sound after coming back: {after[1:]}')
        tally.check(asked == [], f'{year}: a page that was kept in memory still leaves')
        page.context.close()


def paper_lifts_again(tally, browser, base):
    """No plain page comes: the visitor gets the scene back, with its sound."""
    page = quiet_page(browser, reduced_motion='no-preference')
    page.goto(base + BANKS['1298'])
    page.wait_for_function("() => window.__q && document.querySelector('#intro').classList.contains('off')", timeout=40000)
    page.wait_for_timeout(1200)
    page.click('#snd')
    page.click('#snd')
    held, told = Held(page, base + '/'), []
    page.on('console', lambda message: told.append(message.text))
    page.evaluate("""() => { const tell = () => console.log(document.documentElement.classList.contains('to-plain'), window.__q.ac()[2] > .8)
      setTimeout(tell, 1200), setTimeout(tell, 10000) }""")  # Chromium does not answer questions while the next page is on its way
    page.click('header nav a')
    page.wait_for_timeout(10500)
    tally.check(told == ['true false', 'false true'], f'under the sheet and with sound, after 1 and 10 seconds: {told}')
    held.end()
    page.context.close()


def site_data_refused(tally, browser, base):
    """Nothing can be remembered; the plain site must still be within reach."""
    page = quiet_page(browser)
    page.add_init_script(NO_SITE_DATA)
    tally.check(visit(page, base + '/') == 'river', 'without site data a first visit does not open on the river')
    page.locator('#past').click(timeout=3000)
    page.wait_for_timeout(1500)
    tally.check(page.url == base + '/' and page.is_visible('.travel-spread'), f'without site data the plain site leads to {page.url}')
    page.reload()
    page.wait_for_timeout(1500)
    tally.check(page.url == base + '/', 'without site data a reload leaves the plain page')

    page = quiet_page(browser, reduced_motion='no-preference', color_scheme='dark')
    page.add_init_script(NO_SITE_DATA)
    page.goto(base + BANKS['1298'])
    page.evaluate("() => document.querySelector('header nav a').click()")
    color = page.evaluate("() => getComputedStyle(document.documentElement, '::after').backgroundColor")
    tally.check(color == 'rgb(239, 231, 216)', f'without site data the plain page is light and the sheet {color}')


def river_does_not_answer(tally, browser, base):
    page = quiet_page(browser)
    page.route(RIVER, lambda route: route.fulfill(status=204))  # no content: the browser stays where it is
    page.goto(base + '/', wait_until='commit')
    page.wait_for_timeout(300)
    tally.check(not page.is_visible('.hero h1'), 'the plain page flashes on the way to the river')
    page.wait_for_timeout(5500)
    tally.check(page.is_visible('.hero h1') and page.is_visible('.travel-spread'), 'when the river does not answer the page stays empty')
    tally.check(page.evaluate("() => localStorage.getItem('front')") is None, 'a river that did not answer once counts as a choice for the plain site')
    tally.check(page.evaluate("() => sessionStorage.getItem('straight')") is None, 'a river that did not answer takes the sheet from the next visit')


def river_hangs(tally, browser, base):
    page = quiet_page(browser)
    held = Held(page, RIVER)
    page.goto(base + '/', wait_until='commit')
    page.wait_for_timeout(6500)
    tally.check(page.is_visible('.hero h1') and page.is_visible('.travel-spread'), 'when the river hangs the page stays empty')
    held.end()


# checks that belong to no scene, or to one of them alone
SITE = {'front': (opens_on_the_river, past_the_scene, past_a_scene_that_fails, tab_key_while_loading, site_data_refused, river_does_not_answer, river_hangs),
        'plain': (links_stay_plain, back_to_the_plain_page, plain_for),
        'paper': (paper_between, no_paper, paper_in_hand, paper_lifts_again),
        '1473-trees': (trees_live, trees_at_every_hour, trees_in_the_canal, bridge_in_the_canal)}


def main():
    args, tally = arguments(__doc__, *BANKS, *(f'{year}-{part}' for year in BANKS for part in PARTS if part), *SITE, 'cross'), Tally()
    with site(args.base) as base, sync_playwright() as playwright:
        browser = launch(playwright, args.engine)
        if args.scene == 'cross':
            crossing(tally, browser, base)
            same_stars_on_the_way(tally, browser, base)
        elif args.scene in SITE:
            for check in SITE[args.scene]:
                check(tally, browser, base)
                for context in browser.contexts:
                    context.close()
        else:
            year, _, part = args.scene.partition('-')
            for check in PARTS[part]:
                check(tally, browser, base, year)
                for context in browser.contexts:  # a scene left open goes on drawing and slows the next
                    context.close()
        browser.close()
    tally.finish(f'{args.scene}, {args.engine}')


if __name__ == '__main__':
    main()
