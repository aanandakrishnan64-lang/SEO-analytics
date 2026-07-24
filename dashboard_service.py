"""
Dashboard Service — Advanced analytics, filtering, search, and statistics.
All functions query the Report model and return structured data for the dashboard.
"""

from datetime import datetime, timedelta
from sqlalchemy import func, desc
from database import db, Report


def get_dashboard_stats(reports):
    """Compute comprehensive statistics from a list of Report ORM objects."""
    if not reports:
        return {
            "total_reports": 0,
            "total_websites": 0,
            "avg_score": 0,
            "highest_score": 0,
            "lowest_score": 0,
            "avg_technical": 0,
            "avg_content": 0,
            "avg_performance": 0,
            "avg_accessibility": 0,
            "avg_security": 0,
            "avg_social": 0,
            "total_broken": 0,
            "total_images": 0,
            "total_keywords": 0,
            "total_recommendations": 0,
        }

    scores = [r.score for r in reports]
    domains = set()
    tech_scores = []
    content_scores = []
    perf_scores = []
    acc_scores = []
    sec_scores = []
    social_scores = []
    total_broken = 0
    total_images = 0
    total_keywords = 0
    total_recs = 0

    for r in reports:
        try:
            d = r.url.replace("https://", "").replace("http://", "").split("/")[0].replace("www.", "")
            domains.add(d)
        except Exception:
            pass

        try:
            data = r.get_report()
            checks = data.get("checks", {})
            cats = data.get("scores", {}).get("categories", {})

            for key, label in [("technical", "Technical SEO"), ("content", "Content SEO"),
                               ("performance", "Performance"), ("accessibility", "Accessibility"),
                               ("security", "Security"), ("social", "Social SEO")]:
                cat = cats.get(key, {})
                s = cat.get("score", 0)
                m = cat.get("max", 1)
                if key == "technical":
                    tech_scores.append(s / m * 100 if m else 0)
                elif key == "content":
                    content_scores.append(s / m * 100 if m else 0)
                elif key == "performance":
                    perf_scores.append(s / m * 100 if m else 0)
                elif key == "accessibility":
                    acc_scores.append(s / m * 100 if m else 0)
                elif key == "security":
                    sec_scores.append(s / m * 100 if m else 0)
                elif key == "social":
                    social_scores.append(s / m * 100 if m else 0)

            total_broken += checks.get("broken_resources", {}).get("count", 0)
            total_images += checks.get("images", {}).get("total", 0)
            total_keywords += len(checks.get("keywords", []))

            ai = data.get("ai_insights", {})
            total_recs += len(ai.get("recommendations", {}).get("high", []))
            total_recs += len(ai.get("recommendations", {}).get("medium", []))
            total_recs += len(ai.get("recommendations", {}).get("low", []))
        except Exception:
            pass

    avg = lambda lst: round(sum(lst) / len(lst), 1) if lst else 0

    return {
        "total_reports": len(reports),
        "total_websites": len(domains),
        "avg_score": avg(scores),
        "highest_score": max(scores) if scores else 0,
        "lowest_score": min(scores) if scores else 0,
        "avg_technical": avg(tech_scores),
        "avg_content": avg(content_scores),
        "avg_performance": avg(perf_scores),
        "avg_accessibility": avg(acc_scores),
        "avg_security": avg(sec_scores),
        "avg_social": avg(social_scores),
        "total_broken": total_broken,
        "total_images": total_images,
        "total_keywords": total_keywords,
        "total_recommendations": total_recs,
    }


def get_category_chart_data(reports):
    """Get average category scores for bar/radar charts."""
    tech, content, perf, acc, sec, social = [], [], [], [], [], []

    for r in reports:
        try:
            data = r.get_report()
            cats = data.get("scores", {}).get("categories", {})
            for key, lst in [("technical", tech), ("content", content),
                              ("performance", perf), ("accessibility", acc),
                              ("security", sec), ("social", social)]:
                cat = cats.get(key, {})
                s = cat.get("score", 0)
                m = cat.get("max", 1)
                lst.append(round(s / m * 100, 1) if m else 0)
        except Exception:
            pass

    avg = lambda lst: round(sum(lst) / len(lst), 1) if lst else 0

    return {
        "labels": ["Technical", "Content", "Performance", "Accessibility", "Security", "Social"],
        "values": [avg(tech), avg(content), avg(perf), avg(acc), avg(sec), avg(social)],
    }


def get_reports_per_day(reports, days=30):
    """Get report counts grouped by day."""
    now = datetime.utcnow()
    day_map = {}

    for i in range(days):
        d = (now - timedelta(days=i)).strftime("%Y-%m-%d")
        day_map[d] = 0

    for r in reports:
        try:
            d = r.analyzed_at.strftime("%Y-%m-%d")
            if d in day_map:
                day_map[d] += 1
        except Exception:
            pass

    sorted_days = sorted(day_map.keys())
    return {
        "labels": [d[5:] for d in sorted_days],
        "values": [day_map[d] for d in sorted_days],
    }


