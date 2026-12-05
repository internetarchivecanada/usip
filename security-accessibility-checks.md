# Security and accessibility checks

**Status: not passing.** 3 of 3 checks have open items. Each one below has a recommended fix. Make the fixes, then re-run the explorer-checks skill. This file is replaced on every run.

| | |
|---|---|
| Explorer | https://github.com/internetarchivecanada/usip |
| Commit | `dfe016f3df` on `explorer-checks` |
| Date | 2026-12-04 |
| Pages checked | `./`, `./site/`, `./site/about/leadership`, `./site/no-such-page`, `./search?q=peace`, `./about`, `./history/about-us` |
| Served from | https://wayback-labs.sf.archive.org/usip/ |
| Live site (headers) | https://wayback-labs.sf.archive.org/usip/ |
| Standard | WCAG 2.2 Level AA |
| Security references | OWASP Top 10:2025 and ASVS 5.0.0 |
| Tools | axe-core 4.14.1, html5lib, ruff, bandit, pip-audit, headless Chromium |
| Reviewed by | Claude (claude-sonnet-5-5) via the explorer-checks skill |
| Skill version | 2026.11.30.1 |

## Summary

| Check | Result | Must fix | Needs review | Advisory |
|---|---|---:|---:|---:|
| Code validity | **Not passing** | 9 | 0 | 28 |
| Code security | **Not passing** | 2 | 0 | 14 |
| Accessibility (WCAG 2.2 AA) | **Not passing** | 5 | 0 | 11 |

## What a pass means

Each check combines automated tools with a review of the code and pages against a written checklist. A pass means neither found anything open on the date and commit above. The standards are met as far as those checks can establish: it is a self-assessment, not third-party certification. Automated testing finds a minority of accessibility barriers. Testing with people who use assistive technology is still worth doing, and a change to the explorer needs a re-run.

## Code validity

### `V-225515` JavaScript console on load

- **Must fix** · found by chromium
- **Where:** `/usip/site/`

```text
Executing inline script violates the following Content Security Policy directive 'script-src 'self''. Either the 'unsafe-inline' keyword, a hash ('sha256-oUkQpwr/1oQ3HOVfTwJZKFLjHZ6JN9btp5Uy2f2K7Cg='), or a nonce ('nonce-...') is required to enable inline execution. The action has been blocked.
```

**Recommended fix:** Fix the error; it may leave part of the page unrendered for every visitor.

### `V-45e003` JavaScript console on load

- **Must fix** · found by chromium
- **Where:** `/usip/site/`

```text
Connecting to '/analytics/api/send' violates the following Content Security Policy directive: "connect-src 'none'". The action has been blocked.
```

**Recommended fix:** Fix the error; it may leave part of the page unrendered for every visitor.

### `V-ce03e7` JavaScript console on load

- **Must fix** · found by chromium
- **Where:** `/usip/site/`

```text
Fetch API cannot load /analytics/api/send. Refused to connect because it violates the document's Content Security Policy.
```

**Recommended fix:** Fix the error; it may leave part of the page unrendered for every visitor.

### `V-2eb6dd` JavaScript console on load

- **Must fix** · found by chromium
- **Where:** `/usip/site/about/leadership`

```text
Executing inline script violates the following Content Security Policy directive 'script-src 'self''. Either the 'unsafe-inline' keyword, a hash ('sha256-oUkQpwr/1oQ3HOVfTwJZKFLjHZ6JN9btp5Uy2f2K7Cg='), or a nonce ('nonce-...') is required to enable inline execution. The action has been blocked.
```

**Recommended fix:** Fix the error; it may leave part of the page unrendered for every visitor.

### `V-b005f6` JavaScript console on load

- **Must fix** · found by chromium
- **Where:** `/usip/site/about/leadership`

```text
Connecting to '/analytics/api/send' violates the following Content Security Policy directive: "connect-src 'none'". The action has been blocked.
```

**Recommended fix:** Fix the error; it may leave part of the page unrendered for every visitor.

### `V-fba689` JavaScript console on load

- **Must fix** · found by chromium
- **Where:** `/usip/site/about/leadership`

```text
Fetch API cannot load /analytics/api/send. Refused to connect because it violates the document's Content Security Policy.
```

