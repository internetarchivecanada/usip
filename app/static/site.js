/* USIP.org, Rebuilt: the rebuilt site's own small script.
 *
 * The old site's scripts are never run on these pages (they would run on this site's address, and some call analytics and
 * advertising services). The old site hides some things until its scripts run: the hero slider, the menu that opens from the
 * hamburger button, and the search panel. This file brings those back with a few lines of its own. It reads the menu lists from
 * the data the old page carried (a JSON block), changes no addresses except to keep links inside the rebuilt site, and makes
 * no network requests. If it does not run, every page still reads and every ordinary link still works. */
(function () {
  'use strict';
  var d = document;
  var me = d.currentScript || d.querySelector('script[data-root]');
  var ROOT = (me && me.getAttribute('data-root')) || '';
  var ERA = (me && me.getAttribute('data-v')) || 'before';
  var ORIGIN = /^https?:\/\/(www\.)?usip\.org(?=[\/?#]|$)/i;

  function all(sel, ctx) { return Array.prototype.slice.call((ctx || d).querySelectorAll(sel)); }
  function one(sel, ctx) { return (ctx || d).querySelector(sel); }
  function hide(el) { el.style.display = 'none'; el.setAttribute('aria-hidden', 'true'); }
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }

  /* An old-site address, as an address inside the rebuilt site. */
  function inSite(u) {
    if (!u) return '#';
    u = String(u).replace(ORIGIN, '');
    if (/^https?:\/\//i.test(u)) return u;                             // another site
    if (u.charAt(0) !== '/' || u.charAt(1) === '/') return '#';        // anything else (javascript:, data:, //host) goes nowhere
    if (u.indexOf('?') >= 0) return 'https://web.archive.org/web/2025/https://www.usip.org' + u;
    var hash = '', i = u.indexOf('#');
    if (i >= 0) { hash = u.slice(i); u = u.slice(0, i); }
    return ROOT + u + (ERA !== 'before' ? '?v=' + ERA : '') + hash;
  }

  /* Menu lists the old page carried, for the second level of the hamburger menu. */
  function menuData() {
    var el = one('script[data-drupal-selector="drupal-settings-json"]');
    if (!el) return {};
    try {
      var m = JSON.parse(el.textContent).twig_mods.menus;
      return m['secondary-navigation'] || {};
    } catch (e) { return {}; }
  }

  /* ---- hero slider (Wallop): show one slide, previous and next buttons, no automatic movement ---- */
  all('.Wallop').forEach(function (w) {
    var items = all('.Wallop-item', w), at = 0;
    if (!items.length) return;
    var prev = one('.Wallop-buttonPrevious', w), next = one('.Wallop-buttonNext', w);
    function show(i) {
      at = (i + items.length) % items.length;
      items.forEach(function (it, k) {
        it.classList.toggle('Wallop-item--current', k === at);
        it.classList.remove('Wallop-item--hidePrevious');
        it.setAttribute('aria-hidden', k === at ? 'false' : 'true');
        all('a,button', it).forEach(function (a) { a.tabIndex = k === at ? 0 : -1; });
      });
    }
    if (prev) { prev.setAttribute('aria-label', 'Previous slide'); prev.setAttribute('type', 'button'); prev.addEventListener('click', function () { show(at - 1); }); }
    if (next) { next.setAttribute('aria-label', 'Next slide'); next.setAttribute('type', 'button'); next.addEventListener('click', function () { show(at + 1); }); }
    if (items.length < 2) { if (prev) hide(prev); if (next) hide(next); }
    show(0);
  });

  /* the old page's slide-dot links have no text; give each a name */
  all('a.item[data-slide]').forEach(function (a) {
    if (!a.textContent.trim() && !a.getAttribute('aria-label')) a.setAttribute('aria-label', 'Slide ' + (Number(a.getAttribute('data-slide')) + 1));
  });

  /* ---- the hamburger menu and the search panel ---- */
  var nav = one('#secondary-nav'), search = one('#site-search');
  var openNav = one('#open-secondary'), openSearch = one('#open-search');

  function overlay(el, opener, on) {
    if (!el) return;
    if (on) {
      var bar = d.getElementById('usip-site-bar');                      // keep the menu panel below the archive bar
      el.style.top = (bar ? Math.max(0, Math.round(bar.getBoundingClientRect().bottom)) : 0) + 'px';
      el.classList.add('-display');
      void el.offsetWidth;
      el.classList.add('-open');
      d.body.classList.add('-header-overlay');
      if (opener) opener.setAttribute('aria-expanded', 'true');
      var first = one('input[name="q"]', el) || one('a,button,input', el);   // the search box, or the first link of the menu
      if (first && first.focus) { try { first.focus({ preventScroll: true }); } catch (e) { first.focus(); } }
    } else {
      el.classList.remove('-open');
      el.classList.remove('-display');
      el.style.top = '';
      d.body.classList.remove('-header-overlay');
      if (opener) opener.setAttribute('aria-expanded', 'false');
    }
  }
  function isOpen(el) { return el && el.classList.contains('-display'); }

  if (nav && openNav) {
    openNav.setAttribute('role', 'button');
    openNav.setAttribute('aria-expanded', 'false');
    openNav.addEventListener('click', function (e) { e.preventDefault(); resetSecond(); overlay(nav, openNav, !isOpen(nav)); });
    all('#close-secondary, .close-secondary', nav).forEach(function (c) {
      c.setAttribute('role', 'button');
      c.addEventListener('click', function (e) { e.preventDefault(); overlay(nav, openNav, false); });
    });
  }
  if (search && openSearch) {
    openSearch.setAttribute('aria-expanded', 'false');
    openSearch.addEventListener('click', function (e) { e.preventDefault(); overlay(search, openSearch, !isOpen(search)); });
    all('#close-search', search).forEach(function (c) {
      c.setAttribute('type', 'button');
      c.addEventListener('click', function (e) { e.preventDefault(); overlay(search, openSearch, false); });
    });
  }
  d.addEventListener('keydown', function (e) {
    if (e.key !== 'Escape' && e.keyCode !== 27) return;
    if (isOpen(nav)) { overlay(nav, openNav, false); if (openNav) openNav.focus(); }
    if (isOpen(search)) { overlay(search, openSearch, false); if (openSearch) openSearch.focus(); }
  });

  /* ---- second level of the hamburger menu: About, Grants & Fellowships, Connect ---- */
  var secondary = nav && one('.secondary-nav__secondary', nav);
  var main = nav && one('.secondary-nav__main', nav);
  var placeholder = nav && one('.secondary-nav__placeholder', nav);
  var data = menuData(), timer = null;

  function resetSecond() {
    if (!secondary) return;
    secondary.innerHTML = '';
    if (main) main.classList.remove('-drawer-open');
    if (placeholder) placeholder.style.opacity = '1';
    all('.btn.-active', nav).forEach(function (b) { b.classList.remove('-active'); });
  }
  function openSecond(btn) {
    var key = btn.getAttribute('data-key'), item = data[key];
    if (!secondary || !item || !item.below || !item.below.length) return false;
    var rows = ['<a class="btn -link -back -mobile" href="#"><i class="arrow -left"></i>Back</a>',
                '<a class="btn -link -overview" href="' + esc(inSite(item.url)) + '">' + esc(item.title) + ' Overview</a>'];
    item.below.forEach(function (b) { rows.push('<a href="' + esc(inSite(b.url)) + '" class="btn -link">' + esc(b.title) + '</a>'); });
    secondary.innerHTML = '<div class="btn-stack">' + rows.join('') + '</div>';
    all('.btn.-active', nav).forEach(function (b) { b.classList.remove('-active'); });
    btn.classList.add('-active');
    if (main) main.classList.add('-drawer-open');
    if (placeholder) placeholder.style.opacity = '0';
    var back = one('.-back', secondary);
    if (back) back.addEventListener('click', function (e) { e.preventDefault(); resetSecond(); btn.focus(); });
    return true;
  }
  if (nav) {
    all('.btn[data-key]', nav).forEach(function (btn) {
      btn.addEventListener('click', function (e) {
        clearTimeout(timer);
        if (btn.classList.contains('-active')) return;               // a second click goes to the page
        if (openSecond(btn)) e.preventDefault();
      });
      btn.addEventListener('mouseenter', function () {
        clearTimeout(timer);
        timer = setTimeout(function () { if (!openSecond(btn)) resetSecond(); }, 250);
      });
    });
    if (secondary) secondary.addEventListener('mouseenter', function () { clearTimeout(timer); });
    nav.addEventListener('mousedown', function (e) { if (!e.target.closest('.secondary-nav__main, .secondary-nav__secondary')) resetSecond(); });
  }

  /* ---- forms: a search box submits to this site's search, which has only words to search for ---- */
  all('form').forEach(function (f) {
    var q = one('input[name="q"]', f);
    if (!q) return;
    all('.form-item, .js-form-item', f).forEach(function (x) { if (!x.contains(q)) hide(x); });   // the old filters do not apply here
    all('.adv-link').forEach(hide);
    all('#site-search h2, #site-search .view-empty').forEach(function (x) { if (/no contents/i.test(x.textContent)) hide(x); });
    all('input[type="submit"]', f).forEach(function (b) { b.value = 'Search'; });
    if (!one('.usip-search-note', f)) {
      var n = d.createElement('p');
      n.className = 'usip-search-note';
      n.textContent = 'This searches the words on the saved pages and PDFs held in this rebuilt copy.';
      (q.closest('.form-item, .js-form-item') || q).insertAdjacentElement('afterend', n);
    }
    f.addEventListener('submit', function (e) {
      if (!q.value.trim()) e.preventDefault();                       // nothing to search for
    });
  });

  /* ---- anything the old page hid until its scripts ran ---- */
  all('.accordion .accordion__header, .accordion__header').forEach(function (h) {
    h.addEventListener('click', function () { var a = h.closest('.accordion__item, .accordion'); if (a) a.classList.toggle('-open'); });
  });
})();
