"""
Core SEO analysis engine.
Fetches and analyzes web pages with parallel checks where possible.
Enhanced with professional-grade analysis similar to SEMrush, Ahrefs, Lighthouse, and Screaming Frog.
"""

import re
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from scoring import calculate_performance_speed_score, calculate_scores
from ai_assistant import generate_ai_insights

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)
HEADERS = {"User-Agent": USER_AGENT}
REQUEST_TIMEOUT = 12
MAX_BROKEN_CHECKS = 16

STOP_WORDS = {
    "this", "that", "with", "from", "have", "will", "your", "about", "they",
    "their", "what", "when", "where", "which", "there", "would", "could",
    "should", "into", "than", "then", "been", "being", "were", "was", "are",
    "also", "just", "only", "more", "some", "such", "other", "these", "those",
    "very", "much", "many", "most", "each", "every", "both", "after", "before",
    "while", "during", "through", "between", "under", "over", "again", "further",
    "once", "here", "make", "like", "time", "even", "back", "well", "still",
}

EXPECTED_OG_TAGS = ["og:title", "og:description", "og:image", "og:url", "og:type"]
EXPECTED_TWITTER_TAGS = ["twitter:card", "twitter:title", "twitter:description"]


def validate_url(url):
    """Validate and normalize URL input."""
    url = url.strip()
    if not url:
        raise ValueError("URL is required")
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    parsed = urlparse(url)
    if not parsed.netloc:
        raise ValueError("Invalid URL format")
    return url


def fetch_page(url):
    """Fetch page HTML and measure response time."""
    start = time.time()
    response = requests.get(url, headers=HEADERS, timeout=REQUEST_TIMEOUT, allow_redirects=True)
    response_time = round(time.time() - start, 2)
    response.raise_for_status()
    return response, response_time


def check_resource(url):
    """Check if a resource URL is reachable."""
    try:
        resp = requests.head(url, headers=HEADERS, timeout=5, allow_redirects=True)
        if resp.status_code >= 400:
            resp = requests.get(url, headers=HEADERS, timeout=5, stream=True)
        return resp.status_code < 400, resp.status_code
    except requests.exceptions.Timeout:
        return False, 0
    except Exception:
        return False, 0


def estimate_pixel_width(text, font_size=16):
    """Estimate pixel width of text (approximate: ~0.6 * font_size per char for proportional fonts)."""
    if not text:
        return 0
    avg_char_width = font_size * 0.62
    return int(len(text) * avg_char_width)


def analyze_title(soup):
    """Analyze page title tag with pixel width estimate, impact, and recommendation."""
    if soup.title and soup.title.get_text(strip=True):
        text = soup.title.get_text(strip=True)
        length = len(text)
        length_ok = 30 <= length <= 60
        pixel_width = estimate_pixel_width(text, 16)
        max_pixel = 580

        if length < 30:
            status = "warning"
            impact = "Short titles may not clearly describe the page in search results."
            recommendation = "Use a descriptive title between 50-60 characters including the primary keyword."
        elif length <= 60:
            status = "pass"
            impact = "Title length is optimal for search engine display."
            recommendation = ""
        else:
            status = "warning"
            impact = f"Title may be truncated in search results (exceeds {max_pixel}px pixel width)."
            recommendation = "Shorten title to 50-60 characters to avoid truncation in SERPs."

        return {
            "text": text,
            "exists": True,
            "length": length,
            "length_ok": length_ok,
            "pixel_width": pixel_width,
            "max_pixel_width": max_pixel,
            "recommended": "50-60 characters",
            "passed": length_ok,
            "status": status,
            "impact": impact,
            "recommendation": recommendation,
        }
    return {
        "text": "No title found",
        "exists": False,
        "length": 0,
        "length_ok": False,
        "pixel_width": 0,
        "max_pixel_width": 580,
        "recommended": "50-60 characters",
        "passed": False,
        "status": "fail",
        "impact": "Missing title tag — critical for search rankings and click-through rates.",
        "recommendation": "Add a unique, descriptive title tag between 50-60 characters.",
    }


