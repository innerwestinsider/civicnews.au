"""Check the Civic News landing page against the design's hard rules.

Usage: python -I tools/check_page.py index.html
Exits 0 when every rule passes, 1 otherwise.
"""
import re
import sys
from html.parser import HTMLParser

REQUIRED_LINKS = [
    "https://innerwestinsider.substack.com/subscribe",
    "https://parramattaguide.substack.com/subscribe",
    "https://rydeguide.substack.com/subscribe",
    "https://liverpoolcouncilnews.substack.com/subscribe",
    "https://baysidewatch.substack.com/subscribe",
    "https://canadabaytoday.substack.com/subscribe",
    "https://kuringgaicourier.substack.com/subscribe",
]
# Second-language editions with a live Substack. Empty until one is created: the zh-Hans addresses
# listed here before 8 Dec 2026 (parramattaguidezh, rydeguidezh, baysidewatchzh) were never set up and 404.
ZH_LINKS: list[str] = []


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.html_lang = None
        self.links = {}  # href -> attrs
        self.tags = set()
        self.meta = {}
        self.title = ""
        self._in_title = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        self.tags.add(tag)
        if tag == "html":
            self.html_lang = a.get("lang")
        elif tag == "a" and "href" in a:
            self.links[a["href"]] = a
        elif tag == "meta":
            key = a.get("name") or a.get("property")
            if key:
                self.meta[key] = a.get("content", "")
        elif tag == "title":
            self._in_title = True

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False

    def handle_data(self, data):
        if self._in_title:
            self.title += data


def check(path):
    text = open(path, encoding="utf-8").read()
    p = Page()
    p.feed(text)
    errors = []
    for url in REQUIRED_LINKS + ZH_LINKS:
        if url not in p.links:
            errors.append(f"missing link {url}")
    for url in ZH_LINKS:
        if url in p.links and p.links[url].get("lang") != "zh-Hans":
            errors.append(f'中文 link {url} needs lang="zh-Hans"')
    for tag in ("script", "form", "iframe"):
        if tag in p.tags:
            errors.append(f"<{tag}> not allowed")
    if re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", text):
        errors.append("email address found")
    if "civic ink" in text.lower():
        errors.append('"Civic Ink" must not appear')
    if "Civic News" not in p.title:
        errors.append("<title> must contain Civic News")
    for key in ("description", "og:title", "og:description", "viewport"):
        if not p.meta.get(key):
            errors.append(f"missing meta {key}")
    if p.html_lang != "en-AU":
        errors.append('<html lang="en-AU"> required')
    if "reply to any of our emails" not in text:
        errors.append("contact line missing")
    if re.search(r"""\ssrc=["']https?://""", text) or re.search(
        r"""<link[^>]+rel=["'](stylesheet|preload|preconnect|dns-prefetch|prefetch)["'][^>]*href=["']https?://""",
        text,
    ):
        errors.append("third-party stylesheet, font or resource request")
    return errors


if __name__ == "__main__":
    try:
        errs = check(sys.argv[1])
    except FileNotFoundError as e:
        print(f"FAIL: {e}")
        sys.exit(1)
    for e in errs:
        print("FAIL:", e)
    print("PASS" if not errs else f"{len(errs)} problem(s)")
    sys.exit(1 if errs else 0)
