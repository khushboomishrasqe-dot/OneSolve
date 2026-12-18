#!/usr/bin/env python3
"""OneSolver website build.

Reads src/ (layout, page fragments, data, styles, scripts) and writes:
  site/                        deployable multi-page static site (SEO-friendly, separate URLs)
  OneSolver-Site-Preview.html  every page in one self-contained file, for browsing without a server
"""
import base64
import html as H
import json
import re
import shutil
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent
SRC, ASSETS = ROOT / "src", ROOT / "assets"
OUT, BUNDLE = ROOT / "site", ROOT / "OneSolver-Site-Preview.html"
import os
CFG = json.loads(Path(os.environ.get("OS_CONFIG", ROOT / "site.config.json")).read_text())
EMAIL = CFG.get("business_email", "").strip()
WHATSAPP = CFG.get("whatsapp", "").strip()
SITE_URL = CFG.get("site_url", "https://onesolver.example").rstrip("/")
LASTMOD = CFG.get("lastmod", "2026-12-15")

SERVICES = json.loads((SRC / "data/services.json").read_text())
FAQS = json.loads((SRC / "data/faqs.json").read_text())
WORK = json.loads((SRC / "data/work.json").read_text())
INDUSTRIES = json.loads((SRC / "data/industries.json").read_text())
INSIGHTS = json.loads((SRC / "data/insights.json").read_text())
LAYOUT = (SRC / "layout.html").read_text()
CSS = (SRC / "styles.css").read_text()
JS = (SRC / "app.js").read_text() + "\n" + (SRC / "scenes.js").read_text()

DEMO_FAQS = [
    ["Is the website demo really free?", "Yes. There is no upfront payment for the demo and no obligation to proceed. Full development, hosting, domain registration and additional pages are quoted separately."],
    ["Who qualifies for a free demo?", "We offer the demo to businesses with a genuine website project. We review every request and let you know quickly whether your project qualifies."],
    ["What will I receive?", "A personalized homepage design concept created around your brand, a conversation about the direction, and a transparent quotation for full development."],
    ["How long does the demo take?", "Timing depends on the complexity of your business and how much information you share. We will give you an expected date when we confirm your request."],
]

STEPS = [
    ("01", "You Imagine", "Tell us your idea, business goals and challenges.", None,
     "You receive a clear brief and a shared understanding of the goal."),
    ("02", "We Understand", "We research your audience and explore possible solutions.", None,
     "You receive a recommended approach and a written scope with pricing."),
    ("03", "We Visualize", "Eligible website projects receive a free personalized homepage concept.", "Free homepage concept",
     "You receive a homepage design concept to review before any commitment."),
    ("04", "We Build", "Once approved, we turn the agreed design into a working digital product.", None,
     "You receive working milestones you can test as the product takes shape."),
    ("05", "We Test", "We check functionality, usability, responsiveness and performance.", "Quality engineering",
     "You receive a test report covering functionality, usability, responsiveness and performance."),
    ("06", "We Launch", "Your digital product goes live, ready for your audience.", None,
     "You receive a live product, full access to your accounts and a handover walkthrough."),
    ("07", "We Grow", "We support, maintain and improve your product as your business evolves.", None,
     "You receive ongoing support, maintenance and improvements as your business evolves."),
]

WHY_TITLES = {
    "website-development": "Why your website matters",
    "3d-website-development": "Why interactive works",
    "ecommerce-development": "What makes a store work",
    "website-redesign": "Why a redesign pays off",
    "app-development": "Why custom software",
    "ui-ux-design": "Why design matters",
    "ai-business-automation": "Where the time goes",
    "software-game-testing": "Why testing matters",
    "seo-website-maintenance": "Why ongoing care matters",
}
RELATED = {
    "website-development": ["3d-website-development", "website-redesign", "seo-website-maintenance"],
    "3d-website-development": ["website-development", "ui-ux-design", "ecommerce-development"],
    "ecommerce-development": ["website-development", "app-development", "seo-website-maintenance"],
    "website-redesign": ["website-development", "ui-ux-design", "seo-website-maintenance"],
    "app-development": ["ui-ux-design", "software-game-testing", "ai-business-automation"],
    "ui-ux-design": ["website-development", "app-development", "3d-website-development"],
    "ai-business-automation": ["app-development", "software-game-testing", "seo-website-maintenance"],
    "software-game-testing": ["app-development", "ui-ux-design", "website-development"],
    "seo-website-maintenance": ["website-development", "website-redesign", "ecommerce-development"],
}


