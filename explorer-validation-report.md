# Explorer validation report: USIP.org, Rebuilt

Live: https://wayback-labs.sf.archive.org/usip/ · Repository: internetarchivecanada/usip · Commit ad096ad on `redesign/home-page` (not deployed) · 2026-12-29
Checker: explorer-checks skill 2026.11.30.1, axe-core 4.14.1, html5lib, ruff, bandit, pip-audit, headless Chromium.
Pages: home, browse (three lists), search, tree/, tree/publications, tree/node, about, history/publications/item-1, site/, site/?v=after (local server, made-up sample data with the real headline numbers).

This run covers the redesigned home page and the new look of every other page. It is **not passing**: four items must be fixed. The full report is `security-accessibility-checks.md`.

| Category | Must fix | Issues filed |
|---|---:|---|
| Accessibility | 3 | none |
| Security | 1 | none |
| Code validity | 0 | none |
| Best practices: missing element | not checked (design checker not run) | |

## Findings

| What | Category | Where | Issue |
|---|---|---|---|
| Search scrolls sideways by 4 px at 320 px wide: the Words box keeps a fixed 18rem minimum width inside the newly padded filter panel. | Accessibility (WCAG 1.4.10 Reflow) | `app/templates/search.html:7` | not filed |
| The pop-up label over a bar of the home page chart does not go away when Esc is pressed. New with the redesign. | Accessibility (WCAG 1.4.13 Content on hover or focus) | `app/static/style.css:280`, `app/static/home.js` | not filed |
| Links in "The graph as a list" are 18 px tall and 23 px apart, under the 24 px the standard asks for. The deployed site has the same fault (16 px tall, 22 px apart). | Accessibility (WCAG 2.5.8 Target size) | `app/templates/radial.html:29`, `app/static/style.css` | not filed |
| Every page now loads its fonts from Google, so each visitor's browser tells Google it is reading this site. New with the redesign. | Security (visitor privacy; ASVS V3) | `app/templates/base.html:8-10` | not filed |
| At 320 px wide, words in tables break in the middle and the chart's year labels stack one digit per line. Nothing is lost. The deployed stylesheet has the same table rule. | Accessibility, advisory (WCAG 1.4.10) | `app/static/style.css:285, 327, 336, 340` | not filed |

## Looked at, not failing

Security: the 20 SQL, Markup, file-mode, URL-open and innerHTML warnings were read again at this commit and cleared; that code is unchanged from December 24 apart from line numbers. The new home page code takes nothing from the request, and every value it writes into a style attribute is a number worked out on the server. `home.js` writes no markup. No secrets, no known vulnerable dependency.

Accessibility: axe-core found no failure on any page in light or dark mode. Text on the gradient band was measured at 4.96:1 at worst; chart bars, hatching, dashed lines and outlined buttons are 3:1 or more in both modes. Home, Browse and the folder tree were tabbed through: order follows the page and the focus ring shows on light and dark backgrounds. Home and History were looked at at 200% zoom, and Home, Browse and History with the text-spacing settings of 1.4.12 applied. Motion (the pictures settling, the bars rising) runs once for about a second and is off under reduced motion.

Code validity: only style advisories from ruff, one of them in the new `tools/make_home_shots.py`. Every page returned the expected status and loaded without script errors.

## Not decided, for the owners

- Fonts: serve them from the explorer (recommended), or keep Google Fonts and name it on the About page.
- The accessibility statement that was in the footer (dated December 24, 2026) is not on this branch. It can go back only after a run that passes.

## Could not check

- Real data: the server's databases are not on this machine. Titles, dates and the saved pages were stand-ins.
- The rebuilt site's own pages (`/site/`): only a stand-in page was served, so the old site's menus and the archive bar were not exercised. Their code is unchanged from the commit that passed on December 24.
- Search results (no search index in the sample data) and the compare page.
- Screen readers; the studio's Caddy configuration and the host it runs on.