def analyze_meta(soup):
    """Analyze meta description tag with pixel width, impact, and recommendation."""
    meta = soup.find("meta", attrs={"name": "description"})
    if meta and meta.get("content", "").strip():
        text = meta.get("content", "").strip()
        length = len(text)
        length_ok = 120 <= length <= 160
        pixel_width = estimate_pixel_width(text, 14)

        if length < 120:
            status = "warning"
            impact = "Description may be too short to effectively describe the page content."
            recommendation = "Expand description to 150-160 characters for optimal display."
        elif length <= 160:
            status = "pass"
            impact = "Description length is optimal for search engine display."
            recommendation = ""
        else:
            status = "warning"
            impact = "Description may be truncated in search results."
            recommendation = "Shorten description to 150-160 characters to avoid truncation."

        return {
            "text": text,
            "exists": True,
            "length": length,
            "length_ok": length_ok,
            "pixel_width": pixel_width,
            "recommended": "150-160 characters",
            "passed": True,
            "status": status,
            "impact": impact,
            "recommendation": recommendation,
        }
    return {
        "text": "No meta description found",
        "exists": False,
        "length": 0,
        "length_ok": False,
        "pixel_width": 0,
        "recommended": "150-160 characters",
        "passed": False,
        "status": "fail",
        "impact": "Search engines may generate their own snippet, reducing click-through rate.",
        "recommendation": "Write a unique meta description between 150-160 characters.",
    }


def analyze_headings(soup):
    """Analyze heading structure, hierarchy tree, missing levels, and multiple H1 detection."""
    h1_tags = soup.find_all("h1")
    h2_tags = soup.find_all("h2")
    h3_tags = soup.find_all("h3")
    h4_tags = soup.find_all("h4")
    h5_tags = soup.find_all("h5")
    h6_tags = soup.find_all("h6")
    h1_count = len(h1_tags)
    h1_ok = h1_count == 1

    total_headings = h1_count + len(h2_tags) + len(h3_tags) + len(h4_tags) + len(h5_tags) + len(h6_tags)
    no_headings = total_headings == 0

    hierarchy_issues = []
    if no_headings:
        hierarchy_issues.append("No heading structure detected. Heading hierarchy cannot be evaluated because no headings exist.")
    elif h1_count == 0:
        hierarchy_issues.append("No H1 heading found. Search engines need an H1 to identify the main topic.")
    elif h1_count > 1:
        hierarchy_issues.append(f"Multiple H1 headings detected ({h1_count}). Use exactly one H1 per page.")

    prev_level = 0
    skipped_levels = []
    for tag in soup.find_all(["h1", "h2", "h3", "h4", "h5", "h6"]):
        level = int(tag.name[1])
        if prev_level > 0 and level > prev_level + 1:
            skipped_levels.append(f"H{prev_level} to H{level}")
        prev_level = level

    if skipped_levels and not no_headings and h1_count > 0:
        hierarchy_issues.append(f"Heading hierarchy contains skipped levels ({', '.join(skipped_levels[:3])}).")

    hierarchy_ok = len(hierarchy_issues) == 0 and h1_count >= 1

    if no_headings:
        hierarchy_message = "No heading structure detected."
    elif hierarchy_ok:
        hierarchy_message = "Heading hierarchy is properly structured."
    elif not h1_ok and h1_count == 0:
        hierarchy_message = "No H1 heading found."
    elif not h1_ok and h1_count > 1:
        hierarchy_message = f"Multiple H1 headings detected ({h1_count})."
    elif skipped_levels:
        hierarchy_message = "Heading hierarchy contains skipped levels."
    else:
        hierarchy_message = "Heading hierarchy has structural issues."

    h1_texts = [h.get_text(strip=True)[:80] for h in h1_tags[:3]]
    h2_texts = [h.get_text(strip=True)[:60] for h in h2_tags[:5]]
    h3_texts = [h.get_text(strip=True)[:60] for h in h3_tags[:5]]

    all_headings = []
    for tag in soup.find_all(["h1", "h2", "h3", "h4", "h5", "h6"]):
        level = int(tag.name[1])
        text = tag.get_text(strip=True)[:60]
        if text:
            all_headings.append({"level": level, "text": text, "tag": tag.name})

    missing_levels = []
    found_levels = set(int(t["tag"][1]) for t in all_headings)
    for lvl in range(1, 7):
        if lvl not in found_levels and lvl <= max(found_levels) if found_levels else False:
            missing_levels.append(f"H{lvl}")

    return {
        "h1_count": h1_count,
        "h2_count": len(h2_tags),
        "h3_count": len(h3_tags),
        "h4_count": len(h4_tags),
        "h5_count": len(h5_tags),
        "h6_count": len(h6_tags),
        "total_headings": total_headings,
        "h1_ok": h1_ok,
        "hierarchy_ok": hierarchy_ok,
        "hierarchy_issues": hierarchy_issues[:5],
        "hierarchy_message": hierarchy_message,
        "hierarchy_tree": all_headings[:20],
        "missing_levels": missing_levels[:5],
        "skipped_levels": skipped_levels[:3],
        "h1_texts": h1_texts,
        "h2_texts": h2_texts,
        "h3_texts": h3_texts,
        "passed": h1_ok and hierarchy_ok,
        "status": "pass" if h1_ok and hierarchy_ok else ("warning" if h1_count > 0 else "fail"),
    }


