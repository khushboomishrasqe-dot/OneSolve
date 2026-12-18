"""Hero at several widths (software WebGL, background on)."""
import io
from PIL import Image
from playwright.sync_api import sync_playwright

out = []
with sync_playwright() as b:
    br = b.chromium.launch(args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
    for w, h in ((1920, 1000), (1280, 800), (1100, 800), (768, 1024)):
        ctx = br.new_context(viewport={"width": w, "height": h})
        pg = ctx.new_page()
        pg.goto("file:///home/user/onesolver/site/index.html")
        pg.wait_for_function("document.readyState === 'complete'")
        pg.add_style_tag(content="html.no-loader .loader{display:none!important}")
        pg.evaluate("document.documentElement.classList.add('no-loader')")
        pg.wait_for_function("() => { const c = document.querySelector('canvas[data-scene=bg]'); return c && c.__os && c.__os.frames > 6; }", timeout=60000)
        pg.evaluate("document.querySelectorAll('canvas[data-scene]').forEach(c => c.__os && c.__os.stop())")
        pg.wait_for_timeout(300)
        info = pg.evaluate("""() => { const g = document.querySelector('.hero__grid').getBoundingClientRect(); const t = document.querySelector('.hero__title');
          const ln = t.querySelector('.ln').getBoundingClientRect(); const c = t.closest('.hero__copy').getBoundingClientRect();
          return { gridCols: getComputedStyle(document.querySelector('.hero__grid')).gridTemplateColumns, line: Math.round(ln.width), copy: Math.round(c.width), overflow: document.documentElement.scrollWidth - innerWidth }; }""")
        print(w, info)
        out.append(Image.open(io.BytesIO(pg.screenshot(type="png"))).convert("RGB"))
        ctx.close()
    br.close()
tw = 960
ims = [i.resize((tw, round(i.height * tw / i.width))) for i in out]
sheet = Image.new("RGB", (tw * 2 + 8, max(ims[0].height, ims[1].height) + max(ims[2].height, ims[3].height) + 8), (60, 60, 60))
sheet.paste(ims[0], (0, 0)); sheet.paste(ims[1], (tw + 8, 0))
y = max(ims[0].height, ims[1].height) + 8
sheet.paste(ims[2], (0, y)); sheet.paste(ims[3], (tw + 8, y))
sheet.save("/home/user/.qa/shots/hero-widths.jpg", quality=85)
print("saved", sheet.size)
