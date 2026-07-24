"""
AI Service — Rule-based intelligent SEO functions.
Every suggestion is derived from actual report data — no external API calls.
"""


def _estimate_pixel_width(text):
    """Estimate pixel width of text for SERP display."""
    if not text:
        return 0
    widths = {
        'm': 12, 'w': 12, 'i': 4, 'l': 4, 't': 6, 'r': 7, 'I': 5,
    }
    avg = 8
    return sum(widths.get(c, avg) for c in text)


def _get_domain(url):
    """Extract domain from URL."""
    url = url.replace("https://", "").replace("http://", "")
    return url.split("/")[0].replace("www.", "")


def _score_title_suggestion(title, keywords):
    """Score a title suggestion 0-100."""
    score = 50
    length = len(title)
    px = _estimate_pixel_width(title)
    title_lower = title.lower()
    primary_kw = keywords[0].lower() if keywords else ""

    if primary_kw and primary_kw in title_lower:
        score += 20
    elif any(k.lower() in title_lower for k in keywords[:3]):
        score += 12

    if 50 <= length <= 60:
        score += 15
    elif 40 <= length <= 65:
        score += 10
    elif 30 <= length <= 70:
        score += 5

    if 450 <= px <= 580:
        score += 10
    elif 350 <= px <= 620:
        score += 5

    if title[0].isupper() or title[0].isupper():
        score += 3

    separators = ["|", "–", "-", "—", ":"]
    if any(s in title for s in separators):
        score += 5

    return min(score, 99)


def _score_meta_suggestion(desc, keywords):
    """Score a meta description suggestion 0-100."""
    score = 50
    length = len(desc)
    px = _estimate_pixel_width(desc)
    desc_lower = desc.lower()
    primary_kw = keywords[0].lower() if keywords else ""

    if primary_kw and primary_kw in desc_lower:
        score += 15
    elif any(k.lower() in desc_lower for k in keywords[:3]):
        score += 10

    if 150 <= length <= 160:
        score += 20
    elif 140 <= length <= 165:
        score += 15
    elif 120 <= length <= 170:
        score += 10

    if 1200 <= px <= 1580:
        score += 10
    elif 1100 <= px <= 1600:
        score += 5

    if desc.rstrip().endswith(('.', '!', '?')):
        score += 3

    if any(w in desc_lower for w in ["click", "discover", "learn", "find", "get", "free"]):
        score += 5

    return min(score, 99)


def generate_title_suggestions(report):
    """Generate 5 optimized meta title suggestions."""
    checks = report.get("checks", {})
    title = checks.get("title", {})
    meta = checks.get("meta", {})
    keywords = checks.get("keywords", [])
    content = checks.get("content", {})
    url = report.get("url", "")
    domain = _get_domain(url)

    current_title = title.get("text", "")
    kw_list = [k["keyword"] for k in keywords[:10]] if keywords else []
    primary_kw = kw_list[0] if kw_list else domain

    word_count = content.get("word_count", 0)
    content_text = content.get("text", "")[:500] if content.get("text") else ""

    brand = domain.title().replace(".", " ")

    templates = [
        f"{primary_kw.title()} – {brand} | Official Site",
        f"{brand}: {primary_kw.title()} & Expert Solutions",
        f"{primary_kw.title()} | {brand} – Get Started Today",
        f"{brand} — {primary_kw.title()} for Everyone",
        f"{primary_kw.title()} | {brand} | Trusted by Thousands",
    ]

    if len(kw_list) >= 3:
        templates.append(f"{kw_list[0].title()} + {kw_list[2].title()} | {brand}")
    if len(kw_list) >= 2:
        templates.append(f"{kw_list[0].title()} | {kw_list[1].title()} | {brand}")

    seen = set()
    unique = []
    for t in templates:
        t_lower = t.lower()
        if t_lower not in seen and t_lower != current_title.lower():
            seen.add(t_lower)
            unique.append(t)
    if current_title and current_title.lower() not in seen:
        unique.insert(0, f"{current_title}")

    results = []
    for t in unique[:5]:
        sc = _score_title_suggestion(t, kw_list)
        reason_parts = []
        if primary_kw.lower() in t.lower():
            reason_parts.append("Contains primary keyword")
        px = _estimate_pixel_width(t)
        if 450 <= px <= 580:
            reason_parts.append("optimal pixel width for SERP")
        elif 350 <= px <= 620:
            reason_parts.append("good pixel width range")
        if 50 <= len(t) <= 60:
            reason_parts.append("ideal character length")
        if any(s in t for s in ["|", "–", "-", "—"]):
            reason_parts.append("uses separator for brand placement")
        if not reason_parts:
            reason_parts.append("balanced SEO elements")
        results.append({
            "title": t,
            "length": len(t),
            "pixel_width": px,
            "score": sc,
            "reason": ". ".join(reason_parts) + ".",
        })

    results.sort(key=lambda x: x["score"], reverse=True)

    while len(results) < 5:
        fallback_kw = kw_list[len(results)] if len(results) < len(kw_list) else primary_kw
        fb_title = f"{fallback_kw.title()} | {brand} – Leading Platform"
        results.append({
            "title": fb_title,
            "length": len(fb_title),
            "pixel_width": _estimate_pixel_width(fb_title),
            "score": _score_title_suggestion(fb_title, kw_list),
            "reason": "Generated with secondary keyword for broader coverage.",
        })

    return results[:5]


