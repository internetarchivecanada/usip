# Explorer validation report: USIP.org, Rebuilt

Live: https://wayback-labs.sf.archive.org/usip/ · Repository: internetarchivecanada/usip · Commit dfe016f · 2026-12-04
Pages: explorer home, /site/, /site/about/leadership, /site/no-such-page, search, About, a history page.

| Category | Must fix | Issues filed |
|---|---:|---|
| Accessibility | 5 | none filed |
| Security | 2 | none filed |
| Code validity | 9 | none filed |
| Best practices: missing element | not checked (design checker not run) | |

## Findings that are ours to fix
- Security: menu addresses in `site.js` are not limited to http(s)/site paths (defence in depth; CSP already blocks script). Fix in `inSite()`.
- Code validity: the CSP on `/site/` pages blocks the studio's own page-view script (3 console errors per page). Fix: allow its hash and `connect-src 'self'`, after confirming with Mike McCabe that the snippet is stable.
- Accessibility: slide-navigation links of the saved home page have no name (fix in `site.js`); the old site's links and the slider buttons show no focus (one CSS rule in the bar).

## Findings that belong to the saved pages
- Links inside text rely on colour alone (2.81:1), skip link with tabindex 1, landmark and heading-order notes: these are the old site's code, shown as saved. Fixing them means changing the copies' look; an owner decision.
- `/site/no-such-page` answers 404 on purpose (the notice page). The checker reports it as a failed request.

## Looked at, not failing
Eight SQL warnings, two Markup warnings and two URL-open warnings were traced and cleared (bound parameters; escape-first; offline tools). Banner contrast was calculated by hand. Keyboard: the bar opens with Enter, focus is visible, Escape closes menus.

## Could not check
Hosts and the studio's Caddy configuration; the saved pages' own content beyond what axe reports; screen-reader testing.
