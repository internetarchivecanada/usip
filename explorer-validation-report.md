# Explorer validation report: USIP.org, Rebuilt

Live: https://wayback-labs.sf.archive.org/usip/ · Repository: internetarchivecanada/usip · Commit d872ef7 · 2026-12-24
Checker: explorer-checks skill 2026.11.30.1, axe-core 4.14.1, html5lib, ruff, bandit, pip-audit, headless Chromium.
Pages: home, tree/, tree/publications, tree/node, about, browse, search, history/about, site/, site/about, site/experts (local server, made-up sample data).

This run covers the radial tree graphs and their spin, with the accessibility fixes, as deployed at 7a64066.

| Category | Must fix | Issues filed |
|---|---:|---|
| Accessibility | 0 | none |
| Security | 0 | none |
| Code validity | 0 | none |
| Best practices: missing element | not checked (design checker not run) | |

## Fixed during this run (deployed at 7a64066)

- WCAG 2.4.4: graph entries have their own full names; their group counts, missing before, are now included.
- WCAG 1.4.11: darker connecting lines and focus ring.
- WCAG 1.4.1: the selected entry is written out above the graph, and the graph is also given as a list.
- WCAG 1.4.4: the graph is kept at full size, so zoom enlarges its text.
- WCAG 2.5.3: a shortened label now starts the entry's name.

## Looked at, not failing
Security: the SQL, Markup, file-mode, URL-open and innerHTML warnings were cleared again (that code is unchanged apart from line numbers); the new graph code writes no markup from data. Code validity: only style advisories. Spin: pauses by button, on pointer and focus, and under reduced motion; labels stay upright.

## Not decided, for the owners
Graph entries are closer together than 24 px (WCAG 2.5.8). Treated as the essential-presentation exception.

## Could not check
Real data (sample data only), screen readers, a full manual tab-through, zoom by eye (1.4.4 is calculated), the studio's Caddy configuration.

## Page note
The footer note is dated December 24, 2026 (WCAG 2.2 AA), and the checks were re-run with it in place.
