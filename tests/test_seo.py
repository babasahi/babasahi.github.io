"""Regression checks for crawlable identity, languages, links, and cache safety."""

import hashlib
import json
from pathlib import Path
import re
import struct
import sys
import tempfile
import unittest
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import build_site
import version_assets

BASE = "https://babasahi.github.io"


def sitemap_paths():
    sitemap = ET.parse(ROOT / "sitemap.xml")
    return [urlsplit(n.text).path for n in sitemap.findall(".//{http://www.sitemaps.org/schemas/sitemap/0.9}loc")]


def document(path):
    return build_site.Parser((ROOT / path.lstrip("/") / "index.html").read_text(encoding="utf-8")).root


def attrs(doc, tag, attribute, value):
    return [n for n in doc.walk() if n.tag == tag and n.attrs.get(attribute) == value]


class SEOTests(unittest.TestCase):
    def test_sitemap_has_every_language_and_project_once(self):
        paths = sitemap_paths()
        expected = {"/", "/ar/"} | {build_site.app_path(a, lang) for a in build_site.APPS for lang in ("en", "ar")}
        self.assertEqual(len(paths), 18)
        self.assertEqual(set(paths), expected)
        robots = (ROOT / "robots.txt").read_text()
        self.assertIn("User-agent: *\nAllow: /", robots)
        self.assertIn(BASE + "/sitemap.xml", robots)

    def test_self_canonicals_and_reciprocal_language_links(self):
        for path in sitemap_paths():
            with self.subTest(path=path):
                doc = document(path)
                canonical = attrs(doc, "link", "rel", "canonical")
                self.assertEqual([n.attrs["href"] for n in canonical], [BASE + path])
                alternates = {n.attrs["hreflang"]: n.attrs["href"] for n in attrs(doc, "link", "rel", "alternate")}
                self.assertEqual(set(alternates), {"en", "ar", "x-default"})
                en = path.removeprefix("/ar") if path.startswith("/ar/") else path
                ar = "/ar" + en
                self.assertEqual(alternates, {"en": BASE + en, "ar": BASE + ar, "x-default": BASE + en})
                for target in (en, ar):
                    partner = document(target)
                    links = {n.attrs.get("href") for n in attrs(partner, "link", "rel", "alternate")}
                    self.assertIn(BASE + path, links)

    def test_page_titles_descriptions_and_static_language(self):
        titles, descriptions = set(), set()
        for path in sitemap_paths():
            with self.subTest(path=path):
                doc = document(path)
                lang = "ar" if path.startswith("/ar/") else "en"
                self.assertEqual(doc.first(tag="html").attrs["lang"], lang)
                self.assertEqual(doc.first(tag="html").attrs["dir"], "rtl" if lang == "ar" else "ltr")
                title = doc.first(tag="title").text()
                desc = attrs(doc, "meta", "name", "description")[0].attrs["content"]
                self.assertNotIn(title, titles)
                self.assertNotIn(desc, descriptions)
                titles.add(title)
                descriptions.add(desc)
                self.assertIn("صالح داهي" if lang == "ar" else "Saleh Dahi", title)
                self.assertEqual(len([n for n in doc.walk() if n.tag == "h1"]), 1)
                body = doc.first(tag="body")
                self.assertIn("صالح داهي" if lang == "ar" else "Saleh Dahi", body.text())
                self.assertFalse(any(any(k.startswith("data-ar") for k in n.attrs) for n in doc.walk()))
                toggle = next(n for n in doc.walk() if n.attrs.get("id") == "lang-toggle")
                self.assertEqual(toggle.tag, "a")
                self.assertEqual(toggle.attrs["href"], path.removeprefix("/ar") if lang == "ar" else "/ar" + path)

    def test_person_app_and_author_connections_are_honest(self):
        for path in sitemap_paths():
            with self.subTest(path=path):
                doc = document(path)
                data = json.loads(attrs(doc, "script", "type", "application/ld+json")[0].text())
                graph = data["@graph"]
                people = [n for n in graph if n["@type"] == "Person"]
                self.assertEqual(len(people), 1)
                person = people[0]
                self.assertEqual(person["@id"], BASE + "/#saleh-dahi")
                self.assertEqual(person["name"], "Saleh Dahi")
                self.assertIn("صالح داهي", person["alternateName"])
                self.assertIn("https://github.com/babasahi", person["sameAs"])
                for app in (n for n in graph if n["@type"] == "MobileApplication"):
                    self.assertEqual(app["contributor"]["@id"], person["@id"])
                    self.assertTrue(all("apps.apple.com" in s or "play.google.com" in s for s in app["sameAs"]))
                    self.assertNotIn("aggregateRating", app)
                    self.assertNotIn("offers", app)
                    self.assertEqual("creator" in app, app["name"] == "Estaraht")
                    if app["name"] == "Rankboard":
                        self.assertEqual(app["operatingSystem"], "iOS")
                if path not in {"/", "/ar/"}:
                    page = next(n for n in graph if n["@type"] == "WebPage")
                    self.assertEqual(page["author"]["@id"], person["@id"])
                    self.assertIn("WebPage", {n["@type"] for n in graph})
                    self.assertIn("BreadcrumbList", {n["@type"] for n in graph})
                    self.assertIn("Saleh Dahi" if not path.startswith("/ar/") else "صالح داهي", doc.first(cls="case__byline").text())

    def test_all_local_assets_links_and_fragments_resolve(self):
        for path in sitemap_paths():
            with self.subTest(path=path):
                doc = document(path)
                ids = [n.attrs["id"] for n in doc.walk() if "id" in n.attrs]
                self.assertEqual(len(ids), len(set(ids)))
                for n in doc.walk():
                    for attr in ("href", "src"):
                        value = n.attrs.get(attr, "")
                        url = urlsplit(value)
                        if not value or value.startswith(("mailto:", "data:", "tel:")) or url.netloc and url.netloc != "babasahi.github.io":
                            continue
                        target_path = unquote(url.path) or path
                        target = ROOT / target_path.lstrip("/")
                        if target.is_dir():
                            target /= "index.html"
                        self.assertTrue(target.is_file(), f"{path}: {value}")
                        if url.fragment:
                            target_ids = {n.attrs.get("id") for n in build_site.Parser(target.read_text()).root.walk()}
                            self.assertIn(url.fragment, target_ids, f"{path}: {value}")
                        if n.tag == "img":
                            self.assertTrue(n.attrs.get("alt"), f"Missing image description: {path}")
                            self.assertIn("width", n.attrs)
                            self.assertIn("height", n.attrs)

    def test_homepages_link_to_all_app_pages(self):
        for lang in ("en", "ar"):
            doc = document(build_site.home_path(lang))
            links = {n.attrs.get("href") for n in doc.walk() if n.tag == "a"}
            for app in build_site.APPS:
                self.assertIn(build_site.app_path(app, lang), links)

    def test_share_previews_exist_and_match_declared_dimensions(self):
        for path in sitemap_paths():
            doc = document(path)
            image = attrs(doc, "meta", "property", "og:image")[0].attrs["content"]
            png = ROOT / urlsplit(image).path.lstrip("/")
            data = png.read_bytes()
            self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n")
            self.assertEqual(struct.unpack(">II", data[16:24]), (1200, 630))
            self.assertEqual(attrs(doc, "meta", "property", "og:url")[0].attrs["content"], BASE + path)

    def test_every_page_has_current_asset_versions(self):
        for path in sitemap_paths():
            doc = document(path)
            for n in doc.walk():
                for attr in ("href", "src"):
                    value = n.attrs.get(attr, "")
                    if re.match(r"/assets/(css|js)/", value):
                        asset = urlsplit(value).path.lstrip("/")
                        expected = hashlib.sha256((ROOT / asset).read_bytes()).hexdigest()[:12]
                        self.assertEqual(urlsplit(value).query, "v=" + expected)

    def test_cache_key_changes_follow_file_contents_on_nested_pages(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for asset in version_assets.ASSETS:
                (root / asset).parent.mkdir(parents=True, exist_ok=True)
                (root / asset).write_text("first")
            page = root / "ar/work/test/index.html"
            page.parent.mkdir(parents=True)
            page.write_text('<link href="/assets/css/style.css?v=old"><script src="/assets/js/main.js"></script>')
            version_assets.version_assets(root)
            first = page.read_text()
            version_assets.version_assets(root)
            self.assertEqual(page.read_text(), first)
            (root / "assets/css/style.css").write_text("second")
            version_assets.version_assets(root)
            self.assertNotEqual(page.read_text(), first)
            js_version = hashlib.sha256(b"first").hexdigest()[:12]
            self.assertIn("main.js?v=" + js_version, page.read_text())

    def test_build_is_deterministic_and_publication_excludes_sources(self):
        files = [ROOT / p.lstrip("/") / "index.html" for p in sitemap_paths()]
        before = {p: p.read_bytes() for p in files}
        build_site.generate()
        self.assertEqual(before, {p: p.read_bytes() for p in files})
        with tempfile.TemporaryDirectory() as directory:
            destination = Path(directory) / "public"
            build_site.publish(destination)
            self.assertEqual({p.name for p in destination.iterdir()}, {"index.html", "404.html", "robots.txt", "sitemap.xml", "assets", "ar", "work"})
            self.assertEqual((destination / "ar/index.html").read_bytes(), (ROOT / "ar/index.html").read_bytes())


if __name__ == "__main__":
    unittest.main()