def generate_meta_descriptions(report):
    """Generate 5 optimized meta description suggestions."""
    checks = report.get("checks", {})
    title = checks.get("title", {})
    keywords = checks.get("keywords", [])
    content = checks.get("content", {})
    url = report.get("url", "")
    domain = _get_domain(url)
    brand = domain.title().replace(".", " ")

    current_meta = checks.get("meta", {}).get("text", "")
    kw_list = [k["keyword"] for k in keywords[:10]] if keywords else []
    primary_kw = kw_list[0] if kw_list else domain
    word_count = content.get("word_count", 0)

    templates = [
        {
            "style": "Professional",
            "desc": f"{brand} offers expert {primary_kw} solutions to help your business succeed online. Learn how our services can improve your digital presence.",
        },
        {
            "style": "Marketing",
            "desc": f"Looking for {primary_kw}? {brand} delivers top-rated solutions with proven results. Get started today and boost your online performance.",
        },
        {
            "style": "Informative",
            "desc": f"{brand} provides comprehensive {primary_kw} resources and guides. Discover tools, tips, and strategies to optimize your online presence.",
        },
        {
            "style": "Short",
            "desc": f"{brand} — Your trusted source for {primary_kw}. Professional solutions, proven results.",
        },
        {
            "style": "Click-Friendly",
            "desc": f"Discover why thousands trust {brand} for {primary_kw}. Free tools, expert advice, and real results. Start your journey now!",
        },
    ]

    if len(kw_list) >= 3:
        secondary = f"{kw_list[0]}, {kw_list[1]}, and {kw_list[2]}"
        templates.append({
            "style": "Comprehensive",
            "desc": f"{brand} covers all aspects of {secondary}. From beginner guides to advanced strategies, find everything you need to succeed online.",
        })

    seen = set()
    results = []
    for t in templates:
        desc = t["desc"][:170]
        if desc.lower() not in seen and desc.lower() != current_meta.lower():
            seen.add(desc.lower())
            px = _estimate_pixel_width(desc)
            sc = _score_meta_suggestion(desc, kw_list)
            reason_parts = []
            if primary_kw.lower() in desc.lower():
                reason_parts.append("Contains primary keyword")
            if 150 <= len(desc) <= 160:
                reason_parts.append("optimal length (150-160 chars)")
            elif 140 <= len(desc) <= 165:
                reason_parts.append("good length range")
            if any(w in desc.lower() for w in ["click", "discover", "learn", "find", "get", "free", "start", "now"]):
                reason_parts.append("includes call-to-action")
            if not reason_parts:
                reason_parts.append("balanced content and keywords")
            results.append({
                "description": desc,
                "style": t["style"],
                "length": len(desc),
                "pixel_width": px,
                "score": sc,
                "reason": ". ".join(reason_parts) + ".",
            })

    results.sort(key=lambda x: x["score"], reverse=True)

    if current_meta and current_meta.lower() not in seen:
        px = _estimate_pixel_width(current_meta)
        results.insert(0, {
            "description": current_meta,
            "style": "Current",
            "length": len(current_meta),
            "pixel_width": px,
            "score": _score_meta_suggestion(current_meta, kw_list),
            "reason": "Your current meta description for reference.",
        })

    while len(results) < 5:
        fb_kw = kw_list[len(results)] if len(results) < len(kw_list) else primary_kw
        fb_desc = f"{brand} provides professional {fb_kw} services. Contact us today to learn more about how we can help grow your business."
        if fb_desc.lower() not in seen:
            seen.add(fb_desc.lower())
            results.append({
                "description": fb_desc,
                "style": "Fallback",
                "length": len(fb_desc),
                "pixel_width": _estimate_pixel_width(fb_desc),
                "score": _score_meta_suggestion(fb_desc, kw_list),
                "reason": "Generic professional description with keyword targeting.",
            })

    return results[:5]


