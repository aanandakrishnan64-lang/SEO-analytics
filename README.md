# SEO Analyzer Pro

AI-powered SEO auditing platform with advanced analytics, performance tracking, and detailed reporting.

## Features

- **200+ SEO Checks** — Technical, Content, Performance, Accessibility, Security, Social
- **AI Assistant** — Chat-based SEO guidance, title/meta generators, content suggestions
- **Advanced Dashboard** — Charts, filters, search, pagination, trend analysis
- **Detailed Reports** — Pixel-width analysis, heading hierarchy, link health, broken resources
- **Export Options** — PDF, Excel, CSV, JSON with full analysis data
- **Dark/Light Theme** — Glassmorphism UI with responsive design
- **Settings Page** — Customizable preferences, data management

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Run in development
python app.py

# Run in production
gunicorn -c gunicorn_config.py app:app
```

## Project Structure

```
seo-analyzer/
  app.py                  # Flask routes and API endpoints
  seo_engine.py           # Core analysis engine (200+ checks)
  scoring.py              # Weighted scoring with contributions
  ai_service.py           # AI features (chat, generators, recommendations)
  ai_assistant.py         # AI insights from analysis data
  dashboard_service.py    # Dashboard analytics, filtering, search
  export_utils.py         # PDF, Excel, CSV, JSON exports
  database.py             # SQLAlchemy Report model
  templates/              # Jinja2 templates
    base.html             # Layout with navbar and footer
    index.html            # Landing page with hero, features, FAQ
    report.html           # Full report with AI panel
    dashboard.html        # Advanced analytics dashboard
    settings.html         # User preferences
    error.html            # Error page
  static/
    css/style.css         # Glassmorphism dark theme, responsive
    js/main.js            # Charts, AI panel, print, export, dashboard
```

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `FLASK_ENV` | `production` | Flask environment |
| `SECRET_KEY` | — | Secret key for sessions |
| `DATABASE_URL` | `sqlite:///instance/seo_analyzer.db` | Database URI |
| `HOST` | `0.0.0.0` | Server bind address |
| `PORT` | `5000` | Server port |
| `WORKERS` | `4` | Gunicorn worker count |

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/analyze` | Run SEO analysis |
| GET | `/report/<id>` | View report |
| GET | `/dashboard` | Analytics dashboard |
| GET | `/settings` | User settings |
| POST | `/api/ai/chat` | AI chat assistant |
| POST | `/api/ai/title` | Generate title suggestions |
| POST | `/api/ai/meta` | Generate meta descriptions |
| POST | `/api/ai/content` | Content suggestions |
| POST | `/api/ai/keywords` | Keyword recommendations |
| POST | `/api/ai/recommendations` | Enhanced recommendations |
| POST | `/api/dashboard/data` | Filtered reports |
| POST | `/api/dashboard/stats` | Dashboard statistics |
| POST | `/api/dashboard/delete` | Delete report(s) |
| GET | `/export/<fmt>/<id>` | Export report (pdf/excel/csv/json) |

## License

MIT
