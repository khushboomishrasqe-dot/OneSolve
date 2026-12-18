"""Functional + link/SEO checks for the OneSolver bundle and static site."""
import json, re, sys
from pathlib import Path
from playwright.sync_api import sync_playwright

BUNDLE = "file:///home/user/onesolver/OneSolver-Site-Preview.html"
SITE = Path("/home/user/onesolver/site")
GL = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"]
results = []


def check(name, ok, info=""):
    results.append((name, bool(ok)))
    print(("PASS  " if ok else "FAIL  ") + name + (("  | " + str(info)) if info else ""), flush=True)


def vis_path(pg):
    return pg.evaluate("() => { const p=[...document.querySelectorAll('.page')].find(x=>!x.hidden); return p ? p.dataset.path : null; }")


def fill_form(pg):
    pg.evaluate("""() => {
      const f = document.querySelector('.page:not([hidden]) form.form');
      f.querySelectorAll('.input[required]').forEach(i => {
        if (i.tagName === 'SELECT') { i.selectedIndex = 1; return; }
        i.value = i.type === 'email' ? 'test@example.com' : i.type === 'tel' ? '+91 98765 43210'
          : i.type === 'url' ? 'https://example.com' : 'Test Value';
      });
      const c = f.querySelector('input[type=checkbox]'); if (c) c.checked = true;
    }""")


