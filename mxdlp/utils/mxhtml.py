import json
import re
from html import unescape


NEXT_DATA_RE = re.compile(
    r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>',
    re.DOTALL,
)
JSON_LD_RE = re.compile(
    r'<script[^>]+type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',
    re.IGNORECASE | re.DOTALL,
)
TITLE_RE = re.compile(r"<title[^>]*>(.*?)</title>", re.IGNORECASE | re.DOTALL)
TAG_RE = re.compile(r"<[^>]+>")
MPD_URL_RE = re.compile(r"https://[^\"'<>\s]+?\.mpd(?:\?[^\"'<>\s]*)?", re.IGNORECASE)
META_TEMPLATE = r"<meta[^>]+{key}=[\"']{name}[\"'][^>]+content=[\"'](.*?)[\"'][^>]*>"
ANCHOR_RE = re.compile(
    r"<a\b[^>]+href=[\"']([^\"']+)[\"'][^>]*>(.*?)</a>",
    re.IGNORECASE | re.DOTALL,
)


def extract_next_data(html):
    match = NEXT_DATA_RE.search(html)
    if not match:
        return None

    return json.loads(match.group(1))


def iter_json_nodes(node):
    if isinstance(node, dict):
        yield node
        for value in node.values():
            yield from iter_json_nodes(value)
        return

    if isinstance(node, list):
        for value in node:
            yield from iter_json_nodes(value)


def extract_json_ld_objects(html):
    objects = []

    for raw in JSON_LD_RE.findall(html):
        try:
            payload = json.loads(unescape(raw))
        except json.JSONDecodeError:
            continue

        for node in iter_json_nodes(payload):
            objects.append(node)

    return objects


def strip_tags(text):
    return re.sub(r"\s+", " ", unescape(TAG_RE.sub(" ", text or ""))).strip()


def extract_meta_content(html, *, property_name=None, name=None):
    key = "property" if property_name else "name"
    lookup = property_name or name
    if not lookup:
        return None

    pattern = re.compile(
        META_TEMPLATE.format(key=key, name=re.escape(lookup)),
        re.IGNORECASE | re.DOTALL,
    )
    match = pattern.search(html)
    if not match:
        return None

    return strip_tags(match.group(1))


def extract_document_title(html):
    match = TITLE_RE.search(html)
    if not match:
        return None

    return strip_tags(match.group(1))


def extract_json_text(value):
    if isinstance(value, str):
        return value.strip()

    if isinstance(value, list):
        for item in value:
            text = extract_json_text(item)
            if text:
                return text
        return None

    if isinstance(value, dict):
        for key in ("@value", "name", "title", "headline"):
            text = extract_json_text(value.get(key))
            if text:
                return text

    return None


def clean_title(title):
    if not title:
        return None

    title = strip_tags(title)
    title = re.sub(r"\s+\|\s+Amazon MX Player$", "", title, flags=re.IGNORECASE)
    title = re.sub(r"\s+\|\s+MX Player$", "", title, flags=re.IGNORECASE)
    title = re.sub(r"\s+", " ", title).strip(" -")
    if not title or title.lower() in {"amazon mx player", "mx player", "mxplayer"}:
        return None

    return title


def pick_best_title(candidates):
    cleaned = []
    seen = set()

    for candidate in candidates:
        title = clean_title(candidate)
        if not title:
            continue
        lowered = title.casefold()
        if lowered in seen:
            continue
        seen.add(lowered)
        cleaned.append(title)

    if not cleaned:
        return None

    return min(cleaned, key=len)


def extract_title_candidates_from_json_ld(html):
    candidates = []
    allowed_types = {"Movie", "TVSeries", "Episode", "VideoObject", "CreativeWork"}

    for obj in extract_json_ld_objects(html):
        obj_type = obj.get("@type")
        if obj_type not in allowed_types:
            continue

        for key in ("name", "title", "headline"):
            text = extract_json_text(obj.get(key))
            if text:
                candidates.append(text)

    return candidates


def extract_mpd_url_from_json_ld(html):
    candidates = []

    for obj in extract_json_ld_objects(html):
        content_url = obj.get("contentUrl")
        if isinstance(content_url, str) and ".mpd" in content_url:
            candidates.append(content_url)

    return candidates[0] if candidates else None


def extract_mpd_url_from_html(html):
    from_json_ld = extract_mpd_url_from_json_ld(html)
    if from_json_ld:
        return from_json_ld

    match = MPD_URL_RE.search(html)
    return match.group(0) if match else None


def extract_best_title_from_html(html):
    candidates = extract_title_candidates_from_json_ld(html)

    for source in (
        extract_meta_content(html, property_name="og:title"),
        extract_document_title(html),
    ):
        if source:
            candidates.append(source)

    return pick_best_title(candidates)


def extract_anchor_links(html):
    links = []

    for href, inner_html in ANCHOR_RE.findall(html):
        text = strip_tags(inner_html)
        if text:
            links.append((href, text))

    return links
