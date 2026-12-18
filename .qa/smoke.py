import pathlib
from playwright.sync_api import sync_playwright

URL = "file://" + str(pathlib.Path("/home/user/onesolver/OneSolver-Site-Preview.html").resolve())
ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"]

JS_INFO = """() => {
  const out = {pages: document.querySelectorAll('.page').length, three: !!window.THREE, htmlClass: document.documentElement.className};
  out.canvases = [...document.querySelectorAll('canvas[data-scene]')].filter(c => c.offsetParent !== null).map(c => ({scene: c.dataset.scene, w: c.width, h: c.height, running: !!(c.__os && c.__os.running)}));
  out.overflow = document.documentElement.scrollWidth - document.documentElement.clientWidth;
  out.revealed = document.querySelectorAll('.page:not([hidden]) .reveal.in').length + '/' + document.querySelectorAll('.page:not([hidden]) .reveal').length;
  return out;
}"""

with sync_playwright() as pw:
    b = pw.chromium.launch(args=ARGS)
    ctx = b.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1)
    pg = ctx.new_page()
    errs, cons = [], []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("console", lambda m: cons.append(m.type + ": " + m.text) if m.type in ("error", "warning") else None)
    pg.goto(URL, wait_until="load")
    pg.wait_for_timeout(4000)
    print("title:", pg.title())
    print("errors:", errs)
    print("console:", cons[:8])
    print(pg.evaluate(JS_INFO))
    pg.screenshot(path="shots/home-hero.png")
    b.close()