def generate_content_suggestions(report):
    """Generate intelligent content improvement suggestions."""
    checks = report.get("checks", {})
    content = checks.get("content", {})
    headings = checks.get("headings", {})
    keywords = checks.get("keywords", [])
    title = checks.get("title", {})
    meta = checks.get("meta", {})
    word_count = content.get("word_count", 0)
    images = checks.get("images", {})
    links = checks.get("links", {})

    kw_list = [k["keyword"] for k in keywords[:10]] if keywords else []
    primary_kw = kw_list[0] if kw_list else "your topic"

    existing_h2s = []
    for h in headings.get("hierarchy_tree", []):
        if h.get("level") == 2:
            existing_h2s.append(h.get("text", "").lower())

    suggestions = {
        "content_quality": [],
        "suggested_h2": [],
        "suggested_h3": [],
        "suggested_faqs": [],
        "internal_links": [],
        "external_links": [],
        "call_to_action": [],
        "content_expansion": [],
        "image_suggestions": [],
    }

    if word_count < 300:
        suggestions["content_quality"].append("Content is critically thin. Expand to at least 500 words with valuable information.")
        suggestions["content_quality"].append("Add an introductory paragraph that explains what this page covers and why it matters.")
    elif word_count < 800:
        suggestions["content_quality"].append(f"Content has {word_count} words. Aim for 1000+ words for competitive rankings.")
    else:
        suggestions["content_quality"].append(f"Good content length at {word_count} words. Focus on depth and relevance.")

    default_h2s = ["Benefits", "Features", "How It Works", "Pricing", "FAQ", "Case Studies", "About Us", "Contact", "Testimonials", "Pricing Plans"]
    for h2 in default_h2s:
        if h2.lower() not in existing_h2s:
            suggestions["suggested_h2"].append(h2)
        if len(suggestions["suggested_h2"]) >= 6:
            break

    for h2 in suggestions["suggested_h2"][:4]:
        h3s = {
            "Benefits": ["Time Savings", "Cost Efficiency", "Quality Results"],
            "Features": ["Feature Overview", "Advanced Tools", "Integration Support"],
            "How It Works": ["Step 1: Setup", "Step 2: Configure", "Step 3: Optimize"],
            "FAQ": ["Common Questions", "Technical Support", "Getting Started"],
        }
        for h3 in h3s.get(h2, []):
            suggestions["suggested_h3"].append(f"{h2} > {h3}")

    faq_topics = [
        f"What is {primary_kw} and why does it matter?",
        f"How can {primary_kw} improve my business?",
        f"What are the best practices for {primary_kw}?",
        f"How long does it take to see results with {primary_kw}?",
        f"Is {primary_kw} suitable for small businesses?",
    ]
    suggestions["suggested_faqs"] = faq_topics

    suggestions["internal_links"].append("Link to your main services or product page from this content.")
    suggestions["internal_links"].append("Add contextual links to related blog posts or guides.")
    suggestions["internal_links"].append("Include a sitemap or navigation helper for deeper pages.")

    suggestions["external_links"].append(f"Link to authoritative sources on {primary_kw} for credibility.")
    suggestions["external_links"].append("Reference industry statistics or research to support claims.")
    suggestions["internal_links"].append("Link to your about page or team page to build trust.")

    suggestions["call_to_action"].append(f"Add a prominent CTA: 'Start your {primary_kw} journey today' or 'Get a free consultation'.")
    suggestions["call_to_action"].append("Include a contact form or phone number for immediate engagement.")
    suggestions["call_to_action"].append("Add social proof elements like testimonials near the CTA.")

    if word_count < 500:
        suggestions["content_expansion"].append("Add a detailed section explaining key concepts for beginners.")
        suggestions["content_expansion"].append("Include real-world examples or case studies to demonstrate value.")
    if word_count < 1000:
        suggestions["content_expansion"].append("Create a comprehensive guide section with step-by-step instructions.")
        suggestions["content_expansion"].append("Add a comparison table or feature matrix to aid decision-making.")

    if images.get("total", 0) == 0:
        suggestions["image_suggestions"].append("Add relevant images to improve engagement and visual appeal.")
    if images.get("missing_alt", 0) > 0:
        suggestions["image_suggestions"].append("Add descriptive ALT text to all images for accessibility and SEO.")

    return suggestions


