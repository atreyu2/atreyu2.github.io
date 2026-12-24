"""Refresh public portfolio feeds. No private data or personal access tokens needed."""
import json, re, datetime, urllib.request, urllib.parse, xml.etree.ElementTree as ET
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
CONTENT_NS = "{http://purl.org/rss/1.0/modules/content/}"
MEDIA_NS = "{http://search.yahoo.com/mrss/}"
IMAGE_HOSTS = {"miro.medium.com", "cdn-images-1.medium.com", "cdn-images-2.medium.com"}

def safe_image(value):
    try:
        parsed = urllib.parse.urlsplit(value or "")
        if parsed.scheme == "https" and parsed.hostname in IMAGE_HOSTS:
            return value
    except ValueError:
        pass
    return ""

class CoverImage(HTMLParser):
    def __init__(self):
        super().__init__()
        self.image = ""
    def handle_starttag(self, tag, attrs):
        if tag != "img" or self.image:
            return
        a = dict(attrs)
        if a.get("width") in {"0", "1"} or a.get("height") in {"0", "1"}:
            return
        self.image = safe_image(a.get("src")) or safe_image(a.get("data-src"))

def cover(item, content):
    for tag in ("thumbnail", "content"):
        for element in item.findall(MEDIA_NS + tag):
            image = safe_image(element.get("url"))
            if image:
                return image
    parser = CoverImage()
    parser.feed(content or "")
    return parser.image

def post_id(value):
    parsed = urllib.parse.urlsplit(value or "")
    if parsed.scheme != "https" or not parsed.hostname or not (parsed.hostname == "medium.com" or parsed.hostname.endswith(".medium.com")):
        return ""
    match = re.search(r"(?:-|/)([a-f0-9]{12})/?$", parsed.path, re.I)
    return match.group(1).lower() if match else parsed.netloc + parsed.path.rstrip("/")

def read(url):
    headers = {"User-Agent": "public-portfolio-refresh/1.0"}
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=25) as response:
        raw = response.read(5_000_001)
        if len(raw) > 5_000_000:
            raise ValueError("Feed too large")
        return raw
def save(name, value):
    (DATA / name).write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n")
errors = []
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
        seen = set()
        for item in root.findall("./channel/item"):
            url = item.findtext("link", "")
            key = post_id(url)
            title = plain(item.findtext("title", ""))
            if not key or key in seen or not title:
                continue
            seen.add(key)
            content = item.findtext(CONTENT_NS + "encoded", "") or item.findtext("description", "")
            description = plain(item.findtext("description", "") or content)
            articles.append({"title": title, "url": url, "description": description, "publishedAt": item.findtext("pubDate", ""), "imageUrl": cover(item, content)})
        # Medium's RSS feed contains a limited number of recent posts.
        # Preserve previously published entries rather than losing older work.
        try:
            previous = json.loads((DATA / "medium.json").read_text())
            if previous.get("profile") == profile:
                for item in previous.get("articles", []):
                    key = post_id(item.get("url", ""))
                    if key and key not in seen:
                        seen.add(key)
                        articles.append(item)
        except (OSError, ValueError, TypeError):
            pass
        save("medium.json", {"updatedAt": now, "profile": profile, "articles": articles})
    except Exception as e:
        errors.append("Medium: " + str(e))
if errors:
    for error in errors:
        print(error)
    raise SystemExit(1)