def bundle_tests(b):
    ctx = b.new_context(viewport={"width": 1440, "height": 900})
    ctx.add_init_script("window.__OS_NO_BG__=true")
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(BUNDLE)
    pg.wait_for_function("document.readyState === 'complete'")
    pg.wait_for_timeout(2300)
    check("bundle: loads, no page errors", not errs, errs)
    check("bundle: home visible", vis_path(pg) == "index.html")
    check("bundle: fonts ready", pg.evaluate("document.fonts.check('600 16px Sora') && document.fonts.check('400 16px Inter')"))

    # nav links, from a scrolled position
    expected = {"Home": "index.html", "About Us": "about.html", "Services": "services.html", "Our Work": "work.html",
                "How We Work": "how-we-work.html", "Insights": "insights.html", "Contact Us": "contact.html"}
    pg.evaluate("window.scrollTo(0, document.body.scrollHeight)")
    for label, path in expected.items():
        pg.click(f".nav a:text-is('{label}')")
        pg.wait_for_timeout(120)
        got, y = vis_path(pg), pg.evaluate("window.scrollY")
        cur = pg.evaluate("() => { const a = document.querySelector('.nav a[aria-current=page]'); return a ? a.textContent.trim() : null; }") == label
        check(f"bundle: nav → {label}", got == path and y == 0 and cur, f"{got}, scrollY={y}, aria-current={cur}")
    check("bundle: title updates", "Contact" in pg.title(), pg.title())

    # service card → service page
    pg.evaluate("location.hash = '#/services.html'")
    pg.wait_for_timeout(150)
    pg.locator(".page:not([hidden]) a[href$='services/website-development.html']").first.click()
    pg.wait_for_timeout(150)
    check("bundle: service card → service page", vis_path(pg) == "services/website-development.html", vis_path(pg))

    # footer link from a sub-folder page must resolve to the site root
    pg.locator("footer.footer a[href$='privacy-policy.html']").first.click()
    pg.wait_for_timeout(150)
    check("bundle: footer link from sub-folder → root page", vis_path(pg) == "privacy-policy.html", vis_path(pg))

    # breadcrumb from an article
    pg.evaluate("location.hash = '#/insights/what-is-a-3d-website.html'")
    pg.wait_for_timeout(200)
    check("bundle: article page", vis_path(pg) == "insights/what-is-a-3d-website.html", vis_path(pg))
    pg.locator(".page:not([hidden]) .breadcrumb a:text-is('Insights')").first.click()
    pg.wait_for_timeout(150)
    check("bundle: breadcrumb → Insights", vis_path(pg) == "insights.html", vis_path(pg))

    # unknown route
    pg.evaluate("location.hash = '#/does-not-exist.html'")
    pg.wait_for_timeout(150)
    check("bundle: unknown route → 404 page", vis_path(pg) == "404.html", vis_path(pg))

    # FAQ accordion
    pg.evaluate("location.hash = '#/faq.html'")
    pg.wait_for_timeout(200)
    item = pg.locator(".page:not([hidden]) .faq__item").nth(1)
    item.locator(".faq__q").click()
    pg.wait_for_function("() => document.querySelectorAll('.page:not([hidden]) .faq__item')[1].querySelector('.faq__a').getBoundingClientRect().height > 20", timeout=5000)
    st = pg.evaluate("""() => { const it = document.querySelectorAll('.page:not([hidden]) .faq__item')[1];
      return { open: it.classList.contains('open'), aria: it.querySelector('.faq__q').getAttribute('aria-expanded'),
               h: it.querySelector('.faq__a').getBoundingClientRect().height }; }""")
    check("bundle: FAQ opens", st["open"] and st["aria"] == "true" and st["h"] > 20, st)
    item.locator(".faq__q").click()
    pg.wait_for_function("() => document.querySelectorAll('.page:not([hidden]) .faq__item')[1].querySelector('.faq__a').getBoundingClientRect().height < 5", timeout=5000)
    st = pg.evaluate("""() => { const it = document.querySelectorAll('.page:not([hidden]) .faq__item')[1];
      return { open: it.classList.contains('open'), h: it.querySelector('.faq__a').getBoundingClientRect().height }; }""")
    check("bundle: FAQ closes", not st["open"] and st["h"] < 5, st)

    # 3D showcase
    pg.evaluate("location.hash = '#/services/3d-website-development.html'")
    pg.wait_for_function("() => { const c = document.querySelector('.page:not([hidden]) canvas[data-scene=knot]'); return c && c.__os && c.__os.frames > 2; }", timeout=20000)
    f0 = pg.evaluate("document.querySelector('.page:not([hidden]) canvas[data-scene=knot]').__os.frames")
    pg.click(".page:not([hidden]) .seg button[data-mode=glass]")
    pg.wait_for_timeout(1500)
    f1 = pg.evaluate("document.querySelector('.page:not([hidden]) canvas[data-scene=knot]').__os.frames")
    pressed = pg.evaluate("document.querySelector('.page:not([hidden]) .seg button[data-mode=glass]').getAttribute('aria-pressed')")
    check("bundle: showcase mode switch + animation", f1 > f0 and pressed == "true", f"frames {f0}→{f1}, pressed={pressed}")
    box = pg.locator(".page:not([hidden]) canvas[data-scene=knot]").bounding_box()
    pg.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
    pg.mouse.down(); pg.mouse.move(box["x"] + box["width"] / 2 + 120, box["y"] + box["height"] / 2 + 40, steps=6); pg.mouse.up()
    pg.click(".page:not([hidden]) .seg button[data-mode=wire]")
    pg.wait_for_timeout(500)
    check("bundle: showcase drag + wireframe, no errors", not errs, errs)

    # demo form
    pg.evaluate("location.hash = '#/free-website-demo.html'")
    pg.wait_for_timeout(200)
    pg.click(".page:not([hidden]) form.form button[type=submit]")
    pg.wait_for_timeout(150)
    n_err = pg.evaluate("() => [...document.querySelectorAll('.page:not([hidden]) form.form .err')].filter(e => e.textContent.trim()).length")
    still = pg.evaluate("!!document.querySelector('.page:not([hidden]) form.form')")
    check("bundle: empty demo form is rejected", n_err >= 2 and still, f"{n_err} errors shown")
    fill_form(pg)
    pg.click(".page:not([hidden]) form.form button[type=submit]")
    pg.wait_for_timeout(200)
    flag = pg.evaluate("() => { const s = document.querySelector('.page:not([hidden]) .form-success'); return s ? (s.querySelector('.demo-flag') || {}).textContent : null; }")
    check("bundle: demo form → success (preview note)", bool(flag and "Preview mode" in flag), flag)

    # contact form
    pg.evaluate("location.hash = '#/contact.html'")
    pg.wait_for_timeout(200)
    fill_form(pg)
    pg.click(".page:not([hidden]) form.form button[type=submit]")
    pg.wait_for_timeout(200)
    ok = pg.evaluate("!!document.querySelector('.page:not([hidden]) .form-success')")
    check("bundle: contact form → success", ok)

    # back / forward
    pg.go_back(); pg.wait_for_timeout(200)
    p1 = vis_path(pg)
    back_form = pg.evaluate("!!document.querySelector('.page:not([hidden]) form.form')")
    check("bundle: form restored after leaving and returning", back_form)
    pg.go_forward(); pg.wait_for_timeout(200)
    p2 = vis_path(pg)
    check("bundle: browser back/forward", p1 == "free-website-demo.html" and p2 == "contact.html", f"{p1} → {p2}")

    # deep link with prefill
    pg.goto(BUNDLE + "#/free-website-demo.html?service=3d-website-development")
    pg.wait_for_function("document.readyState === 'complete'")
    pg.wait_for_timeout(800)
    pre = pg.evaluate("""() => { const p = document.querySelector('.page:not([hidden])');
      const s = p.querySelector('select[name=service]'); const c = p.querySelector('input[type=checkbox][value="3d-website-development"]');
      return { path: p.dataset.path, sel: s ? s.value : null, chip: c ? c.checked : null }; }""")
    check("bundle: deep link prefills service", pre["path"] == "free-website-demo.html" and (pre["sel"] == "3d-website-development" or pre["chip"]), pre)

    # every internal link in every bundled page resolves
    bad = pg.evaluate("""() => {
      const pages = new Set([...document.querySelectorAll('.page')].map(p => p.dataset.path));
      const ids = new Set([...document.querySelectorAll('[id]')].map(e => e.id));
      const out = [];
      document.querySelectorAll('.page a[href]').forEach(a => {
        const h = a.getAttribute('href');
        if (/^(https?:|mailto:|tel:|javascript:|data:)/i.test(h)) return;
        if (h.charAt(0) === '#') { if (h.length > 1 && !ids.has(h.slice(1))) out.push(a.closest('.page').dataset.path + ' ' + h); return; }
        const u = new URL(h, 'https://x/' + a.closest('.page').dataset.path);
        let p = u.pathname.replace(/^\\/+/, '') || 'index.html'; if (!pages.has(p) && pages.has(p + '.html')) p += '.html';
        if (!pages.has(p)) out.push(a.closest('.page').dataset.path + ' ' + h);
        else if (u.hash && u.hash.length > 1 && !ids.has(u.hash.slice(1))) out.push(a.closest('.page').dataset.path + ' ' + h + ' (anchor)');
      });
      return out; }""")
    check("bundle: all internal links resolve", not bad, bad[:8])
    check("bundle: no page errors during run", not errs, errs)
    ctx.close()

    # mobile menu
    mctx = b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    mctx.add_init_script("window.__OS_NO_BG__=true")
    m = mctx.new_page()
    m.goto(BUNDLE)
    m.wait_for_function("document.readyState === 'complete'")
    m.wait_for_timeout(2300)
    m.click("#navToggle")
    m.wait_for_timeout(500)
    st = m.evaluate("""() => { const mn = document.getElementById('mMenu');
      return { hidden: mn.hidden, open: mn.classList.contains('open'), ov: document.body.style.overflow,
               aria: document.getElementById('navToggle').getAttribute('aria-expanded') }; }""")
    check("mobile: menu opens", (not st["hidden"]) and st["open"] and st["ov"] == "hidden" and st["aria"] == "true", st)
    m.screenshot(path=str(Path(__file__).parent / "shots" / "m-menu.jpg"), type="jpeg", quality=80)
    m.locator("#mMenu .m-link:text-is('Services')").click()
    m.wait_for_timeout(600)
    st = m.evaluate("() => ({ hidden: document.getElementById('mMenu').hidden, path: [...document.querySelectorAll('.page')].find(x => !x.hidden).dataset.path, ov: document.body.style.overflow })")
    check("mobile: menu link navigates and closes", st["hidden"] and st["path"] == "services.html" and st["ov"] == "", st)
    m.close()