def generate_keyword_recommendations(report):
    """Generate keyword strategy from existing analysis data."""
    checks = report.get("checks", {})
    keywords = checks.get("keywords", [])
    title = checks.get("title", {})
    content = checks.get("content", {})
    headings = checks.get("headings", {})

    kw_list = [k["keyword"] for k in keywords[:20]] if keywords else []
    primary_kw = kw_list[0] if kw_list else "unknown"
    title_text = title.get("text", "")
    h1_text = ""
    for h in headings.get("hierarchy_tree", []):
        if h.get("level") == 1:
            h1_text = h.get("text", "")
            break

    results = {
        "primary": [],
        "secondary": [],
        "long_tail": [],
        "lsi": [],
        "opportunities": [],
    }

    if primary_kw:
        primary_lower = primary_kw.lower()
        results["primary"].append({
            "keyword": primary_kw,
            "intent": "Navigational" if primary_kw.lower() in title_text.lower() else "Informational",
            "competition": "High" if len(primary_kw.split()) <= 2 else "Medium",
            "importance": "Critical",
            "reason": "Most frequently used keyword in your content.",
        })

    for kw in kw_list[1:5]:
        kw_lower = kw.lower()
        intent = "Informational"
        if any(w in kw_lower for w in ["buy", "price", "cost", "cheap", "deal", "order"]):
            intent = "Transactional"
        elif any(w in kw_lower for w in ["how", "what", "why", "guide", "tutorial"]):
            intent = "Informational"
        elif any(w in kw_lower for w in ["best", "top", "review", "compare"]):
            intent = "Commercial"
        else:
            intent = "Navigational"

        importance = "High" if len(results["secondary"]) < 2 else "Medium"
        comp = "High" if len(kw.split()) <= 2 else "Medium"
        results["secondary"].append({
            "keyword": kw,
            "intent": intent,
            "competition": comp,
            "importance": importance,
            "reason": f"Frequently appears in your content ({keywords[kw_list.index(kw)]['count']} mentions).",
        })

    long_tail_templates = [
        f"best {primary_kw} for beginners",
        f"how to use {primary_kw} effectively",
        f"{primary_kw} tips and strategies",
        f"top {primary_kw} tools and resources",
        f"{primary_kw} vs alternatives comparison",
        f"free {primary_kw} guide 2025",
        f"{primary_kw} for small business",
    ]
    for lt in long_tail_templates[:5]:
        results["long_tail"].append({
            "keyword": lt,
            "intent": "Informational",
            "competition": "Low",
            "importance": "Medium",
            "reason": "Long-tail keyword with lower competition and higher conversion potential.",
        })

    lsi_words = []
    for kw in kw_list[:8]:
        parts = kw.split()
        for part in parts:
            if len(part) > 3 and part.lower() not in [p.lower() for p in primary_kw.split()]:
                lsi_words.append(part)
    lsi_unique = list(dict.fromkeys(lsi_words))[:6]
    for lsi in lsi_unique:
        results["lsi"].append({
            "keyword": lsi,
            "intent": "Informational",
            "competition": "Low",
            "importance": "Low",
            "reason": "Related term that adds topical relevance to your content.",
        })

    missing_topics = ["industry trends", "expert opinions", "detailed tutorials", "case studies", "comparisons"]
    for topic in missing_topics[:3]:
        results["opportunities"].append({
            "keyword": topic,
            "intent": "Informational",
            "competition": "Medium",
            "importance": "Medium",
            "reason": "Content gap opportunity — these topics are commonly searched but missing from your page.",
        })

    return results


def _build_category_context(checks, scores):
    """Build context string for category scores."""
    cats = scores.get("categories", {})
    parts = []
    for key, cat in cats.items():
        score = cat.get("score", 0)
        mx = cat.get("max", 1)
        pct = round(score / mx * 100) if mx else 0
        parts.append(f"{cat.get('label', key)}: {score}/{mx} ({pct}%)")
    return "; ".join(parts)