**Recommended fix:** Fix the error; it may leave part of the page unrendered for every visitor.

### `V-209897` JavaScript console on load

- **Must fix** · found by chromium
- **Where:** `/usip/site/no-such-page`

```text
Failed to load resource: the server responded with a status of 404 ()
```

**Recommended fix:** Fix the error; it may leave part of the page unrendered for every visitor.

### `V-eafcb6` Request failed (HTTP 404): /usip/site/no-such-page

- **Must fix** · found by chromium
- **Where:** `/usip/site/no-such-page`

**Recommended fix:** Fix the path or ship the file.

### `V-a3fbb2` The content-security policy blocks the studio's own page-view script, so every /site/ page logs 3 console errors

- **Must fix** · found by review
- **Where:** `app/app.py SITE_CSP`

```text
'Executing inline script violates ... script-src self' (hash sha256-oUkQpwr/1oQ3HOVfTwJZKFLjHZ6JN9btp5Uy2f2K7Cg=) and "Connecting to '/analytics/api/send' violates connect-src none", on /usip/site/ and every other /site/ page. The snippet is added to responses by the studio, not by the app.
```

**Recommended fix:** Allow exactly that snippet: script-src 'self' 'sha256-oUkQpwr/1oQ3HOVfTwJZKFLjHZ6JN9btp5Uy2f2K7Cg=' and connect-src 'self'. If the studio changes the snippet the hash must be updated, so confirm with Mike McCabe that it is stable; or decide to keep /site/ out of the analytics.

## Code security

### `S-bbbacd` String rendered as markup or code (innerHTML)

- **Must fix** · found by explorer-checks · OWASP A05:2025 · ASVS V1
- **Where:** `app/static/site.js:130`

```text
secondary.innerHTML = '<div class="btn-stack">' + rows.join('') + '</div>';

Review: Menu titles go through esc() (& < > "), but each address goes through inSite(), which returns any value that does not start with '/' unchanged, so a javascript: or data: address in the old page's menu data would reach href. The page's content-security policy (script-src 'self') stops it running today; see the finding on inSite().
```

**Recommended fix:** Trace what reaches this sink. If any part comes from data (archive.org metadata, captured page text, the URL, user input), escape it or build nodes with textContent. Clear it only if every part is a literal or already escaped, and name the escaping function.

### `S-fe2b34` Menu addresses from the saved page are not limited to http(s) or site paths

- **Must fix** · found by review
- **Where:** `app/static/site.js:23-31 (inSite) and :130`

```text
inSite() returns any value that does not start with '/' unchanged and the result goes into href in an innerHTML string.
```

**Recommended fix:** In inSite(): after the origin is stripped, return '#' unless the value starts with '/' (not '//') or matches /^https?:/i. Defence in depth: the content-security policy already stops javascript: addresses.

<details><summary>Manual checklist (10 pass, 2 fail, 9 n/a)</summary>

| Item | Result | Note |
|---|---|---|
| No secrets | pass | Scanner found none; the repository holds code only (data/ and logs/ are ignored); no SECRET_KEY or token in app/ or tools/. |
| Untrusted data is escaped | fail | site.js:130 resolved as fail (href not scheme-checked); every other sink resolved cleared. |
| URLs from data are safe | fail | Menu addresses in site.js inSite() are not limited to http(s) or site paths; in app.py, links from saved pages are rewritten to /site/ paths or absolute http(s) addresses, 'javascript:' hrefs become '#', and inline on* handlers are removed in /site/. |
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

<details><summary>Cleared on review (15)</summary>

