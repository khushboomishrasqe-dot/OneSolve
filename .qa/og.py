"""Render the 1200x630 Open Graph card from the real home hero (WebGL)."""
from pathlib import Path
from playwright.sync_api import sync_playwright

OUT = Path("/home/user/onesolver/assets/img/og.jpg")
CSS = """
html.no-loader .loader{display:none!important}
.header .nav,.header__cta,.nav-toggle,.header__status,.progress{display:none!important}
.header{padding-inline:24px!important}
.header__in{background:none!important;border-color:transparent!important;box-shadow:none!important;-webkit-backdrop-filter:none!important;backdrop-filter:none!important;padding:0!important}
.header__in::after{display:none!important}
.hero{min-height:630px!important;height:630px!important;padding:40px 0 36px!important}
.hero__title{font-size:3.9rem!important;line-height:1.02!important}
.hero__lead{font-size:1.02rem!important;max-width:520px!important;margin-top:18px!important}
.hero__micro,.hero__note,.scroll-cue,.float-cta,.to-top{display:none!important}
"""
with sync_playwright() as b:
    br = b.chromium.launch(args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
    pg = br.new_context(viewport={"width": 1200, "height": 630}, device_scale_factor=1).new_page()
    pg.goto("file:///home/user/onesolver/site/index.html")
    pg.wait_for_function("document.readyState === 'complete'")
    pg.add_style_tag(content=CSS)
    pg.evaluate("document.documentElement.classList.add('no-loader')")
    pg.wait_for_function("() => { const c = document.querySelector('canvas[data-scene=bg]'); return c && c.__os && c.__os.frames > 26; }", timeout=60000)
    pg.evaluate("document.querySelectorAll('canvas[data-scene]').forEach(c => c.__os && c.__os.stop())")
    pg.wait_for_timeout(300)
    pg.screenshot(path=str(OUT), type="jpeg", quality=90)
    print("wrote", OUT, OUT.stat().st_size, "bytes")
    br.close()