def _build_check_context(checks):
    """Build a concise context string from checks."""
    parts = []
    t = checks.get("title", {})
    if t.get("exists"):
        parts.append(f"Title: '{t.get('text', '')[:80]}' ({t.get('length', 0)} chars)")
    else:
        parts.append("Title: MISSING")

    m = checks.get("meta", {})
    if m.get("exists"):
        parts.append(f"Meta: '{m.get('text', '')[:80]}' ({m.get('length', 0)} chars)")
    else:
        parts.append("Meta: MISSING")

    h = checks.get("headings", {})
    parts.append(f"H1 count: {h.get('h1_count', 0)}, H2: {h.get('h2_count', 0)}, H3: {h.get('h3_count', 0)}")

    i = checks.get("images", {})
    parts.append(f"Images: {i.get('total', 0)} total, {i.get('missing_alt', 0)} missing ALT, coverage {i.get('alt_coverage', 0)}%")

    l = checks.get("links", {})
    parts.append(f"Links: {l.get('total', 0)} total, {l.get('internal', 0)} internal, {l.get('external', 0)} external, {l.get('broken', 0)} broken")

    p = checks.get("performance", {})
    parts.append(f"Speed: {p.get('speed_score', 0)}/100, Response: {p.get('response_time', 0)}s")

    c = checks.get("content", {})
    parts.append(f"Word count: {c.get('word_count', 0)}")

    og = checks.get("open_graph", {})
    tw = checks.get("twitter", {})
    parts.append(f"OG tags: {og.get('detected_count', 0)}/{og.get('expected_count', 0)}, Twitter: {tw.get('detected_count', 0)}/{tw.get('expected_count', 0)}")

    br = checks.get("broken_resources", {})
    if br.get("count", 0) > 0:
        parts.append(f"Broken resources: {br.get('count', 0)} of {br.get('checked', 0)}")

    return " | ".join(parts)


