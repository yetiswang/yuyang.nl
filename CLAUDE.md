# yuyang.nl

Personal site at https://yuyang.nl: two 3D scenes (Jingde 1298, Utrecht 1473) and plain pages in English and
Traditional Chinese. Hand-written static HTML, one stylesheet, three.js in the repository, no build step. Visits are
counted without cookies.
Read `DESIGN.md` before any change and update it in the same commit.

## Commands
The scripts run with [uv](https://docs.astral.sh/uv/); the checks need Playwright's Chromium and WebKit, and
`check-site.py chromium` also the installed Google Chrome.
- Look at it: `python3 -m http.server 8000`, then http://localhost:8000/#plain, `/time-travel/` or `/time-travel/utrecht.html`.
  In Safari the music stays silent on this server, because it does not answer range requests.
- Plain pages: `uv run scripts/check-site.py chromium` (and `webkit`)
- Counting of visits: `uv run scripts/check-visits.py chromium` (and `webkit`); it counts nothing itself
- Scenes: `uv run scripts/check-scenes.py chromium 1298` (and `webkit`). Parts: `1298`, `1473`, each also with `-fails -use -flame -sound -sky -water
  -view -hours -leaving -back`, and `1473-trees`, `cross`, `front`, `plain`, `paper`
- Carved and printed characters in Jingde: `uv run scripts/check-carved.py chromium`
- After a change of `shared.css`: `python3 scripts/stamp-css.py`
- When a check says a font lacks a character: `uv run scripts/make-fonts.py`. This one and `check-carved.py` need the full fonts in
  `scripts/.fonts`, which git ignores; each script says where to get them.
- After a change in how the stars are made: `uv run scripts/make-sky.py <two maps from NASA>`; the script says where to get them.
- The grain in the ink of the titles: `uv run scripts/make-ink.py`, then `stamp-css.py`
- After a new post or a changed title: `uv run scripts/make-og.py chromium`
- After a visible change in a scene: `uv run scripts/make-entrance.py chromium 1298` (or `1473`), then `make-og.py`

## Deploy
Pushing `main` publishes the site within a few minutes. Push only when the owner says so. Run the checks before, and again after with
`--base https://yuyang.nl`. To undo: `git revert <commit>` and push.

## Map
- `index.html`, `blog/`, `projects/`, `reading/`: English. `zh/`: the Chinese twins.
- `time-travel/index.html`: Jingde, with `wheel.js` (type table). `utrecht.html`: Utrecht, with `ubench.js` (bench) and `ucellar.js` (press).
- `time-travel/cross.js`, `ucross.js`, `banks.json`: the crossing, and the files it fetches ahead. A file that a scene loads at its
  start belongs in `banks.json`, under `desk` and `phone`.
- `time-travel/care.js`, `way-out.js`, `paper.js`, `music.js`, `flame.js`, `sky.js`, `clouds.js`, `reeds.js`, `birds.js`, `trees.js`, `mirror.js`: messages when something
  fails, the way out, the paper between the plain site and the scenes, the music, the flame, the stars (with `stars.bin` and
  `milky-way.webp`), the clouds over Utrecht, the reeds and grass at Jingde, the birds, the trees at Utrecht (with `u-*.bin`), what the water
  mirrors.
- `moves.js`: titles that travel between a list and their page, on every plain page. `living.js`: the moving pictures on both home pages (`DESIGN.md`, section 5).
- `visits.js`: counts visits through GoatCounter (code `yuyang-nl`), on every page and in both scenes; what it sends stands at its top.
  Both home pages say that visits are counted. A new page needs the script tags of `moves.js` and `visits.js`.
- `assets/fonts/`, `assets/og/`, `assets/time/`: made by the scripts above, never edited by hand.

## Rules
- A change of text, links or inline script goes into both languages.
- A new post follows section 8 of `DESIGN.md`, which also says where the two scenes list posts by hand.
- Plain pages use the colour tokens of `shared.css`, never a colour of their own.
- Never add a macOS font such as Weibei, or a picture or shape drawn from one.
- Keep the credits: the two recordings are CC BY, the two photographs behind the Utrecht pictures are CC BY-SA, the stars come
  from NASA's maps, and the clouds from AllWeatherJS (MIT: its notice stays in `clouds.js`).
- A fault gets a check in `scripts/` that fails first, then the repair.
- Commit messages: one plain sentence, no trailers.

## Gotchas
- Never fade into a scene with the browser's own page transition: Chrome 149 stops drawing the scene.
- Wait for pictures with `unpacked()`, not with `decode()` alone.
- Scene files have no version in their address, and browsers keep files for ten minutes: after a push, old and new ones can mix.
- `way-out.js` and `paper.js` must run in old browsers: no `?.` and no `??`.
- The shapes and light of the scenes are baked in Blender. Those sources are not in this repository.
- The checks measure speed, so run nothing heavy beside them.
