#!/usr/bin/env python3
"""Собирает отдельные страницы victoriapsu.ru из build/content.py.

Что делает:
  - assets/site.css  — стили главной (берутся из <style> в index.html) + стили статей;
  - <slug>/index.html для страниц услуг и voprosy/<slug>/index.html для ответов;
  - voprosy/index.html — список ответов;
  - sitemap.xml и llms.txt — со всеми адресами.

Запуск из корня репозитория:  python3 build/build_pages.py
Главная (index.html) этим скриптом не меняется.
"""
import hashlib
import html
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "build"))
import content as C  # noqa: E402

SITE = "https://victoriapsu.ru"
PERSON_ID = SITE + "/#person"
SERVICE_ID = SITE + "/#service"
WEBSITE_ID = SITE + "/#website"

ARTICLE_CSS = """
/* ─── ОТДЕЛЬНЫЕ СТРАНИЦЫ (генерирует build/build_pages.py) ─── */
.page{padding-top:clamp(104px,14vw,148px);padding-bottom:clamp(56px,8vw,96px)}
.article{max-width:calc(760px + 2*var(--gutter))}
.crumbs{font-size:14px;color:var(--ink-3);margin-bottom:24px;display:flex;flex-wrap:wrap;gap:6px}
.crumbs a{color:var(--ink-2);text-decoration:underline;text-underline-offset:3px;text-decoration-thickness:1px;text-decoration-color:var(--line-2)}
.crumbs a:hover{color:var(--ink)}
.article-title{font-size:clamp(32px,4.4vw,50px);line-height:1.08;letter-spacing:-.025em;color:var(--ink)}
.article-lead{font-size:clamp(18px,1.6vw,21px);line-height:1.55;color:var(--ink);margin-top:20px}
.byline{font-size:14px;color:var(--ink-3);margin-top:20px;padding-bottom:28px;border-bottom:1px solid var(--line)}
.article h2{font-size:clamp(24px,2.4vw,30px);line-height:1.2;letter-spacing:-.015em;margin-top:48px;color:var(--ink)}
.article p{margin-top:16px;color:var(--ink-2);max-width:68ch}
.article-list{list-style:none;margin-top:16px;display:grid;gap:10px;max-width:68ch}
.article-list li{position:relative;padding-left:26px;color:var(--ink-2)}
.article-list li::before{content:"";position:absolute;left:4px;top:.72em;width:8px;height:8px;border-radius:50%;background:var(--gold)}
.article a.inline{color:var(--accent-soft);text-decoration:underline;text-underline-offset:3px;text-decoration-thickness:1px}
.article a.inline:hover{color:var(--accent)}
.note{margin-top:40px;padding:20px 24px;border-radius:var(--r-md);background:var(--bg2);border-left:3px solid var(--gold);color:var(--ink-2);font-size:16px;line-height:1.6}
.note strong{color:var(--ink)}
.cta-box{margin-top:56px;padding:clamp(24px,4vw,40px);border-radius:var(--r-lg);background:var(--accent);color:var(--accent-ink)}
.article .cta-box h2{margin-top:0;color:var(--accent-ink)}
.article .cta-box p,.cta-prices li{color:color-mix(in srgb,var(--accent-ink) 86%,transparent)}
.cta-prices{list-style:none;margin-top:16px;display:grid;gap:6px}
.cta-actions{display:flex;flex-wrap:wrap;gap:12px;margin-top:24px}
.cta-box .btn-primary{background:var(--accent-ink);color:var(--accent)}
.cta-box .btn-primary:hover{background:var(--accent-ink);box-shadow:none;opacity:.92}
.btn-ghost{border:1px solid color-mix(in srgb,var(--accent-ink) 45%,transparent);color:var(--accent-ink)}
.btn-ghost:hover{background:color-mix(in srgb,var(--accent-ink) 12%,transparent)}
.article-faq .faq-list{margin-top:20px}
.link-list{list-style:none;margin-top:16px;display:grid;gap:8px}
.link-list a{display:flex;justify-content:space-between;align-items:center;gap:16px;padding:16px 20px;border-radius:var(--r-sm);background:var(--surface);border:1px solid var(--line);color:var(--ink);font-weight:500;line-height:1.4;transition:border-color .2s}
.link-list a:hover{border-color:var(--line-2)}
.link-list a small{display:block;font-weight:400;color:var(--ink-3);font-size:14px;margin-top:4px}
.link-list .icon{width:18px;height:18px;color:var(--ink-3);flex-shrink:0}
@media (max-width:520px){.note{padding:18px}.link-list a{padding:14px 16px}}
"""

