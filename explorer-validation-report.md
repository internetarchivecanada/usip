# Explorer validation report: USIP.org, Rebuilt

Live: https://wayback-labs.sf.archive.org/usip/ · Repository: internetarchivecanada/usip · Commit 41b6f63 · 2026-12-04
Pages: explorer home, /site/, /site/about, /site/experts (the deliberate 404 notice page was tested by hand).

| Category | Must fix | Issues filed |
|---|---:|---|
| Accessibility | 0 | none |
| Security | 0 | none |
| Code validity | 0 | none |
| Best practices: missing element | not checked (design checker not run) | |

## Fixed
- Security: `inSite()` returns only a site path, an http(s) address or `#`.
- Code validity: the content-security policy allows the studio's page-view script by hash and `connect-src 'self'`; saved video frames are a plain link to the video (no replayed tracker frame).
- Accessibility: slide-dot links are named; every link, button and field on saved pages has a visible focus ring; links inside text on saved pages are underlined (WCAG 1.4.1); a list item with `role="presentation"` in the saved pager no longer breaks the list (WCAG 1.3.1).

Both of the last two are changes to how saved pages are shown, a small step from "as saved".

## Looked at, not failing
Eight SQL warnings, two Markup warnings and two URL-open warnings were traced and cleared (bound parameters; escape-first; offline tools). Banner contrast was calculated by hand. Keyboard: the bar opens with Enter, focus is visible, Escape closes menus.

## Could not check
Hosts and the studio's Caddy configuration; the saved pages' own content beyond what axe reports; screen-reader testing.

## Archive bar wording
The bar now says which copy is on screen, and separately, in the copy-switcher row, "This address today: on / not on the live site" with the date we last read it. The Before / After / Live switcher is always visible; the Live link is "Live site, as last read" with a note that it is our saved read, not the live web. A link back to the explorer home sits at the start of the copy-switcher row, and the Internet Archive logo links there too (placed beside the summary, not inside it, so no controls are nested). The re-run passed, including reflow at 320 px.

## Local copy of page styles and images
`/asset` serves our own copy of the stylesheets, images and fonts that saved pages load from the Wayback Machine (kept in `USIP_DATA/assets/`, filled in the background, warmed nightly). Only addresses the site signed itself (HMAC) are fetched, only from web.archive.org, only css, image and font types up to 8 MB. Security checklist items about fetches, writes and limits are now answered "pass" instead of "n/a"; the re-run passed. After the first deploy the warm-up showed the service (a different user) could not write to the cache folder or read the shared signing key; the fix (commit 41b6f63) makes the folder and key group-readable, reads one shared key, and records every fetch error. Bandit's file-mode warnings (B103) were reviewed and cleared: group-writable, not world-writable, only public Wayback material.

## Page note
The accessibility note (WCAG 2.2 AA, checked 2026-12-05) is in the footer of every explorer page (`app/templates/base.html`), and the re-run passed with it in place. The saved pages under `/site/` carry the archive bar, not the note.