def esc(s):
    return H.escape(str(s), quote=True)


def ico(name, cls="ico"):
    return f'<svg class="{cls}" aria-hidden="true"><use href="#{name}"/></svg>'


def arrow():
    return ico("i-arrow-up-right")


# ---------------------------------------------------------------- components
def svc_cards():
    items = []
    for s in SERVICES:
        items.append(
            f'<a class="card tilt reveal svc-card" href="services/{s["slug"]}.html">'
            f'<div class="svc-card__top"><span class="svc-card__num">{s["num"]}</span>'
            f'<span class="svc-card__icon">{ico(s["icon"])}</span></div>'
            f'<h3>{esc(s["name"])}</h3><p>{esc(s["desc"])}</p>'
            f'<span class="svc-card__link">Explore service {arrow()}</span></a>'
        )
    return '<div class="svc-grid" data-stagger>' + "".join(items) + "</div>"


def svc_rows():
    rows = []
    for s in SERVICES:
        offers = "".join(f"<span>{esc(o)}</span>" for o in s["offers"])
        rows.append(
            f'<article class="card reveal svc-row" id="{s["slug"]}">'
            f'<div class="svc-row__head"><span class="svc-card__num">{s["num"]}</span>'
            f'<span class="svc-card__icon">{ico(s["icon"])}</span></div>'
            f'<div><h2>{esc(s["name"])}</h2><p>{esc(s["desc"])}</p>'
            f'<div class="offers">{offers}</div></div>'
            f'<div><a class="btn btn--ghost" href="services/{s["slug"]}.html">Explore service {arrow()}</a></div>'
            f"</article>"
        )
    return "".join(rows)


def process(detail=False):
    items = []
    for num, title, desc, tag, more in STEPS:
        tag_html = f'<span class="step__tag">{ico("i-spark")}{esc(tag)}</span>' if tag else ""
        more_html = f'<p class="step__more">{esc(more)}</p>' if detail else ""
        items.append(
            f'<li class="step reveal"><span class="step__num">{num}</span>'
            f'<div class="step__body"><h3>{esc(title)}</h3><p>{esc(desc)}</p>{more_html}{tag_html}</div></li>'
        )
    return '<ol class="steps">' + "".join(items) + "</ol>"


def industries():
    def chip(x):
        return f'<span class="chip"><i></i>{esc(x)}</span>'

    rows = []
    for half in (INDUSTRIES[:6], INDUSTRIES[6:]):
        set_html = "".join(chip(x) for x in half)
        rows.append(f'<div class="ind__row"><div class="ind__set">{set_html}</div>'
                    f'<div class="ind__set" aria-hidden="true">{set_html}</div></div>')
    return f'<div class="ind"><div class="ind__rows">{"".join(rows)}</div><div class="ind__fade"></div></div>'


def work_cards():
    items = []
    for wk in WORK:
        wide = " work-card--wide" if wk.get("wide") else ""
        items.append(
            f'<article class="card tilt reveal work-card{wide}">'
            f'<div class="work-card__img"><img src="assets/img/{wk["img"]}.webp" '
            f'alt="Abstract 3D illustration representing {esc(wk["desc"].lower())} for {esc(wk["name"])}" '
            f'width="960" height="600" loading="lazy" decoding="async">'
            f'<span class="work-card__tag">{esc(wk["tag"])}</span></div>'
            f'<div class="work-card__body"><h3>{esc(wk["name"])}</h3><p>{esc(wk["desc"])}</p>'
            f'<span class="work-card__status"><i></i>Case study in progress</span></div></article>'
        )
    return '<div class="work-grid" data-stagger>' + "".join(items) + "</div>"


def faq_list(items, prefix, limit=None):
    if limit:
        items = items[:limit]
    out = []
    for i, (q, a) in enumerate(items):
        open_ = " open" if i == 0 else ""
        out.append(
            f'<div class="faq__item{open_}"><h3><button class="faq__q" type="button" id="{prefix}-q{i}" '
            f'aria-expanded="{"true" if i == 0 else "false"}" aria-controls="{prefix}-a{i}">'
            f'<span>{esc(q)}</span><span class="plus">{ico("i-plus")}</span></button></h3>'
            f'<div class="faq__a" id="{prefix}-a{i}" role="region" aria-labelledby="{prefix}-q{i}"><div><p>{esc(a)}</p></div></div></div>'
        )
    return '<div class="faq">' + "".join(out) + "</div>"


