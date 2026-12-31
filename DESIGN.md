# yuyang.nl — design canon

The single source of truth for how this site looks and is built. Read this before adding a page, a post, or a component. When you change a shared pattern, update this file in the same commit.

Site: **yuyang.nl** (GitHub Pages, `yetiswang/yuyang.nl`). Bilingual: English at `/`, Traditional Chinese (`zh-Hant`) at `/zh/`. No build step; hand-authored static HTML + one shared stylesheet (`/shared.css`). Per-page inline `<script>` holds behaviour (theme toggle, mobile menu, share links). The ZH pages carry their own copy of the inline scripts, so any script fix must be ported to both languages.

---

## 1. Identity

- **Wordmark / logo:** `Hypomnemata` (EN), `虛室` (ZH). Top-left of the nav, links home.
- **Idea:** the site belongs to two printers' benches, Jingde 1298 and Utrecht 1473. Both live as 3D scenes in `/time-travel/`; the plain pages take their type, paper and red from the cards in those scenes.
- **Home:** the name, one paragraph, then the entrance: both banks side by side, each a link into its scene. The pictures (`/assets/time/<year>-<hour>.webp`, plus `-s` for small screens) follow the visitor's clock: dawn, day, dusk, night. No file of a scene loads on this page.
- **The river comes first:** a script at the top of `/index.html` sends a new visitor on to `/time-travel/`. The plain home page stays for whoever chose it, follows a link on this site, goes back to it or reloads it, cannot show the scene (no WebGL 2, 3D drawn by the processor, no `DecompressionStream`; Google has no WebGL), or has a browser that reports a slow line or data saving. Safari and Firefox report neither, so there everyone gets the river. A river that does not answer within 5 seconds gives the plain page, once. In the scenes "Plain site" links to `/#plain`: that shows the plain page and remembers the choice (`front` in localStorage; Safari may forget it after a week without a visit). Links between plain pages use `/`. `/zh/` never sends anyone on.
- **Voice:** quiet, warm paper, content first.
- **Domain:** `yuyang.nl` (see `CNAME`). Canonical URLs are absolute `https://yuyang.nl/...` and live in each page's `og:url`, plus a `rel="canonical"` link and reciprocal `hreflang` alternates (`en`, `zh-Hant`, `x-default`) in every page's head.

The node-weaver ink intro was removed on 2026-12-29. Git history keeps it.

---

## 2. Design tokens (`/shared.css`)

The styles of the plain pages live in `/shared.css`; they carry no `<style>` block, except one line in `/index.html` that keeps the page dark on its way to the river, before any stylesheet is there. **Never hardcode a hex in a plain page; use the token.** The two scenes keep their own styles and colours, in their page and in `time-travel/cross.css`. Theme is set on `<html data-theme="light|dark">` and mirrored to `<body>`.

| Token | Light (paper) | Dark (night sky) | Use |
|---|---|---|---|
| `--text` | `#17120d` | `#efe7d8` | text |
| `--text-secondary` | `#453b2f` | `#cfc5b3` | summaries, lede |
| `--text-muted` | `#655a4a` | `#a59a87` | dates, tags, footer |
| `--bg` | `#efe7d8` | `#0b0e15` | page |
| `--bg-alt` | `#e4dac7` | `#171c27` | code |
| `--border` | ink at 18% | paper at 18% | hairlines between items |
| `--link` | `#8f2016` (seal and rubric red) | `#ffc98a` (lamp) | links |

Theme switch is a **View Transition circular reveal** on the toggle; preference persists in `localStorage['theme']`; default follows `prefers-color-scheme`. A no-flash bootstrap script in `<head>` sets `data-theme` before paint.

The entrance on the home page stands on pictures in both themes, so it uses the benches' own colours: `--paper`, `--night`, `--lamp`, and `--shade` for the dark behind words (`rgb(var(--shade) / 0.6)`).

Not used: accent bars on one side of a block, letter-spaced capitals, pills, cards, arrows after link text.

---

## 3. Typography

