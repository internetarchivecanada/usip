# Explorer validation report: USIP.org, Rebuilt

Live: https://wayback-labs.sf.archive.org/usip/ · Repository: internetarchivecanada/usip · Commit 3b93710 · 2026-12-04
Pages: explorer home, /site/, /site/about, /site/experts (the deliberate 404 notice page was tested by hand).

| Category | Must fix | Issues filed |
|---|---:|---|
| Accessibility | 2 | none filed |
| Security | 0 | none filed |
| Code validity | 3 | none filed |
| Best practices: missing element | not checked (design checker not run) | |

## Fixed in this run (commit 3b93710)
- Security: `inSite()` in `site.js` now returns only a site path, an http(s) address or `#`.
- Code validity: the CSP on `/site/` allows the studio's page-view script by hash and `connect-src 'self'` (re-check if the studio changes that snippet).
- Accessibility: slide-dot links are named; every link, button and field on saved pages has a visible focus ring.

## Still open (belong to the saved pages, shown as saved)
- Accessibility: links inside text rely on colour alone (2.81:1), WCAG 1.4.1; saved pager list has non-list children (`/site/experts`), WCAG 1.3.1. Fixing them changes the copies' look or markup: an owner decision.
- Code validity (3): `/site/about` has a saved video embed; its Wayback-replayed frame logs two 404s (Google Tag Manager, Facebook pixel) and one script error. They happen on web.archive.org, not in this site's code. Option: replace saved video frames with a plain link.

## Looked at, not failing
Eight SQL warnings, two Markup warnings and two URL-open warnings were traced and cleared (bound parameters; escape-first; offline tools). Banner contrast was calculated by hand. Keyboard: the bar opens with Enter, focus is visible, Escape closes menus.

## Could not check
Hosts and the studio's Caddy configuration; the saved pages' own content beyond what axe reports; screen-reader testing.
