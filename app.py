import os
from datetime import timedelta

from flask import Flask, jsonify, render_template, request

from config import Config
from extras import extras
from models import SearchHistory, db
from services import indicators, prediction, stock_data


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    os.makedirs(app.instance_path, exist_ok=True)
    db.init_app(app)
    app.register_blueprint(extras)
    with app.app_context():
        db.create_all()

    @app.get("/")
    def home():
        return render_template("index.html")

    @app.get("/dashboard")
    def dashboard():
        return render_template("dashboard.html")

    @app.get("/prediction")
    def prediction_page():
        return render_template("prediction.html")

    @app.get("/about")
    def about():
        return render_template("about.html")

    @app.get("/api/chart/<symbol>")
    def chart(symbol):
        period = request.args.get("period", "6mo")
        days = {"1mo": 31, "3mo": 92, "6mo": 183, "1y": 366, "5y": 1830}
        if period not in days:
            raise ValueError("Choose a period of 1M, 3M, 6M, 1Y or 5Y.")
        frame = stock_data.get_history(symbol, "5y")
        data = indicators.add_indicators(frame)
        data = data[data.index >= data.index[-1] - timedelta(days=days[period])]
        names = {"open": "Open", "high": "High", "low": "Low", "close": "Close",
                 "sma20": "SMA20", "ema20": "EMA20", "rsi": "RSI",
                 "macd": "MACD", "signal": "Signal"}
        rows = []
        for date, row in data.iterrows():
            item = {k: None if row[v] != row[v] else round(float(row[v]), 2)
                    for k, v in names.items()}
            item.update(date=date.strftime("%Y-%m-%d"), volume=int(row["Volume"]))
            rows.append(item)
        return jsonify(symbol=symbol.upper(), rows=rows,
                       indicators=indicators.latest_values(frame))

    @app.get("/api/search")
    def search():
        query = request.args.get("q", "")
        results = stock_data.search_stocks(query)
        db.session.add(SearchHistory(query_text=query.strip()))
        db.session.commit()
        return jsonify(results=results)

    @app.get("/api/history/<symbol>")
    def history(symbol):
        period = request.args.get("period", "6mo")
        frame = stock_data.get_history(symbol, period)
        rows = [
            {"date": date.strftime("%Y-%m-%d"),
             "open": round(float(r.Open), 2), "high": round(float(r.High), 2),
             "low": round(float(r.Low), 2), "close": round(float(r.Close), 2),
             "volume": int(r.Volume)}
            for date, r in zip(frame.index, frame.itertuples())
        ]
        return jsonify(symbol=symbol.upper(), period=period,
                       data_type="historical daily (may be delayed, not live)",
                       rows=rows)

    @app.get("/api/indicators/<symbol>")
    def technical(symbol):
        frame = stock_data.get_history(symbol, "1y")
        return jsonify(symbol=symbol.upper(), indicators=indicators.latest_values(frame))

    @app.get("/api/predict/<symbol>")
    def forecast(symbol):
        days = request.args.get("days", 5, type=int)
        frame = stock_data.get_history(symbol, "5y")
        return jsonify(symbol=symbol.upper(), **prediction.predict(frame, days))

    @app.errorhandler(ValueError)
    def bad_input(error):
        return jsonify(error=str(error)), 400

    @app.errorhandler(stock_data.DataUnavailable)
    def no_data(error):
        return jsonify(error=str(error)), 503

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=app.config["DEBUG"])
