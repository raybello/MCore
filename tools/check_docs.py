"""Check local destinations and fragments in the deployed HTML, including API output."""
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit, unquote

ROOT = Path("build/site").resolve()


PRIVATE = re.compile(
    r"[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}|gh[pousr]_[a-zA-Z0-9]{36}|"
    r"github_pat_[A-Za-z0-9_]{60,}|AKIA[A-Z0-9]{16}|-----BEGIN [A-Z ]*PRIVATE KEY-----"
)


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.ids = set()
        self.links = set()
        html = path.read_text()
        if PRIVATE.search(html):
            raise SystemExit(f"Review possible private information in {path.relative_to(ROOT)}")
        self.feed(html)
        self.close()

    def handle_starttag(self, tag, attrs):
        data = dict(attrs)
        if "id" in data:
            self.ids.add(data["id"])
        if tag in ("a", "img", "script", "link", "source", "video"):
            self.links.add(data.get("href") or data.get("src") or "")


def main():
    if any(path.is_dir() for path in ROOT.rglob("reviews")):
        raise SystemExit("Review screenshots must stay outside the published site")
    pages = {p: Page(p) for p in ROOT.rglob("*.html")}
    if ROOT / "index.html" not in pages:
        raise SystemExit("Build the site first")
    errors = set()
    for path, page in pages.items():
        for link in page.links:
            url = urlsplit(link)
            if url.scheme or url.netloc or not link:
                continue
            base = ROOT if url.path.startswith("/MCore/") else path.parent
            target = (base / unquote(url.path.removeprefix("/MCore/"))).resolve() if url.path else path
            if target.is_dir():
                target /= "index.html"
            if not target.is_relative_to(ROOT) or not target.is_file():
                errors.add(f"{path.relative_to(ROOT)} missing {link}")
            elif url.fragment and target in pages and unquote(url.fragment) not in pages[target].ids:
                errors.add(f"{path.relative_to(ROOT)} unknown anchor {link}")
    print(f"{len(pages)} pages, {len(errors)} errors")
    for error in sorted(errors):
        print(error)
    return bool(errors)


if __name__ == "__main__":
    raise SystemExit(main())
