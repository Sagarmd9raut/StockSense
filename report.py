"""Build downloadable reports."""
import io

from matplotlib.figure import Figure

from .indicators import latest_values


def text_report(symbol, frame):
    lines = [f"StockSense report: {symbol}",
             f"Data up to: {frame.index[-1]:%Y-%m-%d} (historical, may be delayed)",
             f"Last close: {frame['Close'].iloc[-1]:.2f}",
             f"1 year high: {frame['High'].max():.2f}",
             f"1 year low: {frame['Low'].min():.2f}", "", "Indicators"]
    for key, item in latest_values(frame).items():
        value = "n/a" if item["value"] is None else item["value"]
        lines.append(f"{key}: {value} - {item['meaning']}")
    lines += ["", "For learning only. Not investment advice."]
    return "\n".join(lines)


def chart_png(symbol, frame):
    figure = Figure(figsize=(9, 4))
    axis = figure.subplots()
    axis.plot(frame.index, frame["Close"])
    axis.set_title(f"{symbol} closing price")
    figure.autofmt_xdate()
    output = io.BytesIO()
    figure.savefig(output, format="png", dpi=120)
    output.seek(0)
    return output