| Id | Item | Where | Why cleared |
|---|---|---|---|
| `S-855143` | String rendered as markup or code (innerHTML) | `app/static/site.js:119` | Assigned the empty string literal. |
| `S-53d231` | Possible SQL injection vector through string-based query construction. | `app/app.py:190` | Only placeholder lists ('?' x n), fixed dictionary entries (ORDER, SHOW, TYPES) or literals are joined into the SQL text; every value from the request or the data goes in as a bound parameter. |
| `S-a95c78` | Possible SQL injection vector through string-based query construction. | `app/app.py:266` | Only placeholder lists ('?' x n), fixed dictionary entries (ORDER, SHOW, TYPES) or literals are joined into the SQL text; every value from the request or the data goes in as a bound parameter. |
| `S-47cc21` | Possible SQL injection vector through string-based query construction. | `app/app.py:267` | Only placeholder lists ('?' x n), fixed dictionary entries (ORDER, SHOW, TYPES) or literals are joined into the SQL text; every value from the request or the data goes in as a bound parameter. |
| `S-19de5f` | Possible SQL injection vector through string-based query construction. | `app/app.py:270` | Only placeholder lists ('?' x n), fixed dictionary entries (ORDER, SHOW, TYPES) or literals are joined into the SQL text; every value from the request or the data goes in as a bound parameter. |
| `S-d2cddb` | Possible SQL injection vector through string-based query construction. | `app/app.py:272` | Only placeholder lists ('?' x n), fixed dictionary entries (ORDER, SHOW, TYPES) or literals are joined into the SQL text; every value from the request or the data goes in as a bound parameter. |
| `S-244bab` | Possible SQL injection vector through string-based query construction. | `app/app.py:290` | Only placeholder lists ('?' x n), fixed dictionary entries (ORDER, SHOW, TYPES) or literals are joined into the SQL text; every value from the request or the data goes in as a bound parameter. |
| `S-bfef50` | Possible SQL injection vector through string-based query construction. | `app/app.py:328` | Only placeholder lists ('?' x n), fixed dictionary entries (ORDER, SHOW, TYPES) or literals are joined into the SQL text; every value from the request or the data goes in as a bound parameter. |
| `S-32f196` | Possible SQL injection vector through string-based query construction. | `app/app.py:329` | Only placeholder lists ('?' x n), fixed dictionary entries (ORDER, SHOW, TYPES) or literals are joined into the SQL text; every value from the request or the data goes in as a bound parameter. |
| `S-cca9cd` | Potential XSS with ``markupsafe.Markup`` detected. Do not use ``Markup`` on untrusted data. | `app/app.py:333` | Markup is applied after escape(): the text is HTML-escaped first, then only the two private marker characters \x01 and \x02 that the full-text query itself inserts are turned into <mark> tags. |
| `S-2d62d1` | Potential XSS with ``markupsafe.Markup`` detected. Do not use ``Markup`` on untrusted data. | `app/app.py:857` | Every segment is either escape() output or Markup('<del>%s</del>') % words, which escapes its argument; only the <br> replacement is added to markup that is already escaped. |
| `S-0e4396` | Possible SQL injection vector through string-based query construction. | `app/app.py:871` | Only placeholder lists ('?' x n), fixed dictionary entries (ORDER, SHOW, TYPES) or literals are joined into the SQL text; every value from the request or the data goes in as a bound parameter. |
| `S-d26d95` | Possible SQL injection vector through string-based query construction. | `tools/catalogue.py:41` | Only placeholder lists ('?' x n), fixed dictionary entries (ORDER, SHOW, TYPES) or literals are joined into the SQL text; every value from the request or the data goes in as a bound parameter. |
| `S-d077f5` | Audit url open for permitted schemes. Allowing use of file:/ or custom schemes is often unexpected. | `tools/cdx_pull.py:18` | Offline build tool, not served; the URL is built from a constant https://web.archive.org prefix and the command-line arguments of whoever runs it. |
| `S-8c37a8` | Audit url open for permitted schemes. Allowing use of file:/ or custom schemes is often unexpected. | `tools/wbpeek.py:9` | Offline build tool, not served; the URL is built from a constant https://web.archive.org prefix and the command-line arguments of whoever runs it. |

</details>

## Accessibility (WCAG 2.2 AA)

### `A-c44193` Focused elements look the same as unfocused ones

- **Must fix** · found by explorer-checks · WCAG 2.4.7
- **Where:** `/usip/site/`

```text
a "Skip to main content"; a "WATCH LIVE TUESDAY, JANUARY 14, AT 12:30"; a ""; a#open-secondary "Menu"; a "Experts"; a "Regions"; a "Issue Areas"; a "Education & Training"; a "Events"; a "Passing the Baton 2025: Securing America"; button "Previous slide"; button "Next slide"; a "Learn more"; a "Register Now"; a "Africa"; a "Americas"

Review: By keyboard, the old site's links and the slider buttons that site.js restores show no focus indicator (the old stylesheet removes it). The archive bar's own summary and links do show one (3 px gold outline, checked). Fix: one rule in the bar's style element for the whole page.
```

