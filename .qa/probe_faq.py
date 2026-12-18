import pathlib
from playwright.sync_api import sync_playwright

URL = "file://" + str(pathlib.Path("/home/user/onesolver/site/faq.html").resolve())
ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"]
JS = """() => {
  const item = document.querySelector('.faq__item.open');
  const q = item.querySelector('.faq__q');
  const cs = getComputedStyle(q), ci = getComputedStyle(item);
  const a = item.querySelector('.faq__a'), ad = a.firstElementChild;
  return {qBg: cs.backgroundImage, qBgColor: cs.backgroundColor, qAppearance: cs.appearance, qFilter: cs.filter, qTransform: cs.transform,
          itemBg: ci.backgroundImage, itemOverflow: ci.overflow, aDisplay: getComputedStyle(a).display, aRows: getComputedStyle(a).gridTemplateRows,
          adOverflow: getComputedStyle(ad).overflow, h3: getComputedStyle(item.querySelector('h3')).cssText.slice(0, 0)};
}"""
with sync_playwright() as pw:
    b = pw.chromium.launch(args=ARGS)
    pg = b.new_context(viewport={"width": 1440, "height": 900}).new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(URL, wait_until="load")
    pg.wait_for_timeout(1500)
    pg.evaluate("() => { const el = document.querySelector('.faq'); window.scrollTo({top: el.getBoundingClientRect().top + window.scrollY - 160, behavior: 'instant'}); }")
    pg.wait_for_timeout(1200)
    print(pg.evaluate(JS))
    print("errors", errs)
    pg.screenshot(path="shots/probe-faq.png")
    b.close()
