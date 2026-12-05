# Security and accessibility checks

**Status: not passing.** 2 of 3 checks have open items. Each one below has a recommended fix. Make the fixes, then re-run the explorer-checks skill. This file is replaced on every run.

| | |
|---|---|
| Explorer | https://github.com/internetarchivecanada/usip |
| Commit | `3b93710ae7` on `explorer-checks` |
| Date | 2026-12-04 |
| Pages checked | `./`, `site/`, `site/about`, `site/experts` |
| Served from | http://127.0.0.1:8477/ |
| Live site (headers) | https://wayback-labs.sf.archive.org/usip/ |
| Standard | WCAG 2.2 Level AA |
| Security references | OWASP Top 10:2025 and ASVS 5.0.0 |
| Tools | axe-core 4.14.1, html5lib, ruff, bandit, pip-audit, headless Chromium |
| Reviewed by | Claude (claude-sonnet-5-5) via the explorer-checks skill |
| Skill version | 2026.11.30.1 |

## Summary

| Check | Result | Must fix | Needs review | Advisory |
|---|---|---:|---:|---:|
| Code validity | **Not passing** | 3 | 0 | 30 |
| Code security | Pass | 0 | 0 | 11 |
| Accessibility (WCAG 2.2 AA) | **Not passing** | 2 | 0 | 16 |

## What a pass means

Each check combines automated tools with a review of the code and pages against a written checklist. A pass means neither found anything open on the date and commit above. The standards are met as far as those checks can establish: it is a self-assessment, not third-party certification. Automated testing finds a minority of accessibility barriers. Testing with people who use assistive technology is still worth doing, and a change to the explorer needs a re-run.

## Code validity

### `V-358709` JavaScript console on load

- **Must fix** · found by chromium
- **Where:** `/site/about`

```text
Failed to load resource: the server responded with a status of 404 ()
```

**Recommended fix:** Fix the error; it may leave part of the page unrendered for every visitor.

### `V-1edf14` JavaScript exception on load

- **Must fix** · found by chromium
- **Where:** `/site/about`

```text
Unexpected end of input
```

**Recommended fix:** Fix the error; it may leave part of the page unrendered for every visitor.

### `V-670c99` Saved video embeds load the Wayback Machine's replay of the old site's trackers

- **Must fix** · found by review
- **Where:** `/site/about (iframe to web.archive.org oembed)`

```text
Inside the Wayback-replayed frame, calls to googletagmanager and facebook pixel return 404 and one script throws; they log console errors on the page. They run on web.archive.org, not on this site, and change nothing a visitor sees.
```

**Recommended fix:** Optional: replace saved oembed iframes with a plain link to the video, so no tracker replay loads at all; the owner decides whether embedded video should stay.

## Code security

No open items.

<details><summary>Manual checklist (12 pass, 0 fail, 9 n/a)</summary>

