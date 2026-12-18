"""How long after a page switch does the hero heading start and finish revealing?"""
import time
from playwright.sync_api import sync_playwright

with sync_playwright() as b:
    br = b.chromium.launch(args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
    for label, gl in (("no webgl", False), ("webgl + background", True)):
        ctx = br.new_context(viewport={"width": 1440, "height": 900})
        if not gl:
            ctx.add_init_script("window.__OS_NO_BG__=true; (function(){ const g = HTMLCanvasElement.prototype.getContext; HTMLCanvasElement.prototype.getContext = function(t){ return /webgl/.test(t) ? null : g.call(this, t); }; })()")
        pg = ctx.new_page()
        pg.goto("file:///home/user/onesolver/OneSolver-Site-Preview.html")
        pg.wait_for_function("document.readyState === 'complete'")
        pg.wait_for_timeout(2500)
        pg.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        pg.wait_for_timeout(400)
        pg.click(".nav a:text-is('About Us')")
        t0 = time.time()
        started = done = None
        while time.time() - t0 < 6:
            st = pg.evaluate("""() => { const h = document.querySelector('.page:not([hidden]) .phero h1');
              return { in: h.classList.contains('in'), op: +getComputedStyle(h).opacity, y: window.scrollY }; }""")
            if started is None and st["in"]:
                started = round(time.time() - t0, 2)
            if started is not None and st["op"] > 0.99:
                done = round(time.time() - t0, 2); break
            pg.wait_for_timeout(50)
        print(label, "| reveal starts", started, "s | fully visible", done, "s | scrollY", st["y"])
        ctx.close()
    br.close()
