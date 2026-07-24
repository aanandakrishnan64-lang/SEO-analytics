from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import json

db = SQLAlchemy()


class Report(db.Model):
    __tablename__ = "reports"

    id = db.Column(db.Integer, primary_key=True)

    # Website Information
    url = db.Column(db.String(500), nullable=False)
    title = db.Column(db.String(300))

    # SEO Results
    score = db.Column(db.Integer, default=0)
    grade = db.Column(db.String(5))

    # AI Summary
    summary = db.Column(db.Text)

    # Complete Report (stored as JSON string)
    report_json = db.Column(db.Text)

    # Optional Fields (for future use)
    keyword = db.Column(db.String(200))
    response_time = db.Column(db.Float)
    page_size = db.Column(db.Integer)

    # Date & Time
    analyzed_at = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )

    def set_report(self, report):
        """Store complete report as JSON."""
        self.report_json = json.dumps(report)

    def get_report(self):
        """Return stored report as Python dictionary."""
        if self.report_json:
            return json.loads(self.report_json)
        return {}

    def __repr__(self):
        return f"<Report {self.url}>"


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)

    username = db.Column(
        db.String(100),
        unique=True,
        nullable=False
    )

    email = db.Column(
        db.String(150),
        unique=True,
        nullable=False
    )

    password = db.Column(
        db.String(255),
        nullable=False
    )

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )

    def __repr__(self):
        return f"<User {self.username}>"