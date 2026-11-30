# AtlasFigures — rules for every change

## ⚠️ Going live (owner's rule — never skip)
- Never publish directly. Pushing to `main` deploys the live site, so work ONLY on the `dev` branch.
- When work is done: show the owner what changed (screenshots at 1280px and 390px + a short list). Do not merge.
- Merge `dev` → `main` (go live) ONLY after the owner explicitly says to make it live. One approval covers only that piece of work.
- `main` is protected by a GitHub ruleset ("Protect main (live site)"): no direct pushes, no force push, no deletion;
  changes reach `main` only through a pull request from `dev`, and the `check` job must pass first.
- **Data updates (owner's decision, 27 Nov 2026):** a new source version found by the monthly watch (1st of each month, owner 30 Nov 2026)
  (`watch-sources.yml` → branch `data-update-YYYYMMDD` → pull request into `main`) may go live WITHOUT waiting
  for approval, but only after `npm run check` passes, the changed figures are re-verified against the original
  files (verify scripts + reading the changed sentences), and Updated/dateModified/sitemap/changelog are set for
  the real changes. No link list to the owner is needed afterwards (owner, 27 Nov 2026). Everything else (new
  pages, design, tools) still needs explicit approval.
- **URLs before launch (owner, 27 Nov 2026):** the site is not in Google yet, so URLs may still change. From launch
  on, URLs never change. **Done in task 148:** every country page lives at `/country/<slug>/<topic>/` — files
  `src/pages/country/<slug>/population.astro` and `src/pages/country/<slug>/economy.astro` (new topics the same way;
  the hub `/country/<slug>/` comes with task 160). Section hubs stay at `/population/` and `/economy/`; the World
  page stays at `/population/world/`; rankings, time, holidays, `/data/*.csv` unchanged. All tabs: create and edit
  country pages ONLY at the new place, link with the new URLs, add sitemap lines as `/country/<slug>/<topic>/`.
- **Launch pacing (owner, 27 Nov 2026):** the 3–5 countries a day rule starts at launch; until then, finish the project.

## Second work tab: economy and other data (owner's decision, 25 Nov 2026)
- Population work continues on `dev` (work list `claude/atlasfigures-worklist.md`, tasks 1–30). Economy and other
  data topics run in parallel on the `dev-data` branch (made from `main`), work list
  `claude/atlasfigures-worklist-data.md`, tasks 101+. Task 29 moved there (101–104).
- `dev-data` follows EVERY rule in this file and in all Project guides exactly like `dev`: one numbered task at a
  time, show the owner (screenshots 1280px + 390px), go live only after "live koro" via PR `dev-data` → `main`
  with `check` passing (rebase on the latest `main` first). World Bank data rules: `claude/atlasfigures-data-guide-wdi.md`.
- Keep edits to shared files (`check-site.mjs`, `figures.ts`, `package.json`, CI, header/nav, sitemap) small;
  put new topics in their own files (`build-wdi.mjs`, `check-wdi.mjs`, `econ.ts`). Each tab updates only its own
  work list and guide file.
- Economy/other pages get the same automatic checks as country pages (uniqueness, page = data = JSON-LD = CSV,
  closed FAQ/Sources, Report an error, links, sitemap) — extend the checks when the first such page is added.

## Tools: no laptop needed for normal work
- Push, pull requests, merges, CI status: do it from this workspace with `git` and `gh api` (authenticated as
  shariful881; ignore `gh auth status` saying the token is invalid). Example go-live:
  `gh api repos/shariful881/atlasfigures/pulls -f head=dev -f base=main -f title=... -f body=...` then
  `gh api -X PUT repos/shariful881/atlasfigures/pulls/<n>/merge` after the `check` job passed.
- UN data downloads: the "Fetch UN data (dev)" workflow. Screenshots/Lighthouse: Playwright + local Chrome here.
- The owner's laptop (Chrome) only for things that need the owner's own login: domain/Cloudflare, Search Console,
  AdSense, GitHub identity prompts. Tell the owner beforehand so the laptop is on.

## AI team (owner, 30 Nov 2026)
- The main session is the AI CEO: it splits the owner's task, briefs the nine agents in `.claude/agents/`
  (seo, developer, data, country-research, content, analytics, qa, devops, growth), checks their work and
  reports to the owner in Bangla. Roles and flow: `.claude/AI-TEAM.md`.
- Work written by one agent is checked by `qa-agent`, never by its writer. The owner's rules above are unchanged:
  only the task the owner names, show the owner, live only after "live koro" (monthly data update excepted).

## Work list (owner's rule)
- All tasks are numbered in the Project doc `claude/atlasfigures-worklist.md`. Do ONLY the task number the owner
  names, one at a time; never start the next one on your own. When done: call the owner (changes + screenshots),
  ask whether to make it live, mark it 👀, and propose the next task number with a one-line reason. Wait.
  After "live koro" → PR dev → main, merge, mark ✅ with the date. Update the work list after every task.

Full guides live in the claude.ai Project "World Meters":
`claude/atlasfigures-plan.md`, `claude/atlasfigures-design-guide.md`, `claude/atlasfigures-components-guide.md`,
`claude/atlasfigures-seo-guide.md`, `claude/atlasfigures-data-guide.md`.
Every new page, section or change must follow all of them. Summary:

## Content
- No content templates. Each country/topic page is its own `.astro` file written around that place's own story.
- **No two country pages may share wording (owner's rule).** Not a sentence, not a heading, not an FAQ question,
  not the title or meta description — even with the country name and numbers swapped. Each page picks its own
  story sections, its own question headings (from what people actually search about that country), its own
  FAQ questions and its own chart/table titles. Only fixed site UI (live counter, Key facts labels, tabs,
  table cells, badges, the Sources accordion's citations, header/footer) may repeat.
- Enforced by `npm run check` (build + `scripts/check-unique.mjs`, also run by CI on `dev`). A page that fails
  is rewritten, never published. Country JSON must have `name`, `demonym` and `capital` for the check.
- Every number has a source; numbers in JSON-LD must equal numbers on the page.
- Page order: H1 → live counter (if relevant) → 1–2 sentence direct answer → Key facts → story sections
  (H2 phrased as the question people search, first sentence answers it) → charts (same numbers also in an HTML table)
  → yearly table + CSV download → Quick answers (FAQ) → Sources and methodology.
- Sources section is ALWAYS a collapsed `<details>` accordion (like FAQ) on desktop and mobile, containing
  the source list, methodology link and Published/Updated dates.
- Projections are always labelled "UN projection".
- FAQ: every question starts CLOSED (no `open` attribute), desktop and mobile.
- "Verified" badge (`SourceBadge` with `checkedOn`) only after the figures were actually checked against the
  named source; record the check in the country JSON under `verification` (date, what was checked, against what).
  Without a check, pass no `checkedOn` (plain "Source:" line, no badge).

## Google safety (spam / AI-content policies)
- Before publishing, check every claim and number by hand against the source, INCLUDING title, meta description,
  JSON-LD and image alt text (Google generative-AI guidance, Oct 2026). Record it in `verification`
  (`checkedOn`, `checkedBy`, `what`, `against`).
- Every page has at least one section that is only about that country. Publish slowly: 3–5 countries a day.
- Dates: Published never changes. Updated changes only for real changes (new data, new/rewritten section,
  correction), never for typos/style/code. Updated = Article dateModified = sitemap lastmod. Log the reason in
  the country JSON `changelog`.
- During a Google core update, don't react to ranking moves; wait until rollout ends + 1 week.

## Data
- No hand-typed numbers in `.astro`. Original UN files live in `data/raw/un-wpp-2024/` (fetched by the
  "Fetch UN data (dev)" workflow; `SOURCE.md` has URLs, download date, SHA-256). `scripts/build-data.mjs`
  (`npm run data`, also runs automatically before every build) turns them into `src/data/wpp/` — `world.json`,
  `index.json`, `countries/<ISO3>.json` (1950–2100, `projection` flag, rank and world share per year). These are
  generated, git-ignored, never edited by hand. `src/data/countries/<slug>.json` holds only editorial fields
  (name, demonym, capital, iso3, verification, changelog) and pages take every figure from `src/data/wpp/`.
  The UN interim update (19 Jan 2026, Togo) replaces the original rows. Urban share (`urbanPct`, national definition)
  comes from UN WUP 2025 F15 in `data/raw/un-wup-2025/` ("Fetch UN urbanization data (dev)" workflow) — cite it as
  World Urbanization Prospects 2025, never as WPP. Helpers and number style: `src/lib/figures.ts` (`int`, `dec`,
  `millions`, `pct`, `ord`, `displayRows`); every sentence that depends on the data gets an `assertClaim(...)` so
  the build fails if it stops being true. Per-country verification script: `scripts/verify/<slug>.py` (manual,
  independent). Automatic: `scripts/check-site.mjs` (in `npm run check` and CI; blocks merging to `main`) checks
  generated data = original UN files (every country, every year), page = data = JSON-LD = CSV for every country page,
  number style in prose (mark exact counts like census totals with `data-exact`), schema types/dates/FAQ,
  internal links and #anchors, live-counter label, closed FAQ/Sources, "Report an error", sitemap vs noindex.
- New UN WPP revision → update and re-verify ALL pages together. Current: WPP 2024.
- Number style: prose millions 1 decimal ("177.8 million"), billions 1–2 decimals, percent 1 decimal, density
  whole number; tables/Key facts/CSV full numbers with commas; dates "25 November 2026".
- Country list per UN WPP; titles/H1/URL use the common English name, UN official name in Key facts/Sources.
  Disputed areas: neutral factual wording, "country or area", no side taken.
- Every live counter shows "Estimate based on UN projections" — built into `LiveCounter` (with a "How it works" link to
  `/methodology/#live-counters`), so pages cannot drop it. The `note` prop names the source and daily rate.

## Ads & privacy (before AdSense goes on)
- Google-certified IAB TCF CMP for EEA/UK/Switzerland; Privacy policy updated.
- Ad slots reserve their height (CLS ≤ 0.1); never before H1/live counter/direct answer; mobile max one ad per
  screen, between cards; no sticky ads over the tab bar/app bar.
- Analytics (owner, 30 Nov 2026): Google Analytics 4 (`G-35X8EF2DML`, `src/components/Analytics.astro`, only on
  atlasfigures.com) with Google Consent Mode v2: EEA/UK/Switzerland analytics cookies off until "Accept"; ads storage
  always denied; banner above the mobile tab bar. Privacy policy must describe it. No other tracking without the owner's OK.
- Search Console: Domain property `sc-domain:atlasfigures.com` (DNS TXT in Cloudflare — never delete it). Monthly report
  `gsc-report.yml` (4th of each month → GitHub issue "search-console"); login via Workload Identity, no key files.

## Quality
- URLs never change once published (301 via Cloudflare only if unavoidable, after launch).
- Each country page links to its hub, 3–5 same-region countries that have pages, and related rankings; no orphans.
- "Report an error" link in every Sources accordion (`reportErrorUrl()` in `src/site.ts`, pre-filled GitHub issue) +
  Corrections page `/corrections/`, built automatically from every country JSON `changelog` entry with
  `"type": "correction"` and from `src/data/site-corrections.json` (non-country pages). Log every correction there.
- Trust pages are listed once in `INFO_LINKS` (`src/site.ts`): desktop footer + mobile "More" screen (`/more/`,
  noindex, opened by the ⋯ button in the app bar). Add new trust pages there, not by hand.

## Components (use these, don't hand-roll)
- `LiveCounter`: LIVE pill + local clock, rolling odometer digits, "Next +1" progress bar, today / this year / per day.
- `KeyFacts`: titled "<Country> at a glance" card with flag and grouped rows (People / Land / Society);
  mobile = titled tiles + bottom sheet. Verified badge in the footer.
- `LineChart`: title, subtitle, legend, area fill, labelled first / now / last points, dashed UN projection band,
  optional reference line, hover/touch readout, verified badge footer. Separate desktop and mobile SVGs.
- `DataTable`: titled card, CSV button, inline population bars, "Now" row highlight, "UN projections" band,
  verified badge + licence footer.
- Tabular figures only in table cells and the odometer; never on numbers containing "." inside running text or chips.

## Design (two designs, one URL)
- < 768px: mobile app shell (app bar, bottom tab bar, segment tabs, bottom sheets). >= 768px: website layout.
- Same content on both; mobile may fold content (tabs/sheets), never drop it.
- Use the shared layout `src/layouts/Base.astro` and components in `src/components/`.

## SEO
- Pass `breadcrumbs` and `schema` to `Base` (it adds Organization + WebSite + BreadcrumbList). Show Published/Updated dates on the page and use the same dates in the Article schema. Add every indexable page to `src/pages/sitemap.xml.ts`.
- Country pages: Article + about Country + Dataset (with real CSV) + FAQPage. Hubs: CollectionPage + ItemList.
  Time/city pages: WebPage + about City. Never Event schema for holidays; never schema for content not shown.
- JSON-LD dates are full ISO datetimes with time zone (e.g. 2026-11-25T12:00:00+06:00). UN WPP data licence = CC BY 3.0 IGO (verified); add `license` to Dataset only when verified.
- Thin or "coming soon" pages: `noindex`. **Launched 30 Nov 2026 (task 23):** atlasfigures.com is open to Google
  (`deploy-cloudflare.yml` builds with PUBLIC_INDEXABLE=true; sitemap submitted in Search Console). From now on URLs never
  change and the 3–5 countries a day pacing applies.
- **SEO audit rules (30 Nov 2026, `scripts/check-seo.mjs` in `npm run check`):** rendered `<title>` ≤ 65 characters and
  meta description 50–165. `Base.astro` shortens automatically (`src/lib/seo.ts`: drops " | AtlasFigures", then whole
  trailing ", "/"; " parts of the title and whole trailing sentences of the description), but a title whose first part
  after ": " is already too long fails — write it shorter. Keep a page-specific word right after the shared opening
  ("<Country> Population 2026 (N M): <unique word>…") or check-unique fails. A real `404.html` must exist. Topic pages of
  countries that have a hub get the hub breadcrumb automatically. The site lives at atlasfigures.com (Cloudflare);
  the GitHub Pages address only redirects there (`scripts/build-redirect-site.mjs`); www → apex 301 in Cloudflare.
- Do not add llms.txt, chunked "AI" pages, or nosnippet.
- Before publishing: `npm run check` (build + uniqueness + site check), check JSON-LD, Lighthouse mobile ≥ 90 (Performance/SEO/Accessibility), screenshots at 1280px and 390px.