def analyze_url(url):
    """Analyze URL structure and security."""
    parsed = urlparse(url)
    path = parsed.path or "/"
    length = len(url)
    https = parsed.scheme == "https"
    clean_url = not re.search(r"[_\?&=]{2,}|[^\w\-./?&=%]", path) and len(path) < 100

    return {
        "full_url": url,
        "length": length,
        "length_ok": length <= 100,
        "https": https,
        "clean_url": clean_url,
        "domain": parsed.netloc,
        "path": path,
        "passed": https and clean_url,
        "status": "pass" if https else "fail",
    }


def analyze_images(soup):
    """Enhanced image analysis with ALT coverage, decorative, large, lazy loaded, responsive detection."""
    images = soup.find_all("img")
    missing_alt = 0
    empty_alt = 0
    valid_alt = 0
    decorative = 0
    lazy_loaded = 0
    responsive = 0

    for img in images:
        alt = img.get("alt")
        if alt is None:
            missing_alt += 1
        elif alt.strip() == "":
            decorative += 1
            empty_alt += 1
        else:
            valid_alt += 1

        loading = (img.get("loading", "") or "").lower()
        if loading == "lazy":
            lazy_loaded += 1

        if img.get("srcset") or img.get("sizes") or img.get("src", "").endswith((".webp", ".avif")):
            responsive += 1

        width = img.get("width")
        height = img.get("height")
        if width and height:
            try:
                w = int(width)
                h = int(height)
                if w > 1200 or h > 1200:
                    responsive += 1
            except (ValueError, TypeError):
                pass

    total = len(images)
    if total > 0:
        alt_coverage = round(valid_alt / total * 100, 1)
    else:
        alt_coverage = 100.0

    passed = total == 0 or (missing_alt == 0 and empty_alt == 0)

    if total == 0:
        accessibility_rating = "N/A"
    elif alt_coverage >= 90:
        accessibility_rating = "Excellent"
    elif alt_coverage >= 70:
        accessibility_rating = "Good"
    elif alt_coverage >= 50:
        accessibility_rating = "Needs Work"
    else:
        accessibility_rating = "Poor"

    return {
        "total": total,
        "missing_alt": missing_alt,
        "empty_alt": empty_alt,
        "valid_alt": valid_alt,
        "decorative": decorative,
        "alt_coverage": alt_coverage,
        "accessibility_rating": accessibility_rating,
        "lazy_loaded": lazy_loaded,
        "responsive": responsive,
        "passed": passed,
        "status": "pass" if passed else ("warning" if missing_alt + empty_alt <= 2 else "fail"),
    }