**Recommended fix:** Look at each in a browser with the keyboard. If there is no visible indicator, add :focus-visible { outline: 2px solid; outline-offset: 2px } and never outline: none without a replacement.

### `A-1d4fa8` Links must have discernible text

- **Must fix** · found by axe-core 4.14.1 · WCAG 2.4.4, 4.1.2
- **Where:** `/usip/site/ link-name`

```text
1 element(s): .item
Fix all of the following:
  Element is in tab order and does not have accessible text

Fix any of the following:
  Element does not have text that is visible to screen readers
  aria-label attribute does not exist or is empty
  aria-labelledby attribute does not exist, references elements that do not exist or references elements that are empty
  Element has no title attribute
```

**Recommended fix:** Ensure links have discernible text See https://dequeuniversity.com/rules/axe/4.14/link-name?application=axeAPI

### `A-8073d2` Focused elements look the same as unfocused ones

- **Must fix** · found by explorer-checks · WCAG 2.4.7
- **Where:** `/usip/site/about/leadership`

```text
a "Skip to main content"; a "WATCH LIVE TUESDAY, JANUARY 14, AT 12:30"; a#open-secondary "Menu"; a "United States Institute of Peace"; a "Experts"; a "Regions"; a "Issue Areas"; a "Education & Training"; a "Events"; a "Home"; a "About"; a "Share This"; a "Print the Page"; a "Board of Directors"; a "Senior Staff"; a "All Staff"; a "George Moose"; a "Michael Bruhn"

Review: By keyboard, the old site's links and the slider buttons that site.js restores show no focus indicator (the old stylesheet removes it). The archive bar's own summary and links do show one (3 px gold outline, checked). Fix: one rule in the bar's style element for the whole page.
```

**Recommended fix:** Look at each in a browser with the keyboard. If there is no visible indicator, add :focus-visible { outline: 2px solid; outline-offset: 2px } and never outline: none without a replacement.

### `A-aff107` Links must be distinguishable without relying on color

- **Must fix** · found by axe-core 4.14.1 · WCAG 1.4.1
- **Where:** `/usip/site/about/leadership link-in-text-block`

```text
13 element(s): a[href="/usip/site/node/43881"]; .wysiwyg > ul:nth-child(2) > li:nth-child(2) > a; a[title="Anna Dean"]; a[href="/usip/site/node/103131"]; a[title="Terry Jones, D.M."]
Fix any of the following:
  The link has insufficient color contrast of 2.81:1 with the surrounding text. (Minimum contrast is 3:1, link text: #3aacfe, surrounding text: #4a5c69)
  The link has no styling (such as underline) to distinguish it from the surrounding text
```

**Recommended fix:** Ensure links are distinguished from surrounding text in a way that does not rely on color See https://dequeuniversity.com/rules/axe/4.14/link-in-text-block?application=axeAPI

### `A-c59d7f` Saved pages show no focus indicator and links in text rely on colour

- **Must fix** · found by review · WCAG 2.4.7, 1.4.1
- **Where:** `app/app.py SITE_BAR_CSS (applies to the whole page)`

```text
focus:no-style-change on the old site's links and the slider buttons; axe link-in-text-block 2.81:1 on /site/about/leadership.
```

**Recommended fix:** Add to the bar's style element: a:focus-visible,button:focus-visible,summary:focus-visible{outline:3px solid #c9a227!important;outline-offset:2px!important} and, for the saved page, .wysiwyg a,main p a,main li a{text-decoration:underline}. Both change how a saved page looks, a small step away from 'as saved'; the owner decides.

<details><summary>Manual checklist (40 pass, 4 fail, 4 n/a)</summary>

