"""Offline boundary probes for synthetic research fixtures, not a fill engine."""
from dataclasses import dataclass
from datetime import date, datetime, timedelta


@dataclass(frozen=True)
class Session:
    starts_at: datetime
    ends_at: datetime
    trading_date: date


@dataclass(frozen=True)
class Quote:
    contract: str
    available_at: datetime
    bid_ticks: int
    ask_ticks: int
    bid_size: int
    ask_size: int


def _utc(*values):
    return all(isinstance(value, datetime) and value.tzinfo is not None
               and value.utcoffset() == timedelta(0) for value in values)


def _valid_session(session):
    return (_utc(session.starts_at, session.ends_at)
            and session.starts_at < session.ends_at)


def cash_bar_reason(session, start, end):
    """Check a declared continuous-session interval, not provider bar labels."""
    if not (_valid_session(session) and _utc(start, end) and start < end):
        return "invalid_bar_window"
    if not session.starts_at <= start < end <= session.ends_at:
        return "bar_outside_continuous_session"
    return "boundary_eligible"


def quote_reason(*, session, contract, last_trading_date, signal_at, order_at,
                 max_wait, max_signal_age, side, quantity, quote):
    """Check one explicitly selected observation; no price or fill is produced."""
    if (not _valid_session(session) or not _utc(signal_at, order_at)
            or not isinstance(max_wait, timedelta) or max_wait <= timedelta(0)
            or not isinstance(max_signal_age, timedelta) or max_signal_age <= timedelta(0)
            or type(quantity) is not int or quantity < 1
            or side not in ("buy", "sell")
            or not isinstance(contract, str) or not contract.strip()
            or type(last_trading_date) is not date or type(session.trading_date) is not date
            or not signal_at <= order_at
            or not session.starts_at <= order_at < session.ends_at):
        return "invalid_order_window"
    if signal_at < session.starts_at:
        return "signal_from_prior_segment"
    if order_at - signal_at > max_signal_age:
        return "signal_expired"
    if session.trading_date > last_trading_date:
        return "contract_expired"
    if quote is None:
        return "quote_missing"
    if quote.contract != contract:
        return "quote_contract_mismatch"
    if not _utc(quote.available_at) or quote.available_at <= order_at:
        return "quote_not_strictly_after_order"
    if quote.available_at >= session.ends_at or quote.available_at - order_at > max_wait:
        return "quote_outside_window"
    if quote.available_at - signal_at > max_signal_age:
        return "signal_expired"
    values = (quote.bid_ticks, quote.ask_ticks, quote.bid_size, quote.ask_size)
    if (any(type(value) is not int or value <= 0 for value in values)
            or quote.bid_ticks > quote.ask_ticks):
        return "invalid_quote"
    if (quote.ask_size if side == "buy" else quote.bid_size) < quantity:
        return "insufficient_size"
    return "boundary_eligible"
