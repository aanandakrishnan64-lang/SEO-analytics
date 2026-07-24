"""
SEO Analyzer Pro — Production-grade AI-powered SEO auditing platform.
"""

import io
import json
import uuid

from flask import (
    Flask,
    jsonify,
    redirect,
    render_template,
    request,
    send_file,
    url_for,
)

from seo_engine import analyze_website, validate_url
from database import db, Report
from export_utils import generate_csv, generate_excel, generate_pdf, safe_filename
from ai_service import (
    answer_ai_question,
    generate_title_suggestions,
    generate_meta_descriptions,
    generate_content_suggestions,
    generate_keyword_recommendations,
    generate_recommendations_enhanced,
)
from dashboard_service import (
    get_dashboard_stats, get_category_chart_data, get_reports_per_day,
    get_reports_per_month, get_common_issues, get_performance_trend,
    get_grade_distribution, get_keyword_distribution, get_score_trend,
    filter_reports, search_reports, paginate, get_widgets,
)

app = Flask(__name__)

# ==========================
# Database Configuration
# ==========================
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///seo_reports.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db.init_app(app)

with app.app_context():
    db.create_all()

# ==========================
# Flask Configuration
# ==========================
app.secret_key = "seo-analyzer-pro-secret-key-change-in-production"
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024


def get_scan_history():
    reports = Report.query.order_by(Report.analyzed_at.desc()).limit(10).all()

    history = []

    for report in reports:
        history.append({
            "id": report.id,
            "url": report.url,
            "score": report.score,
            "grade": report.grade,
            "analyzed_at": report.analyzed_at.strftime("%Y-%m-%d %H:%M")
        })

    return history


def add_to_history(report_summary):
    # Reports are now stored in SQLite.
    # No session history required.
    pass


def save_report_to_database(report):
    """Save the SEO report permanently into SQLite."""

    ai_summary = ""

    if isinstance(report.get("ai_insights"), dict):
        ai_summary = report["ai_insights"].get("summary", "")
    elif report.get("ai_insights"):
        ai_summary = str(report["ai_insights"])

    report_db = Report(
        url=report["url"],
        title=report["checks"]["title"]["text"],
        score=report["scores"]["overall_score"],
        grade=report["scores"]["grade"],
        summary=ai_summary,
        response_time=report["checks"]["performance"]["response_time"],
    )

    report_db.set_report(report)

    db.session.add(report_db)
    db.session.commit()

    return report_db.id


@app.route("/")
def index():
    """Premium landing page."""
    return render_template(
        "index.html",
        scan_history=get_scan_history()
    )


@app.route("/analyze", methods=["POST"])
def analyze():
    """Analyze website and redirect to report."""

    url = request.form.get("url", "").strip()

    if not url:
        return render_template(
            "error.html",
            error="Please enter a valid website URL."
        ), 400

    try:

        report = analyze_website(url)

        report_id = save_report_to_database(report)

        add_to_history(
            {
                "id": report_id,
                "url": report["url"],
                "score": report["scores"]["overall_score"],
                "grade": report["scores"]["grade"],
                "analyzed_at": report["analyzed_at"],
            }
        )

        return redirect(
            url_for(
                "report",
                report_id=report_id
            )
        )

    except ValueError as e:
        return render_template(
            "error.html",
            error=str(e)
        ), 400

    except Exception as e:

        db.session.rollback()

        return render_template(
            "error.html",
            error=f"Analysis failed: {str(e)}"
        ), 500
