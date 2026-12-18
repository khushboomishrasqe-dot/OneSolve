import sys
from playwright.sync_api import sync_playwright

with sync_playwright() as b:
    br = b.chromium.launch(args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
    pg = br.new_context(viewport={"width": 1440, "height": 900}).new_page()
    pg.goto("file:///home/user/onesolver/OneSolver-Site-Preview.html#/faq.html")
    pg.wait_for_function("document.readyState === 'complete'")
    pg.wait_for_timeout(1200)
    probe = """() => { const it = document.querySelectorAll('.page:not([hidden]) .faq__item')[1]; const a = it.querySelector('.faq__a');
      return { open: it.classList.contains('open'), h: a.getBoundingClientRect().height, rows: getComputedStyle(a).gridTemplateRows,
               inner: a.firstElementChild.getBoundingClientRect().height, n: a.children.length }; }"""
    print("initial", pg.evaluate(probe))
    pg.evaluate("document.querySelectorAll('.page:not([hidden]) .faq__item')[1].querySelector('.faq__q').click()")
    for t in (100, 300, 700):
        pg.wait_for_timeout(t if t == 100 else 200 if t == 300 else 400)
        print("open +", t, pg.evaluate(probe))
    pg.evaluate("document.querySelectorAll('.page:not([hidden]) .faq__item')[1].querySelector('.faq__q').click()")
    for t in (100, 300, 700, 1500):
        pg.wait_for_timeout(t if t == 100 else 200 if t == 300 else 400 if t == 700 else 800)
        print("closed +", t, pg.evaluate(probe))
    br.close()
