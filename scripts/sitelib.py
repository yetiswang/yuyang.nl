"""Shared by the scripts here: the characters in use, a local server, a test browser and a tally."""
import argparse
import re
import sys
import threading
from contextlib import contextmanager
from functools import partial
from hashlib import sha256
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from io import BytesIO
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLAIN = '/#plain'  # the plain home page: `/` alone sends a new visitor to the river
BANKS = {'1298': '/time-travel/', '1473': '/time-travel/utrecht.html'}
# a scene that opened, or that waits for a click after everything is loaded
READY = '() => window.__q && (window.__q.open || (window.__q.ready !== undefined && !window.__came))'


def characters(chinese_pages=True):
    """Every character in the pages and the scenes, with or without the pages under /zh/."""
    files = [p for p in ROOT.rglob('*.html') if chinese_pages or ROOT / 'zh' not in p.parents]
    files += [p for p in ROOT.glob('time-travel/*.js') if not p.name.startswith('three.')]
    return set(''.join(p.read_text(encoding='utf-8') for p in files))


def is_chinese(character):
    return ord(character) >= 0x2E80


def fingerprint(content):
    return sha256(content).hexdigest()[:8]


class Quiet(SimpleHTTPRequestHandler):
    """Sends a part of a file when asked, as GitHub Pages does. Safari plays no music without it."""

    def log_message(self, *args):
        pass

    def send_head(self):
        part = re.fullmatch(r'bytes=(\d+)-(\d*)', self.headers.get('Range', ''))
        path = Path(self.translate_path(self.path))
        if not part or not path.is_file():
            return super().send_head()
        size = path.stat().st_size
        first, last = int(part[1]), min(int(part[2] or size), size - 1)
        if first > last:
            return self.send_error(416)
        with path.open('rb') as file:
            file.seek(first)
            body = file.read(last - first + 1)
        self.send_response(206)
        for name, value in {'Content-Type': self.guess_type(path), 'Content-Length': len(body),
                            'Content-Range': f'bytes {first}-{last}/{size}', 'Accept-Ranges': 'bytes'}.items():
            self.send_header(name, str(value))
        self.end_headers()
        return BytesIO(body)


@contextmanager
def site(base):
    """Yield the address to test: `base` if given, else this folder on a free local port."""
    if base:
        yield base.rstrip('/')
        return
    server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        yield f'http://127.0.0.1:{server.server_port}'
    finally:
        server.shutdown()


def launch(playwright, engine):
    """Open Playwright's own browser, or the closest installed version when that one is missing.

    Not the newest: a much newer WebKit starts but never opens a page.
    """
    kind = getattr(playwright, engine)
    program = Path(kind.executable_path)
    if not program.exists():
        at = next(i for i, part in enumerate(program.parts) if re.fullmatch(engine + r'-\d+', part))
        cache, inside = Path(*program.parts[:at]), Path(*program.parts[at + 1:])
        found = [p for p in cache.glob(f'{engine}-*') if (p / inside).exists()]
        if not found:
            sys.exit(f'No {engine} for Playwright. Install it with: playwright install {engine}')
        wanted = int(program.parts[at].split('-')[1])
        program = min(found, key=lambda p: abs(int(p.name.split('-')[1]) - wanted)) / inside
    # the scenes need the real graphics card; without these flags headless Chromium draws in software
    flags = ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist'] if sys.platform == 'darwin' else []
    flags.append('--autoplay-policy=no-user-gesture-required')
    return kind.launch(executable_path=str(program), args=flags if engine == 'chromium' else [])


def without_weibei(page, address):
    """Show the files at `address` as on a computer that is not Apple's: only those have Weibei."""
    page.route(address, lambda route: route.fulfill(
        response=(reply := route.fetch()), body=reply.text().replace("'Weibei TC'", "'Not here'")))


def loaded_fonts(page):
    return set(page.evaluate("""async () => { await document.fonts.ready
      return [...document.fonts].filter(f => f.status === 'loaded').map(f => f.family.replace(/"/g, '')) }"""))


class Tally:
    def __init__(self):
        self.good, self.bad = 0, []

    def check(self, passed, message):
        if passed:
            self.good += 1
        else:
            self.bad.append(message)

    def listen(self, page):
        """Count script errors and failed requests on this page as failures."""
        page.on('pageerror', lambda e: self.bad.append(f'{page.url}: {str(e)[:160]}'))
        page.on('response', lambda r: r.status > 399 and self.bad.append(f'{r.status} {r.url}'))
        page.on('requestfailed', self.request_failed)

    def request_failed(self, request):
        reason = request.failure or ''
        if not re.search('abort|cancel', reason, re.IGNORECASE):  # those are downloads broken off by leaving
            self.bad.append(f'{reason}: {request.url}')

    def finish(self, label):
        print(f'{label}: ok {self.good}, bad {self.bad}')
        sys.exit(bool(self.bad))


def arguments(description, *choices):
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument('engine', choices=('chromium', 'webkit'))
    if choices:
        parser.add_argument('scene', choices=choices)
    parser.add_argument('--base', help='test this address, for example https://yuyang.nl')
    return parser.parse_args()