@app.route("/api/analyze", methods=["POST"])
def api_analyze():
    """JSON API endpoint for async frontend analysis."""

    data = request.get_json(silent=True) or {}

    url = data.get(
        "url",
        request.form.get("url", "")
    ).strip()

    if not url:
        return jsonify(
            {
                "success": False,
                "error": "URL is required"
            }
        ), 400

    try:

        validate_url(url)

        report = analyze_website(url)

        report_id = save_report_to_database(report)

        add_to_history(
            {
                "id": report_id,
                "url": report["url"],
                "score": report["scores"]["overall_score"],
                "grade": report["scores"]["grade"],
                "analyzed_at": report["analyzed_at"],
            }
        )

        return jsonify(
            {
                "success": True,
                "report_id": report_id,
                "redirect": url_for(
                    "report",
                    report_id=report_id
                ),
                "score": report["scores"]["overall_score"],
                "grade": report["scores"]["grade"],
            }
        )

    except ValueError as e:

        return jsonify(
            {
                "success": False,
                "error": str(e)
            }
        ), 400

    except Exception as e:

        db.session.rollback()

        return jsonify(
            {
                "success": False,
                "error": f"Analysis failed: {str(e)}"
            }
        ), 500


@app.route("/report/<int:report_id>")
def report(report_id):

    report_db = Report.query.get(report_id)
    

    if report_db is None:
        return render_template(
            "error.html",
            error="Report not found."
        ), 404

    report_data = report_db.get_report()

    return render_template(
        "report.html",
        report=report_data,
        report_id=report_id,
        chart_data=json.dumps(
            report_data.get("chart_data", {})
        ),
        scan_history=get_scan_history(),
    )


@app.route("/dashboard")
def dashboard():
    """Advanced analytics dashboard."""
    all_reports = Report.query.order_by(Report.analyzed_at.desc()).all()
    stats = get_dashboard_stats(all_reports)
    widgets = get_widgets(all_reports)

    cat_chart = get_category_chart_data(all_reports[:20])
    grade_chart = get_grade_distribution(all_reports)
    daily_chart = get_reports_per_day(all_reports, 30)
    monthly_chart = get_reports_per_month(all_reports)
    issues_chart = get_common_issues(all_reports)
    perf_trend = get_performance_trend(all_reports, 20)
    kw_dist = get_keyword_distribution(all_reports, 15)
    score_trend = get_score_trend(all_reports, 20)

    paginated = paginate(all_reports, 1, 10)

    return render_template(
        "dashboard.html",
        stats=stats,
        widgets=widgets,
        scan_history=[{
            "id": r.id, "url": r.url, "score": r.score,
            "grade": r.grade,
            "analyzed_at": r.analyzed_at.strftime("%Y-%m-%d %H:%M"),
        } for r in paginated["items"]],
        total_scans=stats["total_reports"],
        avg_score=stats["avg_score"],
        cat_chart=json.dumps(cat_chart),
        grade_chart=json.dumps(grade_chart),
        daily_chart=json.dumps(daily_chart),
        monthly_chart=json.dumps(monthly_chart),
        issues_chart=json.dumps(issues_chart),
        perf_trend=json.dumps(perf_trend),
        kw_dist=json.dumps(kw_dist),
        score_trend=json.dumps(score_trend),
        pagination=json.dumps({
            "page": paginated["page"],
            "total_pages": paginated["total_pages"],
            "total": paginated["total"],
            "showing_from": paginated["showing_from"],
            "showing_to": paginated["showing_to"],
        }),
    )