YM_ID = 114778153
CHANNEL_URL = "https://t.me/victoria_psyyy"

METRIKA_HEAD = f"""<!-- Yandex.Metrika counter (вебвизор выключен; цели: lead_form, click_phone, click_telegram) -->
<script type="text/javascript">
    window.YM_ID = {YM_ID};
    (function(m,e,t,r,i,k,a){{
        m[i]=m[i]||function(){{(m[i].a=m[i].a||[]).push(arguments)}};
        m[i].l=1*new Date();
        for (var j = 0; j < document.scripts.length; j++) {{if (document.scripts[j].src === r) {{ return; }}}}
        k=e.createElement(t),a=e.getElementsByTagName(t)[0],k.async=1,k.src=r,a.parentNode.insertBefore(k,a)
    }})(window, document,'script','https://mc.yandex.ru/metrika/tag.js?id={YM_ID}', 'ym');
    ym({YM_ID}, 'init', {{ssr:true, clickmap:true, referrer: document.referrer, url: location.href, accurateTrackBounce:true, trackLinks:true}});
</script>
<!-- /Yandex.Metrika counter -->"""

METRIKA_NOSCRIPT = f'<noscript><div><img src="https://mc.yandex.ru/watch/{YM_ID}" style="position:absolute; left:-9999px;" alt="" /></div></noscript>'

# То же, что на главной: первый заход за 30 дней (для строки «Источник» в заявке) и цели кликов.
PAGE_JS = """(function(){
  var n=document.getElementById('nav');function f(){n.classList.toggle('scrolled',window.scrollY>8)}f();window.addEventListener('scroll',f,{passive:true});
  function track(g){try{if(window.ym&&window.YM_ID)ym(window.YM_ID,'reachGoal',g)}catch(e){}}
  try{
    var KEY='vp_first_touch',now=Date.now(),old=JSON.parse(localStorage.getItem(KEY)||'null');
    if(!(old&&now-old.t<30*864e5)){
      var u=new URL(location.href),ref=document.referrer,host=ref?new URL(ref).hostname.replace(/^www\\./,''):'';
      localStorage.setItem(KEY,JSON.stringify({t:now,ref:host&&host!==location.hostname?host:'',
        utm:['utm_source','utm_medium','utm_campaign'].map(function(k){return u.searchParams.get(k)}).filter(Boolean).join(' / '),
        page:u.pathname}));
    }
  }catch(e){}
  document.querySelectorAll('a[href^="tel:"]').forEach(function(a){a.addEventListener('click',function(){track('click_phone')})});
  document.querySelectorAll('a[href*="t.me/"]').forEach(function(a){a.addEventListener('click',function(){track('click_telegram')})});
})();"""

SPRITE = """<svg width="0" height="0" style="position:absolute" aria-hidden="true">
  <symbol id="i-arrow" viewBox="0 0 24 24"><path d="M5 12h14M13 6l6 6-6 6"/></symbol>
  <symbol id="i-chev" viewBox="0 0 24 24"><path d="M9 6l6 6-6 6"/></symbol>
</svg>"""


def esc(s):
    return html.escape(s, quote=True)


def typo(s):
    """Неразрывные пробелы в ценах и после коротких предлогов не трогаем — только цены/минуты."""
    s = re.sub(r"(\d) (000) ₽", "\\1\u00a0\\2\u00a0₽", s)
    s = re.sub(r"(\d+) (минут)", "\\1\u00a0\\2", s)
    return s


def inline(s):
    """Текст -> HTML: экранирование, **жирный**, [ссылка](/url/)."""
    s = esc(typo(s))
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"\[(.+?)\]\((/[^)\s]*)\)", r'<a class="inline" href="\2">\1</a>', s)
    return s