| Item | Result | Note |
|---|---|---|
| No secrets | pass | Scanner found none; the repository holds code only (data/ and logs/ are ignored); no SECRET_KEY or token in app/ or tools/. |
| Untrusted data is escaped | pass | All innerHTML sinks resolved cleared; menu addresses are scheme-checked in inSite(). |
| URLs from data are safe | pass | Menu addresses in site.js inSite() are limited to site paths, http(s) or #; in app.py, links from saved pages are rewritten to /site/ paths or absolute http(s) addresses, 'javascript:' hrefs become '#', and inline on* handlers are removed in /site/. |
| Harvested data is validated | pass | Copies are rejected unless they look whole (closing tag, not cut at 1 MiB, not a bot-check page; PDFs end with %%EOF); saved HTML is never trusted: scripts are removed and a strict content-security policy blocks inline and external script. |
| Third-party code is pinned | n/a | No third-party script is loaded by any page; the old site's scripts are removed. |
| No mixed content | pass | Pages are served over https; saved resources are requested from https://web.archive.org. |
| Dependencies are pinned and maintained | pass | requirements.txt names versions; no advisory raised. |
| Dependencies have no known vulnerabilities | pass | pip-audit reported none. |
| Third parties a visitor's browser contacts | pass | apollo.archive.org (Internet Archive's own site files) on every page; web.archive.org on /site/ pages for the saved images, styles and fonts, which is the point of the page and is named on the About page; embedded players that the saved pages carry load from their own hosts. |
| What Pages publishes | n/a | No GitHub Pages; the studio serves main. |
| Server input is validated | pass | All SQL uses bound parameters (B608 findings cleared); paths are looked up as catalogue keys, files come from copy.db paths under USIP_DATA, never from the request; search text is quoted before MATCH. |
| Response headers reflect no CR or LF | pass | Redirects to the Wayback Machine (/view/) re-quote the path and query; /site/ builds no redirect. |
| Configuration is safe to serve | pass | No debug mode; waitress listens on 127.0.0.1 behind Caddy; no secret key. |
| Errors are handled and do not leak | pass | Unknown addresses get the notice page (404); a failed search query returns 503 with a message; no traceback reaches the page. |
| Commands built from data | n/a | The served app runs no subprocess. |
| Who can write | n/a | The site has no write routes. |
| Fetches of submitted URLs | n/a | The server fetches nothing a visitor submits. |
| Scope of writes | n/a | No uploads. |
| Limits | n/a | No queue a visitor can feed. |
| Model output is untrusted | n/a | No model in the served app. |
| Models are pinned | n/a | No model. |

</details>

<details><summary>Cleared on review (16)</summary>