def posts():
    items = []
    for p in INSIGHTS:
        if not p.get("published"):
            continue
        items.append(
            f'<a class="card tilt reveal post" href="insights/{p["slug"]}.html">'
            f'<div class="post__img"><img src="assets/img/{p["img"]}.webp" alt="" width="960" height="540" loading="lazy" decoding="async"></div>'
            f'<div class="post__body"><div class="post__meta"><span>Article {p["n"]}</span><i></i><span>{p["minutes"]} min read</span></div>'
            f'<h3>{esc(p["title"])}</h3><p>{esc(p["excerpt"])}</p>'
            f'<span class="post__link">Read article {arrow()}</span></div></a>'
        )
    return '<div class="posts" data-stagger>' + "".join(items) + "</div>"


def upcoming():
    items = [f'<li><span>{p["n"]}</span>{esc(p["title"])}</li>' for p in INSIGHTS if not p.get("published")]
    return '<ul class="upcoming reveal">' + "".join(items) + "</ul>"


def industry_options():
    return "".join(f"<option>{esc(x)}</option>" for x in INDUSTRIES)


def service_options():
    return "".join(f'<option value="{s["slug"]}">{esc(s["name"])}</option>' for s in SERVICES)


def service_checks():
    out = [f'<label class="check-chip"><input type="checkbox" name="services" value="{s["slug"]}"><span>{esc(s["name"])}</span></label>'
           for s in SERVICES]
    out.append('<label class="check-chip"><input type="checkbox" name="services" value="not-sure"><span>Not sure yet</span></label>')
    return "".join(out)


def cta_block(title, text, primary=("Let's Talk", "contact.html"), secondary=("Get a Free Demo", "free-website-demo.html"), prefix=""):
    return (
        f'<section class="section section--tight"><div class="container"><div class="cta reveal"><div class="cta__in">'
        f'<h2>{title}</h2><p>{esc(text)}</p><div class="cta__actions">'
        f'<a class="btn btn--primary btn--lg" href="{prefix}{primary[1]}">{esc(primary[0])} {arrow()}</a>'
        f'<a class="btn btn--ghost btn--lg" href="{prefix}{secondary[1]}">{esc(secondary[0])}</a>'
        f"</div></div></div></div></section>"
    )


def breadcrumb(items):
    lis = []
    for i, (label, href) in enumerate(items):
        lis.append(f'<li><a href="{href}">{esc(label)}</a></li>' if href else f"<li>{esc(label)}</li>")
    return '<ol class="breadcrumb">' + "".join(lis) + "</ol>"