- **Display (`--display`):** UnifrakturMaguntia, for the name, page titles, `h2` and years. Capitals such as AI or SDL stand in roman: `<span class="ro">AI</span>`.
- **Text (`--text-font`):** Alegreya, 20px / 1.55, for everything that is read, including titles in lists.
- **Chinese headings (`--han`):** Weibei TC where the reader's system has it, else LXGW WenKai TC. **Chinese text:** the serif of the reader's system, Songti TC first, 19px / 1.85; a phone without one uses its own font. Never ship the Weibei font file, or a picture or shape drawn from it.
- **Carved and printed characters in Jingde:** Yuji Mai, with WenKai for the 25 of the wheel's 1,000 characters that it lacks. `uv run scripts/check-carved.py chromium` compares the wheel, the prints, the seal and the large pieces with the fonts. It does not see the small characters in the tray and on the book: look at those yourself.
- **The five themes in Jingde** each have a Chinese word of two characters: 同舟 People, 利器 Tools, 新知 Ideas, 共濟 Funding, 求索 Research. The large piece and its print carry one of the two (同 器 知 濟 求), the whole word stands beside them. The words are in `time-travel/index.html`, the carved characters in `time-travel/wheel.js`.
- Chinese inside `<em>` stays upright: `<em lang="zh-Hant">`.

The fonts are on the site itself, in `assets/fonts`, with their licences. Alegreya and WenKai are cut to the characters the site needs: when `check-site.py` says that one is missing, run `uv run scripts/make-fonts.py` and commit the files it changes. UnifrakturMaguntia is whole and has no letters such as č or ł, so keep names with those out of `h1` and `h2`.

---

## 4. Layout

- **Container:** `max-width: 720px`, one column, for every page but the home page.
- **Home:** `<body class="home">`; nav, name, entrance and sections run to `--edge` (1240px at most), headings beside their section. Stacks under 900px, the two banks stack under 760px.
- **Nav:** logo left, then `.links` with `Time travel` (`.travel`, link colour) and the language switch (`.lang`) last, theme toggle, hamburger under 760px.
- **Footer:** left, muted.

---

## 5. Components

### Nav, theme toggle, hamburger
Shared markup + the inline theme/menu script. Copy verbatim from an existing post; the ZH copy differs only in link labels/hrefs. Keep the toggle script identical across all posts (it is the canonical one in `shared.css`-styled pages).

### Movement
Three things move on the plain pages, all taken from the two printing scenes. A visitor who asks for less movement sees them stand still.
- **Printed titles:** the large title comes up in ink through a grain in 0.8 seconds, once per page (`shared.css`, `scripts/make-ink.py`).
- **Travelling titles:** a title clicked in a list becomes the heading of its page, and goes back again (`moves.js`). It is not printed a second time, and it stays where it is when it stands outside the window. A browser without transitions between pages opens the page as always.
- **Living pictures:** on the home pages the water ripples, the flames sway, and what they light flickers with them (`living.js`).

Text never fades or slides in while scrolling, and links keep their plain line. A brushed line under links was tried on 31 December 2026 and taken out: it ran through the letters.

### Post header
```
<header class="post-header">
  <div class="date">27 June 2026 · 6 min read</div>   <!-- ZH: 2026 年 6 月 27 日 · N min read -->
  <h1 id="title">Title</h1>
  <span class="category">Category</span>               
</header>
```
The `id` belongs to `<link rel="expect" href="#title" blocking="render">` in the head: Chrome then shows the page only once its title is there, so that the title can travel to it.

### Category and tags (`.tag` / `.category`)
Plain muted italic text (upright in Chinese), no pill.

### References (optional, for sourced essays)
`<ol class="references">` at the end of `.post-body`. 18px, `--text-secondary`. In-text markers are `<sup><a href="#refN">N</a></sup>`; list items are `<li id="refN">`. Numbers are author-maintained and must stay sequential with no gaps; the browser also auto-numbers the `<ol>`, so list order and `id` order must match. DOIs/arXiv as full `https://` links.

### Share strip (added 2026-06-28; moved below the title same day)
Sits **directly below the post header**, between `</header>` and `.post-body`, so readers can share from the top. Label, hairline and bare text links; no icons, no cards, no tinted box. The `border-top` hairline separates the title/meta cluster from the share row. Targets: **X, LinkedIn, Bluesky**.