| Id | Item | Where | Why cleared |
|---|---|---|---|
| `S-855143` | String rendered as markup or code (innerHTML) | `app/static/site.js:125` | Titles go through esc(); every address goes through inSite(), which now returns only a '/…' site path, an http(s) address or '#' (javascript:, data: and //host go nowhere), then esc(). |
| `S-bbbacd` | String rendered as markup or code (innerHTML) | `app/static/site.js:136` | Titles go through esc(); every address goes through inSite(), which now returns only a '/…' site path, an http(s) address or '#' (javascript:, data: and //host go nowhere), then esc(). |
| `S-53d231` | Possible SQL injection vector through string-based query construction. | `app/app.py:190` | Only placeholder lists ('?' x n), fixed dictionary entries (ORDER, SHOW, TYPES) or literals are joined into the SQL text; every value from the request or the data goes in as a bound parameter. |
| `S-a95c78` | Possible SQL injection vector through string-based query construction. | `app/app.py:266` | Only placeholder lists ('?' x n), fixed dictionary entries (ORDER, SHOW, TYPES) or literals are joined into the SQL text; every value from the request or the data goes in as a bound parameter. |
| `S-47cc21` | Possible SQL injection vector through string-based query construction. | `app/app.py:267` | Only placeholder lists ('?' x n), fixed dictionary entries (ORDER, SHOW, TYPES) or literals are joined into the SQL text; every value from the request or the data goes in as a bound parameter. |
| `S-19de5f` | Possible SQL injection vector through string-based query construction. | `app/app.py:270` | Only placeholder lists ('?' x n), fixed dictionary entries (ORDER, SHOW, TYPES) or literals are joined into the SQL text; every value from the request or the data goes in as a bound parameter. |
| `S-d2cddb` | Possible SQL injection vector through string-based query construction. | `app/app.py:272` | Only placeholder lists ('?' x n), fixed dictionary entries (ORDER, SHOW, TYPES) or literals are joined into the SQL text; every value from the request or the data goes in as a bound parameter. |
| `S-244bab` | Possible SQL injection vector through string-based query construction. | `app/app.py:290` | Only placeholder lists ('?' x n), fixed dictionary entries (ORDER, SHOW, TYPES) or literals are joined into the SQL text; every value from the request or the data goes in as a bound parameter. |
| `S-bfef50` | Possible SQL injection vector through string-based query construction. | `app/app.py:328` | Only placeholder lists ('?' x n), fixed dictionary entries (ORDER, SHOW, TYPES) or literals are joined into the SQL text; every value from the request or the data goes in as a bound parameter. |
| `S-32f196` | Possible SQL injection vector through string-based query construction. | `app/app.py:329` | Only placeholder lists ('?' x n), fixed dictionary entries (ORDER, SHOW, TYPES) or literals are joined into the SQL text; every value from the request or the data goes in as a bound parameter. |
| `S-cca9cd` | Potential XSS with ``markupsafe.Markup`` detected. Do not use ``Markup`` on untrusted data. | `app/app.py:333` | Markup is applied after escape(): the text is HTML-escaped first, then only the two private marker characters \x01 and \x02 that the full-text query itself inserts are turned into <mark> tags. |
| `S-2d62d1` | Potential XSS with ``markupsafe.Markup`` detected. Do not use ``Markup`` on untrusted data. | `app/app.py:861` | Every segment is either escape() output or Markup('<del>%s</del>') % words, which escapes its argument; only the <br> replacement is added to markup that is already escaped. |
| `S-0e4396` | Possible SQL injection vector through string-based query construction. | `app/app.py:875` | Only placeholder lists ('?' x n), fixed dictionary entries (ORDER, SHOW, TYPES) or literals are joined into the SQL text; every value from the request or the data goes in as a bound parameter. |
| `S-d26d95` | Possible SQL injection vector through string-based query construction. | `tools/catalogue.py:41` | Only placeholder lists ('?' x n), fixed dictionary entries (ORDER, SHOW, TYPES) or literals are joined into the SQL text; every value from the request or the data goes in as a bound parameter. |
| `S-d077f5` | Audit url open for permitted schemes. Allowing use of file:/ or custom schemes is often unexpected. | `tools/cdx_pull.py:18` | Offline build tool, not served; the URL is built from a constant https://web.archive.org prefix and the command-line arguments of whoever runs it. |
| `S-8c37a8` | Audit url open for permitted schemes. Allowing use of file:/ or custom schemes is often unexpected. | `tools/wbpeek.py:9` | Offline build tool, not served; the URL is built from a constant https://web.archive.org prefix and the command-line arguments of whoever runs it. |

</details>

## Accessibility (WCAG 2.2 AA)

### `A-4f3ab6` Links must be distinguishable without relying on color

- **Must fix** · found by axe-core 4.14.1 · WCAG 1.4.1
- **Where:** `/site/experts link-in-text-block`

```text
2 element(s): .box__body > .meta > a:nth-child(2); .box__body > .meta > a:nth-child(6)
Fix any of the following:
  Element's contrast ratio could not be determined because of element overlap

Review: Links inside body text on the saved pages rely on colour alone (2.81:1 against the text). It is the old site's own stylesheet; underlining them would change how a saved page looks, so it stays open for the owner. Fix: in the bar's style element add .wysiwyg a,main p a,main li a{text-decoration:underline}.
```

**Recommended fix:** Ensure links are distinguished from surrounding text in a way that does not rely on color See https://dequeuniversity.com/rules/axe/4.14/link-in-text-block?application=axeAPI

### `A-485b68` <ul> and <ol> must only directly contain <li>, <script> or <template> elements

- **Must fix** · found by axe-core 4.14.1 · WCAG 1.3.1
- **Where:** `/site/experts list`

```text
1 element(s): nav[aria-labelledby="pagination-heading"] > .pager__items.js-pager__items
Fix all of the following:
  List element has direct children that are not allowed: [role=presentation]
```

**Recommended fix:** Ensure that lists are structured correctly See https://dequeuniversity.com/rules/axe/4.14/list?application=axeAPI

<details><summary>Manual checklist (43 pass, 1 fail, 4 n/a)</summary>

| Item | Result | Note |
|---|---|---|
| 1.1.1 Non-text content | pass | Slide-navigation links are now named by site.js (Slide 1, 2, …); the archive bar logo has alt text. |
| 1.3.1 Info and relationships | pass | Archive bar is a labelled region with a details/summary; notice page has one h1. The saved pages' own heading order is as saved. |
| 1.3.2 Meaningful sequence | pass | Bar comes first in the document and reads in order; the saved pages keep their own order. |
| 1.4.1 Use of color | fail | On saved pages, links inside text rely on colour alone (axe link-in-text-block, 2.81:1); the old site's style. In the bar the current copy is bold on a dark chip and the status is written out. |
| 1.4.11 Non-text contrast | pass | Bar focus ring and chevron are 3:1 or more against their backgrounds. |
| 1.4.4 Resize text / 1.4.12 Text spacing | pass | Bar and notice use relative text; the automated reflow check at 320 px passed; saved pages reflow as the old site did. |
| 1.4.10 Reflow | pass | Checked at 375 px by hand (bar, panel, menu, notice page) and by the script at 320 px. |
| 1.4.3 Contrast (minimum) | pass | Bar and notice worked by hand (above); axe's undetermined items are the saved pages' backgrounds. |
| 2.4.4 Link purpose | pass | Bar links say where they go ('Full history of this address', 'About this copy'). |
| 2.4.6 Headings and labels | pass | Panel headings and the search label describe their parts. |
| 3.1.1 Language of page | pass | html lang set on explorer pages; saved pages carry theirs. |
| 2.1.1 Keyboard | pass | The bar opens with Enter or Space, the menu and search panel open from their buttons, Escape closes them, slider buttons are real buttons. |
| 2.1.2 No keyboard trap | pass | Escape closes the overlays and returns focus to the button. |
| 2.4.1 Bypass blocks | pass | Explorer pages have a skip link; saved pages keep theirs (the old site gives its skip link tabindex 1, which axe notes as advisory). |
| 2.4.3 Focus order | pass | Tab runs from the bar into its links, then the page; when the menu opens focus goes to its first link, when search opens to its box. |
| 2.4.7 Focus visible | pass | A navy ring with a white halo now shows on every link, button and field of the saved pages; the bar and explorer pages have their own. |
| 2.4.11 Focus not obscured | pass | The bar is not sticky; the menu panel is placed below it. |
| 2.5.8 Target size | pass | Bar summary is 38 px high; links in the panel are on their own lines. |
| 1.4.13 Content on hover or focus | pass | The menu's second level opens on hover and on click and stays open until closed. |
| 2.2.2 Pause, stop, hide | pass | The slider no longer moves by itself (site.js has no automatic rotation). |
| 3.2.2 On input | pass | Nothing changes on input; the search submits on Enter or the button. |
| 3.3.2 Labels or instructions | pass | The restored search box keeps the old label 'Search USIP.org', plus a note on what is searched. |
| 4.1.2 Name, role, value | pass | Slide-navigation links are named (see 1.1.1). Menu button, slider buttons and search button are named by site.js (aria-label, role, aria-expanded). |
| 4.1.3 Status messages | pass | The note shown when a copy falls back to another has role=status. |
| 1.3.3 Sensory characteristics | pass | No instruction depends on shape or position. |
| 1.3.4 Orientation | pass | No orientation lock. |
| 1.3.5 Identify input purpose | n/a | No field asks for the visitor's own details. |
| 1.4.5 Images of text | pass | Logo only. |
| 2.1.4 Character key shortcuts | pass | Only Escape. |
| 2.2.1 Timing adjustable | pass | No time limits. |
| 2.3.1 Three flashes or below threshold | pass | Nothing flashes. |
| 2.4.2 Page titled | pass | Each saved page keeps its title; explorer pages are titled. |
| 2.4.5 Multiple ways | pass | Menus, browse lists, folder tree and search. |
| 2.5.1 Pointer gestures | pass | Single clicks only. |
| 2.5.2 Pointer cancellation | pass | Native click behaviour. |
| 2.5.3 Label in name | pass | Visible text is in the names. |
| 2.5.4 Motion actuation | pass | None. |
| 2.5.7 Dragging movements | pass | None. |
| 3.1.2 Language of parts | pass | Saved pages mark other-language parts as the old site did; the bar is English. |
| 3.2.1 On focus | pass | Focus changes nothing. |
| 3.2.3 Consistent navigation | pass | Explorer menu is the same on every explorer page; saved pages keep the old site's menus. |
| 3.2.4 Consistent identification | pass | The same bar on every saved page. |
| 3.2.6 Consistent help | pass | Feedback link in the footer of every explorer page; the bar links to About. |
| 3.3.1 Error identification | pass | A missing page says so in words on the notice page. |
| 3.3.3 Error suggestion | pass | The notice offers the Wayback Machine, the live site and search. |
| 3.3.4 Error prevention (legal, financial, data) | n/a | No submissions that matter. |
| 3.3.7 Redundant entry | n/a | No multi-step forms. |
| 3.3.8 Accessible authentication (minimum) | n/a | No sign-in. |

</details>

<details><summary>Cleared on review (5)</summary>

| Id | Item | Where | Why cleared |
|---|---|---|---|
| `A-ed2211` | Elements must meet minimum color contrast ratio thresholds | `/site/ color-contrast` | The archive bar's own text was worked out by hand: white on #14233a is about 15:1; #14233a on its pale chips and on #fbfaf7 is above 12:1; panel links #0b4aa2 on #fbfaf7 about 7:1. axe could not determine the background of the rest because they belong to the saved page (hero images and gradients of  |
| `A-ba9c11` | Elements must meet minimum color contrast ratio thresholds | `/site/about color-contrast` | The archive bar's own text was worked out by hand: white on #14233a is about 15:1; #14233a on its pale chips and on #fbfaf7 is above 12:1; panel links #0b4aa2 on #fbfaf7 about 7:1. axe could not determine the background of the rest because they belong to the saved page (hero images and gradients of  |
| `A-84d884` | Frames should be tested with axe-core | `/site/about frame-tested` | The frame is the Wayback Machine's replay of the old page's saved video, on another origin axe cannot enter; the frame has a title. Same content as before. |
| `A-6ab0a9` | Focused elements look the same as unfocused ones | `/site/about` | Only the saved video's frame; it has a title and its focus is inside the frame's own page. Every link and button on the page now shows the new focus ring (checked in the browser). |
| `A-0ad4d6` | Elements must meet minimum color contrast ratio thresholds | `/site/experts color-contrast` | The archive bar's own text was worked out by hand: white on #14233a is about 15:1; #14233a on its pale chips and on #fbfaf7 is above 12:1; panel links #0b4aa2 on #fbfaf7 about 7:1. axe could not determine the background of the rest because they belong to the saved page (hero images and gradients of  |

</details>

## Fixed since the last run

- `A-1d4fa8` Links must have discernible text
- `A-8073d2` Focused elements look the same as unfocused ones
- `A-aff107` Links must be distinguishable without relying on color
- `A-c44193` Focused elements look the same as unfocused ones
- `A-c59d7f` Saved pages show no focus indicator and links in text rely on colour
- `S-bbbacd` String rendered as markup or code (innerHTML)
- `S-fe2b34` Menu addresses from the saved page are not limited to http(s) or site paths
- `V-209897` JavaScript console on load
- `V-225515` JavaScript console on load
- `V-2eb6dd` JavaScript console on load
- `V-45e003` JavaScript console on load
- `V-a3fbb2` The content-security policy blocks the studio's own page-view script, so every /site/ page logs 3 console errors
- `V-b005f6` JavaScript console on load
- `V-ce03e7` JavaScript console on load
- `V-eafcb6` Request failed (HTTP 404): /usip/site/no-such-page
- `V-fba689` JavaScript console on load

## Advisory (57)

Optional. These items never block a pass.

| Id | Check | Item | Where | Reference | Suggestion |
|---|---|---|---|---|---|
| `V-4faf2f` | validity | Multiple imports on one line | `app/app.py:7` |  | Split imports |
| `V-0c5dde` | validity | `json` imported but unused | `app/app.py:7` |  | Remove unused import: `json` |
| `V-e4b794` | validity | Multiple statements on one line (semicolon) | `app/app.py:289` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-b097cf` | validity | Multiple statements on one line (semicolon) | `app/app.py:297` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-0cb570` | validity | Multiple statements on one line (semicolon) | `app/app.py:325` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-633611` | validity | Do not assign a `lambda` expression, use a `def` | `app/app.py:333` |  | Rewrite `snip` as a `def` |
| `V-25491f` | validity | Multiple imports on one line | `app/textlib.py:2` |  | Split imports |
| `V-93480a` | validity | Multiple imports on one line | `tools/catalogue.py:16` |  | Split imports |
| `V-856ab9` | validity | `time` imported but unused | `tools/catalogue.py:16` |  | Remove unused import: `time` |
| `V-3c4b10` | validity | Multiple statements on one line (semicolon) | `tools/catalogue.py:43` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-2e6c9e` | validity | Multiple statements on one line (semicolon) | `tools/catalogue.py:82` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-d03dd0` | validity | Multiple imports on one line | `tools/cdx_pull.py:8` |  | Split imports |
| `V-438b81` | validity | Multiple imports on one line | `tools/common.py:2` |  | Split imports |
| `V-1547ef` | validity | `urllib.parse` imported but unused | `tools/common.py:2` |  | Remove unused import: `urllib.parse` |
| `V-6c4705` | validity | Multiple imports on one line | `tools/copy.py:18` |  | Split imports |
| `V-7a5c6f` | validity | Multiple imports on one line | `tools/index.py:13` |  | Split imports |
| `V-45477f` | validity | `re` imported but unused | `tools/index.py:13` |  | Remove unused import: `re` |
| `V-5b0988` | validity | Ambiguous variable name: `l` | `tools/index.py:49` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-11611d` | validity | Ambiguous variable name: `l` | `tools/index.py:67` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-6fe936` | validity | Multiple imports on one line | `tools/inventory.py:11` |  | Split imports |
| `V-4ec133` | validity | Multiple imports on one line | `tools/live.py:13` |  | Split imports |
| `V-d470b8` | validity | `common.CUT` imported but unused | `tools/live.py:15` |  | Remove unused import: `common.CUT` |
| `V-aec1b1` | validity | Multiple imports on one line | `tools/sync.py:10` |  | Split imports |
| `V-8eb545` | validity | Ambiguous variable name: `l` | `tools/sync.py:29` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-71b6d7` | validity | Multiple imports on one line | `tools/wbpeek.py:4` |  | Split imports |
| `V-73c2eb` | validity | Multiple statements on one line (semicolon) | `tools/wbpeek.py:10` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-294f97` | validity | Multiple statements on one line (semicolon) | `tools/wbpeek.py:12` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-0465a8` | validity | Multiple statements on one line (colon) | `tools/wbpeek.py:13` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `S-99faeb` | security | Try, Except, Pass detected. | `tools/copy.py:129` |  | See https://bandit.readthedocs.io/en/1.9.4/plugins/b110_try_except_pass.html. If the flagged input can never come from outside (say why in the review), clear it. |
| `S-42a361` | security | Consider possible security implications associated with the subprocess module. | `tools/index.py:13` |  | See https://bandit.readthedocs.io/en/1.9.4/blacklists/blacklist_imports.html#b404-import-subprocess. If the flagged input can never come from outside (say why in the review), clear it. |
| `S-7aa6a0` | security | subprocess call - check for execution of untrusted input. | `tools/index.py:47` | A05:2025 · ASVS V1 | See https://bandit.readthedocs.io/en/1.9.4/plugins/b603_subprocess_without_shell_equals_true.html. If the flagged input can never come from outside (say why in the review), clear it. |
| `S-ae9905` | security | Try, Except, Pass detected. | `tools/live.py:58` |  | See https://bandit.readthedocs.io/en/1.9.4/plugins/b110_try_except_pass.html. If the flagged input can never come from outside (say why in the review), clear it. |
| `S-f45e3f` | security | Standard pseudo-random generators are not suitable for security/cryptographic purposes. | `tools/live.py:208` |  | See https://bandit.readthedocs.io/en/1.9.4/blacklists/blacklist_calls.html#b311-random. If the flagged input can never come from outside (say why in the review), clear it. |
| `S-c8f77d` | security | 2 requirement(s) without an exact version in requirements.txt | `requirements.txt` | A03:2025 · ASVS V15 | Pin each to the version tested (name==1.2.3), for example from `pip freeze`, so the audit and the deployment install the same thing. |
| `S-00994e` | security | No content-security-policy header | `https://wayback-labs.sf.archive.org/usip/` | A02:2025 · ASVS V3 | Set it; it limits the damage of any XSS that gets through; a <meta http-equiv> CSP works on static hosts. |
| `S-68ed4d` | security | Page contacts a third party: web.archive.org | `/site/` | ASVS V3 | Every visitor's IP address and the page they are on go to this host. Serve the file from the explorer itself (fonts and libraries can be vendored), or keep it and say so in the review. |
| `A-2ba85e` | accessibility | Contentinfo landmark should not be contained in another landmark | `/site/ landmark-contentinfo-is-top-level` |  | Ensure the contentinfo landmark is at top level See https://dequeuniversity.com/rules/axe/4.14/landmark-contentinfo-is-top-level?application=axeAPI |
| `A-c15127` | accessibility | Document should not have more than one contentinfo landmark | `/site/ landmark-no-duplicate-contentinfo` |  | Ensure the document has at most one contentinfo landmark See https://dequeuniversity.com/rules/axe/4.14/landmark-no-duplicate-contentinfo?application=axeAPI |
| `A-5b7c80` | accessibility | Landmarks should have a unique role or role/label/title (i.e. accessible name) combination | `/site/ landmark-unique` |  | Ensure landmarks are unique See https://dequeuniversity.com/rules/axe/4.14/landmark-unique?application=axeAPI |
| `A-e558d2` | accessibility | All page content should be contained by landmarks | `/site/ region` |  | Ensure all page content is contained by landmarks See https://dequeuniversity.com/rules/axe/4.14/region?application=axeAPI |
| `A-e215f2` | accessibility | Elements should not have tabindex greater than zero | `/site/ tabindex` |  | Ensure tabindex attribute values are not greater than 0 See https://dequeuniversity.com/rules/axe/4.14/tabindex?application=axeAPI |
| `V-9bd1ea` | validity | Request failed (HTTP 404): https://web.archive.org/web/20250114192723js_/https://www.googletagmanager.com/gtag/js?id=G-L2CHMQHTLG&l=dataLayer&cx=c&gtm=45He51e0h2v71428816za200 | `/site/about` |  | A third-party resource failed; check it is still served, or vendor it. |
| `V-d67de5` | validity | Request failed (HTTP 404): https://web.archive.org/web/20250114192735/https://www.facebook.com/tr/?id=289839664888464&ev=PageView&dl=https%3A%2F%2Fwww.usip.org%2Fmedia%2Foembed%3Furl%3Dhttps%253A%2F%2 | `/site/about` |  | A third-party resource failed; check it is still served, or vendor it. |
| `S-bd4a37` | security | Page contacts a third party: web-static.archive.org | `/site/about` | ASVS V3 | Every visitor's IP address and the page they are on go to this host. Serve the file from the explorer itself (fonts and libraries can be vendored), or keep it and say so in the review. |
| `S-1f270d` | security | Page contacts a third party: web.archive.org | `/site/about` | ASVS V3 | Every visitor's IP address and the page they are on go to this host. Serve the file from the explorer itself (fonts and libraries can be vendored), or keep it and say so in the review. |
| `A-1ee6e7` | accessibility | Contentinfo landmark should not be contained in another landmark | `/site/about landmark-contentinfo-is-top-level` |  | Ensure the contentinfo landmark is at top level See https://dequeuniversity.com/rules/axe/4.14/landmark-contentinfo-is-top-level?application=axeAPI |
| `A-bc0e3b` | accessibility | Document should not have more than one contentinfo landmark | `/site/about landmark-no-duplicate-contentinfo` |  | Ensure the document has at most one contentinfo landmark See https://dequeuniversity.com/rules/axe/4.14/landmark-no-duplicate-contentinfo?application=axeAPI |
| `A-72146b` | accessibility | Landmarks should have a unique role or role/label/title (i.e. accessible name) combination | `/site/about landmark-unique` |  | Ensure landmarks are unique See https://dequeuniversity.com/rules/axe/4.14/landmark-unique?application=axeAPI |
| `A-b20086` | accessibility | All page content should be contained by landmarks | `/site/about region` |  | Ensure all page content is contained by landmarks See https://dequeuniversity.com/rules/axe/4.14/region?application=axeAPI |
| `A-283d60` | accessibility | Elements should not have tabindex greater than zero | `/site/about tabindex` |  | Ensure tabindex attribute values are not greater than 0 See https://dequeuniversity.com/rules/axe/4.14/tabindex?application=axeAPI |
| `S-146d08` | security | Page contacts a third party: web.archive.org | `/site/experts` | ASVS V3 | Every visitor's IP address and the page they are on go to this host. Serve the file from the explorer itself (fonts and libraries can be vendored), or keep it and say so in the review. |
| `A-91280f` | accessibility | Heading levels should only increase by one | `/site/experts heading-order` |  | Ensure the order of headings is semantically correct See https://dequeuniversity.com/rules/axe/4.14/heading-order?application=axeAPI |
| `A-41942f` | accessibility | Contentinfo landmark should not be contained in another landmark | `/site/experts landmark-contentinfo-is-top-level` |  | Ensure the contentinfo landmark is at top level See https://dequeuniversity.com/rules/axe/4.14/landmark-contentinfo-is-top-level?application=axeAPI |
| `A-3d9162` | accessibility | Document should not have more than one contentinfo landmark | `/site/experts landmark-no-duplicate-contentinfo` |  | Ensure the document has at most one contentinfo landmark See https://dequeuniversity.com/rules/axe/4.14/landmark-no-duplicate-contentinfo?application=axeAPI |
| `A-c28034` | accessibility | Landmarks should have a unique role or role/label/title (i.e. accessible name) combination | `/site/experts landmark-unique` |  | Ensure landmarks are unique See https://dequeuniversity.com/rules/axe/4.14/landmark-unique?application=axeAPI |
| `A-ba9d26` | accessibility | All page content should be contained by landmarks | `/site/experts region` |  | Ensure all page content is contained by landmarks See https://dequeuniversity.com/rules/axe/4.14/region?application=axeAPI |
| `A-c797ff` | accessibility | Elements should not have tabindex greater than zero | `/site/experts tabindex` |  | Ensure tabindex attribute values are not greater than 0 See https://dequeuniversity.com/rules/axe/4.14/tabindex?application=axeAPI |

<!-- explorer-checks:state {"passing": false, "date": "2026-12-04", "commit": "3b93710ae7c90a9109afbde9f77c74a8e6329ca7", "open": ["A-485b68", "A-4f3ab6", "V-1edf14", "V-358709", "V-670c99"], "titles": {"V-358709": "JavaScript console on load", "V-1edf14": "JavaScript exception on load", "A-485b68": "<ul> and <ol> must only directly contain <li>, <script> or <template> elements", "A-4f3ab6": "Links must be distinguishable without relying on color", "V-670c99": "Saved video embeds load the Wayback Machine's replay of the old site's trackers"}} -->