def analyze_links(soup, base_url):
    """Enhanced link analysis with follow/nofollow, redirect, anchor-only, mail, and health metrics."""
    links = soup.find_all("a", href=True)
    internal = 0
    external = 0
    follow = 0
    nofollow = 0
    mailto = 0
    anchor_only = 0
    link_urls = []
    parsed_base = urlparse(base_url)

    for link in links:
        href = link.get("href", "").strip()
        if not href:
            continue
        if href.startswith("#"):
            anchor_only += 1
            continue
        if href.startswith("mailto:"):
            mailto += 1
            continue
        if href.startswith("tel:") or href.startswith("javascript:"):
            continue

        rel = (link.get("rel") or [])
        if isinstance(rel, str):
            rel = rel.split()
        if "nofollow" in rel:
            nofollow += 1
        else:
            follow += 1

        absolute = urljoin(base_url, href)
        link_parsed = urlparse(absolute)
        if link_parsed.netloc == parsed_base.netloc or href.startswith("/"):
            internal += 1
        elif href.startswith("http"):
            external += 1
        if href.startswith("http") or href.startswith("/"):
            link_urls.append(absolute)

    total_links = internal + external + mailto + anchor_only

    broken = 0
    broken_urls = []
    sample_urls = link_urls[:MAX_BROKEN_CHECKS]

    if sample_urls:
        with ThreadPoolExecutor(max_workers=4) as executor:
            future_map = {executor.submit(check_resource, u): u for u in sample_urls}
            for future in as_completed(future_map):
                u = future_map[future]
                try:
                    ok, status_code = future.result()
                    if not ok:
                        broken += 1
                        broken_urls.append({"url": u, "status": status_code})
                except Exception:
                    broken += 1
                    broken_urls.append({"url": u, "status": 0})

    checked_count = len(sample_urls)
    if total_links > 0:
        link_health = round((total_links - broken) / total_links * 100, 1)
    else:
        link_health = 100.0

    anchor_texts = []
    for link in links[:50]:
        text = link.get_text(strip=True)[:80]
        if text:
            anchor_texts.append(text)
    avg_anchor_length = 0
    if anchor_texts:
        avg_anchor_length = round(sum(len(a) for a in anchor_texts) / len(anchor_texts), 1)

    return {
        "internal": internal,
        "external": external,
        "total": total_links,
        "follow": follow,
        "nofollow": nofollow,
        "mailto": mailto,
        "anchor_only": anchor_only,
        "broken": broken,
        "broken_urls": broken_urls[:5],
        "checked_count": checked_count,
        "link_health": link_health,
        "avg_anchor_length": avg_anchor_length,
        "passed": broken == 0 and total_links > 0,
        "status": "pass" if broken == 0 else "fail",
    }


def analyze_content(soup):
    """Analyze page content quality and length."""
    text = soup.get_text(separator=" ", strip=True)
    words = text.split()
    word_count = len(words)
    char_count = len(text)
    reading_time = max(1, round(word_count / 200))

    if word_count >= 800:
        quality = "good"
    elif word_count >= 300:
        quality = "fair"
    else:
        quality = "poor"

    return {
        "word_count": word_count,
        "char_count": char_count,
        "reading_time": reading_time,
        "quality": quality,
        "passed": word_count >= 300,
        "status": "pass" if word_count >= 500 else ("warning" if word_count >= 300 else "fail"),
    }


def analyze_keywords(soup):
    """Extract top 20 keywords from page content."""
    text = soup.get_text(separator=" ").lower()
    words = re.findall(r"\b[a-z]{4,}\b", text)
    filtered = [w for w in words if w not in STOP_WORDS]
    top = Counter(filtered).most_common(20)
    return [{"keyword": kw, "count": cnt} for kw, cnt in top]


def analyze_mobile(soup):
    """Check mobile friendliness indicators."""
    viewport = soup.find("meta", attrs={"name": "viewport"})
    has_viewport = viewport is not None and bool(viewport.get("content", "").strip())

    return {
        "viewport": has_viewport,
        "viewport_content": viewport.get("content", "") if viewport else "",
        "passed": has_viewport,
        "status": "pass" if has_viewport else "fail",
    }