@app.route("/api/export/<int:report_id>/<format>")
def export_report(report_id, format):
    """Export report as JSON, PDF, Excel, or CSV — loaded directly from SQLite."""

    report_db = Report.query.get(report_id)

    print("=" * 50)
    print("Requested Report ID:", report_id)
    print("Database Report ID:", report_db.id if report_db else None)
    print("Database URL:", report_db.url if report_db else None)
    print("=" * 50)
    if report_db is None:
        return jsonify({"error": "Report not found", "report_id": report_id}), 404

    report_data = report_db.get_report()
    
    print("Report data exists:", report_data is not None)
    print("Report URL:", report_data.get("url") if report_data else None)
    if not report_data:
        return jsonify({"error": "Report data is empty or corrupted", "report_id": report_id}), 404

    filename_base = safe_filename(report_data.get("url", "report"))

    if format == "json":
        json_buffer = io.BytesIO(
            json.dumps(report_data, indent=2, ensure_ascii=False).encode("utf-8")
        )
        return send_file(
            json_buffer,
            mimetype="application/json",
            as_attachment=True,
            download_name=f"{filename_base}-seo-report.json",
        )

    try:
        if format == "pdf":
            pdf_buffer = generate_pdf(report_data)
            return send_file(
                pdf_buffer,
                mimetype="application/pdf",
                as_attachment=True,
                download_name=f"{filename_base}-seo-report.pdf",
            )

        if format == "excel":
            excel_buffer = generate_excel(report_data)
            return send_file(
                excel_buffer,
                mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                as_attachment=True,
                download_name=f"{filename_base}-seo-report.xlsx",
            )

        if format == "csv":
            csv_bytes = generate_csv(report_data)
            return send_file(
                io.BytesIO(csv_bytes),
                mimetype="text/csv",
                as_attachment=True,
                download_name=f"{filename_base}-seo-report.csv",
            )
    except Exception as exc:
        return jsonify({"error": f"Export failed: {exc}"}), 500

    return jsonify({"error": "Unsupported format. Use json, pdf, excel, or csv."}), 400


# ==========================
# AI Service API Endpoints
# ==========================

@app.route("/api/ai/chat", methods=["POST"])
def ai_chat():
    """Answer a user question about a report."""
    data = request.get_json(silent=True) or {}
    report_id = data.get("report_id")
    question = data.get("question", "").strip()

    if not report_id:
        return jsonify({"error": "report_id is required"}), 400
    if not question:
        return jsonify({"error": "question is required"}), 400

    report_db = Report.query.get(report_id)
    if not report_db:
        return jsonify({"error": "Report not found"}), 404

    report_data = report_db.get_report()
    answer = answer_ai_question(question, report_data)

    return jsonify({"success": True, "answer": answer, "question": question})


@app.route("/api/ai/title", methods=["POST"])
def ai_title():
    """Generate optimized title suggestions."""
    data = request.get_json(silent=True) or {}
    report_id = data.get("report_id")

    if not report_id:
        return jsonify({"error": "report_id is required"}), 400

    report_db = Report.query.get(report_id)
    if not report_db:
        return jsonify({"error": "Report not found"}), 404

    report_data = report_db.get_report()
    suggestions = generate_title_suggestions(report_data)

    return jsonify({"success": True, "suggestions": suggestions})


@app.route("/api/ai/meta", methods=["POST"])
def ai_meta():
    """Generate optimized meta description suggestions."""
    data = request.get_json(silent=True) or {}
    report_id = data.get("report_id")

    if not report_id:
        return jsonify({"error": "report_id is required"}), 400

    report_db = Report.query.get(report_id)
    if not report_db:
        return jsonify({"error": "Report not found"}), 404

    report_data = report_db.get_report()
    suggestions = generate_meta_descriptions(report_data)

    return jsonify({"success": True, "suggestions": suggestions})


@app.route("/api/ai/content", methods=["POST"])
def ai_content():
    """Generate content improvement suggestions."""
    data = request.get_json(silent=True) or {}
    report_id = data.get("report_id")

    if not report_id:
        return jsonify({"error": "report_id is required"}), 400

    report_db = Report.query.get(report_id)
    if not report_db:
        return jsonify({"error": "Report not found"}), 404

    report_data = report_db.get_report()
    suggestions = generate_content_suggestions(report_data)

    return jsonify({"success": True, "suggestions": suggestions})


@app.route("/api/ai/keywords", methods=["POST"])
def ai_keywords():
    """Generate keyword recommendations."""
    data = request.get_json(silent=True) or {}
    report_id = data.get("report_id")

    if not report_id:
        return jsonify({"error": "report_id is required"}), 400

    report_db = Report.query.get(report_id)
    if not report_db:
        return jsonify({"error": "Report not found"}), 404

    report_data = report_db.get_report()
    recommendations = generate_keyword_recommendations(report_data)

    return jsonify({"success": True, "recommendations": recommendations})