Markup (label `Share` on EN, `分享` on ZH):
```html
<div class="share-strip" aria-label="Share this article">
  <span class="share-label">Share</span>
  <a class="share-link" data-share="x" href="#" target="_blank" rel="noopener">X</a>
  <a class="share-link" data-share="linkedin" href="#" target="_blank" rel="noopener">LinkedIn</a>
  <a class="share-link" data-share="bluesky" href="#" target="_blank" rel="noopener">Bluesky</a>
</div>
```

CSS: `.share-strip` in `/shared.css`.

Behaviour (inline `<script>`, identical EN/ZH): build the share URLs at runtime from the page's own `og:url` and `og:title` (title suffix `— Yuyang Wang` / `— 王昱揚` stripped). This keeps every post's links correct with zero per-post hardcoding.
```
X:        https://twitter.com/intent/tweet?text={title}&url={url}
LinkedIn: https://www.linkedin.com/sharing/share-offsite/?url={url}   (pulls OG tags)
Bluesky:  https://bsky.app/intent/compose?text={title}%20{url}
```
To add a network later: add one `<a data-share="...">` and one entry to the script's `map`.

---

## 6. Bilingual rules

- Every content page has an EN original at `/<path>/` and a ZH twin at `/zh/<path>/`. The `.lang` nav link and each post's language toggle must point at the mirror, reciprocally.
- ZH is **Traditional Chinese (`zh-Hant`)**. Use Traditional vocabulary (人工智慧, not 人工智能).
- ZH pages keep their own inline scripts; a script change must be applied to both copies.
- Listings (`/blog/`, `/zh/blog/`) and `sitemap.xml` both need the new entry; newest first.

---

## 7. Content rules (writing, not CSS)

- **No em-dashes in body prose** (any language; in ZH avoid the 破折號 too — use a comma construction). The only `—` allowed is the structural `Title — Name` in `<title>`/`og:title` meta, which is the site convention.
- No software-engineering metaphors in essays.
- DOIs/arXiv as full `https://` URLs in references.
- Hard-refresh with a cache-buster when testing changes; GitHub Pages + browser cache `index.html` aggressively.

---

## 8. Add a new blog post — checklist

1. Create `blog/<slug>/index.html` from an existing post (copy head, nav, article scaffold, scripts). Set `og:url`, `og:title`/`twitter:title` (`Title — Yuyang Wang`), `og:description`, `meta description`, `<title>`, and the `canonical` + `hreflang` links (self URL + `/zh/` twin).
2. Write the body in `.post-body`; add `.standfirst`, `h2` sections, and `references` if sourced.
3. Keep the **share strip** below the header / before `.post-body` (already in the template).
4. Add the entry to `blog/index.html` (newest first), to `sitemap.xml`, and as an `<item>` in `/feed.xml` (RSS, newest first).
5. Create the ZH twin at `zh/blog/<slug>/index.html` (`虛室` nav, `EN` lang link, `分享` share label), add to `zh/blog/index.html` and `sitemap.xml`.
6. Wire reciprocal language links between the two.
   Then add the post to the two scenes by hand; no check notices a missing one.
   - `time-travel/index.html`: `WRI` (the open book, newest first), `ZH` (its Chinese page) and the fitting theme in `TH` or `RES`. A post in `ZH` must also stand in `WRI`, or the scene does not start on phones.
   - `time-travel/ubench.js`: `WRI`. `time-travel/ucellar.js`: `NEW` (three sheets on a line, the newest posts) and the fitting theme in `WORDS`.
   - The lists in Jingde and `NEW` are printed on pages of a fixed size: let a new entry take the place of an old one, and look at the page on a computer and on a phone. `WRI` in `ubench.js` and `WORDS` can grow.
7. **Make the share pictures:** `uv run scripts/make-og.py chromium`. It reads title and date from the posts (`.post-header`) and writes all of `assets/og/` and `og-image.jpg`: the title on paper, above the bench in Utrecht for English and in Jingde for Chinese. Point `og:image` and `twitter:image` at `assets/og/<slug>.jpg` or `<slug>-zh.jpg`, with `summary_large_image`. The two scenes have `time-1298.jpg` and `time-1473.jpg`; every other page uses `/og-image.jpg`, or `/assets/og/home-zh.jpg` in Chinese. Run the script again after a changed title: no check sees an old picture.
8. Run the checks below, commit, push, and look at both URLs live.

