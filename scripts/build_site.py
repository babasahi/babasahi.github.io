"""Build crawlable bilingual portfolio pages from the existing home template.

Run with Python's standard library only: python3 scripts/build_site.py.
The home template is the source for project descriptions, engineering notes,
store links, and screenshots, so project pages never invent additional claims.
"""

import argparse
from copy import deepcopy
import hashlib
from html import escape
from html.parser import HTMLParser
import json
from pathlib import Path
import shutil
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://babasahi.github.io"
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}
APPS = [
    {"slug": "estaraht", "names": ("Estaraht", "استرحت"), "index": 0, "category": "HealthApplication", "scope": ("Solo full-stack development", "تطوير المنصة بالكامل، بمفردي"), "features": [("Patient and therapist apps from a shared Flutter codebase.", "تطبيقا المستفيد والمعالج من كود Flutter مشترك."), ("Express and Supabase backend, with a React admin dashboard.", "خادم بـ Express وSupabase، ولوحة إدارة بـ React."), ("Scheduled video consultations, with Stripe and Bankily payments.", "حجز جلسات فيديو، مع الدفع عبر Stripe وبنكيلي.")], "tech": "Flutter · Express · Supabase · React · Agora · Stripe · Bankily"},
    {"slug": "4s", "names": ("4s", "4s"), "index": 1, "category": "SportsApplication", "scope": ("Flutter mobile app development", "تطوير تطبيق الجوال باستخدام Flutter"), "features": [("Court and coach booking in one club app.", "حجز الملاعب والمدربين من تطبيق واحد للنادي."), ("Card and installment payments with Moyasar and Tabby.", "الدفع بالبطاقة والتقسيط عبر Moyasar وTabby."), ("An offline booking and payment demo, with separate test suites for demo and live modes.", "تجربة للحجز والدفع دون الاتصال بالخادم، واختبارات مستقلة للنسخة التجريبية والفعلية.")]},
    {"slug": "ohdah", "names": ("Ohdah", "عهدة"), "index": 2, "category": "BusinessApplication", "scope": ("Flutter mobile app development", "تطوير تطبيق الجوال باستخدام Flutter"), "features": [("Receipt capture and AI-assisted data extraction.", "تصوير الفواتير واستخراج بياناتها بالذكاء الاصطناعي."), ("A review and approval flow with retry handling.", "مراجعة بيانات الفاتورة وإرسالها للاعتماد، مع معالجة إعادة المحاولة."), ("Two separately branded apps with a shared design system.", "تطبيقان بهويتين مختلفتين، يشتركان في نظام تصميم واحد.")]},
    {"slug": "rankboard", "names": ("Rankboard", "Rankboard"), "index": 3, "category": "LifestyleApplication", "scope": ("Flutter mobile app development", "تطوير تطبيق الجوال باستخدام Flutter"), "features": [("Restaurant voting and rankings for Riyadh.", "التصويت للمطاعم وترتيبها في الرياض."), ("Arabic and English interfaces.", "واجهات بالعربية والإنجليزية."), ("Accessibility identifiers that keep automated tests independent of the interface language.", "معرّفات لعناصر الواجهة تتيح الاختبار الآلي دون الاعتماد على لغة العرض.")]},
    {"slug": "courta", "names": ("Courta", "Courta"), "index": 4, "category": "SportsApplication", "scope": ("Flutter mobile app development", "تطوير تطبيق الجوال باستخدام Flutter"), "features": [("Tennis, padel, and Pilates bookings.", "حجز التنس والبادل والبيلاتس."), ("Pricing and schedules adapted to the club.", "أسعار ومواعيد تتوافق مع نظام النادي."), ("Session pricing keyed to both the booking time and duration.", "تسعير يربط كل حجز بوقته ومدته.")]},
    {"slug": "fares-academy", "names": ("Fares Academy", "أكاديمية فارس"), "index": 5, "category": "SportsApplication", "scope": ("Flutter mobile app development", "تطوير تطبيق الجوال باستخدام Flutter"), "features": [("Multi-sport bookings and subscription management.", "حجز الأنشطة الرياضية وإدارة الاشتراكات."), ("Card and Apple Pay checkout.", "الدفع بالبطاقة وApple Pay."), ("A payment SDK migration and consistent payment status across screens.", "نقل الدفع إلى الحزمة الجديدة وتوحيد التحقق من حالة العملية بين الشاشات.")]},
    {"slug": "nomad-circle", "names": ("Nomad Circle", "Nomad Circle"), "index": 6, "category": "TravelApplication", "scope": ("Flutter mobile app development", "تطوير تطبيق الجوال باستخدام Flutter"), "features": [("Curated Saudi experiences and concierge booking requests.", "تجارب مختارة في السعودية وطلبات حجز يتولاها فريق مختص."), ("Membership management and passwordless sign-in.", "إدارة العضوية وتسجيل الدخول دون كلمة مرور."), ("Booking integration with an evolving API and demo data isolated per feature.", "ربط الحجز بخادم قيد التطوير، وفصل البيانات التجريبية لكل ميزة.")]},
    {"slug": "flex", "names": ("Flex", "Flex"), "index": 7, "category": "SportsApplication", "scope": ("Flutter mobile app development", "تطوير تطبيق الجوال باستخدام Flutter"), "features": [("Tournament registration, payments, and player rankings.", "التسجيل في البطولات والدفع وترتيب اللاعبين."), ("A shared codebase also used by the Saudi Padel Federation app.", "كود مشترك يشغّل أيضًا تطبيق الاتحاد السعودي للبادل."), ("Brand configuration and a shared continuous integration pipeline.", "إعدادات لكل هوية ومسار مشترك للتكامل والنشر المستمر.")]},
]


