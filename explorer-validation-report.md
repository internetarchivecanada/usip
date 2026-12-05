# Explorer validation report: USIP.org, Rebuilt

Live: https://wayback-labs.sf.archive.org/usip/ · Repository: internetarchivecanada/usip · Commit 2452530 · 2026-12-04
Pages: explorer home, /site/, /site/about, /site/experts (the deliberate 404 notice page was tested by hand).

| Category | Must fix | Issues filed |
|---|---:|---|
| Accessibility | 3 (two causes) | none filed |
| Security | 0 | none filed |
| Code validity | 0 | none filed |
| Best practices: missing element | not checked (design checker not run) | |

## Fixed (on main: 44c7aff, 2452530)
- Security: `inSite()` returns only a site path, an http(s) address or `#`.
- Code validity: the content-security policy allows the studio's page-view script by hash and `connect-src 'self'`; saved video frames are now a plain link to the video, so no Wayback-replayed tracker frame loads (the console errors and script error on `/site/about` are gone).
- Accessibility: slide-dot links are named; every link, button and field on saved pages has a visible focus ring.

## Still open (belong to the saved pages, shown as saved)
- Links inside text rely on colour alone (2.81:1), WCAG 1.4.1, on `/site/about` and `/site/experts`. Underlining them changes how saved pages look: an owner decision.
- A saved pager list on `/site/experts` has non-list children (WCAG 1.3.1), as the old site wrote it.

## Looked at, not failing
Eight SQL warnings, two Markup warnings and two URL-open warnings were traced and cleared (bound parameters; escape-first; offline tools). Banner contrast was calculated by hand. Keyboard: the bar opens with Enter, focus is visible, Escape closes menus.

## Could not check
Hosts and the studio's Caddy configuration; the saved pages' own content beyond what axe reports; screen-reader testing.
