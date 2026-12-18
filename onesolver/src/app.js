/* OneSolver — interactions
   You imagine it. We build it. */
(function () {
  'use strict';
  var d = document, w = window;
  function $(s, c) { return (c || d).querySelector(s); }
  function $$(s, c) { return Array.prototype.slice.call((c || d).querySelectorAll(s)); }
  function safe(name, fn) { try { fn(); } catch (e) { if (w.console) console.warn('[OneSolver] ' + name + ' failed:', e); } }
  var reduceMotion = !!(w.matchMedia && w.matchMedia('(prefers-reduced-motion: reduce)').matches);
  var finePointer = !!(w.matchMedia && w.matchMedia('(pointer: fine)').matches);

  /* ---------- toast ---------- */
  var toastTimer = 0;
  function toast(msg) {
    var t = $('#toast'); if (!t) return;
    t.textContent = msg; t.classList.add('show');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { t.classList.remove('show'); }, 3400);
  }

  /* ---------- header + mobile menu ---------- */
  function initHeader() {
    var header = $('#header'), toggle = $('#navToggle'), menu = $('#mMenu'), ico = $('#navToggleIco');
    if (header) {
      var onScroll = function () { header.classList.toggle('scrolled', w.scrollY > 16); };
      onScroll(); w.addEventListener('scroll', onScroll, { passive: true });
    }
    if (!toggle || !menu) return;
    var closeTimer = 0;
    function setOpen(open) {
      clearTimeout(closeTimer);
      toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
      toggle.setAttribute('aria-label', open ? 'Close menu' : 'Open menu');
      if (ico) ico.setAttribute('href', open ? '#i-close' : '#i-menu');
      d.body.style.overflow = open ? 'hidden' : '';
      if (open) {
        menu.hidden = false; void menu.offsetWidth; menu.classList.add('open');
        $$('.m-link', menu).forEach(function (a, i) { a.style.transitionDelay = (70 + i * 45) + 'ms'; });
      } else {
        menu.classList.remove('open');
        closeTimer = setTimeout(function () { if (!menu.classList.contains('open')) menu.hidden = true; }, 320);
      }
    }
    toggle.addEventListener('click', function () { setOpen(menu.hidden); });
    menu.addEventListener('click', function (e) { if (e.target.closest('a')) setOpen(false); });
    d.addEventListener('keydown', function (e) { if (e.key === 'Escape' && !menu.hidden) { setOpen(false); toggle.focus(); } });
    w.addEventListener('resize', function () { if (w.innerWidth > 1180 && !menu.hidden) setOpen(false); });
  }

  /* ---------- placeholder links ---------- */
  function initDemoLinks() {
    d.addEventListener('click', function (e) {
      var a = e.target.closest('[data-demo]'); if (!a) return;
      e.preventDefault(); toast(a.getAttribute('data-demo'));
    });
  }

  /* ---------- scroll reveal ---------- */
  function initReveal() {
    $$('[data-stagger]').forEach(function (g) {
      $$('.reveal', g).forEach(function (el, i) { el.style.setProperty('--d', (i * 70) + 'ms'); });
    });
    var els = $$('.reveal');
    if (reduceMotion || !('IntersectionObserver' in w)) { els.forEach(function (el) { el.classList.add('in'); }); return; }
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) { if (en.isIntersecting) { en.target.classList.add('in'); io.unobserve(en.target); } });
    }, { rootMargin: '0px 0px -6% 0px', threshold: 0.06 });
    els.forEach(function (el) { io.observe(el); });
  }

  /* ---------- hero mockup: follows the pointer ---------- */
  function initHeroMock() {
    var el = $('#heroMock'); if (!el) return;
    if (reduceMotion || !finePointer) return;
    var tx = 0, ty = 0, cx = 0, cy = 0, raf = 0;
    function frame() {
      cx += (tx - cx) * 0.09; cy += (ty - cy) * 0.09;
      el.style.transform = 'rotateY(' + (-15 + cx * 8).toFixed(2) + 'deg) rotateX(' + (6 - cy * 6).toFixed(2) + 'deg)';
      raf = Math.abs(tx - cx) > 0.002 || Math.abs(ty - cy) > 0.002 ? requestAnimationFrame(frame) : 0;
    }
    w.addEventListener('pointermove', function (e) {
      tx = (e.clientX / Math.max(1, w.innerWidth)) * 2 - 1; ty = (e.clientY / Math.max(1, w.innerHeight)) * 2 - 1;
      if (!raf) raf = requestAnimationFrame(frame);
    }, { passive: true });
  }

  /* ---------- 3D tilt cards ---------- */
  function initTilt() {
    if (!finePointer || reduceMotion) return;
    $$('.tilt').forEach(function (card) {
      card.addEventListener('pointermove', function (e) {
        var r = card.getBoundingClientRect();
        var x = e.clientX - r.left, y = e.clientY - r.top;
        card.classList.add('is-tilting');
        card.style.setProperty('--rx', ((0.5 - y / r.height) * 7).toFixed(2) + 'deg');
        card.style.setProperty('--ry', ((x / r.width - 0.5) * 9).toFixed(2) + 'deg');
        card.style.setProperty('--mx', x.toFixed(0) + 'px');
        card.style.setProperty('--my', y.toFixed(0) + 'px');
      });
      card.addEventListener('pointerleave', function () {
        card.classList.remove('is-tilting');
        card.style.setProperty('--rx', '0deg'); card.style.setProperty('--ry', '0deg');
      });
    });
  }

  /* ---------- process timeline ---------- */
  function initSteps() {
    var lists = $$('.steps'); if (!lists.length) return;
    function update() {
      var vh = w.innerHeight;
      lists.forEach(function (list) {
        var r = list.getBoundingClientRect();
        var p = (vh * 0.7 - r.top) / Math.max(r.height, 1);
        list.style.setProperty('--p', Math.max(0, Math.min(1, p)).toFixed(3));
        $$('.step', list).forEach(function (s) { s.classList.toggle('in', s.getBoundingClientRect().top < vh * 0.78); });
      });
    }
    update();
    w.addEventListener('scroll', update, { passive: true });
    w.addEventListener('resize', update);
    d.addEventListener('os:page', function () { setTimeout(update, 60); });
  }

  /* ---------- FAQ accordion ---------- */
  function initFaq() {
    $$('.faq__item').forEach(function (item) {
      var btn = $('.faq__q', item); if (!btn) return;
      btn.addEventListener('click', function () {
        var open = item.classList.toggle('open');
        btn.setAttribute('aria-expanded', open ? 'true' : 'false');
      });
    });
  }

  /* ---------- form helpers ---------- */
  function showSuccess(form) {
    var title = form.getAttribute('data-success-title') || 'Thank you!';
    var text = form.getAttribute('data-success-text') || '';
    var demo = !form.getAttribute('data-endpoint');
    var box = d.createElement('div');
    box.className = 'form-success'; box.setAttribute('role', 'status'); box.tabIndex = -1;
    box.innerHTML = '<div class="form-success__ico"><svg class="ico" aria-hidden="true"><use href="#i-check"/></svg></div>' +
      '<h3></h3><p></p>' +
      (demo ? '<p class="demo-flag">Preview mode: this form is not connected to a server yet. Add a form endpoint to start receiving submissions.</p>' : '') +
      '<a class="btn btn--ghost" href="index.html">Back to Home</a>';
    $('h3', box).textContent = title; $('p', box).textContent = text;
    box.__osForm = form;
    form.replaceWith(box); box.focus();
  }

  function initPrefill(query) {
    var m = /[?&]service=([\w-]+)/.exec(query || '');
    if (!m) return;
    var slug = m[1];
    $$('select[name=service]').forEach(function (sel) {
      if ($('option[value="' + slug + '"]', sel)) sel.value = slug;
    });
    $$('input[type=checkbox][value="' + slug + '"]').forEach(function (c) {
      c.checked = true;
      var chip = c.closest('.check-chip'); if (chip) chip.classList.add('on');
    });
  }

  function initForms() {
    var emailRe = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;
    d.addEventListener('change', function (e) {
      var c = e.target;
      if (c && c.matches && c.matches('.check-chip input')) {
        var chip = c.closest('.check-chip'); if (chip) chip.classList.toggle('on', c.checked);
      }
    });
    $$('form.form').forEach(function (form) {
      function setErr(input, msg) {
        var f = input.closest('.field'); if (!f) return;
        var err = $('.err', f);
        input.classList.toggle('invalid', !!msg);
        if (err) err.textContent = msg || '';
      }
      function validate() {
        var ok = true, first = null;
        $$('.input[required]', form).forEach(function (inp) {
          var v = inp.value.trim(), msg = '';
          if (!v) msg = 'This field is required.';
          else if (inp.type === 'email' && !emailRe.test(v)) msg = 'Enter a valid email address.';
          else if (inp.type === 'tel' && v.replace(/\D/g, '').length < 8) msg = 'Enter a valid phone number.';
          else if (inp.type === 'url' && !/^https?:\/\/.+/i.test(v)) msg = 'Start the address with http:// or https://';
          setErr(inp, msg);
          if (msg) { ok = false; first = first || inp; }
        });
        var checks = $$('input[type=checkbox]', form);
        if (checks.length) {
          var any = checks.some(function (c) { return c.checked; });
          var fs = checks[0].closest('fieldset'), err = fs && $('.err', fs);
          if (err) err.textContent = any ? '' : 'Select at least one service.';
          if (!any) { ok = false; first = first || checks[0]; }
        }
        if (first && first.focus) first.focus();
        return ok;
      }
      $$('.input', form).forEach(function (inp) {
        inp.addEventListener('input', function () { if (inp.classList.contains('invalid')) setErr(inp, ''); });
      });
      form.addEventListener('submit', function (e) {
        e.preventDefault();
        if (!validate()) return;
        var btn = $('button[type=submit]', form), label = btn ? btn.innerHTML : '';
        var endpoint = form.getAttribute('data-endpoint');
        if (!endpoint) { showSuccess(form); return; }
        var data = {};
        new FormData(form).forEach(function (v, k) { data[k] = data[k] ? [].concat(data[k], v) : v; });
        if (btn) { btn.disabled = true; btn.textContent = 'Sending…'; }
        fetch(endpoint, { method: 'POST', headers: { 'Content-Type': 'application/json', 'Accept': 'application/json' }, body: JSON.stringify(data) })
          .then(function (r) { if (!r.ok) throw new Error('Request failed'); showSuccess(form); })
          .catch(function () { toast('Something went wrong. Please try again in a moment.'); })
          .finally(function () { if (btn) { btn.disabled = false; btn.innerHTML = label; } });
      });
    });
    initPrefill(w.location.search);
  }

  /* ---------- floating CTA + back to top ---------- */
  function initFloat() {
    var f = $('#floatCta'), t = $('#toTop'), bar = $('#progressBar');
    function update() {
      var y = w.scrollY;
      if (f) f.classList.toggle('show', y > w.innerHeight * 0.6);
      if (t) t.classList.toggle('show', y > w.innerHeight * 1.3);
      if (bar) {
        var max = d.documentElement.scrollHeight - w.innerHeight;
        bar.style.transform = 'scaleX(' + (max > 0 ? Math.min(1, Math.max(0, y / max)) : 0).toFixed(4) + ')';
      }
    }
    update(); w.addEventListener('scroll', update, { passive: true });
    w.addEventListener('resize', update);
    d.addEventListener('os:page', function () { setTimeout(update, 60); });
    if (t) t.addEventListener('click', function () { w.scrollTo({ top: 0, behavior: reduceMotion ? 'auto' : 'smooth' }); });
  }

  /* ---------- 3D showcase controls ---------- */
  function initSeg() {
    $$('.seg').forEach(function (seg) {
      seg.addEventListener('click', function (e) {
        var b = e.target.closest('button[data-mode]'); if (!b) return;
        $$('button[data-mode]', seg).forEach(function (x) { x.setAttribute('aria-pressed', x === b ? 'true' : 'false'); });
        d.dispatchEvent(new CustomEvent('os:mode', { detail: { mode: b.getAttribute('data-mode'), scene: seg.getAttribute('data-scene') } }));
      });
    });
  }

  /* ---------- single-file preview router ---------- */
  function initRouter() {
    if (!w.OS_BUNDLE) return;
    var pages = {};
    $$('.page').forEach(function (p) { pages[p.getAttribute('data-path')] = p; });
    var current = null;
    function norm(href, root) {
      var u;
      try { u = new URL(href, 'https://onesolver.invalid/' + (root || !current ? '' : current)); } catch (e) { return null; }
      var p = u.pathname.replace(/^\/+/, ''); if (!p) p = 'index.html';
      if (!pages[p] && pages[p + '.html']) p += '.html';
      return { path: p, hash: u.hash, search: u.search };
    }
    function scrollHash(hash) {
      /* instant, so a page switch never animates from the previous page's scroll position */
      var el = hash && hash.length > 1 ? d.getElementById(hash.slice(1)) : null;
      if (el) el.scrollIntoView({ behavior: 'instant' }); else w.scrollTo({ top: 0, behavior: 'instant' });
    }
    function show(path, opts) {
      opts = opts || {};
      if (!pages[path]) path = '404.html';
      if (current === path) { scrollHash(opts.hash || ''); return; }
      if (current && pages[current]) {
        /* a submitted form leaves a success card behind: put the form back when the page is left */
        $$('.form-success', pages[current]).forEach(function (box) {
          var f = box.__osForm; if (!f) return;
          f.reset();
          $$('.check-chip.on', f).forEach(function (c) { c.classList.remove('on'); });
          $$('.invalid', f).forEach(function (i) { i.classList.remove('invalid'); });
          $$('.err', f).forEach(function (e) { e.textContent = ''; });
          box.replaceWith(f);
        });
        pages[current].hidden = true;
      }
      current = path;
      var page = pages[path]; page.hidden = false;
      d.title = page.getAttribute('data-title') || d.title;
      var meta = $('meta[name=description]');
      if (meta) meta.setAttribute('content', page.getAttribute('data-desc') || '');
      var nav = page.getAttribute('data-nav');
      $$('.nav a').forEach(function (a) {
        if (a.getAttribute('data-nav') === nav) a.setAttribute('aria-current', 'page'); else a.removeAttribute('aria-current');
      });
      d.body.className = page.getAttribute('data-body') || '';
      scrollHash(opts.hash || '');
      d.dispatchEvent(new CustomEvent('os:page', { detail: { path: path, search: opts.search || '' } }));
      if (opts.search) initPrefill(opts.search);
    }
    d.addEventListener('click', function (e) {
      var a = e.target.closest('a[href]'); if (!a) return;
      if (e.defaultPrevented || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey || a.target === '_blank') return;
      var href = a.getAttribute('href');
      if (/^(https?:|mailto:|tel:|javascript:)/i.test(href)) return;
      e.preventDefault();
      if (href.charAt(0) === '#') { if (href.length > 1) scrollHash(href); return; }
      /* links inside the page resolve against the current page; the shared header, menu and footer are site-root links */
      var r = a.closest('.page') ? norm(href) : norm(href, true); if (!r) return;
      show(r.path, r);
      var h = '#/' + r.path + r.search + r.hash;
      try { w.location.hash = h; } catch (err) { /* sandboxed frame */ }
    });
    w.addEventListener('hashchange', function () {
      var h = w.location.hash;
      if (h.indexOf('#/') === 0) { var r = norm(h.slice(2), true); if (r) show(r.path, r); }
    });
    var start = w.location.hash.indexOf('#/') === 0 ? w.location.hash.slice(2) : 'index.html';
    var r = norm(start, true);
    show(r.path, r);
  }

  safe('header', initHeader);
  safe('demo links', initDemoLinks);
  safe('reveal', initReveal);
  safe('hero mockup', initHeroMock);
  safe('tilt', initTilt);
  safe('steps', initSteps);
  safe('faq', initFaq);
  safe('forms', initForms);
  safe('float', initFloat);
  safe('showcase controls', initSeg);
  safe('router', initRouter);
})();