class Node:
    def __init__(self, tag="", attrs=None, children=None):
        self.tag, self.attrs, self.children = tag, dict(attrs or []), children or []

    def walk(self):
        yield self
        for child in self.children:
            if isinstance(child, Node):
                yield from child.walk()

    def first(self, *, tag=None, cls=None):
        return next(n for n in self.walk() if (tag is None or n.tag == tag) and (cls is None or cls in n.attrs.get("class", "").split()))

    def text(self):
        return "".join(child.text() if isinstance(child, Node) else child for child in self.children)

    def render(self):
        if not self.tag:
            return "".join(child.render() if isinstance(child, Node) else escape(child) for child in self.children)
        attrs = "".join(" " + key + (f'="{escape(value, quote=True)}"' if value is not None else "") for key, value in self.attrs.items())
        if self.tag in VOID:
            return f"<{self.tag}{attrs} />"
        body = "".join(child.render() if isinstance(child, Node) else child if self.tag in {"script", "style"} else escape(child) for child in self.children)
        return f"<{self.tag}{attrs}>{body}</{self.tag}>"


class Parser(HTMLParser):
    def __init__(self, source):
        super().__init__(convert_charrefs=True)
        self.root = Node()
        self.stack = [self.root]
        self.feed(source)
        self.close()
        if len(self.stack) != 1:
            raise ValueError("Unclosed HTML element in template")

    def handle_starttag(self, tag, attrs):
        node = Node(tag, attrs)
        self.stack[-1].children.append(node)
        if tag not in VOID:
            self.stack.append(node)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        if tag in VOID:
            return
        if self.stack[-1].tag != tag:
            raise ValueError(f"Unexpected closing tag: {tag}; expected {self.stack[-1].tag}")
        self.stack.pop()

    def handle_data(self, data):
        self.stack[-1].children.append(data)


def language_index(lang):
    return int(lang == "ar")


def localize(node, lang):
    node = deepcopy(node)
    for item in node.walk():
        if lang == "ar":
            if "data-ar" in item.attrs:
                item.children = [item.attrs["data-ar"]]
            for source, target in [("data-ar-alt", "alt"), ("data-ar-label", "aria-label"), ("data-ar-title", "title"), ("data-ar-content", "content"), ("data-ar-src", "src")]:
                if source in item.attrs:
                    item.attrs[target] = item.attrs[source]
        item.attrs = {key: value for key, value in item.attrs.items() if not key.startswith("data-ar")}
        # Root-relative assets also work on deeply nested project and language URLs.
        for attr in ("src", "href"):
            if item.attrs.get(attr, "").startswith("assets/"):
                item.attrs[attr] = "/" + item.attrs[attr]
    return node


def text(node, lang):
    return " ".join(localize(node, lang).text().split())


def home_path(lang):
    return "/ar/" if lang == "ar" else "/"


def app_path(app, lang):
    return home_path(lang) + "work/" + app["slug"] + "/"