# ---------------------------------------------------------------- generated pages
def service_page(s):
    slug, name = s["slug"], s["name"]
    offers = "".join(f'<div class="offer reveal">{ico("i-check")}<span>{esc(o)}</span></div>' for o in s["offers"])
    why = "".join(f"<p>{esc(p)}</p>" for p in s["why"])
    steps = "".join(f'<li><span class="n">{n:02d}</span><div><b>{esc(t)}</b><span>{esc(d)}</span></div></li>'
                    for n, (t, d) in enumerate(s["steps"], 1))
    rel = "".join(f'<a href="{r}.html">{esc(next(x["name"] for x in SERVICES if x["slug"] == r))} {arrow()}</a>' for r in RELATED[slug])
    showcase = ""
    if slug == "3d-website-development":
        showcase = (
            '<section class="section section--tight"><div class="container">'
            '<div class="showcase reveal">'
            '<canvas class="scene" id="showcaseScene" data-scene="knot" data-scene-id="showcase" aria-label="Interactive 3D object. Drag to rotate it."></canvas>'
            '<div class="showcase__ui"><div class="seg" data-scene="showcase" role="group" aria-label="Material">'
            '<button type="button" data-mode="iridescent" aria-pressed="true">Iridescent</button>'
            '<button type="button" data-mode="glass" aria-pressed="false">Glass</button>'
            '<button type="button" data-mode="wire" aria-pressed="false">Wireframe</button></div>'
            '<span class="showcase__hint">Drag to rotate · Live WebGL</span></div></div>'
            '<p style="text-align:center;color:var(--ink-3);font-size:.88rem;margin-top:14px">A small taste of what an interactive 3D element can feel like on your own website.</p>'
            "</div></section>"
        )
    areas = ""
    if slug == "website-development":
        areas = (
            '<section class="section section--tight"><div class="container"><div class="split">'
            '<div class="reveal"><p class="kicker">Local SEO</p><h2>Website development across <span class="grad">Hyderabad.</span></h2>'
            '<p class="lead">We are based in Hyderabad and work with businesses across the city — and remotely with clients across India and internationally.</p>'
            '<p>Whether you are a startup in Madhapur, a clinic in Kondapur, a retailer in Gachibowli or a consultancy near HITEC City, we build websites around your customers and your market.</p></div>'
            '<div class="card side-card reveal"><h3>Areas we serve in Hyderabad</h3>'
            '<p style="font-size:.9rem;color:var(--ink-2)">We work with businesses in these areas and across the city.</p>'
            '<div class="areas"><span>Gachibowli</span><span>Kondapur</span><span>Madhapur</span><span>HITEC City</span><span>Financial District</span><span>Gowlidoddy</span></div></div>'
            "</div></div></section>"
        )
    return (
        f'<section class="phero"><div class="container phero__in">'
        f'{breadcrumb([("Home", "../index.html"), ("Services", "../services.html"), (name, None)])}'
        f'<p class="kicker reveal" style="margin-top:24px">{s["num"]} · {esc(s["kicker"])}</p>'
        f'<h1 class="phero__title reveal" style="--d:60ms">{esc(s["h1"])}</h1>'
        f'<p class="phero__lead reveal" style="--d:120ms">{esc(s["lead"])}</p>'
        f'<p class="reveal" style="--d:160ms;color:var(--ink-2);max-width:700px;margin-top:14px">{esc(s["intro"])}</p>'
        f'<div class="phero__actions reveal" style="--d:220ms">'
        f'<a class="btn btn--primary btn--lg" href="../{s["cta_href"]}">{esc(s["cta"])} {arrow()}</a>'
        f'<a class="btn btn--ghost btn--lg" href="../how-we-work.html">See How We Work</a></div>'
        f"</div></section>{showcase}"
        f'<section class="section section--tight"><div class="container">'
        f'<div class="section-head reveal"><p class="kicker">What we offer</p><h2>What we <span class="grad">offer.</span></h2></div>'
        f'<div class="offer-grid" data-stagger>{offers}</div></div></section>'
        f'<section class="section"><div class="container"><div class="split">'
        f'<div class="reveal"><p class="kicker">Why it matters</p><h2>{WHY_TITLES[slug]}</h2>{why}</div>'
        f'<div class="reveal"><p class="kicker">How we approach it</p><h2 style="margin-bottom:24px">From first conversation to launch</h2>'
        f'<ol class="mini-steps">{steps}</ol></div>'
        f"</div></div></section>{areas}"
        f'<section class="section section--tight"><div class="container">'
        f'<div class="section-head reveal"><p class="kicker">FAQs</p><h2>Common <span class="grad">questions.</span></h2></div>'
        f'{faq_list(s["faqs"], "sfq-" + slug)}</div></section>'
        f'<section class="section section--tight"><div class="container">'
        f'<div class="section-head reveal"><p class="kicker">Related services</p><h2>Explore <span class="grad">more.</span></h2></div>'
        f'<div class="related reveal">{rel}</div></div></section>'
        + cta_block('Ready to <span class="grad">get started?</span>', "Tell us what you're imagining, or see your website before you pay.",
                    primary=(s["cta"], s["cta_href"]), prefix="../")
    )


def article_page(p):
    body = (SRC / "pages/insights" / f'{p["slug"]}.html').read_text()
    toc = "".join(f'<a href="#{m.group(1)}">{esc(re.sub(r"<[^>]+>", "", m.group(2)))}</a>'
                  for m in re.finditer(r'<h2 id="([^"]+)">(.*?)</h2>', body))
    return (
        f'<section class="phero"><div class="container phero__in">'
        f'{breadcrumb([("Home", "../index.html"), ("Insights", "../insights.html"), (p["title"], None)])}'
        f'<h1 class="phero__title reveal">{esc(p["title"])}</h1>'
        f'<p class="phero__lead reveal" style="--d:100ms">{esc(p["excerpt"])}</p>'
        f'<div class="article__meta reveal" style="--d:160ms;margin-top:22px"><span>OneSolver Insights</span><span>·</span>'
        f'<span>Article {p["n"]}</span><span>·</span><span>{p["minutes"]} min read</span></div>'
        f"</div></section>"
        f'<section class="section section--tight"><div class="container"><article class="article reveal">'
        f'<nav class="toc" aria-label="On this page">{toc}</nav><div class="prose">{body}</div></article></div></section>'
        + cta_block('Have a project in mind?', "Tell us what you're imagining, or see your website before you pay.", prefix="../")
    )