def analyze_open_graph(soup):
    """Enhanced Open Graph analysis with detected/missing tag details."""
    og_tags = {}
    for meta in soup.find_all("meta"):
        prop = meta.get("property", "")
        if prop.startswith("og:"):
            og_tags[prop] = meta.get("content", "")

    detected = [tag for tag in EXPECTED_OG_TAGS if tag in og_tags]
    missing = [tag for tag in EXPECTED_OG_TAGS if tag not in og_tags]

    return {
        "exists": len(og_tags) > 0,
        "tags": og_tags,
        "tag_count": len(og_tags),
        "detected": detected,
        "missing": missing,
        "detected_count": len(detected),
        "expected_count": len(EXPECTED_OG_TAGS),
        "passed": len(og_tags) >= 3,
        "status": "pass" if len(og_tags) >= 3 else ("warning" if og_tags else "fail"),
    }


def analyze_twitter(soup):
    """Enhanced Twitter Card analysis with detected/missing tag details."""
    tw_tags = {}
    for meta in soup.find_all("meta"):
        name = meta.get("name", "")
        if name.startswith("twitter:"):
            tw_tags[name] = meta.get("content", "")

    detected = [tag for tag in EXPECTED_TWITTER_TAGS if tag in tw_tags]
    missing = [tag for tag in EXPECTED_TWITTER_TAGS if tag not in tw_tags]

    return {
        "exists": len(tw_tags) > 0,
        "tags": tw_tags,
        "tag_count": len(tw_tags),
        "detected": detected,
        "missing": missing,
        "detected_count": len(detected),
        "expected_count": len(EXPECTED_TWITTER_TAGS),
        "passed": len(tw_tags) >= 2,
        "status": "pass" if len(tw_tags) >= 2 else ("warning" if tw_tags else "fail"),
    }


def analyze_canonical(soup):
    """Check canonical link tag."""
    canonical = soup.find("link", rel="canonical")
    href = canonical.get("href", "") if canonical else ""
    return {
        "exists": bool(href),
        "url": href,
        "passed": bool(href),
        "status": "pass" if href else "warning",
    }


def analyze_structured_data(soup):
    """Detect JSON-LD structured data."""
    scripts = soup.find_all("script", type="application/ld+json")
    schemas = []
    for script in scripts:
        try:
            content = script.string or ""
            if "@type" in content:
                type_match = re.search(r'"@type"\s*:\s*"([^"]+)"', content)
                if type_match:
                    schemas.append(type_match.group(1))
        except Exception:
            pass

    return {
        "exists": len(schemas) > 0,
        "count": len(scripts),
        "types": schemas[:5],
        "type": schemas[0] if schemas else None,
        "passed": len(schemas) > 0,
        "status": "pass" if schemas else "warning",
    }


def analyze_favicon(soup, base_url):
    """Detect favicon presence."""
    icon = soup.find("link", rel=lambda x: x and "icon" in x.lower())
    if icon and icon.get("href"):
        return {"exists": True, "url": urljoin(base_url, icon["href"]), "passed": True, "status": "pass"}
    favicon_url = urljoin(base_url, "/favicon.ico")
    exists, status_code = check_resource(favicon_url)
    return {"exists": exists, "url": favicon_url if exists else "", "passed": exists, "status": "pass" if exists else "warning"}


def fetch_auxiliary(url, path):
    """Fetch robots.txt or sitemap.xml."""
    check_url = urljoin(url, path)
    try:
        resp = requests.get(check_url, headers=HEADERS, timeout=6)
        if resp.status_code == 200 and len(resp.text.strip()) > 0:
            return True, check_url, resp.status_code
        return False, check_url, resp.status_code
    except Exception:
        return False, check_url, 0