def plain(s):
    """Текст для JSON-LD и meta: без разметки ссылок и звёздочек."""
    s = re.sub(r"\[(.+?)\]\((/[^)\s]*)\)", r"\1", s)
    s = s.replace("**", "")
    return typo(s)


def url_of(item):
    if item.get("kind") == "service":
        return f"{SITE}/{item['slug']}/"
    return f"{SITE}/voprosy/{item['slug']}/"


def path_of(item):
    if item.get("kind") == "service":
        return f"/{item['slug']}/"
    return f"/voprosy/{item['slug']}/"


def all_items():
    return {x["slug"]: x for x in C.SERVICES + C.ANSWERS}


def head(title, description, canonical, css_href, ld, og_type="article"):
    return f"""<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="UTF-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover"/>
<title>{esc(title)}</title>
<meta name="description" content="{esc(plain(description))}"/>
<link rel="canonical" href="{canonical}"/>
<meta name="theme-color" content="#faf7f2" media="(prefers-color-scheme: light)"/>
<meta name="theme-color" content="#16120e" media="(prefers-color-scheme: dark)"/>
<meta name="color-scheme" content="light dark"/>
<meta property="og:type" content="{og_type}"/>
<meta property="og:locale" content="ru_RU"/>
<meta property="og:site_name" content="Виктория Бирюкова — психолог-консультант"/>
<meta property="og:url" content="{canonical}"/>
<meta property="og:title" content="{esc(title)}"/>
<meta property="og:description" content="{esc(plain(description))}"/>
<meta property="og:image" content="{SITE}/og-image.jpg"/>
<meta property="og:image:width" content="1200"/>
<meta property="og:image:height" content="630"/>
<meta name="twitter:card" content="summary_large_image"/>
<meta name="robots" content="index, follow, max-image-preview:large"/>
<link rel="icon" href="/favicon.ico" sizes="any"/>
<link rel="icon" href="/favicon.svg" type="image/svg+xml"/>
<link rel="apple-touch-icon" href="/apple-touch-icon.png"/>
<link rel="preconnect" href="https://fonts.googleapis.com"/>
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin/>
<link href="https://fonts.googleapis.com/css2?family=Onest:wght@400;500;600;700&family=Lora:ital,wght@1,400;1,500&display=swap" rel="stylesheet"/>
<link rel="stylesheet" href="{css_href}"/>
<script type="application/ld+json">
{json.dumps(ld, ensure_ascii=False, indent=2)}
</script>
{METRIKA_HEAD}
</head>"""


def header():
    return """<body>
""" + METRIKA_NOSCRIPT + """
<a class="skip" href="#main">Перейти к содержанию</a>
""" + SPRITE + """
<header class="nav" id="nav">
  <a class="nav-logo" href="/" aria-label="Виктория Бирюкова — на главную">Виктория Бирюкова</a>
  <nav class="nav-links" aria-label="Разделы">
    <a href="/#about">Обо мне</a>
    <a href="/#prices">Стоимость</a>
    <a href="/voprosy/">Вопросы</a>
    <a href="/#booking">Контакты</a>
  </nav>
  <a href="/#booking" class="btn btn-primary">Записаться</a>
</header>
"""


def footer():
    return """
<footer class="footer">
  <div class="wrap">
    <div class="footer-top">
      <div>
        <div class="footer-brand">Виктория Бирюкова</div>
        <p>Психолог-консультант, семейный психолог. Онлайн и очно в Москве.</p>
      </div>
      <nav class="footer-links" aria-label="Нижнее меню">
        <a href="/">Главная</a>
        <a href="/konsultaciya-dlya-par/">Для пар и семей</a>
        <a href="/individualnaya-konsultaciya/">Индивидуально</a>
        <a href="/semejnyj-psiholog-onlajn/">Онлайн</a>
        <a href="/voprosy/">Вопросы</a>
        <a href="/#booking">Запись</a>
        <a href="https://t.me/victoria_psyy" target="_blank" rel="noopener">Telegram</a>
        <a href="https://t.me/victoria_psyyy" target="_blank" rel="noopener">Канал «Дело не в этом»</a>
        <a href="tel:+79067277691">+7 906 727-76-91</a>
      </nav>
    </div>
    <div class="footer-bottom">
      <span>© 2026 Самозанятая Бирюкова В.&nbsp;А.</span>
      <span><a href="/#privacy">Политика конфиденциальности</a>&nbsp;·&nbsp;<a href="/#terms">Условия оказания услуг</a></span>
    </div>
  </div>
</footer>
<script>
""" + PAGE_JS + """
</script>
</body>
</html>
"""


