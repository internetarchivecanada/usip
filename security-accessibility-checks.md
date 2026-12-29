# Security and accessibility checks

**Status: not passing.** 2 of 3 checks have open items. Each one below has a recommended fix. Make the fixes, then re-run the explorer-checks skill. This file is replaced on every run.

| | |
|---|---|
| Explorer | https://github.com/internetarchivecanada/usip |
| Commit | `ad096ad5e5` on `redesign/home-page` |
| Date | 2026-12-29 |
| Pages checked | `./`, `browse`, `browse?show=removed`, `browse?show=added&type=all`, `search?q=peace`, `tree/`, `tree/publications`, `tree/node`, `about`, `history/publications/item-1`, `site/`, `site/?v=after` |
| Served from | http://127.0.0.1:8791/ |
| Live site (headers) | https://wayback-labs.sf.archive.org/usip/ |
| Standard | WCAG 2.2 Level AA |
| Security references | OWASP Top 10:2025 and ASVS 5.0.0 |
| Tools | axe-core 4.14.1, html5lib, ruff, bandit, pip-audit, headless Chromium |
| Reviewed by | Claude (claude-fable-5-2) via the explorer-checks skill |
| Skill version | 2026.11.30.1 |

## Summary

| Check | Result | Must fix | Needs review | Advisory |
|---|---|---:|---:|---:|
| Code validity | Pass | 0 | 0 | 31 |
| Code security | **Not passing** | 1 | 0 | 26 |
| Accessibility (WCAG 2.2 AA) | **Not passing** | 3 | 0 | 1 |

## What a pass means

Each check combines automated tools with a review of the code and pages against a written checklist. A pass means neither found anything open on the date and commit above. The standards are met as far as those checks can establish: it is a self-assessment, not third-party certification. Automated testing finds a minority of accessibility barriers. Testing with people who use assistive technology is still worth doing, and a change to the explorer needs a re-run.

## Code validity

No open items.

## Code security

### `S-29d206` Every page now loads its fonts from Google

- **Must fix** · found by review · OWASP ASVS V3
- **Where:** `app/templates/base.html:8-10`

```text
The redesign added three <link> tags to fonts.googleapis.com and fonts.gstatic.com. Each visitor's browser now tells Google its IP address and that it is reading this site, on every page (the privacy:third-party advisories S-36c938 and the rest). The deployed pages contact no such host. The fonts can be served from the explorer, so the request is not needed.
```

**Recommended fix:** Put the WOFF2 files for Albert Sans, IBM Plex Mono and Spectral SC (all under the SIL Open Font License) in app/static/fonts/, declare them with @font-face in style.css, and remove the three <link> tags from base.html. If the owners would rather keep Google Fonts, name it on the About page beside web.archive.org.

<details><summary>Manual checklist (15 pass, 1 fail, 5 n/a)</summary>

| Item | Result | Note |
|---|---|---|
| No secrets | pass | Scanner found none. The repository holds code and three pictures of public pages only (data/ and logs/ are ignored); no SECRET_KEY or token in app/ or tools/. The new files (home.js, make_home_shots.py, the pictures) hold none. |
| Untrusted data is escaped | pass | innerHTML sinks in site.js cleared again. New on the home page: every value written into a style attribute is a number worked out on the server (a count, a share rounded by Jinja, the loop index); years and part names reach the page only through Jinja autoescaping and url_for. home.js writes no mark |
| URLs from data are safe | pass | Unchanged: links are built with url_for and site_url, so they are paths on this site; the three new picture links use site_url('/'). |
| Harvested data is validated | pass | Unchanged from December 24: copies are rejected unless they look whole; saved HTML is never trusted (scripts removed, strict content-security policy on /site/ pages). Not exercised here: this run used stand-in data. |
| Third-party code is pinned | n/a | No third-party script is loaded by any page. (Fonts are not code; see the third-party item.) |
| No mixed content | pass | Nothing is requested over http: the new font links and the saved resources are https. |
| Dependencies are pinned and maintained | pass | requirements.txt names flask and waitress without exact versions (advisory S-c8f77d, unchanged); nothing is past its end of life. |
| Dependencies have no known vulnerabilities | pass | pip-audit reported none. |
| Third parties a visitor's browser contacts | fail | New with the redesign: fonts.googleapis.com and fonts.gstatic.com on every page, not needed and not named on the About page. See the finding. web.archive.org on /site/ pages is needed and named, as before. |
| What Pages publishes | n/a | No GitHub Pages; the studio serves main. |
| Server input is validated | pass | All SQL uses bound parameters (B608 findings cleared). The new home_fates, home_chart and home_doors take nothing from the request. |
| Response headers reflect no CR or LF | pass | Unchanged: redirects are built with Flask's redirect() from re-quoted paths; the redesign adds no header. |
| Configuration is safe to serve | pass | No debug mode in run.sh or app.py; waitress listens on 127.0.0.1 behind Caddy; no secret key. |
| Errors are handled and do not leak | pass | Unknown addresses returned the notice page with 404 in this run; a failed search returns 503 with a message. The new assert in home_fates (advisory S-aaf0ac) checks two constants against each other at request time and cannot be reached by input. |
| Commands built from data | n/a | The served app runs no subprocess. tools/make_home_shots.py (new, offline) runs Chrome with a list of arguments and the address typed by whoever runs it. |
| Who can write | pass | Unchanged: the only write a visitor can cause is a cache file for an address the site itself signed. |
| Fetches of submitted URLs | pass | Unchanged: /asset fetches only from web.archive.org and only addresses this site signed (HMAC); assets.py is the file checked on December 24. |
| Scope of writes | pass | Unchanged: writes go to USIP_DATA/assets/ by hash name with an atomic rename; type and size are checked. |
| Limits | pass | Unchanged: at most 3 fetches at once and 500 waiting; a failed address waits an hour. |
| Model output is untrusted | n/a | No model in the served app. |
| Models are pinned | n/a | No model. |

