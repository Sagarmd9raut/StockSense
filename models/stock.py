from datetime import datetime, timezone

from .database import db


def utcnow():
    return datetime.now(timezone.utc)


class Stock(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    symbol = db.Column(db.String(15), unique=True, nullable=False)
    name = db.Column(db.String(120))


class WatchlistItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    client_id = db.Column(db.String(36), nullable=False)  # one list per browser
    stock_id = db.Column(db.Integer, db.ForeignKey("stock.id"), nullable=False)
    added_at = db.Column(db.DateTime, default=utcnow)
    stock = db.relationship(Stock)
    __table_args__ = (db.UniqueConstraint("client_id", "stock_id"),)


class SearchHistory(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    query_text = db.Column(db.String(60), nullable=False)
    searched_at = db.Column(db.DateTime, default=utcnow)


class AnalysisHistory(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    stock_id = db.Column(db.Integer, db.ForeignKey("stock.id"), nullable=False)
    kind = db.Column(db.String(30), nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow)
    stock = db.relationship(Stock)
