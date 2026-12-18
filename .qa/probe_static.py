import pathlib, time
from playwright.sync_api import sync_playwright

URL = "file://" + str(pathlib.Path("/home/user/onesolver/site/faq.html").resolve())
ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"]
with sync_playwright() as pw:
    b = pw.chromium.launch(args=ARGS)
    pg = b.new_context(viewport={"width": 1440, "height": 900}).new_page()
    errs, cons, fails = [], [], []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("console", lambda m: cons.append(m.type + ": " + m.text[:200]))
    pg.on("requestfailed", lambda r: fails.append(r.url.split("/")[-1] + " :: " + str(r.failure)))
    t0 = time.time()
    pg.goto(URL, wait_until="commit", timeout=60000)
    for i in range(6):
        pg.wait_for_timeout(2000)
        try:
            st = pg.evaluate("() => ({rs: document.readyState, fonts: document.fonts.status, n: document.fonts.size, three: !!window.THREE})")
        except Exception as e:
            st = "eval failed: " + str(e)[:120]
        print(round(time.time() - t0, 1), st)
    print("errors:", errs)
    print("console:", cons[:12])
    print("failed:", fails[:12])
    b.close()