# ---------------------------------------------------------------- pages
PAGES = [
    dict(path="index.html", src="home.html", nav="home", body="is-home", og="website", schema="home", priority="1.0",
         title="Website & App Development in Hyderabad | OneSolver",
         desc="OneSolver builds custom websites, mobile apps and AI automation solutions in Hyderabad. Explore our services and request a free website design demo."),
    dict(path="about.html", src="about.html", nav="about", schema="about", priority="0.8",
         title="About OneSolver | Our Story, Mission & Founder",
         desc="Meet OneSolver, a Hyderabad-based technology company bringing creative design, software development and quality engineering together."),
    dict(path="services.html", src="services.html", nav="services", schema="services", priority="0.9",
         title="Web, App, AI & Software Testing Services | OneSolver",
         desc="Explore OneSolver's website development, mobile apps, 3D websites, AI automation, UI/UX design, software testing and SEO services."),
    dict(path="free-website-demo.html", src="free-website-demo.html", nav="demo", schema="demo", priority="0.9",
         title="Get a Free Website Design Demo | OneSolver",
         desc="See your website before you pay. Request a free personalized homepage design concept from OneSolver with no obligation to proceed."),
    dict(path="contact.html", src="contact.html", nav="contact", schema="contact", priority="0.8",
         title="Contact OneSolver | Let's Discuss Your Project",
         desc="Contact OneSolver in Hyderabad to discuss website development, mobile applications, AI automation, software testing or your next digital project."),
    dict(path="work.html", src="work.html", nav="work", schema="page", priority="0.7",
         title="Our Work & Digital Projects | OneSolver",
         desc="Explore OneSolver's digital projects across interactive experiences, mobile applications, gaming, lifestyle and product development."),
    dict(path="how-we-work.html", src="how-we-work.html", nav="process", schema="page", priority="0.7",
         title="How We Work | OneSolver's Process",
         desc="From idea to launch in seven transparent steps. See how OneSolver works, including the free homepage concept for eligible website projects."),
    dict(path="insights.html", src="insights.html", nav="insights", schema="page", priority="0.7",
         title="Insights | OneSolver — Ideas, Technology & Everything In Between",
         desc="Practical guides from OneSolver on website costs, choosing a development partner, 3D websites and software testing."),
    dict(path="faq.html", src="faq.html", nav="faq", schema="faqpage", priority="0.6",
         title="FAQs | OneSolver",
         desc="Answers to common questions about OneSolver's services, the free website demo, pricing, timelines, testing, automation and support."),
    dict(path="privacy-policy.html", src="privacy-policy.html", nav="legal", schema="page", priority="0.3",
         title="Privacy Policy | OneSolver", desc="How OneSolver collects, uses and protects your personal information."),
    dict(path="terms-and-conditions.html", src="terms-and-conditions.html", nav="legal", schema="page", priority="0.3",
         title="Terms & Conditions | OneSolver", desc="The general terms that apply to the OneSolver website and our services."),
    dict(path="demo-policy.html", src="demo-policy.html", nav="legal", schema="page", priority="0.4",
         title="Demo Policy | OneSolver", desc="How the OneSolver free website demo works: what is included, eligibility and ownership of the concept."),
    dict(path="refund-and-cancellation-policy.html", src="refund-and-cancellation-policy.html", nav="legal", schema="page", priority="0.3",
         title="Refund & Cancellation Policy | OneSolver", desc="How cancellations and refunds work for OneSolver projects."),
    dict(path="thank-you.html", src="thank-you.html", nav="none", schema="", priority=None, noindex=True,
         title="Thank You | OneSolver", desc="Thank you for reaching out to OneSolver. We have received your message and will get back to you soon."),
    dict(path="404.html", src="404.html", nav="none", schema="", priority=None, noindex=True,
         title="Page Not Found | OneSolver", desc="The page you are looking for could not be found. Explore OneSolver services, our work or the free website demo instead."),
]
for s in SERVICES:
    PAGES.append(dict(path=f'services/{s["slug"]}.html', nav="services", schema="service", service=s, priority="0.8",
                      title=s["meta_title"], desc=s["meta_desc"]))
for p in INSIGHTS:
    if p.get("published"):
        PAGES.append(dict(path=f'insights/{p["slug"]}.html', nav="insights", schema="article", post=p, og="article", priority="0.6",
                          title=f'{p["title"]} | OneSolver', desc=p["meta_desc"]))

