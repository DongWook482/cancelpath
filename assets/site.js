/* CancelPath - progressive enhancement only. Every page works without this file. */
(function () {
  'use strict';

  var doc = document;
  var reduceMotion = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  function each(list, fn) {
    Array.prototype.forEach.call(list, fn);
  }

  /* ---------- Mobile navigation ---------- */
  (function initNav() {
    var toggle = doc.querySelector('.nav-toggle');
    var nav = doc.getElementById('site-nav');
    if (!toggle || !nav) return;
    var mq = window.matchMedia ? window.matchMedia('(min-width: 820px)') : null;

    function setOpen(open, restoreFocus) {
      toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
      toggle.setAttribute('aria-label', open ? 'Close menu' : 'Open menu');
      nav.classList.toggle('is-open', open);
      if (!open && restoreFocus) toggle.focus();
    }

    toggle.addEventListener('click', function () {
      setOpen(toggle.getAttribute('aria-expanded') !== 'true');
    });
    doc.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && toggle.getAttribute('aria-expanded') === 'true') setOpen(false, true);
    });
    doc.addEventListener('click', function (e) {
      if (toggle.getAttribute('aria-expanded') !== 'true') return;
      if (!nav.contains(e.target) && !toggle.contains(e.target)) setOpen(false, false);
    });
    nav.addEventListener('click', function (e) {
      if (e.target.closest && e.target.closest('a')) setOpen(false, false);
    });
    if (mq) {
      var onChange = function (e) { if (e.matches) setOpen(false, false); };
      if (mq.addEventListener) mq.addEventListener('change', onChange);
      else if (mq.addListener) mq.addListener(onChange);
    }
  })();

  /* ---------- Home: search + category filter ---------- */
  (function initFilter() {
    var input = doc.getElementById('filterInput');
    var grid = doc.getElementById('guidesGrid');
    if (!input || !grid) return;

    var cards = Array.prototype.slice.call(grid.querySelectorAll('.guide-card'));
    var chips = Array.prototype.slice.call(doc.querySelectorAll('.chips [data-cat]'));
    var countEl = doc.getElementById('guideCount');
    var emptyEl = doc.getElementById('emptyState');
    var total = cards.length;
    var state = { q: '', cat: 'all' };

    function label(n) {
      return n + (n === 1 ? ' guide' : ' guides');
    }

    function apply() {
      var terms = state.q.toLowerCase().split(/\s+/).filter(Boolean);
      var shown = 0;
      cards.forEach(function (card) {
        var hay = card.getAttribute('data-search') || '';
        var matchesText = terms.every(function (t) { return hay.indexOf(t) !== -1; });
        var matchesCat = state.cat === 'all' || card.getAttribute('data-cat') === state.cat;
        var show = matchesText && matchesCat;
        card.hidden = !show;
        if (show) shown += 1;
      });
      if (countEl) {
        countEl.textContent = shown === total ? label(total) : shown + ' of ' + label(total);
      }
      if (emptyEl) emptyEl.hidden = shown !== 0;
    }

    function setCategory(cat) {
      state.cat = cat;
      chips.forEach(function (chip) {
        var on = chip.getAttribute('data-cat') === cat;
        chip.classList.toggle('is-active', on);
        chip.setAttribute('aria-pressed', on ? 'true' : 'false');
      });
      apply();
    }

    // Upgrade the category links into filter toggles; without JS they stay plain links.
    chips.forEach(function (chip) {
      chip.setAttribute('role', 'button');
      chip.setAttribute('aria-pressed', chip.classList.contains('is-active') ? 'true' : 'false');
      chip.addEventListener('click', function (e) {
        if (e.metaKey || e.ctrlKey || e.shiftKey || e.altKey || e.button > 0) return;
        e.preventDefault();
        setCategory(chip.getAttribute('data-cat') || 'all');
      });
    });

    input.addEventListener('input', function () {
      state.q = input.value;
      apply();
    });

    var form = input.form;
    if (form) {
      form.addEventListener('submit', function (e) {
        e.preventDefault();
        var target = doc.getElementById('guides');
        if (target && target.scrollIntoView) {
          target.scrollIntoView({ behavior: reduceMotion ? 'auto' : 'smooth', block: 'start' });
        }
      });
    }

    var initial = '';
    try {
      initial = new URLSearchParams(window.location.search).get('q') || '';
    } catch (err) {
      initial = '';
    }
    if (initial) {
      input.value = initial;
      state.q = initial;
    }
    apply();
  })();

  /* ---------- Copy buttons on code blocks ---------- */
  (function initCopy() {
    var blocks = doc.querySelectorAll('.code-block');
    if (!blocks.length) return;

    var svgOpen = '<svg class="icon" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" ' +
      'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">';
    var iconCopy = svgOpen +
      '<rect x="9" y="9" width="13" height="13" rx="2" ry="2"/>' +
      '<path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/></svg>';
    var iconCheck = svgOpen + '<polyline points="20 6 9 17 4 12"/></svg>';

    function fallbackCopy(text) {
      var ta = doc.createElement('textarea');
      ta.value = text;
      ta.setAttribute('readonly', '');
      ta.style.position = 'fixed';
      ta.style.top = '-1000px';
      doc.body.appendChild(ta);
      ta.select();
      var ok = false;
      try { ok = doc.execCommand('copy'); } catch (err) { ok = false; }
      doc.body.removeChild(ta);
      return ok;
    }

    function copyText(text) {
      if (navigator.clipboard && navigator.clipboard.writeText) {
        return navigator.clipboard.writeText(text).then(function () { return true; }, function () { return fallbackCopy(text); });
      }
      return Promise.resolve(fallbackCopy(text));
    }

    each(blocks, function (block) {
      var pre = block.querySelector('pre');
      if (!pre) return;
      var btn = doc.createElement('button');
      btn.type = 'button';
      btn.className = 'copy-btn';
      btn.setAttribute('aria-label', 'Copy code to clipboard');
      btn.innerHTML = iconCopy + '<span>Copy</span>';
      var timer = null;

      btn.addEventListener('click', function () {
        copyText(pre.innerText.replace(/\n$/, '')).then(function (ok) {
          btn.classList.toggle('is-copied', ok);
          btn.innerHTML = (ok ? iconCheck : iconCopy) + '<span>' + (ok ? 'Copied' : 'Press Ctrl+C') + '</span>';
          window.clearTimeout(timer);
          timer = window.setTimeout(function () {
            btn.classList.remove('is-copied');
            btn.innerHTML = iconCopy + '<span>Copy</span>';
          }, 2000);
        });
      });

      block.classList.add('has-copy');
      block.appendChild(btn);
    });
  })();

  /* ---------- Table of contents: highlight the section being read ---------- */
  (function initToc() {
    var links = Array.prototype.slice.call(doc.querySelectorAll('.toc a[href^="#"]'));
    if (!links.length) return;

    var byId = {};
    links.forEach(function (a) {
      var id = decodeURIComponent(a.getAttribute('href').slice(1));
      (byId[id] = byId[id] || []).push(a);
    });
    var headings = Object.keys(byId)
      .map(function (id) { return doc.getElementById(id); })
      .filter(Boolean);
    if (!headings.length) return;

    var LINE = 100; // px from the viewport top; just below the sticky header
    var activeId = null;

    function setActive(id) {
      if (id === activeId) return;
      activeId = id;
      links.forEach(function (a) {
        var on = decodeURIComponent(a.getAttribute('href').slice(1)) === id;
        a.classList.toggle('is-active', on);
        if (on) a.setAttribute('aria-current', 'true');
        else a.removeAttribute('aria-current');
      });
    }

    function update() {
      var current = null;
      headings.forEach(function (h) {
        if (h.getBoundingClientRect().top <= LINE) current = h.id;
      });
      setActive(current);
    }

    if ('IntersectionObserver' in window) {
      // The observed root starts at the header line, so the callback fires whenever a heading crosses it.
      var io = new IntersectionObserver(function () { update(); }, { rootMargin: '-' + LINE + 'px 0px 0px 0px', threshold: 0 });
      headings.forEach(function (h) { io.observe(h); });
    }

    // Jump scrolls (anchor clicks, back/forward, Home/End) can skip observer callbacks, so also
    // re-evaluate by position, at most once per animation frame.
    var ticking = false;
    function onScroll() {
      if (ticking) return;
      ticking = true;
      var raf = window.requestAnimationFrame || function (fn) { return window.setTimeout(fn, 16); };
      raf(function () {
        ticking = false;
        update();
      });
    }
    window.addEventListener('scroll', onScroll, { passive: true });
    window.addEventListener('resize', onScroll);
    update();
  })();
})();
