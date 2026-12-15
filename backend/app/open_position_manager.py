from datetime import datetime
from app.automatic_signal_tracker import load_open_position


def calculate_time_open(opened_at):
    try:
        opened_time = datetime.strptime(opened_at, "%Y-%m-%d %H:%M:%S")
        now = datetime.now()

        minutes_open = int((now - opened_time).total_seconds() / 60)

        if minutes_open < 60:
            return f"{minutes_open}m"

        hours = minutes_open // 60
        minutes = minutes_open % 60

        return f"{hours}h {minutes}m"

    except Exception:
        return "Unknown"


def get_open_position_status():
    open_position = load_open_position()

    if not open_position:
        return {
            "has_open_position": False,
            "status": "IDLE",
            "message": "No open position"
        }

    entry_price = float(open_position.get("entry_price", 0))
    direction = open_position.get("signal", "UNKNOWN")

    return {
        "has_open_position": True,
        "status": "ACTIVE",
        "symbol": open_position.get("symbol", "HK50"),
        "direction": direction,
        "entry_price": entry_price,
        "mark_status": "UNAVAILABLE",
        "current_price": None,
        "unrealised_return": None,
        "strategy": open_position.get("reason", "Unknown"),
        "confidence": open_position.get("confidence", 0),
        "opened_at": open_position.get("opened_at"),
        "peak_profit_percent": open_position.get("peak_profit_percent", 0),
        "trailing_active": open_position.get("trailing_active", False),
        "time_open": calculate_time_open(open_position.get("opened_at")),
    }