def analyze_broken_resources(soup, base_url):
    """Enhanced broken resource analysis categorized by type."""
    resource_map = {
        "css": [],
        "js": [],
        "images": [],
        "fonts": [],
        "other": [],
    }

    for el in soup.find_all("link", rel="stylesheet"):
        val = el.get("href", "")
        if val and not val.startswith("data:"):
            resource_map["css"].append(urljoin(base_url, val))

    for el in soup.find_all("script", src=True):
        val = el.get("src", "")
        if val and not val.startswith("data:"):
            resource_map["js"].append(urljoin(base_url, val))

    for el in soup.find_all("img", src=True):
        val = el.get("src", "")
        if val and not val.startswith("data:"):
            resource_map["images"].append(urljoin(base_url, val))

    for el in soup.find_all("link", rel="preload"):
        val = el.get("href", "")
        as_type = el.get("as", "")
        if val and not val.startswith("data:"):
            if as_type in ("font", "style"):
                resource_map["fonts"].append(urljoin(base_url, val))
            else:
                resource_map["other"].append(urljoin(base_url, val))

    all_resources = []
    categorized = []
    for category, urls in resource_map.items():
        for url in urls[:MAX_BROKEN_CHECKS]:
            all_resources.append(url)
            categorized.append((url, category))

    unique = list(dict.fromkeys(all_resources))[:MAX_BROKEN_CHECKS]
    broken_list = []

    if unique:
        with ThreadPoolExecutor(max_workers=4) as executor:
            future_map = {executor.submit(check_resource, u): u for u in unique}
            for future in as_completed(future_map):
                u = future_map[future]
                try:
                    ok, status_code = future.result()
                    if not ok:
                        category = "other"
                        for url, cat in categorized:
                            if url == u:
                                category = cat
                                break
                        broken_list.append({"url": u, "status": status_code, "category": category})
                except Exception:
                    broken_list.append({"url": u, "status": 0, "category": "other"})

    broken_by_category = {}
    for item in broken_list:
        cat = item["category"]
        if cat not in broken_by_category:
            broken_by_category[cat] = []
        broken_by_category[cat].append(item)

    return {
        "count": len(broken_list),
        "urls": [item["url"] for item in broken_list[:5]],
        "broken_details": broken_list[:10],
        "by_category": broken_by_category,
        "checked": len(unique),
        "passed": len(broken_list) == 0,
        "status": "pass" if not broken_list else "fail",
    }


def analyze_website_info(response, soup, final_url):
    """Analyze website technical information."""
    html_size = len(response.content)
    dom_elements = len(soup.find_all())
    encoding = response.encoding or "UTF-8"

    lang_tag = soup.find("html", lang=True)
    language = lang_tag.get("lang", "Not specified") if lang_tag else "Not specified"

    charset_meta = soup.find("meta", charset=True)
    if charset_meta:
        charset = charset_meta.get("charset", "UTF-8")
    else:
        charset_meta = soup.find("meta", attrs={"http-equiv": "Content-Type"})
        if charset_meta:
            content = charset_meta.get("content", "")
            charset_match = re.search(r"charset=(\S+)", content)
            charset = charset_match.group(1) if charset_match else "UTF-8"
        else:
            charset = "UTF-8"

    server = response.headers.get("Server", "Unknown")

    compression = "None"
    content_encoding = response.headers.get("Content-Encoding", "")
    if content_encoding:
        compression = content_encoding.title()
    elif "gzip" in response.headers.get("Vary", "").lower():
        compression = "gzip"

    http_version = "HTTP/1.1"
    if hasattr(response, "raw") and hasattr(response.raw, "version"):
        ver = response.raw.version
        if ver == 20:
            http_version = "HTTP/2"
        elif ver == 30:
            http_version = "HTTP/3"

    content_type = response.headers.get("Content-Type", "text/html")

    etag = response.headers.get("ETag", "")
    last_modified = response.headers.get("Last-Modified", "")
    cache_control = response.headers.get("Cache-Control", "")

    ip_version = "IPv4"
    try:
        parsed = urlparse(final_url)
        if ":" in parsed.netloc:
            ip_version = "IPv6"
    except Exception:
        pass

    page_size_kb = round(html_size / 1024, 1)

    return {
        "html_size": html_size,
        "page_size_kb": page_size_kb,
        "dom_elements": dom_elements,
        "encoding": encoding,
        "language": language,
        "charset": charset,
        "server": server,
        "compression": compression,
        "http_version": http_version,
        "content_type": content_type,
        "http_status": response.status_code,
        "etag": bool(etag),
        "last_modified": last_modified,
        "cache_control": cache_control,
        "ip_version": ip_version,
        "passed": True,
        "status": "pass",
    }


