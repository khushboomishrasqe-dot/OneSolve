"""Header capsule at several widths (nogl for speed)."""
import io
from PIL import Image
from playwright.sync_api import sync_playwright

out = []
with sync_playwright() as b:
    br = b.chromium.launch(args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
    for w, h in ((1280, 800), (1024, 768), (768, 900)):
        ctx = br.new_context(viewport={"width": w, "height": h})
        ctx.add_init_script("window.__OS_NO_BG__=true")
        pg = ctx.new_page()
        pg.goto("file:///home/user/onesolver/site/index.html")
        pg.wait_for_function("document.readyState === 'complete'")
        pg.wait_for_timeout(900)
        pg.evaluate("document.documentElement.classList.add('no-loader')")
        if w == 1280:
            pg.evaluate("window.scrollTo(0, 900)")
            pg.wait_for_timeout(500)
        info = pg.evaluate("""() => { const c = document.querySelector('.header__in').getBoundingClientRect();
          const st = document.querySelector('.header__status'); const nav = document.querySelector('.nav');
          return { capsule: [Math.round(c.left), Math.round(c.right), Math.round(c.height)], status: getComputedStyle(st).display, nav: getComputedStyle(nav).display,
                   overflow: document.documentElement.scrollWidth - window.innerWidth }; }""")
        print(w, info)
        buf = pg.screenshot(type="png", clip={"x": 0, "y": 0, "width": w, "height": 190})
        out.append(Image.open(io.BytesIO(buf)).convert("RGB"))
        ctx.close()
    br.close()
W = max(i.width for i in out)
sheet = Image.new("RGB", (W, sum(i.height for i in out) + 8 * (len(out) - 1)), (40, 40, 40))
y = 0
for i in out:
    sheet.paste(i, (0, y)); y += i.height + 8
sheet.save("/home/user/.qa/shots/header-widths.jpg", quality=88)
print("saved")
