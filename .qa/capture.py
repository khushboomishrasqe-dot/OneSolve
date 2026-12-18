"""Capture screenshots of the OneSolver preview bundle.

usage: python3 capture.py gl|nogl [name-filter]
  gl   : launch Chromium with software WebGL (slow) — use for pages with 3D scenes
  nogl : no WebGL — fast, for everything else
"""
import pathlib, sys, time
from playwright.sync_api import sync_playwright
from PIL import Image

ROOT = pathlib.Path("/home/user/onesolver")
URL = "file://" + str((ROOT / "OneSolver-Site-Preview.html").resolve())
ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"]
SHOTS = pathlib.Path("/home/user/.qa/shots")
SHOTS.mkdir(parents=True, exist_ok=True)

FREEZE = "() => document.querySelectorAll('canvas[data-scene]').forEach(c => { if (c.__os) c.__os.stop(); })"
RESUME = "() => document.querySelectorAll('canvas[data-scene]').forEach(c => { if (c.__os) { const r = c.getBoundingClientRect(); if (r.bottom > 0 && r.top < innerHeight) c.__os.start(); } })"
SCROLL = "([sel, off]) => { const el = document.querySelector(sel); if (!el) return; window.scrollTo({top: el.getBoundingClientRect().top + window.scrollY - off, behavior: 'instant'}); }"

# (name, page path or None, selector or None, offset)
GL = [
    ("home-top", None, "#top", 0),
    ("home-demo", None, "#demo", 70),
    ("svc-3d", "services/3d-website-development.html", None, 0),
    ("svc-3d-show", "services/3d-website-development.html", ".showcase", 110),
    ("home-faq", "index.html", "#faq", 70),
    ("home-work", "index.html", "#work", 70),
]
NOGL = [
    ("home-about", None, "#about", 70),
    ("home-services", None, "#services", 70),
    ("home-why", None, "#why", 70),
    ("home-industries", None, "#industries", 70),
    ("home-process", None, "#process", 70),
    ("home-founder", None, "#founder", 70),
    ("home-work", None, "#work", 70),
    ("home-faq", None, "#faq", 70),
    ("home-cta", None, ".cta", 150),
    ("about", "about.html", None, 0),
    ("about-f", "about.html", "#founder", 90),
    ("services", "services.html", None, 0),
    ("services-rows", "services.html", ".svc-row", 110),
    ("svc-web", "services/website-development.html", None, 0),
    ("svc-web-offers", "services/website-development.html", ".offer-grid", 150),
    ("svc-web-split", "services/website-development.html", ".split", 150),
    ("svc-test", "services/software-game-testing.html", None, 0),
    ("demo", "free-website-demo.html", None, 0),
    ("demo-form", "free-website-demo.html", "#request", 90),
    ("contact", "contact.html", None, 0),
    ("contact-form", "contact.html", ".contact__grid", 110),
    ("work", "work.html", None, 0),
    ("process", "how-we-work.html", None, 0),
    ("insights", "insights.html", None, 0),
    ("insights-posts", "insights.html", ".posts", 150),
    ("article", "insights/what-is-a-3d-website.html", None, 0),
    ("article-body", "insights/what-is-a-3d-website.html", ".article", 120),
    ("faq", "faq.html", None, 0),
    ("legal", "demo-policy.html", None, 0),
    ("e404", "404.html", None, 0),
    ("thanks", "thank-you.html", None, 0),
]


def run(gl, targets, flt=None, mobile=False):
    vw, vh = (390, 844) if mobile else (1440, 900)
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=ARGS if gl else [])
        pg = b.new_context(viewport={"width": vw, "height": vh}, is_mobile=mobile, has_touch=mobile).new_page()
        errs, cons = [], []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.on("console", lambda m: cons.append(m.type + ": " + m.text[:200]) if m.type == "error" else None)
        pg.goto(URL, wait_until="load")
        pg.wait_for_timeout(3200)
        out = []
        for name, path, sel, off in targets:
            if flt and flt not in name:
                continue
            t0 = time.time()
            if path:
                pg.evaluate("p => { window.location.hash = '#/' + p; }", path)
                pg.wait_for_timeout(900)
            if sel:
                pg.evaluate(SCROLL, [sel, off])
                pg.wait_for_timeout(1300 if gl else 1000)
            if gl:
                pg.evaluate(FREEZE); pg.wait_for_timeout(250)
            p = SHOTS / f"{'m' if mobile else 'g' if gl else 'n'}-{name}.png"
            pg.screenshot(path=str(p), timeout=120000)
            if gl:
                pg.evaluate(RESUME)
            p.with_suffix(".jpg").unlink(missing_ok=True)
            Image.open(p).convert("RGB").save(p.with_suffix(".jpg"), "JPEG", quality=85)
            p.unlink()
            out.append(p.with_suffix(".jpg"))
            print(f"  {name}: {time.time() - t0:.1f}s", flush=True)
        ov = pg.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
        print(("gl" if gl else "nogl"), "errors:", errs, "| console:", cons[:6], "| overflow:", ov)
        b.close()
    return out