TOKENS = {
    "svc_cards": svc_cards,
    "svc_rows": svc_rows,
    "industries": industries,
    "process": lambda: process(False),
    "process:detail": lambda: process(True),
    "work_cards": work_cards,
    "posts": posts,
    "upcoming": upcoming,
    "faq:8": lambda: faq_list(FAQS, "faq-home", 8),
    "faq:all": lambda: faq_list(FAQS, "faq-all"),
    "demo_faq": lambda: faq_list(DEMO_FAQS, "faq-demo"),
    "industry_options": industry_options,
    "service_options": service_options,
    "service_checks": service_checks,
}


def email_html():
    return f'<a href="mailto:{esc(EMAIL)}">{esc(EMAIL)}</a>' if EMAIL else "To be configured"


def whatsapp_html():
    digits = re.sub(r"\D", "", WHATSAPP)
    if not digits:
        return "Business number to be added"
    return f'<a href="https://wa.me/{digits}" target="_blank" rel="noopener">{esc(WHATSAPP)}</a>'


TOKENS["EMAIL"] = email_html
TOKENS["WHATSAPP"] = whatsapp_html


def page_main(page):
    if "service" in page:
        return service_page(page["service"])
    if "post" in page:
        return article_page(page["post"])
    frag = (SRC / "pages" / page["src"]).read_text()
    for name, fn in TOKENS.items():
        frag = frag.replace("{{" + name + "}}", fn())
    left = re.findall(r"\{\{[^}]+\}\}", frag)
    assert not left, f'unresolved tokens in {page["path"]}: {left}'
    return frag


# ---------------------------------------------------------------- structured data
def url_of(path):
    return SITE_URL + ("/" if path == "index.html" else "/" + path)


def org_node():
    return {
        "@type": "Organization", "@id": SITE_URL + "/#organization", "name": "OneSolver", "url": SITE_URL + "/",
        "description": "Technology and digital solutions company in Hyderabad, India: website development, mobile apps, UI/UX design, AI automation, software and game testing, and SEO.",
        "founder": {"@type": "Person", "name": "Khushi Mishra", "jobTitle": "Founder"},
        **({"email": EMAIL} if EMAIL else {}), **({"telephone": WHATSAPP} if WHATSAPP else {}),
        "address": {"@type": "PostalAddress", "addressLocality": "Hyderabad", "addressRegion": "Telangana", "addressCountry": "IN"},
        "areaServed": [{"@type": "City", "name": "Hyderabad"}, {"@type": "Country", "name": "India"}],
        "slogan": "You imagine it. We build it.",
    }


def breadcrumb_node(items):
    return {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": n, "item": SITE_URL + h} for i, (n, h) in enumerate(items)]}


def faq_node(items):
    return {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in items]}


def schema_for(page):
    k = page.get("schema")
    graph = []
    if k == "home":
        graph = [org_node(), {"@type": "WebSite", "@id": SITE_URL + "/#website", "url": SITE_URL + "/", "name": "OneSolver",
                              "publisher": {"@id": SITE_URL + "/#organization"}}, faq_node(FAQS)]
    elif k == "about":
        graph = [org_node(), breadcrumb_node([("Home", "/"), ("About Us", "/about.html")])]
    elif k == "services":
        graph = [org_node(), breadcrumb_node([("Home", "/"), ("Services", "/services.html")]),
                 {"@type": "ItemList", "name": "OneSolver services", "itemListElement": [
                     {"@type": "ListItem", "position": i + 1, "name": s["name"], "url": url_of(f'services/{s["slug"]}.html')} for i, s in enumerate(SERVICES)]}]
    elif k == "service":
        s = page["service"]
        graph = [org_node(), breadcrumb_node([("Home", "/"), ("Services", "/services.html"), (s["name"], "/" + page["path"])]),
                 {"@type": "Service", "name": s["name"], "serviceType": s["kicker"], "description": s["meta_desc"],
                  "url": url_of(page["path"]), "provider": {"@id": SITE_URL + "/#organization"},
                  "areaServed": [{"@type": "City", "name": "Hyderabad"}, {"@type": "Country", "name": "India"}]},
                 faq_node(s["faqs"])]
    elif k == "demo":
        graph = [org_node(), breadcrumb_node([("Home", "/"), ("Free Website Demo", "/free-website-demo.html")]), faq_node(DEMO_FAQS)]
    elif k == "contact":
        graph = [org_node(), breadcrumb_node([("Home", "/"), ("Contact Us", "/contact.html")]),
                 {"@type": "ContactPage", "name": "Contact OneSolver", "url": url_of("contact.html"), "mainEntity": {"@id": SITE_URL + "/#organization"}}]
    elif k == "faqpage":
        graph = [org_node(), breadcrumb_node([("Home", "/"), ("FAQs", "/faq.html")]), faq_node(FAQS)]
    elif k == "article":
        p = page["post"]
        graph = [org_node(), breadcrumb_node([("Home", "/"), ("Insights", "/insights.html"), (p["title"], "/" + page["path"])]),
                 {"@type": "BlogPosting", "headline": p["title"], "description": p["meta_desc"], "url": url_of(page["path"]),
                  "mainEntityOfPage": url_of(page["path"]), "datePublished": LASTMOD, "dateModified": LASTMOD,
                  "author": {"@id": SITE_URL + "/#organization"}, "publisher": {"@id": SITE_URL + "/#organization"}}]
    elif k == "page":
        name = page["title"].split("|")[0].strip()
        graph = [org_node(), breadcrumb_node([("Home", "/"), (name, "/" + page["path"])])]
    if not graph:
        return ""
    data = {"@context": "https://schema.org", "@graph": graph}
    return '<script type="application/ld+json">' + json.dumps(data, ensure_ascii=False).replace("</", "<\\/") + "</script>"