def render_sections(sections):
    out = []
    for h2, blocks in sections:
        out.append(f"  <h2>{inline(h2)}</h2>")
        for b in blocks:
            if isinstance(b, list):
                lis = "\n".join(f"    <li>{inline(x)}</li>" for x in b)
                out.append(f'  <ul class="article-list">\n{lis}\n  </ul>')
            else:
                out.append(f"  <p>{inline(b)}</p>")
    return "\n".join(out)


def render_faq(faq):
    if not faq:
        return ""
    items = "\n".join(
        f"""    <details class="faq-item">
      <summary>{inline(q)}<svg class="icon" aria-hidden="true"><use href="#i-chev"/></svg></summary>
      <p>{inline(a)}</p>
    </details>""" for q, a in faq)
    return f"""
  <section class="article-faq" aria-labelledby="faq-title">
    <h2 id="faq-title">Частые вопросы</h2>
    <div class="faq-list">
{items}
    </div>
  </section>"""


def render_related(slugs, title="Ещё по теме"):
    items = all_items()
    lis = []
    for s in slugs:
        it = items[s]
        lis.append(f'    <li><a href="{path_of(it)}"><span>{esc(it["h1"])}</span>'
                   f'<svg class="icon" aria-hidden="true"><use href="#i-arrow"/></svg></a></li>')
    return f"""
  <nav class="related" aria-label="{esc(title)}">
    <h2>{esc(title)}</h2>
    <ul class="link-list">
{chr(10).join(lis)}
    </ul>
  </nav>"""


def cta():
    return """
  <section class="cta-box" aria-labelledby="cta-title">
    <h2 id="cta-title">Записаться на консультацию</h2>
    <ul class="cta-prices">
      <li>Консультация по отношениям для пар и семей — 90&nbsp;минут, 7&nbsp;000&nbsp;₽</li>
      <li>Индивидуальная консультация — 55&nbsp;минут, 5&nbsp;000&nbsp;₽</li>
      <li>Онлайн в Яндекс Телемосте или очно в Москве</li>
    </ul>
    <p>Оставьте заявку — свяжусь с вами в течение нескольких часов, и мы подберём удобное время.</p>
    <div class="cta-actions">
      <a href="/#booking" class="btn btn-primary">Оставить заявку</a>
      <a href="https://t.me/victoria_psyy" class="btn btn-ghost" target="_blank" rel="noopener">Написать в Telegram</a>
    </div>
  </section>"""


def person_node():
    return {"@type": "Person", "@id": PERSON_ID, "name": "Виктория Бирюкова",
            "jobTitle": "Психолог-консультант, семейный психолог", "url": SITE + "/",
            "sameAs": ["https://t.me/victoria_psyy", CHANNEL_URL]}


def faq_node(url, faq):
    return {"@type": "FAQPage", "@id": url + "#faq",
            "mainEntity": [{"@type": "Question", "name": plain(q),
                            "acceptedAnswer": {"@type": "Answer", "text": plain(a)}} for q, a in faq]}


def crumbs_node(url, trail):
    return {"@type": "BreadcrumbList", "@id": url + "#breadcrumbs",
            "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": u}
                                for i, (n, u) in enumerate(trail)]}


def crumbs_html(trail):
    parts = []
    for i, (n, u) in enumerate(trail):
        if i < len(trail) - 1:
            parts.append(f'<a href="{u.replace(SITE, "") or "/"}">{esc(n)}</a><span aria-hidden="true">/</span>')
        else:
            parts.append(f'<span aria-current="page">{esc(n)}</span>')
    return '  <nav class="crumbs" aria-label="Навигация">' + "".join(parts) + "</nav>"


