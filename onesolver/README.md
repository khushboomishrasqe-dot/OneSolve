# OneSolver website

Premium, futuristic 3D website for OneSolver (Hyderabad, India). One source, two outputs:

| Output | Use |
| --- | --- |
| `site/` | The deployable website: 29 pages with their own URLs, SEO tags, JSON-LD, sitemap and `robots.txt`. |
| `OneSolver-Site-Preview.html` | Every page in one self-contained file (2.6 MB) for previewing and sharing. Opens by double-click, no server needed. |

## Before you launch

Edit `site.config.json`, then run `python3 build.py`.

| Key | What it changes |
| --- | --- |
| `site_url` | Canonical URLs, sitemap, `robots.txt`, structured data. Currently the placeholder `https://onesolver.example`. |
| `business_email` | Contact page, legal pages, footer email icon, Organization schema. Empty shows "To be configured". |
| `whatsapp` | Contact page WhatsApp link and footer WhatsApp icon. Empty shows "Business number to be added". |
| `form_endpoint_contact`, `form_endpoint_demo` | Where the two forms POST their JSON (for example a Formspree endpoint). Until set, a submitted form shows a "Preview mode" success message and sends nothing. |
| `lastmod` | Date written into the sitemap. |

Still to do by hand:

- Social links: the LinkedIn and Instagram icons in the footer (`src/layout.html`) show a "to be added" note until they point to real profiles.
- Legal pages are templates dated December 2026. Read them against how you actually work before publishing.
- The demo form's budget ranges, the "areas we serve" list and the contact page heading are drafts to confirm.
- Portfolio cards say "case study in progress" until the current version of each project is verified.

## Deploy

Upload the contents of `site/` to any static host over HTTPS. `404.html` is the not-found page.

## Editing

- `src/pages/` and `src/pages/insights/` — page content
- `src/data/*.json` — services, FAQs, work, industries, insights
- `src/layout.html` — header, footer, icons
- `src/styles.css` — design system (black, red and white theme, Sora and Inter embedded)
- `src/app.js` — interactions and the preview router
- `src/scenes.js` — the Three.js scenes (home hero, free-demo concept, 3D showcase)

The build needs Python 3 with Pillow.

## 3D

Three.js r160 is bundled locally (`assets/vendor/three.iife.min.js`). It powers the site-wide background (a flowing red energy field that follows the pointer and scroll), the free-demo concept panel and the draggable 3D showcase. The home hero's website preview is plain HTML and CSS. Scenes pause off-screen, respect reduced-motion settings and fall back to a CSS glow if WebGL is unavailable.

## Old files

`index.html`, `src/index.html`, `assets/case-*.jpg` and `noc.jpg` are from the earlier single-file version. They are not part of this build and can be deleted.