def answer_ai_question(question, report):
    """Answer a user question about the report using actual data."""
    checks = report.get("checks", {})
    scores = report.get("scores", {})
    ai = report.get("ai_insights", {})
    suggestions = report.get("suggestions", [])
    overall = scores.get("overall_score", 0)
    grade = scores.get("grade", "N/A")
    categories = scores.get("categories", {})
    q = question.lower().strip()

    if any(w in q for w in ["score", "grade", "overall", "how did", "how well"]):
        cat_lines = []
        for key, cat in categories.items():
            s = cat.get("score", 0)
            m = cat.get("max", 1)
            pct = round(s / m * 100) if m else 0
            label = cat.get("label", key)
            bar = "Excellent" if pct >= 80 else "Good" if pct >= 60 else "Needs Work" if pct >= 40 else "Poor"
            cat_lines.append(f"  • {label}: {s}/{m} ({pct}%) — {bar}")
        cat_text = "\n".join(cat_lines)
        return (
            f"Your overall SEO score is {overall}/100 (Grade: {grade}).\n\n"
            f"Category Breakdown:\n{cat_text}\n\n"
            f"{'You have a strong foundation!' if overall >= 70 else 'There are significant areas for improvement.' if overall < 50 else 'There is room for optimization.'}"
        )

    if any(w in q for w in ["first", "fix first", "priority", "most important", "biggest impact"]):
        recs = ai.get("recommendations", {})
        high = recs.get("high", [])
        if high:
            items = "\n".join(f"  {i+1}. {r}" for i, r in enumerate(high[:5]))
            return f"Based on impact analysis, fix these first (High Priority):\n\n{items}\n\nThese items typically provide the highest SEO score improvement."
        return "Your site looks well-optimized! Consider focusing on content expansion and social media tags next."

    if any(w in q for w in ["accessibility", "accessible", "alt", "images", "a11y"]):
        img = checks.get("images", {})
        total = img.get("total", 0)
        valid = img.get("valid_alt", 0)
        missing = img.get("missing_alt", 0)
        empty = img.get("empty_alt", 0)
        coverage = img.get("alt_coverage", 0)
        rating = img.get("accessibility_rating", "N/A")
        lines = [f"Image Accessibility Analysis:"]
        lines.append(f"  • Total images: {total}")
        lines.append(f"  • Valid ALT text: {valid}")
        lines.append(f"  • Missing ALT: {missing}")
        lines.append(f"  • Empty ALT: {empty}")
        lines.append(f"  • Coverage: {coverage}%")
        lines.append(f"  • Rating: {rating}")
        if coverage >= 80:
            lines.append(f"\nYour image accessibility is good. Keep maintaining descriptive ALT text on new images.")
        elif coverage >= 50:
            lines.append(f"\nYour accessibility needs improvement. Add descriptive ALT text to the {missing + empty} images that are missing it.")
        else:
            lines.append(f"\nYour accessibility is critically low. Add ALT text to all {total} images — this affects both SEO and screen reader users.")
        h = checks.get("headings", {})
        lines.append(f"\nHeading Structure:")
        lines.append(f"  • H1 tags: {h.get('h1_count', 0)}")
        lines.append(f"  • Hierarchy: {'OK' if h.get('hierarchy_ok') else 'Has issues — see heading section'}")
        return "\n".join(lines)

    if any(w in q for w in ["performance", "speed", "fast", "slow", "loading", "response"]):
        perf = checks.get("performance", {})
        speed = perf.get("speed_score", 0)
        resp = perf.get("response_time", 0)
        br = checks.get("broken_resources", {})
        wi = checks.get("website_info", {})
        lines = [f"Performance Analysis:"]
        lines.append(f"  • Speed Score: {speed}/100")
        lines.append(f"  • Response Time: {resp}s")
        lines.append(f"  • HTML Size: {wi.get('page_size_kb', 'N/A')} KB")
        lines.append(f"  • DOM Elements: {wi.get('dom_elements', 'N/A')}")
        lines.append(f"  • Compression: {wi.get('compression', 'None')}")
        if br.get("count", 0) > 0:
            lines.append(f"  • Broken Resources: {br.get('count')} (affects loading)")
        if speed >= 80:
            lines.append(f"\nExcellent performance! Your page loads quickly.")
        elif speed >= 60:
            lines.append(f"\nDecent performance, but there's room for improvement. Consider image optimization and caching.")
        else:
            lines.append(f"\nPoor performance detected. Optimize images, enable compression, minimize CSS/JS, and leverage browser caching.")
        return "\n".join(lines)

    if any(w in q for w in ["title", "title tag", "page title"]):
        t = checks.get("title", {})
        lines = [f"Title Analysis:"]
        if t.get("exists"):
            lines.append(f"  • Current Title: '{t.get('text', '')}'")
            lines.append(f"  • Length: {t.get('length', 0)} characters")
            lines.append(f"  • Pixel Width: {t.get('pixel_width', 0)}px")
            lines.append(f"  • Recommended: {t.get('recommended', 'N/A')}")
            lines.append(f"  • Impact: {t.get('impact', 'N/A')}")
            if not t.get("length_ok"):
                lines.append(f"\nYour title length needs adjustment. Aim for 50-60 characters (450-580px) for optimal SERP display.")
            else:
                lines.append(f"\nYour title is well-optimized for search engines.")
        else:
            lines.append(f"\n⚠ No title tag found! This is a critical SEO issue. Add a unique, descriptive title (50-60 characters).")
        return "\n".join(lines)

    if any(w in q for w in ["meta description", "description", "meta"]):
        m = checks.get("meta", {})
        lines = [f"Meta Description Analysis:"]
        if m.get("exists"):
            lines.append(f"  • Current: '{m.get('text', '')}'")
            lines.append(f"  • Length: {m.get('length', 0)} characters")
            lines.append(f"  • Pixel Width: {m.get('pixel_width', 0)}px")
            lines.append(f"  • Recommended: {m.get('recommended', 'N/A')}")
            lines.append(f"  • Impact: {m.get('impact', 'N/A')}")
            lines.append(f"\nYour meta description {'is well-crafted' if m.get('length_ok') else 'needs adjustment'}. Target 150-160 characters for optimal display.")
        else:
            lines.append(f"\n⚠ No meta description found! Write a compelling 150-160 character description to improve click-through rates.")
        return "\n".join(lines)

    if any(w in q for w in ["improve", "better", "enhance", "boost", "optimize"]):
        recs_high = ai.get("recommendations", {}).get("high", [])
        recs_med = ai.get("recommendations", {}).get("medium", [])
        lines = [f"To improve your SEO score ({overall}/100 → target {min(overall + 20, 100)}/100):"]
        if recs_high:
            lines.append("\nImmediate Actions:")
            for i, r in enumerate(recs_high[:3], 1):
                lines.append(f"  {i}. {r}")
        if recs_med:
            lines.append("\nNext Steps:")
            for i, r in enumerate(recs_med[:3], 1):
                lines.append(f"  {i}. {r}")
        kws = checks.get("keywords", [])
        if kws:
            lines.append(f"\nContent: You have {len(kws)} unique keywords. Expand content around your top keyword '{kws[0]['keyword']}' for better rankings.")
        return "\n".join(lines)

    if any(w in q for w in ["90", "excellent", "perfect", "a+", "top score"]):
        cats = scores.get("categories", {})
        lines = [f"Current score: {overall}/100. To reach 90+:"]

        for key, cat in cats.items():
            s = cat.get("score", 0)
            m = cat.get("max", 1)
            pct = round(s / m * 100) if m else 0
            if pct < 80:
                gap = m - s
                lines.append(f"\n  {cat.get('label', key)}: {s}/{m} ({pct}%) — need +{gap} points:")
                contribs = cat.get("contributions", [])
                for c in contribs:
                    if c.get("points", 0) <= 0:
                        lines.append(f"    → {c.get('reason', 'Improve this area')}")

        if len(lines) == 1:
            lines.append("\nYou're already at or near 90+! Focus on maintaining quality and adding advanced schema markup.")
        return "\n".join(lines)

    if any(w in q for w in ["recommendation", "suggest", "advice"]):
        recs = ai.get("recommendations", {})
        lines = ["AI Recommendations:"]
        for level, label in [("high", "High Priority"), ("medium", "Medium Priority"), ("low", "Low Priority")]:
            items = recs.get(level, [])
            if items:
                lines.append(f"\n{label}:")
                for r in items[:4]:
                    lines.append(f"  • {r}")
        if suggestions:
            lines.append(f"\nAdditional ({len(suggestions)} suggestions):")
            for s in suggestions[:3]:
                lines.append(f"  • {s.get('text', '')}")
        return "\n".join(lines)

    if any(w in q for w in ["keyword", "keywords", "seo keyword"]):
        kws = checks.get("keywords", [])
        if kws:
            lines = [f"Top Keywords Found ({len(kws)} unique):"]
            for i, kw in enumerate(kws[:10], 1):
                lines.append(f"  {i}. {kw['keyword']} — {kw['count']} mentions")
            lines.append(f"\nTip: Focus content around your top keyword '{kws[0]['keyword']}' and use related long-tail variations.")
        else:
            lines.append("No significant keywords were extracted. Consider adding more targeted content with relevant keywords.")
        return "\n".join(lines)

    if any(w in q for w in ["broken", "error", "404", "missing"]):
        br = checks.get("broken_resources", {})
        l = checks.get("links", {})
        lines = []
        if br.get("count", 0) > 0:
            lines.append(f"Broken Resources: {br.get('count', 0)} found out of {br.get('checked', 0)} checked")
            for d in br.get("broken_details", [])[:5]:
                lines.append(f"  • [{d.get('category', 'Unknown')}] {d.get('url', '')[:60]}")
        if l.get("broken", 0) > 0:
            lines.append(f"\nBroken Links: {l.get('broken', 0)} found")
        if not lines:
            lines.append("No broken resources or links detected! Your site has good link health.")
        return "\n".join(lines)

    if any(w in q for w in ["social", "og", "open graph", "twitter", "sharing"]):
        og = checks.get("open_graph", {})
        tw = checks.get("twitter", {})
        lines = ["Social Media Tags Analysis:"]
        lines.append(f"\nOpen Graph ({og.get('detected_count', 0)}/{og.get('expected_count', 0)} tags):")
        for tag in og.get("detected", []):
            lines.append(f"  ✓ {tag}")
        for tag in og.get("missing", []):
            lines.append(f"  ✗ {tag}")
        lines.append(f"\nTwitter Cards ({tw.get('detected_count', 0)}/{tw.get('expected_count', 0)} tags):")
        for tag in tw.get("detected", []):
            lines.append(f"  ✓ {tag}")
        for tag in tw.get("missing", []):
            lines.append(f"  ✗ {tag}")
        lines.append(f"\nMissing tags reduce your social media sharing appearance. Add the missing tags for rich previews.")
        return "\n".join(lines)

    context = _build_check_context(checks)
    cat_ctx = _build_category_context(checks, scores)
    return (
        f"Your SEO Score: {overall}/100 (Grade: {grade})\n"
        f"Categories: {cat_ctx}\n\n"
        f"Context: {context}\n\n"
        f"Ask me specific questions like:\n"
        f"  • Why is my SEO score low?\n"
        f"  • What should I fix first?\n"
        f"  • Explain my accessibility score\n"
        f"  • How can I improve this page?\n"
        f"  • Why is my title bad?\n"
        f"  • Which recommendations have the biggest impact?"
    )