@app.route("/api/ai/recommendations", methods=["POST"])
def ai_recommendations():
    """Generate enhanced recommendations."""
    data = request.get_json(silent=True) or {}
    report_id = data.get("report_id")

    if not report_id:
        return jsonify({"error": "report_id is required"}), 400

    report_db = Report.query.get(report_id)
    if not report_db:
        return jsonify({"error": "Report not found"}), 404

    report_data = report_db.get_report()
    recs = generate_recommendations_enhanced(report_data)

    return jsonify({"success": True, "recommendations": recs})


# ==========================
# Dashboard API Endpoints
# ==========================

@app.route("/api/dashboard/data", methods=["POST"])
def dashboard_data():
    """Return filtered, searched, paginated report data."""
    data = request.get_json(silent=True) or {}
    filters = data.get("filters", {})
    search_query = data.get("search", "")
    page = int(data.get("page", 1))
    per_page = int(data.get("per_page", 10))

    all_reports = Report.query.order_by(Report.analyzed_at.desc()).all()

    if search_query:
        all_reports = search_reports(all_reports, search_query)

    filtered = filter_reports(all_reports, filters)
    paginated = paginate(filtered, page, per_page)

    items = [{
        "id": r.id,
        "url": r.url,
        "score": r.score,
        "grade": r.grade,
        "analyzed_at": r.analyzed_at.strftime("%Y-%m-%d %H:%M"),
    } for r in paginated["items"]]

    return jsonify({
        "success": True,
        "reports": items,
        "pagination": {
            "page": paginated["page"],
            "total_pages": paginated["total_pages"],
            "total": paginated["total"],
            "showing_from": paginated["showing_from"],
            "showing_to": paginated["showing_to"],
            "has_prev": paginated["has_prev"],
            "has_next": paginated["has_next"],
        },
    })


@app.route("/api/dashboard/stats", methods=["POST"])
def dashboard_stats_api():
    """Return updated stats after filtering."""
    data = request.get_json(silent=True) or {}
    filters = data.get("filters", {})
    search_query = data.get("search", "")

    all_reports = Report.query.order_by(Report.analyzed_at.desc()).all()

    if search_query:
        all_reports = search_reports(all_reports, search_query)

    filtered = filter_reports(all_reports, filters)
    stats = get_dashboard_stats(filtered)
    widgets = get_widgets(filtered)
    cat_chart = get_category_chart_data(filtered[:20])

    return jsonify({
        "success": True,
        "stats": stats,
        "widgets": widgets,
        "cat_chart": cat_chart,
    })


@app.route("/api/dashboard/delete", methods=["POST"])
def dashboard_delete():
    """Delete a report by ID or all reports."""
    data = request.get_json(silent=True) or {}

    if data.get("delete_all"):
        Report.query.delete()
        db.session.commit()
        return jsonify({"success": True})

    report_id = data.get("report_id")

    if not report_id:
        return jsonify({"error": "report_id is required"}), 400

    report = Report.query.get(report_id)
    if not report:
        return jsonify({"error": "Report not found"}), 404

    db.session.delete(report)
    db.session.commit()

    return jsonify({"success": True})


@app.route("/settings")
def settings():
    """Settings page."""
    return render_template("settings.html")


@app.errorhandler(404)
def not_found(e):
    """Handle 404 errors."""
    return render_template(
        "error.html",
        error="Page not found."
    ), 404


@app.errorhandler(500)
def server_error(e):
    """Handle 500 errors."""
    return render_template(
        "error.html",
        error="Internal server error."
    ), 500


# ==========================
# Future Database Routes
# ==========================

@app.route("/reports")
def reports():
    """Redirect to dashboard (unified view)."""
    return redirect(url_for("dashboard"))


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=5000,
        debug=True,
    )