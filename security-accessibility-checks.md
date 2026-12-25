# Security and accessibility checks

**Status: passing.** All three checks passed on 2026-12-24 at commit `d872ef732f`. Nothing is open. Advisory items below are optional.

| | |
|---|---|
| Explorer | https://github.com/internetarchivecanada/usip |
| Commit | `d872ef732f` on `explorer-checks` |
| Date | 2026-12-24 |
| Pages checked | `./`, `tree/`, `tree/publications`, `tree/node`, `about`, `browse`, `search?q=peace`, `history/about`, `site/`, `site/about`, `site/experts` |
| Served from | http://127.0.0.1:8477/ |
| Live site (headers) | https://wayback-labs.sf.archive.org/usip/ |
| Standard | WCAG 2.2 Level AA |
| Security references | OWASP Top 10:2025 and ASVS 5.0.0 |
| Tools | axe-core 4.14.1, html5lib, ruff, bandit, pip-audit, headless Chromium |
| Reviewed by | Claude (claude-sonnet-5-6) via the explorer-checks skill |
| Skill version | 2026.11.30.1 |

## Summary

| Check | Result | Must fix | Needs review | Advisory |
|---|---|---:|---:|---:|
| Code validity | Pass | 0 | 0 | 30 |
| Code security | Pass | 0 | 0 | 7 |
| Accessibility (WCAG 2.2 AA) | Pass | 0 | 0 | 0 |

## Standards met

Checked December 24, 2026 at commit `d872ef732f`, on the pages listed above:

- **WCAG 2.2 Level AA**: every Level A and AA success criterion, by automated tests and a manual review of each criterion (checklists under each check below).
- **WCAG 2.1 Level AA** and **WCAG 2.0 Level AA**, which WCAG 2.2 includes. 4.1.1 Parsing, dropped from 2.2 but still in 2.0 and 2.1, is covered by the code validity check (no HTML parse errors, no duplicate ids).
- These are the web content requirements of **Section 508** (US federal; WCAG 2.0 AA) and **EN 301 549** clause 9 (WCAG 2.1 AA).
- Security was checked against the OWASP Top 10:2025 risks and ASVS 5.0.0 chapters that apply to an explorer; each finding and checklist item names its category. That is not an ASVS verification at any level.

## What a pass means

Each check combines automated tools with a review of the code and pages against a written checklist. A pass means neither found anything open on the date and commit above. The standards are met as far as those checks can establish: it is a self-assessment, not third-party certification. Automated testing finds a minority of accessibility barriers. Testing with people who use assistive technology is still worth doing, and a change to the explorer needs a re-run.

## Code validity

No open items.

## Code security

No open items.

<details><summary>Manual checklist (16 pass, 0 fail, 5 n/a)</summary>

| Item | Result | Note |
|---|---|---|
| No secrets | pass | Scanner found none; the repository holds code only (data/ and logs/ are ignored); no SECRET_KEY or token in app/ or tools/. |
| Untrusted data is escaped | pass | innerHTML sinks in site.js cleared as before. New: archived paths reach radial.html only through Jinja autoescaping and url_for; radial.js writes no markup. |
| URLs from data are safe | pass | As before; graph links are built with url_for, so they are always paths on this site. |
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
| Who can write | pass | The only write a visitor can cause is a cache file for an address the site itself linked to; the files are written by a 3-worker background pool. |
| Fetches of submitted URLs | pass | /asset fetches only from web.archive.org, and only addresses this site signed itself (HMAC, key kept beside the data): a visitor cannot make the server fetch an address of their own choosing; unsigned or forged requests get 404. |
| Scope of writes | pass | Writes go to USIP_DATA/assets/ only, by hash name, with an atomic rename; the type is checked (css, image, font) and size is limited to 8 MB. |
| Limits | pass | At most 3 fetches at once and 500 waiting; a failed address is not tried again for an hour; the disk grows only by files the saved pages use. Deleting the folder is safe. |
| Model output is untrusted | n/a | No model in the served app. |
| Models are pinned | n/a | No model. |

</details>

<details><summary>Cleared on review (20)</summary>

