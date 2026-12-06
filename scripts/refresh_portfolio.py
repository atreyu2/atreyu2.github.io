"""Refresh public portfolio feeds. No private data or personal access tokens needed."""
import json, os, re, datetime, urllib.request, urllib.parse, xml.etree.ElementTree as ET
from pathlib import Path
from html.parser import HTMLParser

ROOT = Path(__file__).resolve().parents[1] / "docs"
DATA = ROOT / "data"
DATA.mkdir(exist_ok=True)
cfg = json.loads((ROOT / "config.json").read_text())
now = datetime.datetime.now(datetime.timezone.utc).isoformat()
class PlainText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
    def handle_data(self, text):
        self.parts.append(text)
def plain(value):
    parser = PlainText()
    parser.feed(value or "")
    return re.sub(r"\s+", " ", " ".join(parser.parts)).strip()[:240]
def read(url, github=False):
    headers = {"User-Agent": "public-portfolio-refresh/1.0"}
    if github and os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=25) as response:
        raw = response.read(5_000_001)
        if len(raw) > 5_000_000:
            raise ValueError("Feed too large")
        return raw
def save(name, value):
    (DATA / name).write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n")
errors = []
try:
    rows = []
    for page in range(1, 11):
        batch = json.loads(read(f"https://api.github.com/users/atreyu2/repos?type=owner&sort=updated&per_page=100&page={page}", True))
        if not isinstance(batch, list):
            raise ValueError("Unexpected GitHub response")
        rows.extend(batch)
        if len(batch) < 100:
            break
    fields = ("name", "description", "language", "html_url", "updated_at", "stargazers_count", "topics")
    selected = [{k: r.get(k) for k in fields} for r in rows if not r.get("private") and not r.get("fork") and not r.get("archived") and r["name"].lower() not in {"atreyu2.github.io", "valentine", "test-site"}]
    save("github.json", {"updatedAt": now, "publicCount": len(rows), "repositories": selected})
except Exception as e:
    errors.append("GitHub: " + str(e))
profile = cfg.get("medium", "")
if profile:
    try:
        feed = cfg.get("mediumFeed", "")
        parsed = urllib.parse.urlsplit(profile)
        if parsed.scheme != "https" or parsed.hostname not in {"medium.com", "www.medium.com"}:
            raise ValueError("Use a public medium.com profile URL")
        if not feed:
            if not re.fullmatch(r"/@[A-Za-z0-9_.-]+/?", parsed.path):
                raise ValueError("Set mediumFeed for nonstandard profiles")
            feed = "https://medium.com/feed/" + parsed.path.strip("/")
        parsed_feed = urllib.parse.urlsplit(feed)
        if parsed_feed.scheme != "https" or parsed_feed.hostname not in {"medium.com", "www.medium.com"} or not parsed_feed.path.startswith("/feed/"):
            raise ValueError("Use a public Medium RSS feed URL")
        root = ET.fromstring(read(feed))
        articles = []
        for item in root.findall("./channel/item")[:12]:
            url = item.findtext("link", "")
            if urllib.parse.urlsplit(url).scheme != "https":
                continue
            articles.append({"title": plain(item.findtext("title", "")), "url": url, "description": plain(item.findtext("description", "")), "publishedAt": item.findtext("pubDate", "")})
        save("medium.json", {"updatedAt": now, "profile": profile, "articles": articles})
    except Exception as e:
        errors.append("Medium: " + str(e))
if errors:
    for error in errors:
        print(error)
    raise SystemExit(1)
