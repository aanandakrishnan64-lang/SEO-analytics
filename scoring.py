"""
Weighted SEO scoring system.
Categories: Technical SEO (25), Content SEO (20), Performance (20),
Accessibility (15), Security (10), Social SEO (10) — total 100.
Enhanced with weight tracking and reason strings.
"""


def calculate_grade(score):
    """Map numeric score to letter grade."""
    if score >= 90:
        return "A+"
    if score >= 80:
        return "A"
    if score >= 70:
        return "B"
    if score >= 60:
        return "C"
    if score >= 50:
        return "D"
    return "F"


def calculate_performance_speed_score(response_time):
    """Estimate speed score from response time in seconds."""
    if response_time <= 0.5:
        return 100
    if response_time <= 1.0:
        return 90
    if response_time <= 2.0:
        return 75
    if response_time <= 3.0:
        return 60
    if response_time <= 5.0:
        return 40
    return 20


def _add(contributions, points, reason):
    """Append a contribution entry if points > 0."""
    if points > 0:
        contributions.append({"points": points, "reason": reason})


def calculate_scores(analysis):
    """
    Compute category scores and overall SEO score from raw analysis data.
    Returns dict with category breakdown and overall score.
    """
    checks = analysis.get("checks", {})

    # --- Technical SEO (max 25) ---
    technical = []
    title = checks.get("title", {})
    meta = checks.get("meta", {})
    url_info = checks.get("url", {})
    canonical = checks.get("canonical", {})
    robots = checks.get("robots_txt", {})
    sitemap = checks.get("sitemap", {})
    structured = checks.get("structured_data", {})
    favicon = checks.get("favicon", {})

    if title.get("exists"):
        _add(technical, 4, "Title tag present")
        if title.get("length_ok"):
            _add(technical, 2, "Title length optimal (30-60 chars)")
    if meta.get("exists"):
        _add(technical, 4, "Meta description present")
        if meta.get("length_ok"):
            _add(technical, 2, "Meta description length optimal (120-160 chars)")
    if checks.get("headings", {}).get("h1_ok"):
        _add(technical, 3, "Single H1 heading found")
    if checks.get("headings", {}).get("hierarchy_ok"):
        _add(technical, 2, "Heading hierarchy valid")
    if url_info.get("https"):
        _add(technical, 2, "HTTPS enabled")
    if url_info.get("clean_url"):
        _add(technical, 1, "URL is clean and readable")
    if canonical.get("exists"):
        _add(technical, 2, "Canonical tag present")
    if robots.get("exists"):
        _add(technical, 1, "robots.txt found")
    if sitemap.get("exists"):
        _add(technical, 1, "XML sitemap found")
    if structured.get("exists"):
        _add(technical, 2, "Structured data (JSON-LD) detected")
    if favicon.get("exists"):
        _add(technical, 1, "Favicon present")
    technical_score = min(sum(c["points"] for c in technical), 25)

    # --- Content SEO (max 20) ---
    content = []
    content_info = checks.get("content", {})
    keywords = checks.get("keywords", [])

    word_count = content_info.get("word_count", 0)
    if word_count >= 1000:
        _add(content, 8, f"Rich content ({word_count} words)")
    elif word_count >= 500:
        _add(content, 6, f"Good content length ({word_count} words)")
    elif word_count >= 300:
        _add(content, 4, f"Minimum content length ({word_count} words)")
    elif word_count >= 100:
        _add(content, 2, f"Thin content ({word_count} words)")

    if content_info.get("quality") == "good":
        _add(content, 5, "Content quality rated good (800+ words)")
    elif content_info.get("quality") == "fair":
        _add(content, 3, "Content quality rated fair (300-799 words)")
    else:
        _add(content, 1, "Content quality rated poor (<300 words)")

    if len(keywords) >= 10:
        _add(content, 4, f"{len(keywords)} unique keywords found")
    elif len(keywords) >= 5:
        _add(content, 2, f"{len(keywords)} keywords found")
    elif len(keywords) >= 1:
        _add(content, 1, f"{len(keywords)} keyword found")

    if title.get("exists") and meta.get("exists"):
        _add(content, 3, "Title and meta description both present")
    content_score = min(sum(c["points"] for c in content), 20)

    # --- Performance (max 20) ---
    performance = []
    perf_info = checks.get("performance", {})
    speed_score = perf_info.get("speed_score", 0)
    performance.append({"points": int(speed_score * 0.15), "reason": f"Speed score: {speed_score}/100"})

    broken = checks.get("broken_resources", {})
    broken_count = broken.get("count", 0)
    if broken_count == 0:
        _add(performance, 5, "No broken resources detected")
    elif broken_count <= 2:
        _add(performance, 3, f"{broken_count} broken resource(s) found")
    elif broken_count <= 5:
        _add(performance, 1, f"{broken_count} broken resources found")

    response_time = perf_info.get("response_time", 10)
    if response_time <= 1:
        _add(performance, 5, f"Fast response ({response_time}s)")
    elif response_time <= 2:
        _add(performance, 3, f"Moderate response ({response_time}s)")
    elif response_time <= 3:
        _add(performance, 1, f"Slow response ({response_time}s)")

    performance_score = min(sum(c["points"] for c in performance), 20)

    # --- Accessibility (max 15) ---
    accessibility = []
    images = checks.get("images", {})
    img_total = images.get("total", 0)
    missing_alt = images.get("missing_alt", 0)
    empty_alt = images.get("empty_alt", 0)
    valid_alt = images.get("valid_alt", 0)
    alt_coverage = images.get("alt_coverage", 100)

    if img_total == 0:
        _add(accessibility, 5, "No images to evaluate")
    elif missing_alt == 0 and empty_alt == 0:
        _add(accessibility, 8, "All images have descriptive ALT text")
    elif alt_coverage >= 80:
        _add(accessibility, 5, f"ALT coverage at {alt_coverage}%")
    elif alt_coverage >= 50:
        _add(accessibility, 3, f"ALT coverage at {alt_coverage}%")
    elif img_total > 0:
        _add(accessibility, 1, f"ALT coverage at {alt_coverage}%")

    headings = checks.get("headings", {})
    if headings.get("h1_ok"):
        _add(accessibility, 3, "Single H1 heading present")
    if headings.get("hierarchy_ok"):
        _add(accessibility, 2, "Heading hierarchy valid")

    mobile = checks.get("mobile", {})
    if mobile.get("viewport"):
        _add(accessibility, 2, "Mobile viewport configured")

    accessibility_score = min(sum(c["points"] for c in accessibility), 15)

    # --- Security (max 10) ---
    security = []
    if url_info.get("https"):
        _add(security, 7, "HTTPS enabled")
    ssl = checks.get("ssl", {})
    if ssl.get("valid"):
        _add(security, 3, "Valid SSL certificate")

    security_score = min(sum(c["points"] for c in security), 10)

    # --- Social SEO (max 10) ---
    social = []
    og = checks.get("open_graph", {})
    twitter = checks.get("twitter", {})
    og_count = og.get("tag_count", 0)
    tw_count = twitter.get("tag_count", 0)

    if og.get("exists"):
        _add(social, 4, f"Open Graph tags present ({og_count} tags)")
        if og_count >= 4:
            _add(social, 2, f"Comprehensive Open Graph ({og_count} tags)")
    if twitter.get("exists"):
        _add(social, 2, f"Twitter Card tags present ({tw_count} tags)")
        if tw_count >= 3:
            _add(social, 2, f"Comprehensive Twitter Cards ({tw_count} tags)")

    social_score = min(sum(c["points"] for c in social), 10)

    categories = {
        "technical_seo": {
            "score": technical_score,
            "max": 25,
            "label": "Technical SEO",
            "weight": "25%",
            "contributions": technical,
        },
        "content_seo": {
            "score": content_score,
            "max": 20,
            "label": "Content SEO",
            "weight": "20%",
            "contributions": content,
        },
        "performance": {
            "score": performance_score,
            "max": 20,
            "label": "Performance",
            "weight": "20%",
            "contributions": performance,
        },
        "accessibility": {
            "score": accessibility_score,
            "max": 15,
            "label": "Accessibility",
            "weight": "15%",
            "contributions": accessibility,
        },
        "security": {
            "score": security_score,
            "max": 10,
            "label": "Security",
            "weight": "10%",
            "contributions": security,
        },
        "social_seo": {
            "score": social_score,
            "max": 10,
            "label": "Social SEO",
            "weight": "10%",
            "contributions": social,
        },
    }

    overall = sum(c["score"] for c in categories.values())

    pass_count = 0
    fail_count = 0
    for check_name, check_data in checks.items():
        if isinstance(check_data, dict) and "passed" in check_data:
            if check_data["passed"]:
                pass_count += 1
            else:
                fail_count += 1

    return {
        "overall_score": overall,
        "grade": calculate_grade(overall),
        "categories": categories,
        "pass_count": pass_count,
        "fail_count": fail_count,
    }