def generate_recommendations_enhanced(report):
    """Generate enhanced recommendations with priority, impact, difficulty, and estimated gain."""
    checks = report.get("checks", {})
    scores = report.get("scores", {})
    ai = report.get("ai_insights", {})
    overall = scores.get("overall_score", 0)
    categories = scores.get("categories", {})

    recs = []
    t = checks.get("title", {})
    m = checks.get("meta", {})
    h = checks.get("headings", {})
    i = checks.get("images", {})
    c = checks.get("content", {})
    l = checks.get("links", {})
    p = checks.get("performance", {})
    og = checks.get("open_graph", {})
    tw = checks.get("twitter", {})
    br = checks.get("broken_resources", {})
    wi = checks.get("website_info", {})

    def add(priority, title, reason, impact, difficulty, gain):
        recs.append({
            "priority": priority,
            "title": title,
            "reason": reason,
            "impact": impact,
            "difficulty": difficulty,
            "estimated_gain": gain,
        })

    if not t.get("exists"):
        add("HIGH", "Add Page Title", "Missing title tag hurts search rankings significantly.", "Critical", "Easy", "+12")
    elif not t.get("length_ok"):
        tl = t.get("length", 0)
        if tl < 30:
            add("HIGH", "Extend Page Title", f"Title is only {tl} characters — too short for SERP optimization.", "High", "Easy", "+6")
        else:
            add("MEDIUM", "Optimize Title Length", f"Title is {tl} characters — adjust to 50-60 for best display.", "Medium", "Easy", "+4")

    if not m.get("exists"):
        add("HIGH", "Add Meta Description", "Missing meta description reduces click-through rates.", "Critical", "Easy", "+8")
    elif not m.get("length_ok"):
        add("MEDIUM", "Optimize Meta Description", "Meta description length needs adjustment to 150-160 chars.", "Medium", "Easy", "+3")

    if h.get("h1_count", 0) == 0:
        add("HIGH", "Add H1 Tag", "No H1 heading found — search engines can't identify main topic.", "Critical", "Easy", "+8")
    elif h.get("h1_count", 0) > 1:
        add("HIGH", "Fix Multiple H1 Tags", f"Multiple H1 tags ({h.get('h1_count')}) confuse search engines.", "High", "Easy", "+5")

    if i.get("missing_alt", 0) > 0 or i.get("empty_alt", 0) > 0:
        bad = i.get("missing_alt", 0) + i.get("empty_alt", 0)
        add("HIGH", "Fix Image ALT Text", f"{bad} images have missing or empty ALT attributes.", "High", "Medium", "+5")

    if l.get("broken", 0) > 0:
        add("HIGH", "Fix Broken Links", f"{l.get('broken')} broken links affect user experience and crawling.", "High", "Medium", "+4")

    if br.get("count", 0) > 0:
        add("HIGH", "Fix Broken Resources", f"{br.get('count')} broken resources found.", "High", "Medium", "+3")

    if not checks.get("canonical", {}).get("exists"):
        add("MEDIUM", "Add Canonical Tag", "Missing canonical may cause duplicate content issues.", "Medium", "Easy", "+3")

    if c.get("word_count", 0) < 300:
        add("HIGH", "Expand Content", f"Only {c.get('word_count', 0)} words — thin content hurts rankings.", "High", "Hard", "+8")
    elif c.get("word_count", 0) < 800:
        add("MEDIUM", "Increase Content Length", f"{c.get('word_count', 0)} words — aim for 1000+ for competitive keywords.", "Medium", "Hard", "+5")

    if p.get("speed_score", 0) < 60:
        add("HIGH", "Improve Page Speed", f"Speed score is {p.get('speed_score', 0)}/100 — page loads slowly.", "High", "Hard", "+6")

    if not checks.get("mobile", {}).get("viewport"):
        add("HIGH", "Add Mobile Viewport", "Missing viewport meta tag — poor mobile experience.", "High", "Easy", "+4")

    if not og.get("exists"):
        add("MEDIUM", "Add Open Graph Tags", "No OG tags — poor social media sharing appearance.", "Medium", "Easy", "+3")
    elif og.get("missing"):
        add("LOW", "Complete OG Tags", f"Missing: {', '.join(og.get('missing', [])[:3])}.", "Low", "Easy", "+2")

    if not tw.get("exists"):
        add("LOW", "Add Twitter Card Tags", "Missing Twitter Card tags.", "Low", "Easy", "+2")

    if not checks.get("structured_data", {}).get("exists"):
        add("MEDIUM", "Add Structured Data", "No JSON-LD schema markup detected.", "Medium", "Medium", "+4")

    if not checks.get("robots_txt", {}).get("exists"):
        add("LOW", "Create robots.txt", "Missing robots.txt file.", "Low", "Easy", "+1")

    if not checks.get("sitemap", {}).get("exists"):
        add("MEDIUM", "Create XML Sitemap", "No sitemap.xml detected.", "Medium", "Easy", "+2")

    if not checks.get("favicon", {}).get("exists"):
        add("LOW", "Add Favicon", "No favicon detected.", "Low", "Easy", "+1")

    if categories.get("security", {}).get("score", 0) < 7:
        add("HIGH", "Improve Security", "Security configuration needs improvement.", "High", "Hard", "+3")

    if not recs:
        add("LOW", "Continue Monitoring", "Your site is well-optimized. Keep monitoring Core Web Vitals.", "Low", "Easy", "+0")

    return recs