def page_item(item, css_href):
    url = url_of(item)
    is_service = item.get("kind") == "service"
    if is_service:
        trail = [("Главная", SITE + "/"), (item["eyebrow"], url)]
    else:
        trail = [("Главная", SITE + "/"), ("Вопросы", SITE + "/voprosy/"), (item["h1"], url)]
    graph = [person_node(), crumbs_node(url, trail)]
    if is_service:
        fmt = item.get("format_note", "онлайн или очно в Москве")
        offers = [{"@type": "Offer", "name": o["name"], "price": str(o["price"]), "priceCurrency": "RUB",
                   "url": url, "description": f"{o['minutes']} минут, {fmt}"}
                  for o in item["offers"]] if item.get("offers") else \
                 {"@type": "Offer", "price": str(item["price"]), "priceCurrency": "RUB",
                  "url": url, "description": f"{item['minutes']} минут, {fmt}"}
        graph.append({
            "@type": "Service", "@id": url + "#service", "name": item["eyebrow"],
            "description": plain(item["description"]), "url": url,
            "serviceType": "Психологическое консультирование",
            "provider": {"@id": PERSON_ID},
            "areaServed": item.get("area_served",
                                   [{"@type": "City", "name": "Москва"}, {"@type": "Country", "name": "Россия"}]),
            "offers": offers,
        })
        graph.append({"@type": "WebPage", "@id": url, "url": url, "name": item["title"],
                      "inLanguage": "ru", "isPartOf": {"@id": WEBSITE_ID},
                      "about": {"@id": url + "#service"}, "breadcrumb": {"@id": url + "#breadcrumbs"}})
    else:
        graph.append({"@type": "Article", "@id": url + "#article", "headline": item["h1"],
                      "description": plain(item["description"]), "inLanguage": "ru",
                      "author": {"@id": PERSON_ID}, "publisher": {"@id": PERSON_ID},
                      "datePublished": C.PUBLISHED, "dateModified": C.PUBLISHED,
                      "image": SITE + "/og-image.jpg",
                      "mainEntityOfPage": url, "isPartOf": {"@id": WEBSITE_ID}})
    if item.get("faq"):
        graph.append(faq_node(url, item["faq"]))
    ld = {"@context": "https://schema.org", "@graph": graph}

    eyebrow = item["eyebrow"] if is_service else "Вопросы и ответы"
    safety = f'\n  <aside class="note">{inline(C.SAFETY_NOTE)}</aside>' if item.get("safety") else ""
    body = f"""
<main id="main" class="page">
<article class="wrap article">
{crumbs_html(trail)}
  <span class="eyebrow">{esc(eyebrow)}</span>
  <h1 class="article-title">{inline(item['h1'])}</h1>
  <p class="article-lead">{inline(item['lead'])}</p>
  <p class="byline">Виктория Бирюкова, психолог-консультант, семейный психолог · {item.get('published_human', C.PUBLISHED_HUMAN)}</p>
{render_sections(item['sections'])}{safety}{cta()}{render_faq(item.get('faq'))}{render_related(item.get('related', []))}
</article>
</main>"""
    return head(item["title"], item["description"], url, css_href, ld,
                og_type="website" if is_service else "article") + header() + body + footer()


