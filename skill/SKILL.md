---
name: ai-brief-app
description: Update the bilingual (EN/中文) AI World Brief phone app (GitHub Pages) from the newest "AI World Brief" email, keeping every edition in a dated SQLite archive and a top-10 AI model ranking. Use for the twice-daily scheduled update, to backfill a missed brief, or to change the app's look.
---

# AI World Brief app

A bilingual (English / 中文) phone app (installable web app) that shows the owner's "AI World Brief" emails as 6 tabs at the bottom:
- **Today**: headline, glance tiles, 5 things to know (colour cards), stories-by-region bar chart, story teaser, top numbers, top-3 models, recent briefs
- **Story**: story of the day and learn-the-concept, with colour callouts (Facts blue, Why it matters purple, Caveat amber, What to watch teal, Update green)
- **News**: in-depth developments as tap-to-open cards with region chips, then the By-region cards
- **Models**: top 10 AI companies by their best model (from `leaderboard.json`): best US / China / Europe tiles, bar chart, one card per company; tapping a card opens a pop-up (close button top right) listing every ranked model of that company with its overall rank, score per setting and LMArena rank
- **Watch**: numbers to know, what to watch, topic-tracker heat table across the last 6 briefs (computed by build.py), how to read, sources
- **History**: date picker, search (English and Chinese), every edition
The EN / 中文 switch sits top right in the header (never bottom right) and is remembered on the phone.

- Live site: https://yct4792-cpu.github.io/ai-world-brief/ (GitHub Pages from the `main` branch; the site is built in `docs/` and mirrored to the repo root by tools/mirror.sh, so it works whether Pages is set to `/docs` or `/ (root)`)
- Master copy: the GitHub repository `yct4792-cpu/ai-world-brief`. Clone it at the start of every run (the cloud machine is wiped):
  `git clone https://github.com/yct4792-cpu/ai-world-brief /home/claude/ai-world-brief`
  - `docs/` the published site (index.html, archive/<id>.html, img/<id>/, editions.json, sw.js, manifest, icons, .nojekyll)
  - `data/brief.db` SQLite archive, table `editions` (id, date, session, headline, short_headline, data_json, n_images, added_at). data_json holds the English edition with the Chinese one under `"zh"`.
  - `editions/<id>.json` English source of each edition; `editions/<id>.zh.json` its Chinese copy (models: `editions/2026-12-23-pm.json` and `.zh.json`)
  - `leaderboard.json` the Models tab data; `site.json` holds the URL prefix (`/ai-world-brief`) that every link in the site starts with
  - `products.json` the New AI tab: plain-word explainers (schema below)
  - `tools/` ingest.py, build.py, products.py, template.html, update.sh, mirror.sh

The brief emails are written and sent by a separate scheduled job. Never send, change or stop those emails here; this job only reads them.

## Twice-daily update (the helper's steps)

Who runs this: a scheduled check posts "PUBLISH-NEEDED ai-world-brief: <ids>" to the main chat, which starts a helper thread. Scheduled runs themselves cannot push to GitHub. The helper needs nothing outside this repository.

0. Get the repo: attach `yct4792-cpu/ai-world-brief` with **push** access (`add_repo`), then `git clone https://github.com/yct4792-cpu/ai-world-brief /home/claude/ai-world-brief` (if that folder already holds a clone, `git -C /home/claude/ai-world-brief pull` instead). The Claude GitHub app has access to this repo (granted 24 Dec 2026); if the push is refused with 403, stop and report that the app's repository access needs this repo again.
   Publish every id you were given, oldest first (each run of update.sh commits and pushes one edition). For each id, check `editions/<id>.json` doesn't already exist.
1. Find the brief: Gmail `search_threads` with `subject:"AI World Brief" newer_than:2d`. Subject looks like
   `AI World Brief – 23 Dec 2026 AM SGT – <headline>`. AM arrives about 6:52 AM, PM about 6:52 PM Malaysia/Singapore time. Skip anything starting "Fwd:".
