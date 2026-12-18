import pathlib, time
from playwright.sync_api import sync_playwright

URL = "file://" + str(pathlib.Path("/home/user/onesolver/OneSolver-Site-Preview.html").resolve())
ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"]

JS_STATE = """() => {
  const c = document.querySelector('.hero canvas[data-scene=blob]');
  const p = c.parentElement;
  return {hasOs: !!c.__os, running: c.__os ? c.__os.running : null, cw: c.width, ch: c.height, pw: p.clientWidth, ph: p.clientHeight,
          frames: c.__os ? c.__os.frames : null, time: c.__os ? Math.round(c.__os.time) : null, reduce: matchMedia('(prefers-reduced-motion: reduce)').matches,
          io: 'IntersectionObserver' in window, heroHidden: !!document.querySelector('.hero').closest('.page[hidden]')};
}"""

with sync_playwright() as pw:
    b = pw.chromium.launch(args=ARGS)
    pg = b.new_context(viewport={"width": 1440, "height": 900}).new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("console", lambda m: print("console", m.type, m.text[:300]))
    t0 = time.time()
    pg.goto(URL, wait_until="load")
    print("loaded in", round(time.time() - t0, 2), "s")
    for i in range(8):
        pg.wait_for_timeout(1500)
        print(round(time.time() - t0, 1), pg.evaluate(JS_STATE))
    print("errors", errs)
    b.close()
