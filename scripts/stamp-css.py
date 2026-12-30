#!/usr/bin/env python3
"""Put the fingerprint of shared.css behind its link on every page.

GitHub Pages lets browsers keep a file for ten minutes, so without this a visitor can get new
pages with old styles. Run it after every change of shared.css; check-site.py fails when it was
forgotten.
"""
import re

from sitelib import ROOT, fingerprint

LINK = re.compile(r'href="/shared\.css(?:\?v=\w+)?"')


if __name__ == '__main__':
    link = f'href="/shared.css?v={fingerprint((ROOT / "shared.css").read_bytes())}"'
    changed = 0
    for page in ROOT.rglob('*.html'):
        old = page.read_text(encoding='utf-8')
        new = LINK.sub(link, old)
        if new != old:
            page.write_text(new, encoding='utf-8')
            changed += 1
    print(link, 'put on', changed, 'pages')
