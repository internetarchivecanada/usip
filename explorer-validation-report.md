# Explorer validation report: USIP.org, Rebuilt

Live: https://wayback-labs.sf.archive.org/usip/ · Repository: internetarchivecanada/usip · Commit f7fb845 on `redesign/home-page` (not deployed) · 2026-12-29
Checker: explorer-checks skill 2026.11.30.1, axe-core 4.14.1, html5lib, ruff, bandit, pip-audit, headless Chromium.
Pages: home, browse (three lists), search, tree/, tree/publications, tree/node, about, history/publications/item-1, site/, site/?v=after (local server, made-up sample data with the real headline numbers).

This run covers the redesigned home page and the new look of every other page. It is **passing**: all three checks, with nothing open. The full report is `security-accessibility-checks.md`.

| Category | Must fix | Issues filed |
|---|---:|---|
| Accessibility | 0 | none |
| Security | 0 | none |
| Code validity | 0 | none |
| Best practices: missing element | not checked (design checker not run) | |

## Fixed during this run

The first run on this branch (commit ad096ad) found four items to fix and one advisory. Each has its own commit, so any one can be undone with `git revert`.

| What was wrong | Category | Fix | Commit |
|---|---|---|---|
| Every page loaded its fonts from Google, so each visitor's browser told Google it was reading this site. New with the redesign. | Security (visitor privacy; ASVS V3) | The six font files are in `app/static/fonts/` with their licence texts, declared in `style.css`; the links to Google are gone. | 5f90dc4 |
| Search scrolled sideways by 4 px at 320 px wide. | Accessibility (WCAG 1.4.10) | The Words box is 18rem wide and never wider than its panel. | 00277bb |
| The label shown over a bar of the home chart did not go away on Esc, and the pointer could not rest on it. New with the redesign. | Accessibility (WCAG 1.4.13) | The label joins its bar, and Esc puts it away until the pointer leaves that bar. | 00277bb |
| Links in "The graph as a list" were 18 px tall and 23 px apart. The deployed site has the same fault (16 px tall, 22 px apart). | Accessibility (WCAG 2.5.8) | 3 px of padding on each row; the links are 29 px apart. | 00277bb |
| At 320 px, words in tables broke in the middle and the chart's year labels stacked. Advisory. | Accessibility (WCAG 1.4.10) | Cells break between words, tables are set tighter below 400 px so each fits, and every fourth year label is shown. | 00277bb, b11866c |
| Two imports on one line in the new `tools/make_home_shots.py`. Advisory. | Code validity | One import per line. | bbbaf17 |

## Looked at, not failing

Security: the 20 SQL, Markup, file-mode, URL-open and innerHTML warnings were read again at this commit and cleared; that code is unchanged from December 24 apart from line numbers. The new home page code takes nothing from the request, and every value it writes into a style attribute is a number worked out on the server. `home.js` writes no markup. No secrets, no known vulnerable dependency, and no request to another host from the explorer's own pages.

Accessibility: axe-core found no failure on any page in light or dark mode. Text on the gradient band was measured at 4.96:1 at worst; chart bars, hatching, dashed lines and outlined buttons are 3:1 or more in both modes. Home, Browse and the folder tree were tabbed through: order follows the page and the focus ring shows on light and dark backgrounds. Home and History were looked at at 200% zoom and at 320 px; six pages were tested with the text-spacing settings of 1.4.12. Motion (the pictures settling, the bars rising) runs once for about a second and is off under reduced motion.

Code validity: only style advisories from ruff, all in files the redesign did not write. Every page returned the expected status and loaded without script errors.

## Not decided, for the owners

- Graph entries are closer together than 24 px (WCAG 2.5.8), treated as before as essential to the drawing.
- Two older advisories are unchanged: `requirements.txt` names flask and waitress without exact versions, and the explorer's own pages send no content-security-policy header.

## Could not check

- Real data: the server's databases are not on this machine. Titles, dates and the saved pages were stand-ins. Tables with longer real text may still need to scroll in their own box at 320 px.
- The rebuilt site's own pages (`/site/`): only a stand-in page was served, so the old site's menus and the archive bar were not exercised. Their code is unchanged from the commit that passed on December 24.
- Search results (no search index in the sample data) and the compare page.
- Screen readers; the studio's Caddy configuration and the host it runs on.

## Page note

The footer statement is back, dated December 29, 2026 (WCAG 2.2 AA, with 2.1 AA and 2.0 AA), after the last-updated line in `app/templates/base.html` (commit f7fb845). The checks were re-run with it in place and pass. It says nothing about security or code validity.
