"""Synthetic half-day fixtures; neither recorded prices nor a performance test."""
from datetime import date, datetime, timedelta, timezone
import unittest

from scripts.audit_research_boundaries import Quote, Session, cash_bar_reason, quote_reason


DAY = date(2025, 1, 28)


def at(hour, minute, second=0):
    return datetime(2025, 1, 28, hour, minute, second, tzinfo=timezone.utc)


CASH = Session(at(1, 30), at(4, 0), DAY)
FUTURES = Session(at(1, 15), at(4, 30), DAY)


class BoundaryTests(unittest.TestCase):
    def check_quote(self, expected, **overrides):
        case = dict(session=FUTURES, contract="DEMO-FEB", last_trading_date=date(2025, 2, 27),
                    signal_at=at(4, 2), order_at=at(4, 3), max_wait=timedelta(seconds=5),
                    max_signal_age=timedelta(minutes=2),
                    side="buy", quantity=2, quote=Quote("DEMO-FEB", at(4, 3, 2), 99, 100, 2, 3))
        case.update(overrides)
        self.assertEqual(quote_reason(**case), expected)

    def test_cash_hour_crosses_half_day_boundary(self):
        self.assertEqual(cash_bar_reason(CASH, at(3, 30), at(4, 30)), "bar_outside_continuous_session")

    def test_cash_interval_may_end_at_boundary(self):
        self.assertEqual(cash_bar_reason(CASH, at(3, 30), at(4, 0)), "boundary_eligible")

    def test_naive_bar_time_is_invalid(self):
        self.assertEqual(cash_bar_reason(CASH, at(3, 30).replace(tzinfo=None), at(4, 0)),
                         "invalid_bar_window")

    def test_january_last_trading_date_already_passed_even_on_settlement_day(self):
        self.check_quote("contract_expired", contract="DEMO-JAN", last_trading_date=date(2025, 1, 27),
                         quote=Quote("DEMO-JAN", at(4, 3, 2), 99, 100, 2, 3))

    def test_eligible_futures_trade_after_cash_close(self):
        self.check_quote("boundary_eligible")

    def test_missing_quote_on_eligible_contract(self):
        self.check_quote("quote_missing", quote=None)

    def test_wrong_expiry_quote_cannot_substitute(self):
        self.check_quote("quote_contract_mismatch", quote=Quote("DEMO-JAN", at(4, 3, 2), 99, 100, 2, 3))

    def test_equal_timestamp_cannot_establish_order(self):
        self.check_quote("quote_not_strictly_after_order",
                         quote=Quote("DEMO-FEB", at(4, 3), 99, 100, 2, 3))

    def test_quote_after_wait_limit(self):
        self.check_quote("quote_outside_window", quote=Quote("DEMO-FEB", at(4, 3, 6), 99, 100, 2, 3))

    def test_quote_at_close_is_outside_continuous_session(self):
        self.check_quote("quote_outside_window", signal_at=at(4, 29, 58), order_at=at(4, 29, 59),
                         quote=Quote("DEMO-FEB", at(4, 30), 99, 100, 2, 3))

    def test_crossed_quote_is_invalid(self):
        self.check_quote("invalid_quote", quote=Quote("DEMO-FEB", at(4, 3, 2), 102, 100, 2, 3))

    def test_sell_requires_bid_size(self):
        self.check_quote("insufficient_size", side="sell", quantity=3)

    def test_signal_before_segment_start_cannot_carry_over(self):
        self.check_quote("signal_from_prior_segment", session=Session(at(4, 3), at(4, 30), DAY))

    def test_signal_at_segment_start_is_allowed(self):
        self.check_quote("boundary_eligible", session=Session(at(4, 2), at(4, 30), DAY))

    def test_signal_must_remain_fresh_when_order_arrives(self):
        self.check_quote("signal_expired", max_signal_age=timedelta(seconds=59))

    def test_signal_must_remain_fresh_when_quote_arrives(self):
        self.check_quote("signal_expired", max_signal_age=timedelta(seconds=61))

    def test_quote_at_signal_age_limit_is_eligible(self):
        self.check_quote("boundary_eligible", max_signal_age=timedelta(seconds=62))

    def test_signal_age_limit_must_be_positive(self):
        self.check_quote("invalid_order_window", max_signal_age=timedelta(0))

    def test_midnight_within_one_segment_does_not_expire_signal(self):
        midnight = at(0, 0)
        self.check_quote(
            "boundary_eligible",
            session=Session(midnight - timedelta(minutes=5), midnight + timedelta(minutes=5), DAY),
            signal_at=midnight - timedelta(seconds=1),
            order_at=midnight,
            quote=Quote("DEMO-FEB", midnight + timedelta(seconds=1), 99, 100, 2, 3),
        )