# ---------------------------------------------------------------- render
LOADER = ('<div class="loader" aria-hidden="true"><div class="loader__in">'
          '<svg class="loader__mark" viewBox="0 0 40 40"><use href="#os-mark"/></svg>'
          '<p class="loader__text">Something extraordinary is taking shape.</p>'
          '<div class="loader__bar"><i></i></div></div></div>')


def css_with_fonts():
    css = CSS
    for name in ("sora-latin", "inter-latin"):
        b64 = base64.b64encode((ASSETS / "fonts" / f"{name}.woff2").read_bytes()).decode()
        css = css.replace(f'url("fonts/{name}.woff2")', f'url("data:font/woff2;base64,{b64}")')
    return css


def render(page, main, bundle=False):
    prefix = "" if bundle else "../" * page["path"].count("/")
    canonical = url_of(page["path"])
    main = main.replace("{{EMAIL}}", email_html()).replace("{{WHATSAPP}}", whatsapp_html())
    endpoint = CFG.get({"free-website-demo.html": "form_endpoint_demo", "contact.html": "form_endpoint_contact"}.get(page["path"], ""), "").strip()
    if endpoint:
        main = main.replace('<form class="form"', f'<form class="form" data-endpoint="{esc(endpoint)}"', 1)
    digits = re.sub(r"\D", "", WHATSAPP)
    email_attrs = f' href="mailto:{esc(EMAIL)}"' if EMAIL else f' href="{prefix}contact.html" data-demo="Business email to be configured"'
    wa_attrs = (f' href="https://wa.me/{digits}" target="_blank" rel="noopener"' if digits
                else f' href="{prefix}contact.html" data-demo="WhatsApp business number to be added"')
    out = LAYOUT.replace("{{EMAIL_ATTRS}}", email_attrs).replace("{{WA_ATTRS}}", wa_attrs)
    out = out.replace("{{TITLE}}", esc(page["title"])).replace("{{DESC}}", esc(page["desc"]))
    out = out.replace("{{CANONICAL}}", esc(canonical)).replace("{{ROBOTS}}", "noindex, follow" if page.get("noindex") else "index, follow")
    out = out.replace("{{OG_TYPE}}", page.get("og", "website")).replace("{{OG_IMAGE}}", esc(SITE_URL + "/assets/og.jpg"))
    out = out.replace("{{BODY_CLASS}}", page.get("body", "")).replace("{{PREFIX}}", prefix)
    out = out.replace("{{LOADER}}", LOADER if page.get("body") == "is-home" else "")
    out = out.replace("{{JSONLD}}", schema_for(page) if not bundle else "")
    out = out.replace("{{MAIN}}", main)
    if bundle:
        out = out.replace("{{STYLES}}", "<style>\n" + css_with_fonts() + "\n</style>")
        out = out.replace("{{SCRIPTS}}", '<script>window.OS_BUNDLE={pages:%d};</script>' % len(PAGES) +
                          '<script type="text/plain" id="os-three-src">' + THREE_SRC + "</script>" +
                          "<script>\n" + JS.replace("</script", "<\\/script") + "\n</script>")
    else:
        out = out.replace("{{STYLES}}", f'<link rel="stylesheet" href="{prefix}assets/site.css">')
        out = out.replace("{{SCRIPTS}}", f'<script src="{prefix}assets/site.js" defer></script>')
    assert not re.search(r"\{\{[A-Z_]+\}\}", out), f"unresolved layout token in {page['path']}"
    return out