def static_tests(b):
    ctx = b.new_context(viewport={"width": 1440, "height": 900})
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto((SITE / "index.html").as_uri())
    pg.wait_for_function("document.readyState === 'complete'")
    pg.wait_for_timeout(600)
    pg.evaluate("document.querySelector('canvas[data-scene=bg]').scrollIntoView({block:'start'})")
    pg.wait_for_function("() => { const c = document.querySelector('canvas[data-scene=bg]'); return c && c.__os && c.__os.frames > 2; }", timeout=20000)
    f0 = pg.evaluate("document.querySelector('canvas[data-scene=bg]').__os.frames")
    pg.wait_for_timeout(1200)
    f1 = pg.evaluate("document.querySelector('canvas[data-scene=bg]').__os.frames")
    check("static: home loads, background animates", f1 > f0, f"frames {f0}→{f1}")
    check("static: fonts loaded", pg.evaluate("document.fonts.check('600 16px Sora') && document.fonts.check('400 16px Inter')"))
    check("static: no page errors", not errs, errs)

    pg.click(".nav a:text-is('Services')")
    pg.wait_for_load_state("load")
    check("static: nav → services", pg.url.endswith("/services.html") and "Services" in pg.title(), pg.url)
    pg.locator("a[href$='services/website-development.html']").first.click()
    pg.wait_for_load_state("load")
    h1 = pg.locator("h1").first.inner_text()
    check("static: service page H1", "Custom Website Development Company in Hyderabad" in h1, h1)

    pg.goto((SITE / "services/3d-website-development.html").as_uri())
    pg.wait_for_function("document.readyState === 'complete'")
    pg.evaluate("document.querySelector('.showcase').scrollIntoView({block:'start'})")
    pg.wait_for_function("() => { const c = document.querySelector('canvas[data-scene=knot]'); return c && c.__os && c.__os.frames > 2; }", timeout=20000)
    pg.click(".seg button[data-mode=glass]")
    pg.wait_for_timeout(400)
    check("static: 3D service page showcase + mode switch", pg.evaluate("document.querySelector('.seg button[data-mode=glass]').getAttribute('aria-pressed')") == "true")

    pg.goto((SITE / "free-website-demo.html").as_uri())
    pg.wait_for_load_state("load")
    pg.click("form.form button[type=submit]")
    pg.wait_for_timeout(150)
    n_err = pg.evaluate("() => [...document.querySelectorAll('form.form .err')].filter(e => e.textContent.trim()).length")
    check("static: empty demo form is rejected", n_err >= 2, f"{n_err} errors")
    pg.evaluate("""() => { const f = document.querySelector('form.form');
      f.querySelectorAll('.input[required]').forEach(i => { if (i.tagName === 'SELECT') { i.selectedIndex = 1; return; } i.value = i.type === 'email' ? 'test@example.com' : i.type === 'tel' ? '+91 98765 43210' : i.type === 'url' ? 'https://example.com' : 'Test Value'; });
      const c = f.querySelector('input[type=checkbox]'); if (c) c.checked = true; }""")
    pg.click("form.form button[type=submit]")
    pg.wait_for_timeout(200)
    check("static: demo form → success (preview note)", pg.evaluate("!!document.querySelector('.form-success .demo-flag')"))
    check("static: no page errors during run", not errs, errs)
    ctx.close()