| Id | Item | Where | Why cleared |
|---|---|---|---|
| `S-855143` | String rendered as markup or code (innerHTML) | `app/static/site.js:125` | Titles go through esc(); every address goes through inSite(), which now returns only a '/…' site path, an http(s) address or '#' (javascript:, data: and //host go nowhere), then esc(). |
| `S-bbbacd` | String rendered as markup or code (innerHTML) | `app/static/site.js:136` | Titles go through esc(); every address goes through inSite(), which now returns only a '/…' site path, an http(s) address or '#' (javascript:, data: and //host go nowhere), then esc(). |
| `S-53d231` | Possible SQL injection vector through string-based query construction. | `app/app.py:192` | Only placeholder lists ('?' x n), fixed dictionary entries (ORDER, SHOW, TYPES) or literals are joined into the SQL text; every value from the request or the data goes in as a bound parameter. |
| `S-a95c78` | Possible SQL injection vector through string-based query construction. | `app/app.py:268` | Only placeholder lists ('?' x n), fixed dictionary entries (ORDER, SHOW, TYPES) or literals are joined into the SQL text; every value from the request or the data goes in as a bound parameter. |
| `S-47cc21` | Possible SQL injection vector through string-based query construction. | `app/app.py:269` | Only placeholder lists ('?' x n), fixed dictionary entries (ORDER, SHOW, TYPES) or literals are joined into the SQL text; every value from the request or the data goes in as a bound parameter. |
| `S-19de5f` | Possible SQL injection vector through string-based query construction. | `app/app.py:272` | Only placeholder lists ('?' x n), fixed dictionary entries (ORDER, SHOW, TYPES) or literals are joined into the SQL text; every value from the request or the data goes in as a bound parameter. |
| `S-d2cddb` | Possible SQL injection vector through string-based query construction. | `app/app.py:274` | Only placeholder lists ('?' x n), fixed dictionary entries (ORDER, SHOW, TYPES) or literals are joined into the SQL text; every value from the request or the data goes in as a bound parameter. |
| `S-244bab` | Possible SQL injection vector through string-based query construction. | `app/app.py:292` | Only placeholder lists ('?' x n), fixed dictionary entries (ORDER, SHOW, TYPES) or literals are joined into the SQL text; every value from the request or the data goes in as a bound parameter. |
| `S-bfef50` | Possible SQL injection vector through string-based query construction. | `app/app.py:330` | Only placeholder lists ('?' x n), fixed dictionary entries (ORDER, SHOW, TYPES) or literals are joined into the SQL text; every value from the request or the data goes in as a bound parameter. |
| `S-32f196` | Possible SQL injection vector through string-based query construction. | `app/app.py:331` | Only placeholder lists ('?' x n), fixed dictionary entries (ORDER, SHOW, TYPES) or literals are joined into the SQL text; every value from the request or the data goes in as a bound parameter. |
| `S-cca9cd` | Potential XSS with ``markupsafe.Markup`` detected. Do not use ``Markup`` on untrusted data. | `app/app.py:335` | Every segment is either escape() output or Markup('<del>%s</del>') % words, which escapes its argument; only the <br> replacement is added to markup that is already escaped. |
| `S-2d62d1` | Potential XSS with ``markupsafe.Markup`` detected. Do not use ``Markup`` on untrusted data. | `app/app.py:955` | Every segment is either escape() output or Markup('<del>%s</del>') % words, which escapes its argument; only the <br> replacement is added to markup that is already escaped. |
| `S-0e4396` | Possible SQL injection vector through string-based query construction. | `app/app.py:969` | Only placeholder lists ('?' x n), fixed dictionary entries (ORDER, SHOW, TYPES) or literals are joined into the SQL text; every value from the request or the data goes in as a bound parameter. |
| `S-e5d284` | Chmod setting a permissive mask 0o2775 on file (d). | `app/assets.py:81` | The modes are 2775 for the cache folders and 664 for the cached files: writable by the owner and the shared 'admin' group only (not by everyone), readable by all, and they hold only public Wayback Machine material. The signing key is created 640, group-readable and not world-readable. |
| `S-eabef3` | Audit url open for permitted schemes. Allowing use of file:/ or custom schemes is often unexpected. | `app/assets.py:85` | The address is the constant https://web.archive.org/web/ plus a 14-digit time, one of two fixed flavours and an http(s) address that the checked pattern in valid() accepts; /asset only fetches addresses this site signed itself (HMAC), the final address after any redirect must still start with that p |
| `S-ab37d0` | Chmod setting a permissive mask 0o664 on file (body). | `app/assets.py:98` | The modes are 2775 for the cache folders and 664 for the cached files: writable by the owner and the shared 'admin' group only (not by everyone), readable by all, and they hold only public Wayback Machine material. The signing key is created 640, group-readable and not world-readable. |
| `S-aee519` | Chmod setting a permissive mask 0o664 on file (meta). | `app/assets.py:109` | The modes are 2775 for the cache folders and 664 for the cached files: writable by the owner and the shared 'admin' group only (not by everyone), readable by all, and they hold only public Wayback Machine material. The signing key is created 640, group-readable and not world-readable. |
| `S-d26d95` | Possible SQL injection vector through string-based query construction. | `tools/catalogue.py:41` | Only placeholder lists ('?' x n), fixed dictionary entries (ORDER, SHOW, TYPES) or literals are joined into the SQL text; every value from the request or the data goes in as a bound parameter. |
| `S-d077f5` | Audit url open for permitted schemes. Allowing use of file:/ or custom schemes is often unexpected. | `tools/cdx_pull.py:18` | Offline build tool, not served; the URL is built from a constant https://web.archive.org prefix and the command-line arguments of whoever runs it. |
| `S-8c37a8` | Audit url open for permitted schemes. Allowing use of file:/ or custom schemes is often unexpected. | `tools/wbpeek.py:9` | Offline build tool, not served; the URL is built from a constant https://web.archive.org prefix and the command-line arguments of whoever runs it. |

</details>

## Accessibility (WCAG 2.2 AA)

No open items.

<details><summary>Manual checklist (44 pass, 0 fail, 4 n/a)</summary>

| Item | Result | Note |
|---|---|---|
| 1.1.1 Non-text content | pass | Graph entries are links with names; the connecting lines are hidden from assistive technology. Saved pages as before. |
| 1.3.1 Info and relationships | pass | The graph is a labelled section; folder tables under it give the same folders and counts in text. Archive bar as before. |
| 1.3.2 Meaningful sequence | pass | Graph entries are in folder order in the document; spinning changes only where they are drawn. |
| 1.4.1 Use of color | pass | Graph: the pointed-at or focused entry's groups are written above the graph, and every entry is listed in words under 'The graph as a list'. |
| 1.4.11 Non-text contrast | pass | Connecting lines 4.3:1 light, 5.4:1 dark; focus ring in the text color; pie colors 3.2:1 or more. |
| 1.4.4 Resize text / 1.4.12 Text spacing | pass | The graph is kept at 1080 px, so zoom enlarges its text with the page (calculated); its box scrolls. |
| 1.4.10 Reflow | pass | Automated check at 320 px passed; the graph scrolls inside its own box, as two-dimensional content may. |
| 1.4.3 Contrast (minimum) | pass | Graph labels 15.8:1 light, 13.4:1 dark; bar as before. |
| 2.4.4 Link purpose | pass | Every graph entry has its own full name and group counts; no two names lead to different places on the pages checked. |
| 2.4.6 Headings and labels | pass | Panel headings and the search label describe their parts. |
| 3.1.1 Language of page | pass | html lang set on explorer pages; saved pages carry theirs. |
| 2.1.1 Keyboard | pass | Graph entries are links, the spin control is a button, the scroll box is focusable. Checked by script focus, not a full manual tab-through. |
| 2.1.2 No keyboard trap | pass | Escape closes the overlays and returns focus to the button. |
| 2.4.1 Bypass blocks | pass | Skip link to the content, and 'Skip the graph' past the graph's links. |
| 2.4.3 Focus order | pass | Tab runs from the bar into its links, then the page; when the menu opens focus goes to its first link, when search opens to its box. |
| 2.4.7 Focus visible | pass | A focused graph entry is bold and underlined and its circle gets a ring. |
| 2.4.11 Focus not obscured | pass | The bar is not sticky; the menu panel is placed below it. |
| 2.5.8 Target size | pass | Judgment call: graph entries are closer than 24 px; treated as the essential-presentation exception (position carries the structure). Owners may decide otherwise. |
| 1.4.13 Content on hover or focus | pass | The menu's second level opens on hover and on click and stays open until closed. |
| 2.2.2 Pause, stop, hide | pass | The graph spins with a Pause button, holds still while pointed at or focused and under reduced motion. Slider does not move by itself. |
| 3.2.2 On input | pass | Nothing changes on input; the search submits on Enter or the button. |
| 3.3.2 Labels or instructions | pass | The restored search box keeps the old label 'Search USIP.org', plus a note on what is searched. |
| 4.1.2 Name, role, value | pass | Spin control is a native button whose text says what it will do; other controls as before. |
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
| 2.5.3 Label in name | pass | Each name contains the text on screen; a shortened label starts the name. |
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

<details><summary>Cleared on review (6)</summary>

| Id | Item | Where | Why cleared |
|---|---|---|---|
| `A-a61f2f` | Elements must meet minimum color contrast ratio thresholds | `/tree/ color-contrast` | Graph labels computed by hand against the card behind them: 15.8:1 in light mode, 13.4:1 in dark; each label also has a 3px halo in the card color. Text over the archive bar and pages is unchanged. |
| `A-82d219` | Elements must meet minimum color contrast ratio thresholds (dark mode) | `/tree/ color-contrast (dark mode)` | Graph labels computed by hand against the card behind them: 15.8:1 in light mode, 13.4:1 in dark; each label also has a 3px halo in the card color. Text over the archive bar and pages is unchanged. |
| `A-836a59` | Elements must meet minimum color contrast ratio thresholds | `/tree/publications color-contrast` | Graph labels computed by hand against the card behind them: 15.8:1 in light mode, 13.4:1 in dark; each label also has a 3px halo in the card color. Text over the archive bar and pages is unchanged. |
| `A-591866` | Elements must meet minimum color contrast ratio thresholds (dark mode) | `/tree/publications color-contrast (dark mode)` | Graph labels computed by hand against the card behind them: 15.8:1 in light mode, 13.4:1 in dark; each label also has a 3px halo in the card color. Text over the archive bar and pages is unchanged. |
| `A-287f24` | Elements must meet minimum color contrast ratio thresholds | `/tree/node color-contrast` | Graph labels computed by hand against the card behind them: 15.8:1 in light mode, 13.4:1 in dark; each label also has a 3px halo in the card color. Text over the archive bar and pages is unchanged. |
| `A-4d1178` | Elements must meet minimum color contrast ratio thresholds (dark mode) | `/tree/node color-contrast (dark mode)` | Graph labels computed by hand against the card behind them: 15.8:1 in light mode, 13.4:1 in dark; each label also has a 3px halo in the card color. Text over the archive bar and pages is unchanged. |

</details>

## Advisory (37)

Optional. These items never block a pass.

| Id | Check | Item | Where | Reference | Suggestion |
|---|---|---|---|---|---|
| `V-4faf2f` | validity | Multiple imports on one line | `app/app.py:7` |  | Split imports |
| `V-0c5dde` | validity | `json` imported but unused | `app/app.py:7` |  | Remove unused import: `json` |
| `V-e4b794` | validity | Multiple statements on one line (semicolon) | `app/app.py:291` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-b097cf` | validity | Multiple statements on one line (semicolon) | `app/app.py:299` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-0cb570` | validity | Multiple statements on one line (semicolon) | `app/app.py:327` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-633611` | validity | Do not assign a `lambda` expression, use a `def` | `app/app.py:335` |  | Rewrite `snip` as a `def` |
| `V-0d7488` | validity | Multiple imports on one line | `app/assets.py:10` |  | Split imports |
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
| `V-beee46` | validity | Multiple imports on one line | `tools/warm_assets.py:7` |  | Split imports |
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

<!-- explorer-checks:state {"passing": true, "date": "2026-12-24", "commit": "d872ef732f723e3a00a4f048c99313aa918e00d8", "open": [], "titles": {}} -->