def get_reports_per_month(reports):
    """Get report counts grouped by month."""
    month_map = {}
    for r in reports:
        try:
            m = r.analyzed_at.strftime("%Y-%m")
            month_map[m] = month_map.get(m, 0) + 1
        except Exception:
            pass

    sorted_months = sorted(month_map.keys())[-12:]
    return {
        "labels": sorted_months,
        "values": [month_map[m] for m in sorted_months],
    }


def get_common_issues(reports):
    """Find most common SEO issues across all reports."""
    issue_counts = {}
    issue_keys = [
        ("missing_title", "Missing Title"),
        ("missing_meta", "Missing Meta Description"),
        ("missing_h1", "Missing H1 Tag"),
        ("thin_content", "Thin Content (<300 words)"),
        ("slow_speed", "Slow Page Speed"),
        ("missing_og", "Missing Open Graph Tags"),
        ("missing_twitter", "Missing Twitter Cards"),
        ("missing_canonical", "Missing Canonical Tag"),
        ("missing_sitemap", "Missing Sitemap"),
        ("missing_robots", "Missing robots.txt"),
        ("broken_links", "Broken Links"),
        ("missing_alt", "Missing Image ALT Text"),
    ]

    for r in reports:
        try:
            data = r.get_report()
            checks = data.get("checks", {})
            t = checks.get("title", {})
            m = checks.get("meta", {})
            h = checks.get("headings", {})
            c = checks.get("content", {})
            p = checks.get("performance", {})
            og = checks.get("open_graph", {})
            tw = checks.get("twitter", {})
            can = checks.get("canonical", {})
            sm = checks.get("sitemap", {})
            rb = checks.get("robots_txt", {})
            lk = checks.get("links", {})
            img = checks.get("images", {})

            if not t.get("exists"):
                issue_counts["missing_title"] = issue_counts.get("missing_title", 0) + 1
            if not m.get("exists"):
                issue_counts["missing_meta"] = issue_counts.get("missing_meta", 0) + 1
            if h.get("h1_count", 0) == 0:
                issue_counts["missing_h1"] = issue_counts.get("missing_h1", 0) + 1
            if c.get("word_count", 0) < 300:
                issue_counts["thin_content"] = issue_counts.get("thin_content", 0) + 1
            if p.get("speed_score", 0) < 60:
                issue_counts["slow_speed"] = issue_counts.get("slow_speed", 0) + 1
            if not og.get("exists"):
                issue_counts["missing_og"] = issue_counts.get("missing_og", 0) + 1
            if not tw.get("exists"):
                issue_counts["missing_twitter"] = issue_counts.get("missing_twitter", 0) + 1
            if not can.get("exists"):
                issue_counts["missing_canonical"] = issue_counts.get("missing_canonical", 0) + 1
            if not sm.get("exists"):
                issue_counts["missing_sitemap"] = issue_counts.get("missing_sitemap", 0) + 1
            if not rb.get("exists"):
                issue_counts["missing_robots"] = issue_counts.get("missing_robots", 0) + 1
            if lk.get("broken", 0) > 0:
                issue_counts["broken_links"] = issue_counts.get("broken_links", 0) + 1
            if img.get("missing_alt", 0) > 0:
                issue_counts["missing_alt"] = issue_counts.get("missing_alt", 0) + 1
        except Exception:
            pass

    sorted_issues = sorted(issue_counts.items(), key=lambda x: x[1], reverse=True)
    labels = [item[0] for item in sorted_issues[:8]]
    values = [item[1] for item in sorted_issues[:8]]
    display_names = dict(issue_keys)

    return {
        "labels": [display_names.get(l, l) for l in labels],
        "values": values,
    }


def get_performance_trend(reports, limit=20):
    """Get performance score trend."""
    recent = sorted(reports, key=lambda r: r.analyzed_at)[:limit]
    scores = []
    labels = []
    for r in recent:
        try:
            data = r.get_report()
            p = data.get("checks", {}).get("performance", {})
            scores.append(p.get("speed_score", 0))
            labels.append(r.analyzed_at.strftime("%m/%d"))
        except Exception:
            scores.append(0)
            labels.append("?")

    return {"labels": labels, "values": scores}


def get_grade_distribution(reports):
    """Get grade distribution for pie chart."""
    grades = {}
    for r in reports:
        g = r.grade or "N/A"
        grades[g] = grades.get(g, 0) + 1
    return {"labels": list(grades.keys()), "values": list(grades.values())}


def get_keyword_distribution(reports, limit=15):
    """Get top keywords across all reports."""
    kw_counts = {}
    for r in reports:
        try:
            data = r.get_report()
            for kw in data.get("checks", {}).get("keywords", []):
                word = kw.get("keyword", "")
                if word:
                    kw_counts[word] = kw_counts.get(word, 0) + kw.get("count", 0)
        except Exception:
            pass

    sorted_kw = sorted(kw_counts.items(), key=lambda x: x[1], reverse=True)[:limit]
    return {
        "labels": [k[0] for k in sorted_kw],
        "values": [k[1] for k in sorted_kw],
    }