def href(path):
    return BASE + path


def fragment(source):
    return Parser(source).root.children


def asset_url(asset):
    path = asset.lstrip("/").split("?")[0]
    digest = hashlib.sha256((ROOT / path).read_bytes()).hexdigest()[:12]
    return "/" + path + "?v=" + digest


def person(lang):
    return {"@type": "Person", "@id": BASE + "/#saleh-dahi", "name": "Saleh Dahi", "alternateName": ["صالح داهي", "babasahi"], "url": BASE + "/", "jobTitle": "Flutter and mobile app developer", "description": "Mobile developer based in Mauritania with four years of Flutter experience, serving clients in Saudi Arabia and the Gulf.", "homeLocation": {"@type": "Country", "name": "Mauritania"}, "email": "mailto:babesalehmahfoud@gmail.com", "sameAs": ["https://github.com/babasahi", "https://www.linkedin.com/in/babasahi/", "https://www.upwork.com/freelancers/~01959b256c3a4ced6d"], "knowsAbout": ["Flutter", "Dart", "Mobile app development", "Riverpod", "Firebase", "Supabase", "Arabic and English interfaces", "Mobile payments", "Booking applications"]}


def app_schema(app, article, lang):
    gallery = localize(article.first(cls="gallery"), lang)
    screenshots = [href(n.attrs["src"]) for n in gallery.walk() if n.tag == "img"]
    stores = [n.attrs["href"] for n in article.first(cls="store-links").walk() if n.tag == "a"]
    description = article.first(cls="solo__desc" if app["index"] == 0 else "project__desc")
    result = {"@type": "MobileApplication", "@id": href(app_path(app, "en")) + "#app", "name": app["names"][0], "url": href(app_path(app, "en")), "description": text(description, lang), "applicationCategory": app["category"], "operatingSystem": "iOS, Android" if any("play.google.com" in s for s in stores) else "iOS", "sameAs": stores, "installUrl": stores, "screenshot": screenshots, "image": href("/assets/img/social/" + app["slug"] + ".png"), "contributor": {"@id": BASE + "/#saleh-dahi"}}
    if app["names"][0] != app["names"][1]:
        result["alternateName"] = app["names"][1]
    if app["index"] == 0:
        result["creator"] = {"@id": BASE + "/#saleh-dahi"}
    return result


def head(original_head, lang, path, title, description, graph, social_slug="portfolio", alternative=None):
    result = localize(original_head, lang)
    # Keep the incumbent favicon, fonts, viewport, and theme. Replace page-specific SEO.
    kept = []
    for child in result.children:
        if isinstance(child, str):
            continue
        if child.tag == "title" or child.tag == "script":
            continue
        if child.tag == "meta" and (child.attrs.get("name") not in {None, "viewport", "theme-color"} or child.attrs.get("property")):
            continue
        if child.tag == "link" and child.attrs.get("rel") in {"canonical", "alternate"}:
            continue
        if child.tag == "link" and child.attrs.get("rel") == "stylesheet":
            child.attrs["href"] = asset_url("assets/css/style.css")
        kept.append(child)
    result.children = ["\n", Node("title", children=[title]), "\n", *kept]
    en_path = path.removeprefix("/ar") if lang == "ar" else path
    if not en_path:
        en_path = "/"
    ar_path = "/ar" + en_path
    if alternative:
        en_path, ar_path = alternative
    image = href("/assets/img/social/" + social_slug + ".png")
    for attrs in [
        {"name": "description", "content": description},
        {"name": "author", "content": "Saleh Dahi"},
        {"name": "robots", "content": "index, follow, max-image-preview:large"},
        {"property": "og:type", "content": "website"},
        {"property": "og:site_name", "content": "Saleh Dahi"},
        {"property": "og:title", "content": title},
        {"property": "og:description", "content": description},
        {"property": "og:url", "content": href(path)},
        {"property": "og:locale", "content": "ar_MR" if lang == "ar" else "en_US"},
        {"property": "og:locale:alternate", "content": "en_US" if lang == "ar" else "ar_MR"},
        {"property": "og:image", "content": image},
        {"property": "og:image:width", "content": "1200"},
        {"property": "og:image:height", "content": "630"},
        {"property": "og:image:type", "content": "image/png"},
        {"property": "og:image:alt", "content": ("أعمال صالح داهي في تطوير التطبيقات" if lang == "ar" else "Mobile app development work by Saleh Dahi")},
        {"name": "twitter:card", "content": "summary_large_image"},
        {"name": "twitter:title", "content": title},
        {"name": "twitter:description", "content": description},
        {"name": "twitter:image", "content": image},
        {"name": "twitter:image:alt", "content": ("أعمال صالح داهي" if lang == "ar" else "Work by Saleh Dahi")},
    ]:
        result.children += ["\n", Node("meta", attrs)]
    for attrs in [
        {"rel": "canonical", "href": href(path)},
        {"rel": "alternate", "hreflang": "en", "href": href(en_path)},
        {"rel": "alternate", "hreflang": "ar", "href": href(ar_path)},
        {"rel": "alternate", "hreflang": "x-default", "href": href(en_path)},
    ]:
        result.children += ["\n", Node("link", attrs)]
    result.children += ["\n", Node("script", {"type": "application/ld+json"}, [json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False, indent=2).replace("</", "<\\/")]), "\n"]
    return result


