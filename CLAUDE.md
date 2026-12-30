# CLAUDE.md — bwf-source

This repository is the production theme for **brettwfarmer.com**, a Ghost Pro publication. It is a **light fork of Ghost Source** (forked at Source v1.7.0). The entire value of this fork is that its diff from upstream stays tiny, so upstream Source updates merge cheaply. Protect that property in every change.

## What this fork is

Only four files are intended to differ from stock Source:

1. `partials/components/series-nav.hbs` — NEW. A server-rendered "Explore the Series" card row. It deliberately replaces a legacy Code Injection JS row that could break silently.
2. `home.hbs` — ONE added line including the partial, between the CTA and the main post list: `{{> "components/series-nav"}}`
3. `package.json` — name `bwf-source`, version, description, and the `role_line` setting.
4. `partials/components/header-content.hbs` — ONE added block that prints `role_line` under the Landing headline. (Brett approved this fourth file, 2026-12-25.)

If you find yourself changing a fifth file, stop and justify it. The default answer is no.

This four-file rule governs **theme files** — everything that ships in the release zip. Repo-level metadata that Ghost never sees (`CLAUDE.md`, `README.md`, `.gitignore`, `.claude/`, `ghost-admin/`) sits outside it. Verify the theme diff with:

```bash
git diff upstream/main --stat -- . ':!CLAUDE.md' ':!README.md' ':!.gitignore' ':!.claude' ':!ghost-admin'
```

## Hard constraints (never violate)

- **Series page URLs use routes.yaml CHANNEL routes, never Ghost collections.** Collections re-home every post and break existing permalinks. Existing article URLs are flat (`brettwfarmer.com/{slug}/`) and must stay working. Never convert to collections.
- **Brand tokens and fonts live in Ghost Code Injection, not the theme.** Do not move colors, fonts, or brand CSS into theme files. This is deliberate: brand changes must never require a theme release. Reference copies live in `ghost-admin/` in this repo, but they are applied by hand in Ghost Admin.
- **routes.yaml is not a theme file.** A reference copy lives in `ghost-admin/`; it is uploaded in Ghost Admin > Settings > Labs.
- **Retired teal `#4A8A7A` appears nowhere.** Not in code, not in comments, not in examples.
- **The retired taglines appear nowhere in the theme, the Code Injection, or anything written from 2026-12-25 onward:**
  "Real Talk. Real Strategy. Real Results." and "Down to the Hardware" are both retired brand language.
  **Exception, ruled by Brett on 2026-12-25:** the sign-off "Real talk. Real strategy. Real results in
  digital transformation." stays in the 20 pre-rebrand articles that already carry it. It is published
  history and shows how the brand evolved. Do not propose removing it again. The test site checker prints
  a NOTE listing those 20 on every run; that NOTE is expected and is not a regression. The same line in a
  NEW article, or anywhere in the theme or injection, still is.