THREE_SRC = (ASSETS / "vendor/three.iife.min.js").read_text()


def build_images():
    img_out = OUT / "assets/img"
    img_out.mkdir(parents=True, exist_ok=True)
    specs = {wk["img"]: (960, 600) for wk in WORK}
    specs["about-studio"] = (1000, 750)
    for name, (tw, th) in specs.items():
        im = Image.open(ASSETS / "img" / f"{name}.jpg").convert("RGB")
        w, h = im.size
        target = tw / th
        if w / h > target:
            nw = int(h * target)
            im = im.crop(((w - nw) // 2, 0, (w - nw) // 2 + nw, h))
        else:
            nh = int(w / target)
            im = im.crop((0, (h - nh) // 2, w, (h - nh) // 2 + nh))
        im = im.resize((tw, th), Image.LANCZOS)
        im.save(img_out / f"{name}.webp", "WEBP", quality=82, method=6)
    og = ASSETS / "img/og.jpg"
    if og.exists():
        shutil.copy2(og, OUT / "assets/og.jpg")


def build_site():
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "assets").mkdir(parents=True)
    (OUT / "assets/fonts").mkdir()
    for lic in ("OFL-Sora.txt", "OFL-Inter.txt"):
        shutil.copy2(ASSETS / "fonts" / lic, OUT / "assets/fonts" / lic)
    shutil.copytree(ASSETS / "vendor", OUT / "assets/vendor")
    (OUT / "assets/site.css").write_text(css_with_fonts())
    (OUT / "assets/site.js").write_text(JS)
    build_images()
    for page in PAGES:
        target = OUT / page["path"]
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(render(page, page_main(page)), encoding="utf-8")
    urls = "".join(
        f'  <url><loc>{url_of(p["path"])}</loc><lastmod>{LASTMOD}</lastmod><priority>{p["priority"]}</priority></url>\n'
        for p in PAGES if p.get("priority"))
    (OUT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + urls + "</urlset>\n")
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {SITE_URL}/sitemap.xml\n")
    return len(PAGES)


def build_bundle():
    img_map = {}
    for f in sorted((OUT / "assets/img").glob("*.webp")):
        img_map[f.stem] = "data:image/webp;base64," + base64.b64encode(f.read_bytes()).decode()
    pages_html, first = [], True
    for page in PAGES:
        main = page_main(page)
        seen = set()

        def repl(m):
            name = m.group(2)
            if name in seen:
                return f'src="data:image/gif;base64,R0lGODlhAQABAAAAACH5BAEKAAEALAAAAAABAAEAAAICTAEAOw==" data-os-img="{name}"'
            seen.add(name)
            return f'src="{img_map[name]}"'

        main = re.sub(r'src="((?:\.\./)?assets/img/([\w-]+)\.webp)"', repl, main)
        pages_html.append(
            f'<div class="page" data-path="{page["path"]}" data-title="{esc(page["title"])}" data-desc="{esc(page["desc"])}" '
            f'data-nav="{page["nav"]}" data-body="{page.get("body", "")}"{"" if first else " hidden"}>{main}</div>')
        first = False
    home = PAGES[0]
    out = render(home, "".join(pages_html), bundle=True)
    # page-specific JSON-LD for the home page + image map for de-duplicated images
    out = out.replace("</head>", schema_for(home) + "\n</head>", 1)
    out = out.replace("<script>window.OS_BUNDLE=", "<script>window.OS_IMG=" + json.dumps(img_map) + ";</script><script>window.OS_BUNDLE=", 1)
    out = out.replace("</body>", '<script>(function(){var m=window.OS_IMG||{};Array.prototype.forEach.call(document.querySelectorAll("img[data-os-img]"),function(i){if(m[i.getAttribute("data-os-img")])i.src=m[i.getAttribute("data-os-img")];});})();</script>\n</body>', 1)
    BUNDLE.write_text(out, encoding="utf-8")
    return len(out)


if __name__ == "__main__":
    n = build_site()
    size = build_bundle()
    files = sum(1 for _ in OUT.rglob("*") if _.is_file())
    print(f"built site/ ({n} pages, {files} files) and {BUNDLE.name} ({size / 1e6:.2f} MB)")