| Item | Result | Note |
|---|---|---|
| 1.1.1 Non-text content | fail | The old page's slide-navigation links (a.item) have no text or label; site.js can label them. Archive bar logo has alt text. |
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
| 2.4.7 Focus visible | fail | Old site's links and the slider buttons have no visible focus (focus:no-style-change); the bar and the explorer pages do. |
| 2.4.11 Focus not obscured | pass | The bar is not sticky; the menu panel is placed below it. |
| 2.5.8 Target size | pass | Bar summary is 38 px high; links in the panel are on their own lines. |
| 1.4.13 Content on hover or focus | pass | The menu's second level opens on hover and on click and stays open until closed. |
| 2.2.2 Pause, stop, hide | pass | The slider no longer moves by itself (site.js has no automatic rotation). |
| 3.2.2 On input | pass | Nothing changes on input; the search submits on Enter or the button. |
| 3.3.2 Labels or instructions | pass | The restored search box keeps the old label 'Search USIP.org', plus a note on what is searched. |
| 4.1.2 Name, role, value | fail | Slide-navigation links have no name (see 1.1.1). Menu button, slider buttons and search button are named by site.js (aria-label, role, aria-expanded). |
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

<details><summary>Cleared on review (2)</summary>

| Id | Item | Where | Why cleared |
|---|---|---|---|
| `A-11ab94` | Elements must meet minimum color contrast ratio thresholds | `/usip/site/ color-contrast` | The archive bar's own text was worked out by hand: white on #14233a is about 15:1; #14233a on its pale chips and on #fbfaf7 is above 12:1; panel links #0b4aa2 on #fbfaf7 about 7:1. axe could not determine the background of the rest because they belong to the saved page (hero images and gradients of  |
| `A-d10e72` | Elements must meet minimum color contrast ratio thresholds | `/usip/site/about/leadership color-contrast` | The archive bar's own text was worked out by hand: white on #14233a is about 15:1; #14233a on its pale chips and on #fbfaf7 is above 12:1; panel links #0b4aa2 on #fbfaf7 about 7:1. axe could not determine the background of the rest because they belong to the saved page (hero images and gradients of  |

</details>