def page_index(css_href):
    url = SITE + "/voprosy/"
    trail = [("Главная", SITE + "/"), ("Вопросы", url)]
    items = C.ANSWERS
    ld = {"@context": "https://schema.org", "@graph": [
        person_node(), crumbs_node(url, trail),
        {"@type": "CollectionPage", "@id": url, "url": url, "name": "Вопросы семейному психологу",
         "inLanguage": "ru", "isPartOf": {"@id": WEBSITE_ID}, "author": {"@id": PERSON_ID},
         "hasPart": [{"@id": url_of(x) + "#article"} for x in items]},
        {"@type": "ItemList", "@id": url + "#list",
         "itemListElement": [{"@type": "ListItem", "position": i + 1, "url": url_of(x), "name": x["h1"]}
                             for i, x in enumerate(items)]},
    ]}
    lis = "\n".join(
        f'    <li><a href="{path_of(x)}"><span>{esc(x["h1"])}<small>{esc(plain(x["description"]))}</small></span>'
        f'<svg class="icon" aria-hidden="true"><use href="#i-arrow"/></svg></a></li>' for x in items)
    def svc_note(x):
        if x.get("listing"):
            return esc(typo(x["listing"]))
        return f'{x["minutes"]}&nbsp;минут, {x["price"]//1000}&nbsp;000&nbsp;₽ · онлайн или очно в Москве'
    svc = "\n".join(
        f'    <li><a href="{path_of(x)}"><span>{esc(x["eyebrow"])}<small>{svc_note(x)}</small></span>'
        f'<svg class="icon" aria-hidden="true"><use href="#i-arrow"/></svg></a></li>' for x in C.SERVICES)
    body = f"""
<main id="main" class="page">
<article class="wrap article">
{crumbs_html(trail)}
  <span class="eyebrow">Вопросы и ответы</span>
  <h1 class="article-title">Вопросы семейному психологу</h1>
  <p class="article-lead">Короткие ответы на то, о чём чаще всего спрашивают перед первой встречей: когда идти к семейному психологу, как проходит консультация пары, что делать, если партнёр не хочет, и как выбрать специалиста.</p>
  <p class="byline">Виктория Бирюкова, психолог-консультант, семейный психолог</p>
  <h2>Ответы</h2>
  <ul class="link-list">
{lis}
  </ul>
  <h2>Консультации</h2>
  <ul class="link-list">
{svc}
  </ul>{cta()}
</article>
</main>"""
    return head("Вопросы семейному психологу — Виктория Бирюкова", "Ответы семейного психолога Виктории Бирюковой: когда паре пора к психологу, как проходит первая консультация, что делать, если партнёр не хочет, онлайн или очно, как выбрать специалиста.", url, css_href, ld, og_type="website") + header() + body + footer()


def write(rel, text):
    p = os.path.join(ROOT, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(text)
    return rel


def build_css():
    src = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    m = re.search(r"<style>(.*?)</style>", src, re.S)
    if not m:
        sys.exit("ERROR: не нашёл <style> в index.html")
    css = "/* Стили главной (index.html) — генерируется build/build_pages.py, руками не править */\n" + m.group(1).strip() + "\n" + ARTICLE_CSS
    write("assets/site.css", css)
    ver = hashlib.md5(css.encode()).hexdigest()[:8]
    return f"/assets/site.css?v={ver}"


def build_sitemap():
    latest = max([C.PUBLISHED] + [x.get("published", C.PUBLISHED) for x in C.SERVICES + C.ANSWERS])
    urls = [(SITE + "/", latest)]
    urls += [(url_of(x), x.get("published", C.PUBLISHED)) for x in C.SERVICES]
    urls += [(SITE + "/voprosy/", latest)]
    urls += [(url_of(x), x.get("published", C.PUBLISHED)) for x in C.ANSWERS]
    rows = "\n".join(f"  <url>\n    <loc>{u}</loc>\n    <lastmod>{d}</lastmod>\n  </url>" for u, d in urls)
    write("sitemap.xml", f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{rows}\n</urlset>\n')
    return len(urls)


def build_llms():
    p = os.path.join(ROOT, "llms.txt")
    s = open(p, encoding="utf-8").read()
    s = re.split(r"\n## Страницы сайта\n", s)[0].rstrip() + "\n"
    lines = ["", "## Страницы сайта", ""]
    for x in C.SERVICES:
        lines.append(f"- [{x['eyebrow']}]({url_of(x)}): {plain(x['description'])}")
    lines.append(f"- [Вопросы семейному психологу]({SITE}/voprosy/): список ответов.")
    for x in C.ANSWERS:
        lines.append(f"- [{x['h1']}]({url_of(x)}): {plain(x['description'])}")
    with open(p, "w", encoding="utf-8") as f:
        f.write(s + "\n".join(lines) + "\n")


def main():
    css_href = build_css()
    written = ["assets/site.css"]
    for x in C.SERVICES:
        written.append(write(f"{x['slug']}/index.html", page_item(x, css_href)))
    for x in C.ANSWERS:
        written.append(write(f"voprosy/{x['slug']}/index.html", page_item(x, css_href)))
    written.append(write("voprosy/index.html", page_index(css_href)))
    n = build_sitemap()
    build_llms()
    print("\n".join(written))
    print(f"sitemap.xml: {n} адресов; llms.txt обновлён")


if __name__ == "__main__":
    main()