def chrome(template, lang, path, alternate):
    nav = localize(template.first(tag="nav"), lang)
    for n in nav.walk():
        if n.attrs.get("id") == "lang-toggle":
            n.tag = "a"
            n.attrs = {"id": "lang-toggle", "href": alternate, "lang": "en" if lang == "ar" else "ar", "hreflang": "en" if lang == "ar" else "ar", "aria-label": "Switch to English" if lang == "ar" else "التبديل إلى العربية"}
            n.children = ["English" if lang == "ar" else "عربي"]
        elif n.tag == "a" and n.attrs.get("href", "").startswith("#"):
            target = n.attrs["href"]
            n.attrs["href"] = home_path(lang) + ("" if target == "#top" else target)
    return nav


def website():
    return {"@type": "WebSite", "@id": BASE + "/#website", "url": BASE + "/", "name": "Saleh Dahi", "alternateName": ["صالح داهي", "babasahi"], "inLanguage": ["en", "ar"], "publisher": {"@id": BASE + "/#saleh-dahi"}}


def write_page(path, document):
    target = ROOT / path.lstrip("/") / "index.html"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("<!DOCTYPE html>\n" + document.render() + "\n", encoding="utf-8")


def generate():
    template = Parser((ROOT / "templates/home.html").read_text(encoding="utf-8")).root
    articles = [node for node in template.walk() if node.tag == "article"]
    assert len(articles) == len(APPS), "Every app needs its own project page"
    # Editorial changes retain the existing visual system and introduce actual name attribution.
    intro = template.first(cls="hero__intro").first(tag="span")
    intro.children = [intro.text().replace("I’m Saleh,", "I’m Saleh Dahi,")]
    intro.attrs["data-ar"] = intro.attrs["data-ar"].replace("أنا صالح،", "أنا صالح داهي،")
    work_title = next(n for n in template.walk() if n.attrs.get("id") == "work-title").first(tag="span")
    work_title.children = ["Apps developed by Saleh Dahi."]
    work_title.attrs["data-ar"] = "تطبيقات طوّرها صالح داهي."
    paths = []
    for lang in ("en", "ar"):
        i = language_index(lang)
        home = home_path(lang)
        doc = localize(template, lang).first(tag="html")
        doc.attrs.update({"lang": lang, "dir": "rtl" if lang == "ar" else "ltr"})
        app_nodes = [n for n in doc.walk() if n.tag == "article"]
        for app, article in zip(APPS, app_nodes):
            article.attrs["id"] = "project-" + app["slug"]
            title_node = article.first(tag="h3")
            title_node.children = [Node("a", {"href": app_path(app, lang), "class": "project-title-link"}, title_node.children)]
            body = article.first(cls="engineering__body")
            body.children += [Node("a", {"href": app_path(app, lang), "class": "text-link"}, ["تفاصيل مساهمتي في التطبيق" if lang == "ar" else "My work on this app"])]
        body = doc.first(tag="body")
        nav_index = next(i for i, child in enumerate(body.children) if isinstance(child, Node) and child.tag == "nav")
        body.children[nav_index] = chrome(template, lang, home, home_path("en" if lang == "ar" else "ar"))
        for n in doc.walk():
            if n.tag == "script" and "src" in n.attrs:
                n.attrs["src"] = asset_url("assets/js/main.js")
        title = ("Saleh Dahi | Flutter & Mobile App Developer", "صالح داهي | مطوّر تطبيقات Flutter والجوال")[i]
        description = ("Saleh Dahi (babasahi), Flutter developer with 4 years of experience and 8 shipped apps. Solo builder of Estaraht. Available for freelance projects and mobile roles.", "صالح داهي، مطوّر Flutter من موريتانيا بخبرة ٤ سنوات و٨ تطبيقات منشورة. طوّرت استرحت بالكامل، وأعمل مع عملاء في السعودية والخليج. متاح للمشاريع وفرص العمل.")[i]
        page_id = href(home) + "#webpage"
        graph = [website(), person(lang), {"@type": "ProfilePage", "@id": page_id, "url": href(home), "name": title, "description": description, "inLanguage": lang, "isPartOf": {"@id": BASE + "/#website"}, "mainEntity": {"@id": BASE + "/#saleh-dahi"}, "hasPart": [{"@id": href(app_path(a, lang)) + "#webpage"} for a in APPS]}, *[app_schema(app, article, lang) for app, article in zip(APPS, articles)]]
        doc.children[doc.children.index(doc.first(tag="head"))] = head(template.first(tag="head"), lang, home, title, description, graph)
        write_page(home, doc)
        paths.append(home)
        for app, article in zip(APPS, articles):
            path = app_path(app, lang)
            other_path = app_path(app, "en" if lang == "ar" else "ar")
            name = app["names"][i]
            role = app["scope"][i]
            source_desc = article.first(cls="solo__desc" if app["index"] == 0 else "project__desc")
            description_text = text(source_desc, lang)
            title = (f"{name} app — Flutter development by Saleh Dahi", f"تطبيق {name} — تطوير صالح داهي")[i]
            if app["index"] == 0:
                title = ("Estaraht — built solo by Saleh Dahi", "استرحت — منصة طوّرها صالح داهي بالكامل")[i]
            description = (f"Saleh Dahi’s work on {name}: {description_text}", f"مساهمة صالح داهي في تطبيق {name}: {description_text}")[i]
            page_id = href(path) + "#webpage"
            graph = [website(), person(lang), app_schema(app, article, lang), {"@type": "WebPage", "@id": page_id, "url": href(path), "name": title, "description": description, "inLanguage": lang, "isPartOf": {"@id": BASE + "/#website"}, "author": {"@id": BASE + "/#saleh-dahi"}, "about": [{"@id": href(app_path(app, "en")) + "#app"}, {"@id": BASE + "/#saleh-dahi"}], "mainEntity": {"@id": href(app_path(app, "en")) + "#app"}}, {"@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": 1, "name": "صالح داهي" if lang == "ar" else "Saleh Dahi", "item": href(home)}, {"@type": "ListItem", "position": 2, "name": name, "item": href(path)}]}]
            page = Node("html", {"lang": lang, "dir": "rtl" if lang == "ar" else "ltr"})
            page.children.append(head(template.first(tag="head"), lang, path, title, description, graph, app["slug"]))
            note = text(article.first(cls="engineering__body").first(tag="p"), lang)
            tech = app.get("tech") or article.first(cls="tech").text().strip()
            scope_title = ("What I delivered", "ما أنجزته في التطبيق")[i]
            note_title = ("An engineering detail", "من تفاصيل التطوير")[i]
            gallery_title = ("Inside the app", "من داخل التطبيق")[i]
            attribution = (f"{role} by Saleh Dahi", f"{role} — صالح داهي")[i]
            related = [a for a in APPS if a["slug"] != app["slug"]]
            app_body = f'''<body>
<a class="skip-link" href="#main">{("Skip to content", "انتقل إلى المحتوى")[i]}</a>
{chrome(template, lang, path, other_path).render()}
<main class="case wrap" id="main">
<nav class="breadcrumbs" aria-label="{("Breadcrumb", "مسار الصفحة")[i]}"><a href="{home}#work">{("All work", "جميع الأعمال")[i]}</a><span aria-hidden="true">/</span><span>{escape(name)}</span></nav>
<header class="case__header"><h1>{escape(name)}</h1><p class="case__byline">{escape(attribution)}</p><p class="case__intro">{escape(description_text)}</p>{localize(article.first(cls="store-links"), lang).render()}</header>
<div class="case__content"><section aria-labelledby="scope-title"><h2 id="scope-title">{scope_title}</h2><ul class="case__features">{"".join('<li>'+escape(feature[i])+'</li>' for feature in app['features'])}</ul><p class="case__tech" dir="ltr">{escape(tech)}</p><h2 id="engineering-title">{note_title}</h2><p>{escape(note)}</p></section><section class="case__gallery-section" aria-labelledby="screens-title"><h2 id="screens-title">{gallery_title}</h2>{localize(article.first(cls="gallery"), lang).render()}</section></div>
<aside class="case__contact" aria-labelledby="project-contact"><h2 id="project-contact">{("Have a similar project?", "لديك مشروع مشابه؟")[i]}</h2><p>{("I’m Saleh Dahi, a Flutter and mobile developer based in Mauritania, working with clients across Saudi Arabia and the Gulf.", "أنا صالح داهي، مطوّر Flutter وتطبيقات جوال من موريتانيا، وأعمل مع عملاء في السعودية والخليج.")[i]}</p><a class="btn btn--primary" href="mailto:babesalehmahfoud@gmail.com">{("Discuss your app", "لنتحدث عن تطبيقك")[i]}</a><a class="text-link" href="{home}#about">{("About Saleh Dahi", "نبذة عن صالح داهي")[i]}</a></aside>
<nav class="related-work" aria-label="{("More mobile apps by Saleh Dahi", "تطبيقات أخرى طوّرها صالح داهي")[i]}"><h2>{("More of my work", "المزيد من أعمالي")[i]}</h2><ul>{"".join('<li><a href="'+app_path(a,lang)+'">'+escape(a['names'][i])+'</a></li>' for a in related)}</ul></nav>
</main>{localize(template.first(tag="footer"), lang).render()}
<script src="{asset_url('assets/js/main.js')}"></script></body>'''
            body_node = Parser(app_body).root.first(tag="body")
            for n in body_node.first(tag="footer").walk():
                if n.tag == "a" and n.attrs.get("href") == "#top":
                    n.attrs["href"] = home
                    n.children = ["العودة إلى الصفحة الرئيسية" if lang == "ar" else "Back to the portfolio"]
            page.children.append(body_node)
            write_page(path, page)
            paths.append(path)
    ET.register_namespace("", "http://www.sitemaps.org/schemas/sitemap/0.9")
    sitemap = ET.Element("{http://www.sitemaps.org/schemas/sitemap/0.9}urlset")
    for path in sorted(paths):
        url = ET.SubElement(sitemap, "{http://www.sitemaps.org/schemas/sitemap/0.9}url")
        ET.SubElement(url, "{http://www.sitemaps.org/schemas/sitemap/0.9}loc").text = href(path)
    ET.indent(sitemap)
    (ROOT / "sitemap.xml").write_bytes(ET.tostring(sitemap, encoding="utf-8", xml_declaration=True))
    (ROOT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {BASE}/sitemap.xml\n", encoding="utf-8")
    # A real 404 response on GitHub Pages, with navigation that works on nested URLs.
    (ROOT / "404.html").write_text(f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="robots" content="noindex, follow"><title>Page not found | Saleh Dahi</title><link rel="stylesheet" href="{asset_url("assets/css/style.css")}"></head><body><main class="case wrap"><h1>Page not found.</h1><p>Return to Saleh Dahi’s mobile development portfolio.</p><a class="btn btn--primary" href="/">View the portfolio</a><a class="text-link" href="/ar/" lang="ar">الصفحة الرئيسية بالعربية</a></main></body></html>\n', encoding="utf-8")
    print(f"Built {len(paths)} indexable pages, sitemap.xml, robots.txt, and 404.html")


def publish(destination):
    """Publish only public assets and pages, excluding templates, scripts, and tests."""
    destination = Path(destination).resolve()
    if destination == ROOT:
        raise ValueError("Choose a separate publication directory")
    destination.mkdir(parents=True, exist_ok=True)
    for name in ("index.html", "404.html", "robots.txt", "sitemap.xml", "assets", "ar", "work"):
        source = ROOT / name
        if source.is_dir():
            shutil.copytree(source, destination / name, dirs_exist_ok=True)
        else:
            shutil.copy2(source, destination / name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="Copy the public site to this deployment directory")
    args = parser.parse_args()
    generate()
    if args.output:
        publish(args.output)