2. Work out the id: `YYYY-MM-DD-am` or `-pm` from the subject. If `editions/<id>.json` already exists, stop: nothing new.
3. Read it with `get_thread`, `messageFormat: FULL_CONTENT` (everything is in `htmlBody`).
4. Download every PNG attachment with `download_gmail_attachment` (messageId + filename). The tool saves each under `/tmp/claude-tool-results/...` and prints the path; copy them into a new folder `/home/claude/charts-<id>/` under their email filenames. In the HTML, `cid:ii_att0_…` is the 1st attachment, `att1` the 2nd, and so on; use that to know which image goes where.
5. Write `/home/claude/ai-world-brief/editions/<id>.json` (schema below). Copy the email's wording faithfully; put sources as names only. **No web links anywhere** (ingest refuses them).
6. Write the Chinese copy `/home/claude/ai-world-brief/editions/<id>.zh.json`: a faithful Simplified Chinese translation with the same keys and the same block order (see "Chinese file" below). Keep company, model, product and source names as they are written in English where there is no common Chinese name (e.g. OpenAI, Claude, Kimi), and keep image filenames identical.
7. **AM run only (or when the brief reports a new frontier model): refresh `leaderboard.json`.** WebSearch (standard) `Artificial Analysis Intelligence Index leaderboard <Month Year>`, open the BenchLeader "AA Index" page from the results (or another page listing Artificial Analysis Intelligence Index scores) with WebFetch, and ask for each company's single best model and score. Keep the 10 companies with the highest best score; for each keep `company, company_zh, key (company name as the leaderboard spells it), country (US/CN/EU), model, released, aa, arena, arena_model, price_in, open, note, note_zh`. Arena: WebSearch `LMArena text leaderboard <Month Year>` and use the best Elo per company (null if not in its top 30). Also replace `aa_rows` with every row the page shows (`[rank, model, setting, company, score, date]`, company spelled as in each company's `key`) and `arena_rows` with the LMArena top 30 (`[rank, model, setting, company, elo]`); these feed the tap-to-open company pop-ups. Keep the old value for anything you can't confirm, update `as_of` only if you refreshed the scores, write notes in your own words from the briefs (one line, en + zh), no links. If the search or pages fail, leave `leaderboard.json` as it is; the app still builds.
7b. **Every run: keep the New AI explainers current (`products.json`, the "New AI" tab).** The owner asked (24 Dec 2026) that every new product, model, agent, chip or access programme the briefs mention gets explained, with pop-ups. So:
   - List the product, model, agent, chip and programme names in the new edition. A name is covered if it matches an entry's `name` or an alias in `ALIASES` in tools/products.py.
   - For each uncovered name (skip companies, people, laws and benchmarks): research it (WebSearch standard, then WebFetch the company's own page plus one or two reputable outlets) and append an entry to `products.json` following the schema below. If it is really a new version of an existing entry (e.g. a new Gemini Helium), update that entry instead: add a milestone, update tagline/what/how/scores/status, set `checked` to today.
   - For entries the new edition reports news on (a launch date, price cut, wider rollout, pause), add a milestone `["YYYY-MM-DD","EN","ZH"]` and update `status`/`access`/`price` if they changed; set `checked`.
   - Add short names the brief uses (e.g. "Voyager" for GPT-Ada) to `ALIASES` in tools/products.py so they become tappable in the brief.
   - Validate: `python3 -c "import json;d=json.load(open('products.json'));ids=[e['id'] for e in d];assert len(ids)==len(set(ids));[r for e in d for r in e['rivals'] if r not in ids]==[] or exit('bad rival')"`.
   - If research fails, publish the edition anyway; the uncovered name just isn't tappable yet. No web links in any field.
8. Run the one command:
   ```
   bash /home/claude/ai-world-brief/tools/update.sh /home/claude/ai-world-brief/editions/<id>.json /home/claude/charts-<id> push
   ```
   It checks both files, stores the edition (with its Chinese copy) in data/brief.db, copies the images to docs/img/<id>/, rebuilds docs/ (every page, the Models tab, editions.json), then commits and pushes to `main`. GitHub Pages republishes in about a minute. It prints `Pushed <id>` on success; ingest prints `Chinese: yes` when the .zh.json was found. Use `-` instead of `push` to build without committing.
9. Check it published: `gh api "repos/yct4792-cpu/ai-world-brief/actions/runs?per_page=1"` — the newest `pages build and deployment` run for the pushed commit should end `success` (about a minute; poll every 15 s). If it ends `failure`, read the build job's log (`gh api repos/yct4792-cpu/ai-world-brief/actions/jobs/<job_id>/logs`) and report the error.
10. If a brief was missed (e.g. a run failed), backfill it the same way; order is by date and session, so the newest stays on the home page.
11. If anything fails, push nothing (the site stays as it was) and report which step failed. Do not email or message anyone.

## Edition schema (edition.json)

Text fields may use `**bold**` and `*italic*`. Nothing else is markup. A paragraph that starts with a bold label becomes a colour callout:
Facts / 事实 (blue), Why it matters / 为何重要 (purple), Caveat(s) / 注意 / 需要注意 (amber), What to watch / 值得关注 (teal), Update / 最新进展 (green).

| field | rule |
|---|---|
| id, date, session | `2026-12-23-pm`, `2026-12-23`, `PM` (AM, PM or SAMPLE) |
| edition | `Wed 23 Dec 2026 · PM · 6:52pm SGT` |
| headline | the big headline under the kicker line |
| short_headline | under 65 chars, for history lists |
| subline | the small grey line under the headline |
| note | the boxed paragraph if the email has one (keep its bold label, e.g. `**Light day:** …`), else `""` |
| tldr | list of the 5 "things to know", each a string, bold lead kept |
| story | `{"title": "...", "blocks": [...]}` from "📖 Story of the day: <title>" |
| concept | `{"title", "blocks"}` from "🧠 Learn the concept: <title>" (diagram image first) |
| extras | list of `{"title", "blocks"}` for any other h2 section (e.g. "📅 Chart 1: …"), else `[]` |
| developments | list of `{"title", "flags", "blocks"}` from "🔬 Top developments in depth" (title without its number; flags = the emoji flags, which drive the region chips and bar chart) |
| regions | `[["🇺🇸 US", "text"], ["🇨🇳 China", ...], ["🇪🇺 Europe", ...], ["🌏 Asia-Pacific", ...]]` (keep the flag emoji first) |
| numbers | `[["16", "firms in the Reuters cyber survey"], ...]` from "🔢 Numbers to know" |
| watch | list of strings from "👀 What to watch" |
| how_to_read | the "How to read this brief" paragraph |
| sources | the "Sources:" line, names joined by " · " (a linked domain becomes its plain name, e.g. "Google blog") |
| next_edition | e.g. `6:52am SGT Thursday` from the footer, else `""` |

Blocks (in email order): `{"p": "paragraph"}`, `{"ul": ["item", ...]}`, `{"ol": [...]}`, `{"src": "CNBC · Bloomberg"}` (the small linked source line, as names),
`{"img": "cyber_surge.png", "alt": "the img alt text", "takeaway": "the grey Takeaway line after it, without the word Takeaway"}` (omit takeaway if none).
If the brief changes format or leaves a section out, fill what exists, use `[]` or a short "Not in this edition" text for the rest, and say so in the report.

## Explainer schema (products.json, one entry per product)

`id` (kebab-case, unique), `name`, `name_zh`, `company`, `company_zh`, `country` (US/CN/EU/JP/SG/IN/KR/OTHER), `category` (agent, dev, frontier, restricted, fast, media, science, chip, sovereign; see CATS in tools/products.py), `launched` (YYYY-MM-DD, first public announcement), `milestones` (list of `["YYYY-MM-DD","EN","ZH"]`, oldest first), `status` (public, preview, partner-only, open-weights, paused, announced), `access_en/_zh`, `price_en/_zh` (null if unknown), `tagline_en/_zh` (max 12 words), `what_en/_zh` (2-3 plain sentences), `how_en/_zh` (3-4 bullets, same count), `why_en/_zh`, `vs_en/_zh` (vs closest rivals), `caveat_en/_zh` (or null), `rivals` (1-4 ids of other entries), `scores` (optional `aa`, `params`, `context`), `sources` (names only, no URLs), `checked` (date last verified). Plain words, company-only claims marked "company says", nothing you didn't read on a page. The New AI tab has sub-tabs (owner's ask, 24 Dec 2026). The sub-tab bar is a fixed grid of 4 columns pinned under the top while scrolling; it must never scroll sideways or move when tapped (owner's rule), so keep labels short (SUBNAME) and, past 12 sub-tabs, add a row rather than a scroller: Overview (topic tiles + last 31 days), Timeline, Map, then one sub-tab per `category` in CATS order, labelled by SUBNAME in tools/products.py. An entry lands in its sub-tab by its `category`, so pick the category carefully; add a new category only if none fits (add it to CATS, SHORT and SUBNAME and give it a colour class `.c-<id>` in template.html). The build also adds: the timeline, the "last 31 days" list, the landscape map, side-by-side tables for agent/dev/frontier/fast, one pop-up per entry with rivals and "In your briefs" links, tappable dotted names in the newest brief, and a "New this week" card on Today. Explainers and pop-ups are on the newest page only; older pages link to them.

## Chinese file (<id>.zh.json)

Same keys as the English file except `id`, `date`, `session`, `sources` (not needed). Same number of developments in the same order, same block order, same image filenames; `flags` can be left out. Translate every text field, including `edition` (e.g. `2026年12月23日（周三）· 晚间版 · 新加坡时间晚上6:52`), `short_headline` (under 30 characters), callout labels (`**事实：**`, `**为何重要：**`, `**需要注意：**`, `**值得关注：**`, `**最新进展：**`), region labels (`🇺🇸 美国`, `🇨🇳 中国`, `🇪🇺 欧洲`, `🌏 亚太`), takeaways and numbers' labels. Use full-width Chinese punctuation. ingest.py refuses it if the developments count differs or it names an image the English file doesn't. If you can't write it, the app still builds and shows the English text in Chinese mode with a notice.

## Lessons learned (Dec 23 2026)

- **Keep the bottom tab bar clear (owner's rule).** Netlify and other hosts can show a floating toolbar in the bottom-right corner. template.html has the script that grows the bar's bottom padding so the tab buttons sit above anything covering them while the bar still reaches the bottom edge. Keep it in any redesign. Never put buttons in the bottom-right corner, and never let page content show below the tab bar. Keep the light view only (the owner finds dark views hard to read); there is no automatic dark mode.
- **Tabs with no JavaScript:** hidden radio inputs + `label for=` in a fixed bottom nav. JavaScript only adds the date picker and search (from `/editions.json`).
- **Every link starts with the prefix in site.json** (`/ai-world-brief/img/<id>/...`), because a GitHub project site lives under `/<repo>/`. They won't load from a `file://` copy.
- **Pages build failed on 23 Dec 2026** when the Pages source was switched to the repo root: Jekyll choked on the `{{` in this file. The root `.nojekyll` (written by mirror.sh) prevents that. Check a push published with `gh api "repos/yct4792-cpu/ai-world-brief/actions/runs?per_page=3"` (look for `pages build and deployment` → `success`).
- **Moved from Netlify on 23 Dec 2026** because Netlify's free plan doesn't cover twice-daily deploys. The old Netlify site (ai-world-brief-daily) is no longer updated.
- **The service worker is network-first**, and build.py renames its cache each build, so phones show a new edition as soon as they are online.
- **Gmail:** the 20 Dec "SAMPLE" edition went only to the sent folder (no inbox label); the 20 Dec PM and 21 Dec AM editions were never sent (the 21 Dec PM email says so). Each email carries 3–4 PNG charts.
- **Chart images stay in English** (they are the email's PNGs); the Chinese view says so in its footer.
- **No headless browser** is installed; check the build by the printed summary, `grep -c "{{" app/index.html` (build.py also fails on unfilled placeholders) and an HTML tag-balance check.