def get_score_trend(reports, limit=20):
    """Get overall score trend over time."""
    recent = sorted(reports, key=lambda r: r.analyzed_at)[:limit]
    return {
        "labels": [r.analyzed_at.strftime("%m/%d") for r in recent],
        "values": [r.score for r in recent],
        "urls": [r.url for r in recent],
    }


def filter_reports(reports, filters):
    """Filter and sort report list based on filter criteria."""
    result = list(reports)

    date_range = filters.get("date_range", "")
    if date_range:
        now = datetime.utcnow()
        if date_range == "today":
            cutoff = now.replace(hour=0, minute=0, second=0)
        elif date_range == "7days":
            cutoff = now - timedelta(days=7)
        elif date_range == "30days":
            cutoff = now - timedelta(days=30)
        elif date_range == "90days":
            cutoff = now - timedelta(days=90)
        else:
            cutoff = None

        if cutoff:
            result = [r for r in result if r.analyzed_at >= cutoff]

    domain = filters.get("domain", "").strip().lower()
    if domain:
        result = [r for r in result if domain in r.url.lower()]

    grade = filters.get("grade", "").strip().upper()
    if grade:
        result = [r for r in result if r.grade == grade]

    min_score = filters.get("min_score")
    max_score = filters.get("max_score")
    if min_score is not None:
        result = [r for r in result if r.score >= int(min_score)]
    if max_score is not None:
        result = [r for r in result if r.score <= int(max_score)]

    sort_by = filters.get("sort_by", "newest")
    if sort_by == "oldest":
        result.sort(key=lambda r: r.analyzed_at)
    elif sort_by == "highest":
        result.sort(key=lambda r: r.score, reverse=True)
    elif sort_by == "lowest":
        result.sort(key=lambda r: r.score)
    else:
        result.sort(key=lambda r: r.analyzed_at, reverse=True)

    return result


def search_reports(reports, query):
    """Search reports by URL, domain, or keywords."""
    q = query.lower().strip()
    if not q:
        return reports

    results = []
    for r in reports:
        url_lower = r.url.lower()
        domain = url_lower.replace("https://", "").replace("http://", "").split("/")[0]

        if q in url_lower or q in domain or q == str(r.id):
            results.append(r)
            continue

        if q in (r.grade or "").lower():
            results.append(r)
            continue

        try:
            data = r.get_report()
            checks = data.get("checks", {})
            for kw in checks.get("keywords", []):
                if q in kw.get("keyword", "").lower():
                    results.append(r)
                    break
            else:
                ai = data.get("ai_insights", {})
                for rec_list in ai.get("recommendations", {}).values():
                    for rec in rec_list:
                        if q in rec.lower():
                            results.append(r)
                            break
                    else:
                        continue
                    break
        except Exception:
            pass

    return results


def paginate(items, page, per_page):
    """Paginate a list of items."""
    total = len(items)
    total_pages = max(1, (total + per_page - 1) // per_page)
    page = max(1, min(page, total_pages))
    start = (page - 1) * per_page
    end = start + per_page

    return {
        "items": items[start:end],
        "page": page,
        "per_page": per_page,
        "total": total,
        "total_pages": total_pages,
        "has_prev": page > 1,
        "has_next": page < total_pages,
        "showing_from": start + 1 if total > 0 else 0,
        "showing_to": min(end, total),
    }


def get_widgets(reports):
    """Generate dashboard widget data."""
    if not reports:
        return {
            "last_analysis": None,
            "highest": None,
            "lowest": None,
            "avg_load": "0s",
            "most_common_issue": "None",
            "recent_exports": [],
        }

    sorted_by_date = sorted(reports, key=lambda r: r.analyzed_at, reverse=True)
    sorted_by_score = sorted(reports, key=lambda r: r.score, reverse=True)

    last = sorted_by_date[0]
    highest = sorted_by_score[0]
    lowest = sorted_by_score[-1]

    load_times = []
    for r in reports:
        try:
            data = r.get_report()
            load_times.append(data.get("checks", {}).get("performance", {}).get("response_time", 0))
        except Exception:
            pass
    avg_load = round(sum(load_times) / len(load_times), 2) if load_times else 0

    issues = get_common_issues(reports)
    most_common = issues["labels"][0] if issues["labels"] else "None"

    return {
        "last_analysis": {
            "url": last.url,
            "score": last.score,
            "grade": last.grade,
            "date": last.analyzed_at.strftime("%Y-%m-%d %H:%M"),
        },
        "highest": {
            "url": highest.url,
            "score": highest.score,
            "grade": highest.grade,
        },
        "lowest": {
            "url": lowest.url,
            "score": lowest.score,
            "grade": lowest.grade,
        },
        "avg_load": f"{avg_load}s",
        "most_common_issue": most_common,
    }