def build_suggestions(checks):
    """Build human-readable SEO suggestions list."""
    suggestions = []

    title = checks.get("title", {})
    meta = checks.get("meta", {})
    headings = checks.get("headings", {})
    images = checks.get("images", {})
    content = checks.get("content", {})
    mobile = checks.get("mobile", {})
    performance = checks.get("performance", {})
    links = checks.get("links", {})

    if not title.get("exists"):
        suggestions.append({"text": "Add a descriptive title tag", "priority": "high"})
    elif not title.get("length_ok"):
        suggestions.append({"text": "Optimize title length to 50-60 characters", "priority": "medium"})

    if not meta.get("exists"):
        suggestions.append({"text": "Add a meta description tag", "priority": "high"})
    elif not meta.get("length_ok"):
        suggestions.append({"text": "Adjust meta description to 150-160 characters", "priority": "medium"})

    if headings.get("h1_count", 0) == 0:
        suggestions.append({"text": "Add at least one H1 heading tag", "priority": "high"})
    elif headings.get("h1_count", 0) > 1:
        suggestions.append({"text": "Use only one H1 tag per page", "priority": "high"})

    if not headings.get("hierarchy_ok"):
        suggestions.append({"text": "Fix heading hierarchy structure", "priority": "medium"})

    if images.get("missing_alt", 0) > 0:
        suggestions.append({
            "text": f"Add ALT text to {images['missing_alt']} image(s)",
            "priority": "high",
        })

    if images.get("empty_alt", 0) > 0:
        suggestions.append({
            "text": f"Replace empty ALT text on {images['empty_alt']} image(s)",
            "priority": "medium",
        })

    if images.get("alt_coverage", 100) < 80:
        suggestions.append({
            "text": f"Improve ALT text coverage from {images.get('alt_coverage', 0)}% to 90%+",
            "priority": "high",
        })

    if content.get("word_count", 0) < 300:
        suggestions.append({"text": "Increase content length to at least 300 words", "priority": "high"})
    elif content.get("word_count", 0) < 500:
        suggestions.append({"text": "Consider expanding content to 500+ words", "priority": "medium"})

    if not mobile.get("viewport"):
        suggestions.append({"text": "Add viewport meta tag for mobile responsiveness", "priority": "high"})

    if performance.get("speed_score", 100) < 60:
        suggestions.append({"text": "Improve page load speed and performance", "priority": "high"})

    if not checks.get("open_graph", {}).get("exists"):
        suggestions.append({"text": "Add Open Graph meta tags for social sharing", "priority": "medium"})

    if not checks.get("twitter", {}).get("exists"):
        suggestions.append({"text": "Add Twitter Card meta tags", "priority": "low"})

    if not checks.get("structured_data", {}).get("exists"):
        suggestions.append({"text": "Implement JSON-LD structured data markup", "priority": "medium"})

    if not checks.get("canonical", {}).get("exists"):
        suggestions.append({"text": "Add a canonical URL tag", "priority": "medium"})

    if not checks.get("robots_txt", {}).get("exists"):
        suggestions.append({"text": "Create a robots.txt file", "priority": "low"})

    if not checks.get("sitemap", {}).get("exists"):
        suggestions.append({"text": "Submit an XML sitemap", "priority": "medium"})

    if links.get("broken", 0) > 0:
        suggestions.append({
            "text": f"Fix {links['broken']} broken link(s)",
            "priority": "high",
        })

    if not suggestions:
        suggestions.append({"text": "Excellent SEO implementation — keep monitoring!", "priority": "low"})

    return suggestions


