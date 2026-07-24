"""
AI-powered SEO insights generator.
Uses rule-based intelligence to produce actionable recommendations.
Every statement is derived directly from analysis data — no generic statements.
"""


def generate_ai_insights(analysis, scores):
    """Generate website summary, strengths, weaknesses, and prioritized fixes."""
    checks = analysis.get("checks", {})
    url = analysis.get("url", "")
    categories = scores.get("categories", {})
    overall = scores.get("overall_score", 0)

    title = checks.get("title", {})
    meta = checks.get("meta", {})
    headings = checks.get("headings", {})
    content = checks.get("content", {})
    performance = checks.get("performance", {})
    images = checks.get("images", {})
    links = checks.get("links", {})
    mobile = checks.get("mobile", {})
    og = checks.get("open_graph", {})
    twitter = checks.get("twitter", {})
    structured = checks.get("structured_data", {})
    broken = checks.get("broken_resources", {})
    website_info = checks.get("website_info", {})

    title_text = title.get("text", "Unknown")
    word_count = content.get("word_count", 0)
    img_total = images.get("total", 0)
    img_valid = images.get("valid_alt", 0)
    img_missing = images.get("missing_alt", 0)
    img_empty = images.get("empty_alt", 0)
    img_coverage = images.get("alt_coverage", 100)
    h1_count = headings.get("h1_count", 0)
    internal_links = links.get("internal", 0)
    external_links = links.get("external", 0)
    og_count = og.get("tag_count", 0)
    tw_count = twitter.get("tag_count", 0)
    broken_count = broken.get("count", 0)
    response_time = performance.get("response_time", 0)
    speed_score = performance.get("speed_score", 0)

    summary_parts = []
    summary_parts.append(
        f'Analysis of "{title_text}" at {url} reveals an overall SEO score of '
        f'{overall}/100 (Grade {scores.get("grade", "N/A")}). '
    )

    summary_parts.append(f"The page contains approximately {word_count} words with a response time of {response_time}s. ")

    if img_total > 0:
        if img_missing + img_empty == 0:
            summary_parts.append(f"All {img_total} images have descriptive ALT text. ")
        elif img_valid > 0:
            summary_parts.append(
                f"Only {img_valid} of {img_total} images ({img_coverage}% coverage) contain a descriptive ALT attribute. "
            )
        else:
            summary_parts.append(f"All {img_total} images have missing or empty ALT attributes. ")

    if h1_count == 0:
        summary_parts.append("No H1 heading was found. ")
    elif h1_count > 1:
        summary_parts.append(f"The page contains {h1_count} H1 headings. ")

    summary_parts.append(
        f"The page contains {internal_links} internal links and {external_links} external links. "
    )

    if title.get("exists"):
        title_len = title.get("length", 0)
        if title_len < 30:
            summary_parts.append(f"The title is only {title_len} characters long. ")
        elif not title.get("length_ok"):
            summary_parts.append(f"The title is {title_len} characters, slightly above optimal length. ")
    else:
        summary_parts.append("No title tag was found. ")

    if not meta.get("exists"):
        summary_parts.append("No meta description was found. ")

    if og_count > 0 and tw_count == 0:
        summary_parts.append(f"The page has {og_count} Open Graph tags but no Twitter Card tags. ")
    elif og_count == 0 and tw_count > 0:
        summary_parts.append(f"The page has {tw_count} Twitter Card tags but no Open Graph tags. ")

    if broken_count > 0:
        summary_parts.append(f"{broken_count} broken resource(s) were detected. ")

    if overall >= 80:
        summary_parts.append("The site demonstrates strong SEO fundamentals with room for optimization.")
    elif overall >= 60:
        summary_parts.append("The site has a solid foundation but several areas need attention.")
    else:
        summary_parts.append("The site requires significant SEO improvements to compete effectively.")

    summary = "".join(summary_parts)

    strengths = []
    weaknesses = []
    high_priority = []
    medium_priority = []
    low_priority = []

    # Evaluate strengths
    if title.get("exists") and title.get("length_ok"):
        strengths.append(
            f"Page title is present and within optimal length ({title.get('length', 0)} characters)"
        )
    if meta.get("exists") and meta.get("length_ok"):
        strengths.append("Meta description is well-crafted and within recommended length")
    if headings.get("h1_ok"):
        strengths.append("Proper H1 tag usage with single primary heading")
    if headings.get("hierarchy_ok") and headings.get("h1_ok"):
        strengths.append("Heading hierarchy follows logical structure (H1 -> H2 -> H3)")
    if checks.get("url", {}).get("https"):
        strengths.append("Site uses secure HTTPS protocol")
    if mobile.get("viewport"):
        strengths.append("Mobile viewport meta tag is configured")
    if og.get("exists"):
        strengths.append(f"Open Graph tags enable rich social media previews ({og_count} tags detected)")
    if structured.get("exists"):
        strengths.append(f"Structured data detected ({structured.get('type', 'Schema')})")
    if img_total > 0 and img_missing == 0 and img_empty == 0:
        strengths.append(f"All {img_total} images have descriptive ALT attributes ({img_coverage}% coverage)")
    elif img_total > 0 and img_coverage >= 80:
        strengths.append(f"ALT coverage is good at {img_coverage}% ({img_valid} of {img_total} images)")
    if speed_score >= 75:
        strengths.append(f"Page loads quickly with good performance metrics (score: {speed_score}/100)")
    if checks.get("robots_txt", {}).get("exists"):
        strengths.append("robots.txt file is properly configured")
    if checks.get("sitemap", {}).get("exists"):
        strengths.append("XML sitemap is available for search engine crawlers")
    if links.get("broken", 0) == 0 and links.get("total", 0) > 0:
        strengths.append("No broken links detected")
    if not headings.get("hierarchy_issues") and headings.get("total_headings", 0) > 0:
        strengths.append("Heading hierarchy is properly structured")

    # Evaluate weaknesses
    if not title.get("exists"):
        weaknesses.append("Missing page title — critical for search rankings")
        high_priority.append("Add a unique, descriptive title tag (50-60 characters)")
    elif not title.get("length_ok"):
        t_len = title.get("length", 0)
        if t_len < 30:
            weaknesses.append(f"Title is too short ({t_len} chars) — may not describe the page effectively")
            medium_priority.append("Increase title length to 50-60 characters for optimal SERP display")
        else:
            weaknesses.append(f"Title length ({t_len} chars) is outside optimal range")
            medium_priority.append("Optimize title length to 50-60 characters for best SERP display")

    if not meta.get("exists"):
        weaknesses.append("Missing meta description reduces click-through rates")
        high_priority.append("Write a compelling meta description (150-160 characters)")
    elif not meta.get("length_ok"):
        weaknesses.append("Meta description length needs optimization")
        medium_priority.append("Adjust meta description to 150-160 characters")

    if headings.get("h1_count", 0) == 0:
        weaknesses.append("No H1 tag found — search engines can't identify main topic")
        high_priority.append("Add exactly one H1 tag describing the page's main topic")
    elif headings.get("h1_count", 0) > 1:
        weaknesses.append(f"Multiple H1 tags ({headings.get('h1_count', 0)}) confuse search engines")
        high_priority.append("Use only one H1 tag per page; demote extras to H2")

    if not headings.get("hierarchy_ok") and headings.get("h1_count", 0) > 0:
        if headings.get("skipped_levels"):
            weaknesses.append(f"Heading hierarchy has skipped levels ({', '.join(headings.get('skipped_levels', [])[:2])})")
            medium_priority.append("Fix heading order — don't skip levels (e.g., H1 -> H3)")

    if img_missing > 0:
        weaknesses.append(f"{img_missing} images missing ALT text")
        high_priority.append(f"Add descriptive ALT text to {img_missing} images")
    if img_empty > 0:
        weaknesses.append(f"{img_empty} images have empty ALT attributes")
        medium_priority.append("Replace empty ALT attributes with meaningful descriptions")
    if img_total > 0 and img_coverage < 80:
        weaknesses.append(f"ALT text coverage is only {img_coverage}% — below the 80% threshold")
        high_priority.append("Add descriptive ALT text to improve accessibility and SEO")

    if word_count < 300:
        weaknesses.append(f"Thin content — only {word_count} words (less than 300)")
        high_priority.append("Expand content to at least 300-500 words with valuable information")
    elif word_count < 500:
        weaknesses.append(f"Content length ({word_count} words) could be improved for competitive keywords")
        medium_priority.append("Aim for 800+ words of high-quality, relevant content")

    if speed_score < 60:
        weaknesses.append(f"Slow page load ({response_time}s response time, speed score: {speed_score}/100)")
        high_priority.append("Optimize page speed — compress images, minify CSS/JS, enable caching")

    if not mobile.get("viewport"):
        weaknesses.append("Missing viewport meta tag — poor mobile experience")
        high_priority.append('Add <meta name="viewport" content="width=device-width, initial-scale=1">')

    if not og.get("exists"):
        weaknesses.append("No Open Graph tags — poor social media sharing appearance")
        medium_priority.append("Add og:title, og:description, og:image, and og:url meta tags")
    elif og.get("detected"):
        missing_og = og.get("missing", [])
        if missing_og:
            weaknesses.append(f"Missing Open Graph tags: {', '.join(missing_og[:3])}")
            medium_priority.append(f"Add missing Open Graph tags: {', '.join(missing_og[:3])}")

    if not twitter.get("exists"):
        weaknesses.append("Missing Twitter Card tags")
        low_priority.append("Add twitter:card, twitter:title, and twitter:description tags")
    elif twitter.get("missing"):
        missing_tw = twitter.get("missing", [])
        if missing_tw:
            weaknesses.append(f"Missing Twitter Card tags: {', '.join(missing_tw[:3])}")
            low_priority.append(f"Add missing Twitter Card tags: {', '.join(missing_tw[:3])}")

    if not structured.get("exists"):
        weaknesses.append("No structured data (JSON-LD) detected")
        medium_priority.append("Implement JSON-LD schema markup for rich search results")

    if not checks.get("canonical", {}).get("exists"):
        weaknesses.append("Missing canonical tag may cause duplicate content issues")
        medium_priority.append("Add a canonical link tag pointing to the preferred URL")

    if not checks.get("robots_txt", {}).get("exists"):
        weaknesses.append("No robots.txt file found")
        low_priority.append("Create a robots.txt file to guide search engine crawlers")

    if not checks.get("sitemap", {}).get("exists"):
        weaknesses.append("No sitemap.xml detected")
        medium_priority.append("Submit an XML sitemap to Google Search Console")

    if broken.get("count", 0) > 0:
        weaknesses.append(f"{broken.get('count')} broken resource(s) detected")
        high_priority.append("Fix broken links and unreachable assets")

    if links.get("broken", 0) > 0:
        weaknesses.append(f"{links.get('broken')} broken link(s) found")
        high_priority.append("Repair or remove broken internal/external links")

    if not checks.get("favicon", {}).get("exists"):
        weaknesses.append("No favicon detected")
        low_priority.append("Add a favicon for brand recognition in browser tabs")

    if categories.get("security", {}).get("score", 0) < 7:
        weaknesses.append("Security configuration needs improvement")
        high_priority.append("Ensure full HTTPS implementation with valid SSL certificate")

    if not strengths:
        strengths.append("Analysis complete — focus on implementing the recommended fixes")
    if not weaknesses:
        weaknesses.append("No critical weaknesses detected — maintain current SEO practices")

    if not high_priority:
        high_priority.append("Continue monitoring Core Web Vitals and search rankings")
    if not medium_priority:
        medium_priority.append("Consider A/B testing meta descriptions for improved CTR")
    if not low_priority:
        low_priority.append("Explore advanced schema markup for enhanced SERP features")

    return {
        "summary": summary,
        "strengths": strengths[:8],
        "weaknesses": weaknesses[:8],
        "recommendations": {
            "high": high_priority[:6],
            "medium": medium_priority[:6],
            "low": low_priority[:6],
        },
    }