- **The two arc cards are gated.** "Architecture That Persuades" and "Who Pays for Clarity" render only when their tag holds at least 3 published posts (via `{{#get}}` count in the partial). Keep the gate even though both arcs currently satisfy it; it is the correct behavior for future arcs. One exception: "What the Owner Owns", the current series, shows from launch with one article so the newest work has a card.
- **Never pure white (#FFFFFF) or pure black (#000000)** anywhere in any styling you do touch. Text on dark uses `#E8E6E0`; darkest value is `#040A1C`.
- `npx gscan .` must pass clean for Ghost 6.x before any release zip is built.

## Where the knowledge lives

- **Type and card styling follow Brand System 3.0** (Brett, 2026-12-25): Barlow ExtraBold headlines, IBM Plex Sans body, IBM Plex Mono labels, Newsreader for the logo and the italic article subhead. This overrides the typography in the older documents below. The dark palette and series accents are unchanged.
- `ghost-admin/tools/test-site/` — builds the release file and runs the whole site locally with imported content, then checks it. Use it before any release.

- `.claude/skills/bwf-brand-system/` — the full brand token system, typography, series accent mapping, and visual rules. Read it before touching anything visual. The authority it distills is **v1.1.1 (July 2026)**, which is Markdown despite its `.docx` name; the valid `.docx` on the Desktop is the older v1.1.
- `BWF_BRAND_RECONCILIATION.md` — where this repo and the authority document disagree, and the six open decisions that follow. Read it before citing the brand system as settled.
- `.claude/skills/ghost-deploy-qa/` — the upstream-sync, build, staging, QA, and cutover runbook. Read it before any release work.
- `MAINTENANCE.md` — the original fork-maintenance procedure (superset absorbed into the deploy skill; kept for history).
- `ghost-admin/` — reference copies of Code Injection and routes.yaml as applied (or to be applied) in Ghost Admin.

## Reviewed and accepted (do not re-raise)

Findings Brett reviewed on the 2026-12-25 test site pass and chose to leave as
they are. A fresh QA pass will surface them again. They are decisions, not
defects, so report them as settled or not at all.

- **The retired sign-off in 20 pre-rebrand articles.** See the retired-taglines
  constraint above for the full ruling.
- **`/from-features-to-outcomes/` renders its nine reference citations as
  blockquotes,** so the Sources list appears as bold amber pull quotes. Checked
  across the archive: 78 blockquotes in total, and the 69 outside that article
  are genuine pull quotes, so this is confined to that one post. Brett ruled on
  2026-12-25 that it stays.

## Working conventions

- US English spelling everywhere.
- **The site launched on 2026-12-29 on theme 1.4.3.** The live site is the correct version of all wording outside the theme. Read it before proposing a change, and never reload `approved-copy.json` over it. This repository is the correct version of the theme, styles, and routes.
- **Before replacing the live header code or routes,** save the live copy and compare it with the last released version here. A difference means someone edited it by hand; ask Brett before overwriting it.
- **This repository is public.** Keep positioning notes, employer details, and unpublished plans out of it. Settled decisions about wording and layout are kept in Brett's private project; if you cannot read them, ask Brett before changing a visible choice.
- **Every code change goes through a pull request.** Branch, commit, push, open the PR, never push to `main` directly. (Brett, 2026-12-25; replaces the earlier rule against pushing.)
- **Minor PRs: merge and close them yourself** once every check passes. Minor means repo docs, reference copies, tooling, or a fix that restores something Brett already approved.
- **Major PRs: leave open and ask Brett.** Major means a visible change he has not approved (design, copy, layout), a theme file beyond the four, any change to a public address, an upstream sync that conflicts outside `package.json` and `README.md` or moves to a new minor version, a failing check, or anything you are unsure about.
- Merge upstream syncs with a merge commit, never a squash, or the next sync will conflict.
- **The live Ghost site changes only when Brett says "go" for that change.** (Brett, 2026-12-30; replaces the rule that only Brett changes it.) Brett first approves a picture or the wording. After the "go", Claude makes the change in Ghost Admin on the Mac mini while Brett is signed in; Brett chooses the file when a theme is uploaded. Approval of a picture or a pull request is not a "go", and one "go" covers one change or one named batch. A merged PR does not change the live site. Save the old version first and check the live pages afterward. Brett can always edit Ghost directly.
- **Claude never handles a Ghost key or password,** and never uses an Admin API key against the live site. The one-time copy load on 2026-12-29 is done.
- When syncing upstream, conflicts should only ever appear in `home.hbs`, `header-content.hbs`, `package.json`, and `README.md`. Keep the series-nav include line and the role line block; keep the `bwf-source` name; bump version; resolve `README.md` as ours (this fork's README replaces Source's, so upstream README edits conflict by design and are always discarded).
- Anything you cannot verify from this repo, the live site, or Brett directly gets flagged as unverified, not assumed.
