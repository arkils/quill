import hashlib
import json
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlparse, urlunparse

import httpx

from app.skills.base import Skill, SkillError

MAX_PAGES = 40
TIMEOUT = 12.0
LOGIN_MARKERS = (
    "login",
    "signin",
    "sign-in",
    "log-in",
    "logon",
    "oauth",
    "sso",
    "/auth",
)


class _PageParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.parts = []
        self._skip = 0
        self.has_password = False

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag in {"script", "style", "noscript"}:
            self._skip += 1
        if tag == "a" and attributes.get("href"):
            self.links.append(attributes["href"])
        if tag == "input" and (attributes.get("type") or "").lower() == "password":
            self.has_password = True

    def handle_endtag(self, tag):
        if tag in {"script", "style", "noscript"} and self._skip:
            self._skip -= 1

    def handle_data(self, data):
        if self._skip:
            return
        text = data.strip()
        if text:
            self.parts.append(text)


class UrlSkill(Skill):
    name = "url"

    def can_read(self, source: dict) -> bool:
        return source.get("type") == "url"

    def read(self, source: dict, data_dir: Path) -> str:
        result = scan_website(source, data_dir)
        if result["status"] == "failed" and not result["text"].strip():
            raise SkillError("Failed to read")
        return result["text"]


def scan_website(source: dict, data_dir: Path) -> dict:
    start_url = (source.get("url") or source.get("name") or "").strip()
    if not start_url:
        return {"status": "failed", "text": "", "error": "Failed to read", "pages": []}

    folder = data_dir / "websites" / source["id"]
    folder.mkdir(parents=True, exist_ok=True)
    previous = _load_manifest(folder)
    previous_pages = {page["url"]: page for page in previous.get("pages", [])}

    domain = _domain(start_url)
    queue = [start_url]
    seen = set()
    pages = []
    failures = 0

    with httpx.Client(follow_redirects=True, timeout=TIMEOUT, headers={"User-Agent": "QuillKnowledge/1.0"}) as client:
        while queue and len(pages) < MAX_PAGES:
            current = queue.pop(0)
            normalized = _normalize(current)
            if not normalized or normalized in seen:
                continue
            seen.add(normalized)
            if _domain(normalized) != domain:
                continue
            if _is_login_url(normalized):
                continue

            fetched = _fetch_page(client, normalized)
            if fetched is None:
                failures += 1
                old = previous_pages.get(normalized)
                if old and (folder / old["file"]).exists():
                    pages.append(old)
                continue
            final_url, html = fetched
            if _is_login_url(final_url) or _looks_like_login(html):
                continue

            text = _html_to_text(html)
            filename = _page_file(normalized)
            (folder / filename).write_text(text, encoding="utf-8")
            pages.append({"url": normalized, "file": filename, "ok": True})

            for link in _page_links(html, final_url):
                if link not in seen and _domain(link) == domain and not _is_login_url(link):
                    queue.append(link)

    # Keep older pages that were not reached this time only when the re-read failed.
    reached = {page["url"] for page in pages}
    if failures:
        for url, old in previous_pages.items():
            if url not in reached and (folder / old["file"]).exists():
                pages.append(old)

    _write_manifest(folder, {"pages": pages})
    combined = "\n\n".join(
        (folder / page["file"]).read_text(encoding="utf-8")
        for page in pages
        if (folder / page["file"]).exists()
    )

    if not pages:
        status = "failed"
        error = "Failed to read"
    elif failures:
        status = "partial"
        error = "Failed to read"
    else:
        status = "ok"
        error = None
    return {"status": status, "text": combined, "error": error, "pages": pages}


def _fetch_page(client: httpx.Client, url: str):
    try:
        response = client.get(url)
        if response.status_code >= 400:
            return None
        content_type = response.headers.get("content-type", "")
        if "html" not in content_type and "text/" not in content_type and content_type:
            return None
        return str(response.url), response.text
    except Exception:
        return None


def _page_links(html: str, base: str) -> list[str]:
    parser = _PageParser()
    try:
        parser.feed(html)
    except Exception:
        return []
    links = []
    for href in parser.links:
        absolute = _normalize(urljoin(base, href))
        if absolute:
            links.append(absolute)
    return links


def _html_to_text(html: str) -> str:
    parser = _PageParser()
    try:
        parser.feed(html)
    except Exception:
        return re.sub(r"<[^>]+>", " ", html)
    return "\n".join(parser.parts)


def _looks_like_login(html: str) -> bool:
    parser = _PageParser()
    try:
        parser.feed(html)
    except Exception:
        return False
    if not parser.has_password:
        return False
    text = " ".join(parser.parts).lower()
    return any(marker.replace("/", "") in text for marker in ("login", "sign in", "signin", "log in"))


def _is_login_url(url: str) -> bool:
    parsed = urlparse(url)
    haystack = f"{parsed.path} {parsed.query}".lower()
    return any(marker in haystack for marker in LOGIN_MARKERS)


def _domain(url: str) -> str:
    host = (urlparse(url).hostname or "").lower()
    return host[4:] if host.startswith("www.") else host


def _normalize(url: str) -> str | None:
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        return None
    cleaned = parsed._replace(fragment="", query=parsed.query)
    path = cleaned.path or "/"
    return urlunparse((cleaned.scheme, cleaned.netloc.lower(), path, "", cleaned.query, ""))


def _page_file(url: str) -> str:
    return hashlib.sha1(url.encode("utf-8")).hexdigest() + ".txt"


def _load_manifest(folder: Path) -> dict:
    path = folder / "manifest.json"
    if not path.exists():
        return {"pages": []}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {"pages": []}


def _write_manifest(folder: Path, manifest: dict) -> None:
    (folder / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