def audit():
    files = sorted(SITE.rglob("*.html"))
    ids, links = {}, {}
    for f in files:
        t = f.read_text()
        ids[f] = set(re.findall(r'\bid="([^"]+)"', t))
        links[f] = re.findall(r'<a\b[^>]*\bhref="([^"]+)"', t)
    broken = []
    for f, hrefs in links.items():
        for h in hrefs:
            if re.match(r"^(https?:|mailto:|tel:|javascript:|data:)", h):
                continue
            path, _, frag = h.partition("#")
            path = path.split("?")[0]
            if path:
                target = (f.parent / path).resolve()
                if not target.exists():
                    broken.append(f"{f.relative_to(SITE)} → {h} (missing file)")
                elif frag and frag not in ids.get(target, set()):
                    broken.append(f"{f.relative_to(SITE)} → {h} (missing anchor)")
            elif frag and frag not in ids[f]:
                broken.append(f"{f.relative_to(SITE)} → {h} (missing anchor)")
    check(f"audit: links in {len(files)} pages resolve", not broken, broken[:8])

    # assets referenced by pages exist
    miss = []
    for f in files:
        t = f.read_text()
        for m in re.findall(r'<(?:img|source|script|link)\b[^>]*\b(?:src|href)="([^"]+)"', t):
            if re.match(r"^(https?:|data:|#|mailto:)", m):
                continue
            if not (f.parent / m.split("?")[0]).exists():
                miss.append(f"{f.relative_to(SITE)} → {m}")
    check("audit: referenced assets exist", not miss, miss[:8])

    # SEO basics
    seo = []
    for f in files:
        t = f.read_text()
        rel = str(f.relative_to(SITE))
        title = re.search(r"<title>(.*?)</title>", t, re.S)
        desc = re.search(r'<meta name="description" content="([^"]*)"', t)
        canon = re.search(r'<link rel="canonical" href="([^"]+)"', t)
        h1s = re.findall(r"<h1\b", t)
        if not title or not (15 <= len(title.group(1)) <= 75):
            seo.append(f"{rel}: title")
        if not desc or not (50 <= len(desc.group(1)) <= 170):
            seo.append(f"{rel}: description ({len(desc.group(1)) if desc else 0})")
        if not canon:
            seo.append(f"{rel}: canonical")
        if len(h1s) != 1:
            seo.append(f"{rel}: {len(h1s)} h1")
        if "og:image" not in t:
            seo.append(f"{rel}: og:image")
        for blk in re.findall(r'<script type="application/ld\+json">(.*?)</script>', t, re.S):
            try:
                json.loads(blk)
            except Exception as e:
                seo.append(f"{rel}: JSON-LD {e}")
        for img in re.findall(r"<img\b[^>]*>", t):
            if 'alt="' not in img:
                seo.append(f"{rel}: img without alt")
        if re.search(r"\{\{[A-Z_]+\}\}", t):
            seo.append(f"{rel}: unreplaced token")
    check("audit: SEO basics (title, description, canonical, single H1, OG, JSON-LD, alt)", not seo, seo[:10])

    sm = (SITE / "sitemap.xml").read_text()
    listed = set(re.findall(r"<loc>([^<]+)</loc>", sm))
    paths = {("https://onesolver.example/" + str(f.relative_to(SITE)).replace("index.html", "")) for f in files}
    missing = [p for p in paths if p not in listed and "404" not in p and "thank-you" not in p]
    check("audit: sitemap covers all indexable pages", not missing, missing[:8])
    robots = (SITE / "robots.txt").read_text()
    check("audit: robots.txt", "Sitemap:" in robots)


with sync_playwright() as b:
    br = b.chromium.launch(args=GL)
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    if which in ("all", "bundle"):
        bundle_tests(br)
    if which in ("all", "static"):
        static_tests(br)
    br.close()
audit()
fails = [n for n, ok in results if not ok]
print(f"\n{len(results) - len(fails)}/{len(results)} passed")
if fails:
    print("FAILED: " + "; ".join(fails))