def sheet(names, out, cols, scale=1.0):
    ims = [Image.open(SHOTS / n).convert("RGB") for n in names if (SHOTS / n).exists()]
    if not ims:
        return
    if scale != 1.0:
        ims = [im.resize((int(im.width * scale), int(im.height * scale)), Image.LANCZOS) for im in ims]
    rows = (len(ims) + cols - 1) // cols
    cw, ch = ims[0].size
    canvas = Image.new("RGB", (cols * cw + (cols - 1) * 8, rows * ch + (rows - 1) * 8), (70, 70, 70))
    for i, im in enumerate(ims):
        canvas.paste(im, ((i % cols) * (cw + 8), (i // cols) * (ch + 8)))
    canvas.save(SHOTS / out, "JPEG", quality=82)
    print(out, canvas.size)


M_GL = [("home-top", None, "#top", 0), ("home-demo", None, "#demo", 64), ("svc-3d-show", "services/3d-website-development.html", ".showcase", 90)]
M_NOGL = [
    ("home-about", None, "#about", 64), ("home-services", None, "#services", 64), ("home-why", None, "#why", 64),
    ("home-process", None, "#process", 64), ("home-founder", None, "#founder", 64), ("home-work", None, "#work", 64),
    ("home-faq", None, "#faq", 64), ("home-cta", None, ".cta", 110),
    ("services", "services.html", None, 0), ("svc-web", "services/website-development.html", None, 0),
    ("demo", "free-website-demo.html", None, 0), ("demo-form", "free-website-demo.html", "#request", 80),
    ("contact", "contact.html", None, 0), ("contact-form", "contact.html", ".contact__grid", 80),
    ("insights", "insights.html", None, 0), ("article", "insights/what-is-a-3d-website.html", None, 0),
    ("faq", "faq.html", None, 0), ("e404", "404.html", None, 0),
]

if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "nogl"
    flt = sys.argv[2] if len(sys.argv) > 2 else None
    if mode in ("mgl", "mall"):
        run(True, M_GL, flt, mobile=True)
    if mode in ("mnogl", "mall"):
        run(False, M_NOGL, flt, mobile=True)
        sheet(["m-home-about.jpg", "m-home-services.jpg", "m-home-why.jpg", "m-home-process.jpg", "m-home-founder.jpg"], "s-m1.jpg", 5)
        sheet(["m-home-work.jpg", "m-home-faq.jpg", "m-home-cta.jpg", "m-services.jpg", "m-svc-web.jpg"], "s-m2.jpg", 5)
        sheet(["m-demo.jpg", "m-demo-form.jpg", "m-contact.jpg", "m-contact-form.jpg", "m-insights.jpg"], "s-m3.jpg", 5)
        sheet(["m-article.jpg", "m-faq.jpg", "m-e404.jpg"], "s-m4.jpg", 5)
    if mode in ("gl", "all"):
        run(True, GL, flt)
    if mode in ("nogl", "all"):
        run(False, NOGL, flt)
        sheet(["n-home-about.jpg", "n-home-services.jpg", "n-home-why.jpg", "n-home-industries.jpg"], "s-home1.jpg", 2, 0.6)
        sheet(["n-home-process.jpg", "n-home-founder.jpg", "n-home-work.jpg", "n-home-faq.jpg"], "s-home2.jpg", 2, 0.6)
        sheet(["n-about.jpg", "n-about-f.jpg", "n-services.jpg", "n-services-rows.jpg"], "s-p1.jpg", 2, 0.6)
        sheet(["n-svc-web.jpg", "n-svc-web-offers.jpg", "n-svc-web-split.jpg", "n-svc-test.jpg"], "s-p2.jpg", 2, 0.6)
        sheet(["n-demo.jpg", "n-demo-form.jpg", "n-contact.jpg", "n-contact-form.jpg"], "s-p3.jpg", 2, 0.6)
        sheet(["n-work.jpg", "n-process.jpg", "n-insights.jpg", "n-insights-posts.jpg"], "s-p4.jpg", 2, 0.6)
        sheet(["n-article.jpg", "n-article-body.jpg", "n-faq.jpg", "n-legal.jpg"], "s-p5.jpg", 2, 0.6)
        sheet(["n-home-cta.jpg", "n-e404.jpg", "n-thanks.jpg"], "s-p6.jpg", 2, 0.6)