def analyze_website(url):
    """
    Main entry point: analyze a website and return comprehensive report data.
    """
    url = validate_url(url)
    response, response_time = fetch_page(url)
    soup = BeautifulSoup(response.text, "html.parser")
    final_url = response.url

    speed_score = calculate_performance_speed_score(response_time)

    robots_exists, robots_url, robots_status = False, "", 0
    sitemap_exists, sitemap_url, sitemap_status = False, "", 0

    with ThreadPoolExecutor(max_workers=4) as executor:
        robots_future = executor.submit(fetch_auxiliary, final_url, "/robots.txt")
        sitemap_future = executor.submit(fetch_auxiliary, final_url, "/sitemap.xml")
        broken_future = executor.submit(analyze_broken_resources, soup, final_url)
        favicon_future = executor.submit(analyze_favicon, soup, final_url)

        robots_exists, robots_url, robots_status = robots_future.result()
        sitemap_exists, sitemap_url, sitemap_status = sitemap_future.result()
        broken_resources = broken_future.result()
        favicon = favicon_future.result()

    website_info = analyze_website_info(response, soup, final_url)

    checks = {
        "title": analyze_title(soup),
        "meta": analyze_meta(soup),
        "headings": analyze_headings(soup),
        "url": analyze_url(final_url),
        "images": analyze_images(soup),
        "links": analyze_links(soup, final_url),
        "performance": {
            "response_time": response_time,
            "speed_score": speed_score,
            "passed": speed_score >= 60,
            "status": "pass" if speed_score >= 75 else ("warning" if speed_score >= 50 else "fail"),
        },
        "content": analyze_content(soup),
        "keywords": analyze_keywords(soup),
        "mobile": analyze_mobile(soup),
        "robots_txt": {
            "exists": robots_exists,
            "url": robots_url,
            "status_code": robots_status,
            "passed": robots_exists,
            "status": "pass" if robots_exists else "warning",
        },
        "sitemap": {
            "exists": sitemap_exists,
            "url": sitemap_url,
            "status_code": sitemap_status,
            "passed": sitemap_exists,
            "status": "pass" if sitemap_exists else "warning",
        },
        "canonical": analyze_canonical(soup),
        "open_graph": analyze_open_graph(soup),
        "twitter": analyze_twitter(soup),
        "structured_data": analyze_structured_data(soup),
        "favicon": favicon,
        "ssl": {
            "valid": urlparse(final_url).scheme == "https",
            "passed": urlparse(final_url).scheme == "https",
            "status": "pass" if urlparse(final_url).scheme == "https" else "fail",
        },
        "broken_resources": broken_resources,
        "website_info": website_info,
    }

    scores = calculate_scores({"checks": checks})
    ai_insights = generate_ai_insights({"url": final_url, "checks": checks}, scores)
    suggestions = build_suggestions(checks)

    chart_data = {
        "radar": {
            "labels": [c["label"] for c in scores["categories"].values()],
            "scores": [c["score"] for c in scores["categories"].values()],
            "maxes": [c["max"] for c in scores["categories"].values()],
        },
        "doughnut": {
            "pass": scores["pass_count"],
            "fail": scores["fail_count"],
        },
        "bar": {
            "labels": ["Title", "Meta", "H1", "Images", "Links", "Content", "Mobile", "OG", "Schema"],
            "values": [
                1 if checks["title"]["passed"] else 0,
                1 if checks["meta"]["passed"] else 0,
                1 if checks["headings"]["h1_ok"] else 0,
                1 if checks["images"]["passed"] else 0,
                1 if checks["links"]["passed"] else 0,
                1 if checks["content"]["passed"] else 0,
                1 if checks["mobile"]["passed"] else 0,
                1 if checks["open_graph"]["passed"] else 0,
                1 if checks["structured_data"]["passed"] else 0,
            ],
        },
        "keywords": {
            "labels": [k["keyword"] for k in checks["keywords"][:10]],
            "values": [k["count"] for k in checks["keywords"][:10]],
        },
        "performance_history": {
            "labels": ["TTFB", "Load", "Render", "Interactive", "Complete"],
            "values": [
                min(100, int(speed_score)),
                min(100, int(speed_score * 0.95)),
                min(100, int(speed_score * 0.9)),
                min(100, int(speed_score * 0.85)),
                min(100, int(speed_score * 0.8)),
            ],
        },
    }

    return {
        "url": final_url,
        "checks": checks,
        "scores": scores,
        "ai_insights": ai_insights,
        "suggestions": suggestions,
        "chart_data": chart_data,
        "analyzed_at": time.strftime("%Y-%m-%d %H:%M:%S"),
    }