</details>

<details><summary>Cleared on review (20)</summary>

| Id | Item | Where | Why cleared |
|---|---|---|---|
| `S-855143` | String rendered as markup or code (innerHTML) | `app/static/site.js:125` | site.js is unchanged from the commit checked on December 24. Titles go through esc() (site.js:19, escapes & < > "), and every value sits in a double-quoted attribute or in text; every address goes through inSite() (site.js:22), which returns only a '/…' site path, an http(s) address or '#', then esc |
| `S-bbbacd` | String rendered as markup or code (innerHTML) | `app/static/site.js:136` | site.js is unchanged from the commit checked on December 24. Titles go through esc() (site.js:19, escapes & < > "), and every value sits in a double-quoted attribute or in text; every address goes through inSite() (site.js:22), which returns only a '/…' site path, an http(s) address or '#', then esc |
| `S-53d231` | Possible SQL injection vector through string-based query construction. | `app/app.py:192` | Read again at this commit: only placeholder lists ('?' x n), fixed dictionary entries (ORDER, SHOW, TYPES) or literals are joined into the SQL text; filters() limits show, type and sort to known keys and year to four digits, and section, year, the words searched for and every data value go in as bou |
| `S-a95c78` | Possible SQL injection vector through string-based query construction. | `app/app.py:307` | Read again at this commit: only placeholder lists ('?' x n), fixed dictionary entries (ORDER, SHOW, TYPES) or literals are joined into the SQL text; filters() limits show, type and sort to known keys and year to four digits, and section, year, the words searched for and every data value go in as bou |
| `S-47cc21` | Possible SQL injection vector through string-based query construction. | `app/app.py:308` | Read again at this commit: only placeholder lists ('?' x n), fixed dictionary entries (ORDER, SHOW, TYPES) or literals are joined into the SQL text; filters() limits show, type and sort to known keys and year to four digits, and section, year, the words searched for and every data value go in as bou |
| `S-19de5f` | Possible SQL injection vector through string-based query construction. | `app/app.py:311` | Read again at this commit: only placeholder lists ('?' x n), fixed dictionary entries (ORDER, SHOW, TYPES) or literals are joined into the SQL text; filters() limits show, type and sort to known keys and year to four digits, and section, year, the words searched for and every data value go in as bou |
| `S-d2cddb` | Possible SQL injection vector through string-based query construction. | `app/app.py:313` | Read again at this commit: only placeholder lists ('?' x n), fixed dictionary entries (ORDER, SHOW, TYPES) or literals are joined into the SQL text; filters() limits show, type and sort to known keys and year to four digits, and section, year, the words searched for and every data value go in as bou |
| `S-244bab` | Possible SQL injection vector through string-based query construction. | `app/app.py:331` | Read again at this commit: only placeholder lists ('?' x n), fixed dictionary entries (ORDER, SHOW, TYPES) or literals are joined into the SQL text; filters() limits show, type and sort to known keys and year to four digits, and section, year, the words searched for and every data value go in as bou |
| `S-bfef50` | Possible SQL injection vector through string-based query construction. | `app/app.py:369` | Read again at this commit: only placeholder lists ('?' x n), fixed dictionary entries (ORDER, SHOW, TYPES) or literals are joined into the SQL text; filters() limits show, type and sort to known keys and year to four digits, and section, year, the words searched for and every data value go in as bou |
| `S-32f196` | Possible SQL injection vector through string-based query construction. | `app/app.py:370` | Read again at this commit: only placeholder lists ('?' x n), fixed dictionary entries (ORDER, SHOW, TYPES) or literals are joined into the SQL text; filters() limits show, type and sort to known keys and year to four digits, and section, year, the words searched for and every data value go in as bou |
| `S-cca9cd` | Potential XSS with ``markupsafe.Markup`` detected. Do not use ``Markup`` on untrusted data. | `app/app.py:374` | snip() escapes the snippet with escape() first and only then replaces the two control characters \x01 and \x02, which SQLite's snippet() was told to use as markers, with <mark> and </mark>; no page text reaches the markup unescaped. |
| `S-2d62d1` | Potential XSS with ``markupsafe.Markup`` detected. Do not use ``Markup`` on untrusted data. | `app/app.py:994` | Every segment joined is either escape() output or Markup('<del>%s</del>') % words (and the same for <ins>), which escapes its argument; only '\n' is replaced with <br> in text that is already escaped. |
| `S-0e4396` | Possible SQL injection vector through string-based query construction. | `app/app.py:1008` | Read again at this commit: only placeholder lists ('?' x n), fixed dictionary entries (ORDER, SHOW, TYPES) or literals are joined into the SQL text; filters() limits show, type and sort to known keys and year to four digits, and section, year, the words searched for and every data value go in as bou |
| `S-e5d284` | Chmod setting a permissive mask 0o2775 on file (d). | `app/assets.py:81` | The modes are 2775 for the cache folders and 664 for the cached files: writable by the owner and the shared group only, not by everyone, and they hold only public Wayback Machine material. assets.py is unchanged from the commit checked on December 24. |
| `S-eabef3` | Audit url open for permitted schemes. Allowing use of file:/ or custom schemes is often unexpected. | `app/assets.py:85` | The address is the constant https://web.archive.org/web/ (WB) plus a capture time, one of two fixed flavours and an address that valid() accepted; the final address after any redirect must still start with WB or the file is not kept (assets.py:89). /asset only fetches addresses this site signed itse |
| `S-ab37d0` | Chmod setting a permissive mask 0o664 on file (body). | `app/assets.py:98` | The modes are 2775 for the cache folders and 664 for the cached files: writable by the owner and the shared group only, not by everyone, and they hold only public Wayback Machine material. assets.py is unchanged from the commit checked on December 24. |
| `S-aee519` | Chmod setting a permissive mask 0o664 on file (meta). | `app/assets.py:109` | The modes are 2775 for the cache folders and 664 for the cached files: writable by the owner and the shared group only, not by everyone, and they hold only public Wayback Machine material. assets.py is unchanged from the commit checked on December 24. |
| `S-d26d95` | Possible SQL injection vector through string-based query construction. | `tools/catalogue.py:41` | Offline build tool, not served: the SQL text is a constant with 24 placeholders; the rows are bound parameters. |
| `S-d077f5` | Audit url open for permitted schemes. Allowing use of file:/ or custom schemes is often unexpected. | `tools/cdx_pull.py:18` | Offline build tool, not served: the address is built from the constant https://web.archive.org/cdx/search/cdx? prefix and the command-line arguments of whoever runs it. |
| `S-8c37a8` | Audit url open for permitted schemes. Allowing use of file:/ or custom schemes is often unexpected. | `tools/wbpeek.py:9` | Offline build tool, not served: the address is the constant https://web.archive.org/web/ prefix plus the command-line arguments of whoever runs it. |

</details>

## Accessibility (WCAG 2.2 AA)

### `A-ecc38f` Page scrolls sideways at 320 px wide

- **Must fix** · found by explorer-checks · WCAG 1.4.10
- **Where:** `/search`

```text
4px wider than the viewport
```

**Recommended fix:** Let content wrap at narrow widths: max-width:100% on media and tables in a scrolling container, no fixed widths over 320px. Data tables may scroll inside their own container.

### `A-46d3a5` The chart's pop-up label on the home page cannot be dismissed with Esc

- **Must fix** · found by review · WCAG 1.4.13
- **Where:** `app/static/style.css:280 and app/static/home.js`

```text
Pointing at a bar of 'When each page last worked' shows a label such as '2011: 38,826' above it (.bar::after, shown on :hover). It sits over the chart and can cover a neighbouring bar's printed value. Tested with F114's steps: with the pointer on a bar the label's opacity is 1, and it is still 1 after pressing Esc. The deployed page used the browser's own title tooltip, which is exempt; this label is new with the redesign.
```

**Recommended fix:** In home.js, on keydown Escape add a class 'quiet' to #chart, and remove it on the next pointermove over the chart; in style.css add `.chart.quiet .bar::after{opacity:0}`. The label then goes away on Esc without moving the pointer and comes back when the pointer moves.

### `A-05a434` Links in 'The graph as a list' are 18 px tall and 23 px apart

- **Must fix** · found by review · WCAG 2.5.8
- **Where:** `app/templates/radial.html:29 (styled in app/static/style.css)`

```text
On /tree/ and /tree/publications, with 'The graph as a list' opened, each link is 18 px tall and the links are 23.1 px apart centre to centre, so 24 px circles on neighbouring links overlap by about 1 px. They are a list of links, not links in a sentence. The deployed site measures 16 px tall and 22.3 px apart, so this is older than the redesign and was missed on December 24.
```

**Recommended fix:** In style.css add `details ul.small li{padding:3px 0}` (or margin), which puts the links 29 px apart.

<details><summary>Manual checklist (36 pass, 3 fail, 12 n/a)</summary>

| Item | Result | Note |
|---|---|---|
| 1.1.1 Non-text content | pass | The three pictures of the site have alt text saying what each home page reads; the bar split four ways and the year chart are role=img with a label, and the same numbers follow as a list and as a table. Logos have alt text; decorative swatches are hidden. |
| 1.3.1 Info and relationships | pass | One h1, then h2 and h3 in order on every page. Navigation is a list. 'By part of the site' has a caption, column and row headers with scope; the year table has a caption and header cells. Sections are labelled by their headings. |
| 1.3.2 Meaningful sequence | pass | The document order is the reading order: band, the three pictures, before, the four groups, the January 20 line, added, how to read, chart, parts. The collage only overlaps pictures; it does not reorder them. |
| 1.4.1 Use of color | pass | Each colour in the split bar has a named row with its count and share beside it, and the undated group is hatched as well. The chart's red bars are also the ones right of the labelled 'Jan 20, 2025' line, with years under them and a table. The current page in the menu is underlined. |
| 1.4.11 Non-text contrast | pass | Measured: chart bars 6.56:1 light and 7.59:1 dark; red 5.88 and 6.41; hatching 3.13 and 8.81; grey bars 3.33 and 3.95; green 5.30 and 8.41; dashed lines and outlined buttons 3.78 and 8.66; focus ring 6.2:1 on white and gold on the dark bands. |
| 1.4.4 Resize text / 1.4.12 Text spacing | pass | Looked at 640 px wide (200% zoom) on Home and History: nothing cut off or overlapping. With the 1.4.12 spacing applied at 1280 and 320 px on Home, Browse and History, no text was clipped. |
| 1.4.10 Reflow | fail | Search scrolls sideways by 4 px at 320 px (A-ecc38f). Every other page checked fits; the graph scrolls inside its own box, as two-dimensional content may. Words breaking inside tables at 320 px is listed as an advisory. |
| 1.4.3 Contrast (minimum) | pass | Every pair axe could not settle was measured (see Cleared on review): band text 4.96:1 at worst, graph labels 12.75:1 and 14.19:1, the history line's label 7.7:1. axe found no failure elsewhere in light or dark mode. |
| 2.4.4 Link purpose | pass | Each picture link starts with hidden words that say where it goes ('Browse the site as it was Before Jan 20, 2025'); 'Browse the 8,201' follows the group it lists; counts in the parts table are named by their row and column headers. |
| 2.4.6 Headings and labels | pass | Headings name their sections; the home search box is labelled 'Search the saved pages' (hidden, with the Search button beside it, as on the deployed page); filter fields have visible labels. |
| 3.1.1 Language of page | pass | lang="en" on every explorer page. On /site/ the saved page's own lang is kept (the real home page says lang="en"). |
| 2.1.1 Keyboard | pass | Tabbed through Home, Browse and the folder tree: every link, button, field and the 'same numbers as a table' disclosure is reached and works; a graph entry opened with Enter. The chart's bars are not controls. |
| 2.1.2 No keyboard trap | pass | Focus moved through and out of the search form, the pictures, the disclosure and the graph. |
| 2.4.1 Bypass blocks | pass | 'Skip to the content' is the first stop and shows on focus; header, nav, main and footer landmarks are present, and the graph has its own skip link. |
| 2.4.3 Focus order | pass | Tab order follows the page: menu, search, the three pictures, before and its four groups, added, the three buttons, the table disclosure, the parts table, the footer. |
| 2.4.7 Focus visible | pass | Looked: a 3 px ring, dark gold on light backgrounds and pale gold on the dark bands; the pictures also lift and take a gold border; graph entries get a dark rim and bold underlined label. |
| 2.4.11 Focus not obscured | pass | Nothing on the page is fixed or sticky. |
| 2.5.8 Target size | fail | The links in 'The graph as a list' are 18 px tall and 23 px apart (finding). Everything else is 24 px or more, or far enough apart (table links are 21 px tall in rows about 50 px apart), or a link inside a sentence. |
| 1.4.13 Content on hover or focus | fail | The home chart's pop-up label does not go away on Esc (finding). It stays while pointed at and the pointer can rest on it. |
| 2.2.2 Pause, stop, hide | pass | The pictures settle in about one second and the chart's bars rise once; neither repeats, and both are off under reduced motion (checked). The graph's spin has a Pause button, as before. |
| 3.2.2 On input | pass | Filters apply only on the Show or Search button; no field navigates on change. |
| 3.3.2 Labels or instructions | pass | Filter fields have visible labels. The home search box has a hidden label, a placeholder and a visible Search button beside it, unchanged from the deployed page. |
| 4.1.2 Name, role, value | pass | Native links, buttons, fields and details only; the menu marks the current page with aria-current. axe found no name or role failure. |
| 4.1.3 Status messages | pass | Counts are part of a newly loaded page, not updated in place. The graph's line of text repeats the name the focused link already announces. |
| 1.2.2 Captions | n/a | The explorer's own pages play no audio or video. |
| 1.2.3 / 1.2.5 Audio description | n/a | No video on the explorer's own pages. |
| 1.4.2 Audio control | n/a | Nothing plays sound. |
| 1.3.3 Sensory characteristics | pass | 'Red bars are 2025 and later' is backed by the year under each bar, the labelled line and the table; 'see the chart below' names the chart by its heading. |
| 1.3.4 Orientation | pass | No orientation lock; the layout follows the width. |
| 1.3.5 Identify input purpose | n/a | No field asks for the visitor's own details. |
| 1.4.5 Images of text | pass | The three pictures show archived pages, as scans of archived documents do; their link text and dates are real text. All other text is text. |
| 2.1.4 Character key shortcuts | n/a | No single-key shortcuts. |
| 2.2.1 Timing adjustable | n/a | No time limits. |
| 2.3.1 Three flashes or below threshold | pass | Nothing flashes. |
| 2.4.2 Page titled | pass | Each page has its own title ('Folder / · USIP.org, Rebuilt', 'peace · Search · USIP.org, Rebuilt'). |
| 2.4.5 Multiple ways | pass | Menu, search, the browse lists, the folder tree and the rebuilt site all reach the pages. |
| 2.5.1 Pointer gestures | n/a | Nothing needs a path or multipoint gesture. |
| 2.5.2 Pointer cancellation | pass | Links and buttons act on release. |
| 2.5.3 Label in name | pass | Picture links' names end with their visible words ('Browse the site as it was Before Jan 20, 2025'); the hidden words come first, so the visible text is contained but does not start the name. Other controls' names are their visible text. |
| 2.5.4 Motion actuation | n/a | Nothing responds to device motion. |
| 2.5.7 Dragging movements | n/a | Nothing is dragged. |
| 3.1.2 Language of parts | pass | The explorer's own text is English; saved pages keep their own markup. |
| 3.2.1 On focus | pass | Focus changes nothing but the focus style and, in the graph, the line of text. |
| 3.2.3 Consistent navigation | pass | The same menu in the same order on every page. |
| 3.2.4 Consistent identification | pass | Groups carry the same names on Home, Browse, the tree and History. |
| 3.2.6 Consistent help | pass | 'Feedback? Email us' is in the footer of every page. |
| 3.3.1 Error identification | pass | An unknown address gets a page that says so in text; a failed search says so in text. |
| 3.3.3 Error suggestion | pass | The not-found page points to Browse and Search, unchanged. |
| 3.3.4 Error prevention (legal, financial, data) | n/a | Read-only explorer. |
| 3.3.7 Redundant entry | n/a | No multi-step process. |
| 3.3.8 Accessible authentication (minimum) | n/a | No sign-in. |

</details>

<details><summary>Cleared on review (8)</summary>

| Id | Item | Where | Why cleared |
|---|---|---|---|
| `A-6c64c1` | Elements must meet minimum color contrast ratio thresholds | `/ color-contrast` | Measured: the band behind this text is a top-to-bottom gradient from rgb(23,80,111) to rgb(8,29,43) with a 12% light-blue glow over it; the lightest it can be is rgb(35,93,125). Against that, the small-caps line (rgb(236,214,146)) is 4.96:1, the paragraphs (rgb(211,224,232)) 5.30:1 and the white hea |
| `A-cae34d` | Elements must meet minimum color contrast ratio thresholds (dark mode) | `/ color-contrast (dark mode)` | Measured: the band behind this text is a top-to-bottom gradient from rgb(23,80,111) to rgb(8,29,43) with a 12% light-blue glow over it; the lightest it can be is rgb(35,93,125). Against that, the small-caps line (rgb(236,214,146)) is 4.96:1, the paragraphs (rgb(211,224,232)) 5.30:1 and the white hea |
| `A-a61f2f` | Elements must meet minimum color contrast ratio thresholds | `/tree/ color-contrast` | Measured in the browser: graph labels are rgb(29,53,69) on the white graph box, 12.75:1; the connecting lines are 5.69:1 and the group colours 3.77:1 or more. |
| `A-82d219` | Elements must meet minimum color contrast ratio thresholds (dark mode) | `/tree/ color-contrast (dark mode)` | Measured in the browser in dark mode: graph labels are rgb(237,243,247) on rgb(16,36,51), 14.19:1; the connecting lines are 7.07:1 and the group colours 3.32:1 or more. |
| `A-836a59` | Elements must meet minimum color contrast ratio thresholds | `/tree/publications color-contrast` | Measured in the browser: graph labels are rgb(29,53,69) on the white graph box, 12.75:1; the connecting lines are 5.69:1 and the group colours 3.77:1 or more. |
| `A-591866` | Elements must meet minimum color contrast ratio thresholds (dark mode) | `/tree/publications color-contrast (dark mode)` | Measured in the browser in dark mode: graph labels are rgb(237,243,247) on rgb(16,36,51), 14.19:1; the connecting lines are 7.07:1 and the group colours 3.32:1 or more. |
| `A-d49e87` | Elements must meet minimum color contrast ratio thresholds | `/history/publications/item-1 color-contrast` | The label is #14233a text on its own solid gold background (#cfb364), 7.7:1, in light and dark mode; nothing covers the text (looked at in both modes). |
| `A-b1ed5a` | Elements must meet minimum color contrast ratio thresholds (dark mode) | `/history/publications/item-1 color-contrast (dark mode)` | The label is #14233a text on its own solid gold background (#cfb364), 7.7:1, in light and dark mode; nothing covers the text (looked at in both modes). |

</details>

## Advisory (58)

Optional. These items never block a pass.

| Id | Check | Item | Where | Reference | Suggestion |
|---|---|---|---|---|---|
| `V-4faf2f` | validity | Multiple imports on one line | `app/app.py:7` |  | Split imports |
| `V-0c5dde` | validity | `json` imported but unused | `app/app.py:7` |  | Remove unused import: `json` |
| `V-e4b794` | validity | Multiple statements on one line (semicolon) | `app/app.py:330` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-b097cf` | validity | Multiple statements on one line (semicolon) | `app/app.py:338` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-0cb570` | validity | Multiple statements on one line (semicolon) | `app/app.py:366` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-633611` | validity | Do not assign a `lambda` expression, use a `def` | `app/app.py:374` |  | Rewrite `snip` as a `def` |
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
| `V-f7bdf1` | validity | Multiple imports on one line | `tools/make_home_shots.py:11` |  | Split imports |
| `V-aec1b1` | validity | Multiple imports on one line | `tools/sync.py:10` |  | Split imports |
| `V-8eb545` | validity | Ambiguous variable name: `l` | `tools/sync.py:29` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-beee46` | validity | Multiple imports on one line | `tools/warm_assets.py:7` |  | Split imports |
| `V-71b6d7` | validity | Multiple imports on one line | `tools/wbpeek.py:4` |  | Split imports |
| `V-73c2eb` | validity | Multiple statements on one line (semicolon) | `tools/wbpeek.py:10` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-294f97` | validity | Multiple statements on one line (semicolon) | `tools/wbpeek.py:12` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-0465a8` | validity | Multiple statements on one line (colon) | `tools/wbpeek.py:13` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `S-aaf0ac` | security | Use of assert detected. The enclosed code will be removed when compiling to optimised byte code. | `app/app.py:226` | A07:2025 · ASVS V13 | See https://bandit.readthedocs.io/en/1.9.4/plugins/b101_assert_used.html. If the flagged input can never come from outside (say why in the review), clear it. |
| `S-99faeb` | security | Try, Except, Pass detected. | `tools/copy.py:129` |  | See https://bandit.readthedocs.io/en/1.9.4/plugins/b110_try_except_pass.html. If the flagged input can never come from outside (say why in the review), clear it. |
| `S-42a361` | security | Consider possible security implications associated with the subprocess module. | `tools/index.py:13` |  | See https://bandit.readthedocs.io/en/1.9.4/blacklists/blacklist_imports.html#b404-import-subprocess. If the flagged input can never come from outside (say why in the review), clear it. |
| `S-7aa6a0` | security | subprocess call - check for execution of untrusted input. | `tools/index.py:47` | A05:2025 · ASVS V1 | See https://bandit.readthedocs.io/en/1.9.4/plugins/b603_subprocess_without_shell_equals_true.html. If the flagged input can never come from outside (say why in the review), clear it. |
| `S-ae9905` | security | Try, Except, Pass detected. | `tools/live.py:58` |  | See https://bandit.readthedocs.io/en/1.9.4/plugins/b110_try_except_pass.html. If the flagged input can never come from outside (say why in the review), clear it. |
| `S-f45e3f` | security | Standard pseudo-random generators are not suitable for security/cryptographic purposes. | `tools/live.py:208` |  | See https://bandit.readthedocs.io/en/1.9.4/blacklists/blacklist_calls.html#b311-random. If the flagged input can never come from outside (say why in the review), clear it. |
| `S-aa85e6` | security | Consider possible security implications associated with the subprocess module. | `tools/make_home_shots.py:11` |  | See https://bandit.readthedocs.io/en/1.9.4/blacklists/blacklist_imports.html#b404-import-subprocess. If the flagged input can never come from outside (say why in the review), clear it. |
| `S-52236f` | security | subprocess call - check for execution of untrusted input. | `tools/make_home_shots.py:24` | A05:2025 · ASVS V1 | See https://bandit.readthedocs.io/en/1.9.4/plugins/b603_subprocess_without_shell_equals_true.html. If the flagged input can never come from outside (say why in the review), clear it. |
| `S-c8f77d` | security | 2 requirement(s) without an exact version in requirements.txt | `requirements.txt` | A03:2025 · ASVS V15 | Pin each to the version tested (name==1.2.3), for example from `pip freeze`, so the audit and the deployment install the same thing. |
| `S-00994e` | security | No content-security-policy header | `https://wayback-labs.sf.archive.org/usip/` | A02:2025 · ASVS V3 | Set it; it limits the damage of any XSS that gets through; a <meta http-equiv> CSP works on static hosts. |
| `S-36c938` | security | Page contacts a third party: fonts.googleapis.com | `/` | ASVS V3 | Every visitor's IP address and the page they are on go to this host. Serve the file from the explorer itself (fonts and libraries can be vendored), or keep it and say so in the review. |
| `S-21f485` | security | Page contacts a third party: fonts.gstatic.com | `/` | ASVS V3 | Every visitor's IP address and the page they are on go to this host. Serve the file from the explorer itself (fonts and libraries can be vendored), or keep it and say so in the review. |
| `S-5da5bb` | security | Page contacts a third party: fonts.googleapis.com | `/browse` | ASVS V3 | Every visitor's IP address and the page they are on go to this host. Serve the file from the explorer itself (fonts and libraries can be vendored), or keep it and say so in the review. |
| `S-a12a6c` | security | Page contacts a third party: fonts.gstatic.com | `/browse` | ASVS V3 | Every visitor's IP address and the page they are on go to this host. Serve the file from the explorer itself (fonts and libraries can be vendored), or keep it and say so in the review. |
| `S-78165d` | security | Page contacts a third party: fonts.googleapis.com | `/search` | ASVS V3 | Every visitor's IP address and the page they are on go to this host. Serve the file from the explorer itself (fonts and libraries can be vendored), or keep it and say so in the review. |
| `S-b75f12` | security | Page contacts a third party: fonts.gstatic.com | `/search` | ASVS V3 | Every visitor's IP address and the page they are on go to this host. Serve the file from the explorer itself (fonts and libraries can be vendored), or keep it and say so in the review. |
| `S-e57265` | security | Page contacts a third party: fonts.googleapis.com | `/tree/` | ASVS V3 | Every visitor's IP address and the page they are on go to this host. Serve the file from the explorer itself (fonts and libraries can be vendored), or keep it and say so in the review. |
| `S-d049b4` | security | Page contacts a third party: fonts.gstatic.com | `/tree/` | ASVS V3 | Every visitor's IP address and the page they are on go to this host. Serve the file from the explorer itself (fonts and libraries can be vendored), or keep it and say so in the review. |
| `S-c52c6b` | security | Page contacts a third party: fonts.googleapis.com | `/tree/publications` | ASVS V3 | Every visitor's IP address and the page they are on go to this host. Serve the file from the explorer itself (fonts and libraries can be vendored), or keep it and say so in the review. |
| `S-92b64a` | security | Page contacts a third party: fonts.gstatic.com | `/tree/publications` | ASVS V3 | Every visitor's IP address and the page they are on go to this host. Serve the file from the explorer itself (fonts and libraries can be vendored), or keep it and say so in the review. |
| `S-46c646` | security | Page contacts a third party: fonts.googleapis.com | `/tree/node` | ASVS V3 | Every visitor's IP address and the page they are on go to this host. Serve the file from the explorer itself (fonts and libraries can be vendored), or keep it and say so in the review. |
| `S-b49bc0` | security | Page contacts a third party: fonts.gstatic.com | `/tree/node` | ASVS V3 | Every visitor's IP address and the page they are on go to this host. Serve the file from the explorer itself (fonts and libraries can be vendored), or keep it and say so in the review. |
| `S-81de30` | security | Page contacts a third party: fonts.googleapis.com | `/about` | ASVS V3 | Every visitor's IP address and the page they are on go to this host. Serve the file from the explorer itself (fonts and libraries can be vendored), or keep it and say so in the review. |
| `S-094b89` | security | Page contacts a third party: fonts.gstatic.com | `/about` | ASVS V3 | Every visitor's IP address and the page they are on go to this host. Serve the file from the explorer itself (fonts and libraries can be vendored), or keep it and say so in the review. |
| `S-077f70` | security | Page contacts a third party: fonts.googleapis.com | `/history/publications/item-1` | ASVS V3 | Every visitor's IP address and the page they are on go to this host. Serve the file from the explorer itself (fonts and libraries can be vendored), or keep it and say so in the review. |
| `S-5fa1d0` | security | Page contacts a third party: fonts.gstatic.com | `/history/publications/item-1` | ASVS V3 | Every visitor's IP address and the page they are on go to this host. Serve the file from the explorer itself (fonts and libraries can be vendored), or keep it and say so in the review. |
| `A-a7bbed` | accessibility | At 320 px wide, table words break in the middle and the chart's year labels stack | `app/static/style.css:285, 327, 336 and 340` | WCAG 1.4.10 | Use `overflow-wrap:break-word` for td and th (a column then keeps whole words; a table that cannot fit scrolls inside its own box, which data tables may do), and give `.years span` `white-space:nowrap` with every fourth label shown below 400 px. |

<!-- explorer-checks:state {"passing": false, "date": "2026-12-29", "commit": "ad096ad5e569e4f02d60bdedc7a4786f8a8bd36d", "open": ["A-05a434", "A-46d3a5", "A-ecc38f", "S-29d206"], "titles": {"A-ecc38f": "Page scrolls sideways at 320 px wide", "A-46d3a5": "The chart's pop-up label on the home page cannot be dismissed with Esc", "A-05a434": "Links in 'The graph as a list' are 18 px tall and 23 px apart", "S-29d206": "Every page now loads its fonts from Google"}} -->
