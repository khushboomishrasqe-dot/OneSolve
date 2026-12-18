"""Check the form behaviour when an endpoint is configured (run against a test-config build)."""
from playwright.sync_api import sync_playwright

with sync_playwright() as b:
    br = b.chromium.launch(args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
    pg = br.new_context(viewport={"width": 1440, "height": 900}).new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto("file:///home/user/onesolver/site/contact.html")
    pg.wait_for_load_state("load")
    pg.evaluate("""() => { const f = document.querySelector('form.form');
      f.querySelectorAll('.input[required]').forEach(i => { i.value = i.type === 'email' ? 'test@example.com' : 'Test Value'; }); }""")
    pg.click("form.form button[type=submit]")
    pg.wait_for_timeout(1500)
    print("endpoint:", pg.evaluate("document.querySelector('form.form').getAttribute('data-endpoint')"))
    print("form still present:", pg.evaluate("!!document.querySelector('form.form')"), "| success box:", pg.evaluate("!!document.querySelector('.form-success')"))
    print("toast:", pg.evaluate("() => { const t = document.querySelector('.toast, .toast--show, [class*=toast]'); return t ? t.textContent.trim() : null; }"))
    print("email link:", pg.evaluate("() => { const a = document.querySelector('.contact__list a[href^=mailto]'); return a ? a.textContent : null; }"))
    print("errors:", errs)
    br.close()
