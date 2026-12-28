"""Watchlist, company information and report routes."""
import io
import uuid

from flask import Blueprint, jsonify, render_template, request, send_file, session

from models import AnalysisHistory, Stock, WatchlistItem, db
from services import report, stock_data

extras = Blueprint("extras", __name__)


def client_id():
    if "client_id" not in session:
        session["client_id"] = str(uuid.uuid4())
        session.permanent = True
    return session["client_id"]


def get_stock(symbol):
    stock = Stock.query.filter_by(symbol=symbol).first()
    if not stock:
        stock = Stock(symbol=symbol)
        db.session.add(stock)
        db.session.flush()
    return stock


@extras.get("/watchlist")
def watchlist_page():
    return render_template("watchlist.html")


@extras.get("/reports")
def reports_page():
    return render_template("reports.html")


@extras.get("/api/watchlist")
def show_watchlist():
    rows = []
    for item in WatchlistItem.query.filter_by(client_id=client_id()).all():
        row = {"symbol": item.stock.symbol, "price": None, "change": None, "month": None}
        try:
            close = stock_data.get_history(item.stock.symbol, "1mo")["Close"]
            row["price"] = round(float(close.iloc[-1]), 2)
            row["month"] = round(float(close.iloc[-1] / close.iloc[0] - 1) * 100, 2)
            if len(close) > 1:
                row["change"] = round(float(close.iloc[-1] / close.iloc[-2] - 1) * 100, 2)
        except stock_data.DataUnavailable:
            pass
        rows.append(row)
    return jsonify(rows=rows)


@extras.post("/api/watchlist")
def add_stock():
    body = request.get_json(silent=True) or {}
    symbol = stock_data.validate_symbol(str(body.get("symbol", "")))
    stock_data.get_history(symbol, "1mo")  # rejects tickers with no data
    owner = client_id()
    if WatchlistItem.query.filter_by(client_id=owner).count() >= 20:
        raise ValueError("The watchlist is limited to 20 stocks.")
    stock = get_stock(symbol)
    if not WatchlistItem.query.filter_by(client_id=owner, stock_id=stock.id).first():
        db.session.add(WatchlistItem(client_id=owner, stock_id=stock.id))
    db.session.commit()
    return jsonify(added=symbol)


@extras.delete("/api/watchlist/<symbol>")
def remove_stock(symbol):
    stock = Stock.query.filter_by(symbol=stock_data.validate_symbol(symbol)).first()
    if stock:
        WatchlistItem.query.filter_by(client_id=client_id(), stock_id=stock.id).delete()
        db.session.commit()
    return jsonify(removed=symbol.upper())


@extras.get("/api/company/<symbol>")
def company(symbol):
    return jsonify(stock_data.get_info(symbol))


@extras.get("/download/<kind>/<symbol>")
def download(kind, symbol):
    symbol = stock_data.validate_symbol(symbol)
    if kind not in ("csv", "report", "chart"):
        raise ValueError("Unknown download type.")
    frame = stock_data.get_history(symbol, "1y")
    db.session.add(AnalysisHistory(stock_id=get_stock(symbol).id, kind=kind))
    db.session.commit()
    if kind == "chart":
        return send_file(report.chart_png(symbol, frame), mimetype="image/png",
                         as_attachment=True, download_name=f"{symbol}_chart.png")
    if kind == "csv":
        text = frame.to_csv(index_label="Date", date_format="%Y-%m-%d")
        name = f"{symbol}_history.csv"
    else:
        text, name = report.text_report(symbol, frame), f"{symbol}_report.txt"
    return send_file(io.BytesIO(text.encode()), as_attachment=True, download_name=name)