## Advisory (53)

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
| `S-e69830` | security | Page contacts a third party: apollo.archive.org | `/usip/` | ASVS V3 | Every visitor's IP address and the page they are on go to this host. Serve the file from the explorer itself (fonts and libraries can be vendored), or keep it and say so in the review. |
| `S-3b6a81` | security | Page contacts a third party: web.archive.org | `/usip/site/` | ASVS V3 | Every visitor's IP address and the page they are on go to this host. Serve the file from the explorer itself (fonts and libraries can be vendored), or keep it and say so in the review. |
| `A-b5713d` | accessibility | Contentinfo landmark should not be contained in another landmark | `/usip/site/ landmark-contentinfo-is-top-level` |  | Ensure the contentinfo landmark is at top level See https://dequeuniversity.com/rules/axe/4.14/landmark-contentinfo-is-top-level?application=axeAPI |
| `A-b241c6` | accessibility | Document should not have more than one contentinfo landmark | `/usip/site/ landmark-no-duplicate-contentinfo` |  | Ensure the document has at most one contentinfo landmark See https://dequeuniversity.com/rules/axe/4.14/landmark-no-duplicate-contentinfo?application=axeAPI |
| `A-2ead26` | accessibility | Landmarks should have a unique role or role/label/title (i.e. accessible name) combination | `/usip/site/ landmark-unique` |  | Ensure landmarks are unique See https://dequeuniversity.com/rules/axe/4.14/landmark-unique?application=axeAPI |
| `A-eb2e34` | accessibility | All page content should be contained by landmarks | `/usip/site/ region` |  | Ensure all page content is contained by landmarks See https://dequeuniversity.com/rules/axe/4.14/region?application=axeAPI |
| `A-0c6fb8` | accessibility | Elements should not have tabindex greater than zero | `/usip/site/ tabindex` |  | Ensure tabindex attribute values are not greater than 0 See https://dequeuniversity.com/rules/axe/4.14/tabindex?application=axeAPI |
| `S-0bde9f` | security | Page contacts a third party: web.archive.org | `/usip/site/about/leadership` | ASVS V3 | Every visitor's IP address and the page they are on go to this host. Serve the file from the explorer itself (fonts and libraries can be vendored), or keep it and say so in the review. |
| `A-9b521e` | accessibility | Heading levels should only increase by one | `/usip/site/about/leadership heading-order` |  | Ensure the order of headings is semantically correct See https://dequeuniversity.com/rules/axe/4.14/heading-order?application=axeAPI |
| `A-5123fa` | accessibility | Contentinfo landmark should not be contained in another landmark | `/usip/site/about/leadership landmark-contentinfo-is-top-level` |  | Ensure the contentinfo landmark is at top level See https://dequeuniversity.com/rules/axe/4.14/landmark-contentinfo-is-top-level?application=axeAPI |
| `A-df729e` | accessibility | Document should not have more than one contentinfo landmark | `/usip/site/about/leadership landmark-no-duplicate-contentinfo` |  | Ensure the document has at most one contentinfo landmark See https://dequeuniversity.com/rules/axe/4.14/landmark-no-duplicate-contentinfo?application=axeAPI |
| `A-5670ec` | accessibility | Landmarks should have a unique role or role/label/title (i.e. accessible name) combination | `/usip/site/about/leadership landmark-unique` |  | Ensure landmarks are unique See https://dequeuniversity.com/rules/axe/4.14/landmark-unique?application=axeAPI |
| `A-03ba1f` | accessibility | All page content should be contained by landmarks | `/usip/site/about/leadership region` |  | Ensure all page content is contained by landmarks See https://dequeuniversity.com/rules/axe/4.14/region?application=axeAPI |
| `A-2700bc` | accessibility | Elements should not have tabindex greater than zero | `/usip/site/about/leadership tabindex` |  | Ensure tabindex attribute values are not greater than 0 See https://dequeuniversity.com/rules/axe/4.14/tabindex?application=axeAPI |
| `S-63cc1f` | security | Page contacts a third party: apollo.archive.org | `/usip/site/no-such-page` | ASVS V3 | Every visitor's IP address and the page they are on go to this host. Serve the file from the explorer itself (fonts and libraries can be vendored), or keep it and say so in the review. |
| `S-fbf5df` | security | Page contacts a third party: apollo.archive.org | `/usip/search` | ASVS V3 | Every visitor's IP address and the page they are on go to this host. Serve the file from the explorer itself (fonts and libraries can be vendored), or keep it and say so in the review. |
| `S-04c5cd` | security | Page contacts a third party: apollo.archive.org | `/usip/about` | ASVS V3 | Every visitor's IP address and the page they are on go to this host. Serve the file from the explorer itself (fonts and libraries can be vendored), or keep it and say so in the review. |
| `S-5fbfc1` | security | Page contacts a third party: apollo.archive.org | `/usip/history/about-us` | ASVS V3 | Every visitor's IP address and the page they are on go to this host. Serve the file from the explorer itself (fonts and libraries can be vendored), or keep it and say so in the review. |

<!-- explorer-checks:state {"passing": false, "date": "2026-12-04", "commit": "dfe016f3dfdee565b86055dc49cfdbbf0029acb2", "open": ["A-1d4fa8", "A-8073d2", "A-aff107", "A-c44193", "A-c59d7f", "S-bbbacd", "S-fe2b34", "V-209897", "V-225515", "V-2eb6dd", "V-45e003", "V-a3fbb2", "V-b005f6", "V-ce03e7", "V-eafcb6", "V-fba689"], "titles": {"S-bbbacd": "String rendered as markup or code (innerHTML)", "V-225515": "JavaScript console on load", "V-45e003": "JavaScript console on load", "V-ce03e7": "JavaScript console on load", "A-1d4fa8": "Links must have discernible text", "A-c44193": "Focused elements look the same as unfocused ones", "V-2eb6dd": "JavaScript console on load", "V-b005f6": "JavaScript console on load", "V-fba689": "JavaScript console on load", "A-aff107": "Links must be distinguishable without relying on color", "A-8073d2": "Focused elements look the same as unfocused ones", "V-209897": "JavaScript console on load", "V-eafcb6": "Request failed (HTTP 404): /usip/site/no-such-page", "S-fe2b34": "Menu addresses from the saved page are not limited to http(s) or site paths", "V-a3fbb2": "The content-security policy blocks the studio's own page-view script, so every /site/ page logs 3 console errors", "A-c59d7f": "Saved pages show no focus indicator and links in text rely on colour"}} -->