## 9. Checks

Each needs [uv](https://docs.astral.sh/uv/) and takes about a minute. `--base https://yuyang.nl` tests the live site.

```bash
uv run scripts/check-site.py chromium      # and webkit
uv run scripts/check-visits.py chromium    # and webkit
uv run scripts/check-scenes.py chromium 1298   # and 1473, 1473-trees, cross, front, plain, paper, and per scene -fails, -use, -flame, -sound, -sky, -water, -view, -hours, -leaving, -back; and webkit
uv run scripts/check-carved.py chromium    # after a change of the carved or printed characters
```

- After every change of `shared.css`, run `python3 scripts/stamp-css.py`. It puts the file's fingerprint behind the link on every page, so nobody gets new pages with old styles.
- The pictures at the entrance are photographs of the scenes: after a change in one, run `uv run scripts/make-entrance.py chromium 1298` (or `1473`), then `make-og.py`, which uses them. It also makes `<year>-map.webp`, which tells `living.js` where the water is and where the light of the flame falls.
- The page fade (`@view-transition`) is dropped on the way to a scene, by the `pageswap` line in every head: Chrome 149 stops drawing a scene that it fades into. Instead a sheet of paper in the colour of the plain site lifts off the scene, and settles over it on the way back (`time-travel/paper.js`).
- A scene that cannot run says so on its loading screen and links to the plain site (`time-travel/way-out.js`): no 3D graphics, a file that failed or stalled, or graphics memory taken away by a phone.
- **Music:** "Watch the river" and "Watch the canal" bring one piece each (`time-travel/music.js`): fetched on the click, once through, under the sound button, gone when the visitor turns back. The water goes down a little under it. Both recordings are CC BY, so the player is named while it sounds and on the plain home pages.
- **Flame and water:** the lamp, the candle and the light in the cellar are one flame (`time-travel/flame.js`): see-through at the foot with a thin blue edge, almost still, with a short flutter now and then. The light in the scene takes its strength from the same number. Ripples run at a pace written in metres per second in the water shaders: to the right in Jingde and slower along the bank, along the canal in Utrecht. That is a quarter to nearly half of the pace of real waves; faster than that the water looked restless.
- **Night sky:** the stars stand where they stood over that bank in 1298 or 1473, on the visitor's own day of the year and at the hour of the scene (`time-travel/sky.js`). In Utrecht the photograph sets the direction: the Dom is almost due north. Sun and stars keep to that, although the bridge in the scene follows one that is seen looking south. In Jingde it is a choice: the visitor looks south, as a house there faces. By night the view goes up to sixty degrees, by day it stays low. Under way both banks show one fixed evening, the seventh of the seventh month of 1298, when the Milky Way comes down to the horizon. Not in it: the moon, the planets, and the small movements of the stars themselves. `scripts/make-sky.py` makes `stars.bin` and `milky-way.webp` from NASA's Deep Star Maps 2020; the plain home pages name the source.
- **Clouds:** over Utrecht the clouds are drawn as real volumes and sail with the smoke of the chimneys (`time-travel/clouds.js`, adapted from AllWeatherJS, whose MIT notice stays in the file). One picture of the sky is drawn in strips over many frames, so it costs little. Where a cloud stands before the sun, its shadow crosses the houses with their image in the canal, and by day the bench: `v-sun.webp` says how much sun each point of the picture gets at first light, by day and at dusk. Jingde keeps the mist of its photograph.
- **Bank and reeds:** the bank at Jingde is mixed: damp sand, a bar of river stones along the water with some wood left by high water, a muddy strip where the reeds stand, and short grass towards the table. Reeds root in mud, never between clean stones, so the strip and the reeds use the same list of places. Sand, stones and mud are a picture made in Blender from the seat (`shore-sky.avif` for the view ahead, `ground-sky.avif` for the ground below) and laid back on the shape of the bank. The reeds and the grass are shapes in the scene, each with its own sway, and gusts run through them (`time-travel/reeds.js`). The picture must be as fine as the plants that stand on it: one point of the picture for each point of the screen, or nearly. The reeds stand at both sides, so the river stays open.
- **Wharf:** the banks at Utrecht follow the city's own dig reports on the Oudegracht (numbers 156 and 158). Every house owner kept his own piece of wharf, so no two pieces are alike: boards on posts, driven piles, old brick with hardly any mortar, steps, a landing of planks; older posts left standing in the water; trodden dark clay with puddles, a corner of reused brick, field stones, a drain of broken brick; fences up to the strip that stays free for towing. Nothing straight, new or repeated belongs there. Some things are our own guess and may change: the boats, the woven fences, the stacks of wood and peat, the loose planks, the trees, most of the houses. What stands in the water also needs its line in `water()` in `utrecht.html`, or it has no mirror image.
- **Bridge:** the town is one model, rendered from the seat; of the photographs only the brick is left in it. The bridge head follows the Bakkerbrug in old drawings (Het Utrechts Archief 35741, about 1615; 35757, about 1650; 35742, 1736): two arches over the water and none on the bank, oak posts with rails and never a wall, a shed and a hoist against it, a stair that one can walk up and onto the bridge, a small house with a stepped gable at the corner of the street. The canal bends left right behind it, as it does there, so the houses beyond turn their fronts to the seat and the Dom Tower stays free. The drawings are younger than 1473: they show the place, not the year.
- **Trees:** a white willow on our own wharf, three limes on the wharf behind the bridge, an elder and a vine across the water (`time-travel/trees.js`). Each is a grown shape with leaves set along every shoot, and has its own light for each hour (`u-*.bin`). They answer slow gusts, long shoots late and wide, short ones quick, and rest for visitors who asked for less movement. Weeping willows, London planes and Virginia creeper are all later than 1473 here and do not belong.
- **Birds:** by day white egrets pass over the river at Jingde and jackdaws wheel over the canal and round the Dom Tower (`time-travel/birds.js`). They are shapes with beating wings, lit like the scene, few and slow enough to leave the view open. They rest at night and for visitors who asked for less movement.
- **Mirror images:** what moves above the river must also be seen in it: the egrets, the raft on both rivers, and at Utrecht the limes, the elder and the vine; the willow's image would fall on our own wharf. It is drawn upside down in a picture of its own (`time-travel/mirror.js`), and the water follows seven rays, three for the trees, from each point through its ripples to what they meet there. So the image breaks up as the river does, and takes its colour from the water. A copy with a wobble of its own looked mechanical. A page may read 16 pictures at once in one shader, and the canal uses all of them; that is why the bench's shadows for all hours are one picture (`u-ground.webp`), and why the raft and the trees share one, on two storeys. The still town needs no such picture: `water()` in `utrecht.html` knows the planes of its walls, and has to be told when one moves.
- **The raft under way** is twelve times the cup on the bench, 2.4 metres long, and floats 16 metres out in the water of the river itself, seen from standing height (`RAFT` in `time-travel/cross.js`). Size, distance and water level belong together: before, a raft of half a metre hung above the river at Jingde, and it showed. It swells to that size over the bank, comes down on the water and sails off.
- **Drink:** in Jingde tea, with Lu Yu. In Utrecht beer, in a cup from Siegburg like one dug up on the Domplein. The rule of 1454 in its caption was read on the scanned page; the red wine in the double cup is a guess, and its caption says so.
- **Counting visits:** `visits.js` tells GoatCounter which page was opened and which link to another site was clicked, without cookies, and both home pages say so. The home page sends a new visitor on to the river, so it leaves a note of where they came from, and the river counts them, once. Local servers, browsers steered by a program and whoever chose `?count=off` are left out.
- Once a scene is open, `time-travel/care.js` keeps the visitor informed: an hour or a crossing whose pictures do not come is undone and said on a slip of paper, and the sound rests in a hidden tab.
- The scenes wait for pictures with `unpacked()`, never with `decode()` alone: Chrome 149 and older refuse many large pictures at once.
