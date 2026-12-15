from datetime import date
import unittest
from unittest.mock import patch

import pandas as pd
from fastapi import HTTPException

from app import main


def daily_bars():
    days = pd.date_range("2026-06-01", periods=60, freq="B", tz="Asia/Hong_Kong")
    values = list(range(25000, 25060))
    return pd.DataFrame(
        {"Open": values, "High": [x + 5 for x in values],
         "Low": [x - 5 for x in values], "Close": values}, index=days
    )


class MarketSummaryGuardTests(unittest.TestCase):
    def assert_unavailable(self, endpoint):
        with self.assertRaises(HTTPException) as raised:
            endpoint()
        self.assertEqual(raised.exception.status_code, 503)
        self.assertNotIn("provider secret", raised.exception.detail)
        self.assertIn("paused", raised.exception.detail)

    @patch("app.main.hong_kong_today", return_value=date(2026, 8, 23))
    @patch("yfinance.Ticker")
    def test_valid_daily_bars_are_not_labelled_live_or_open(self, ticker, _clock):
        ticker.return_value.history.return_value = daily_bars()
        summary = main.market_summary()
        self.assertEqual(summary["price"], "25,059.00")
        self.assertEqual(summary["data_interval"], "1d")
        self.assertEqual(summary["data_symbol"], "^HSI")
        self.assertEqual(summary["last_update"], daily_bars().index[-1].date().isoformat())
        self.assertEqual(summary["market_status"], "SESSION UNKNOWN")

    @patch("app.main.hong_kong_today", return_value=date(2026, 8, 23))
    @patch("yfinance.Ticker")
    def test_invalid_bars_return_unavailable(self, ticker, _clock):
        bars = daily_bars()
        bad_high = bars.assign(High=1)
        invalid = [bars.iloc[:2], bars.iloc[::-1],
                   pd.concat([bars.iloc[:-1], bars.iloc[-2:-1]]),
                   bars.assign(Close=float("nan")), bars.assign(Open=float("inf")),
                   bad_high]
        for data in invalid:
            with self.subTest(days=len(data)):
                ticker.return_value.history.return_value = data
                self.assert_unavailable(main.market_summary)

    @patch("app.main.load_open_position", return_value={"entry_price": 25000})
    @patch("app.main.save_trade_journal_entry")
    @patch("app.main.save_open_position")
    @patch("app.main.clear_open_position")
    @patch("app.main.run_automatic_signal_tracker")
    @patch("app.main.generate_live_signal")
    @patch("yfinance.Ticker")
    def test_outage_blocks_all_dependent_market_decisions(self, ticker, *engines_and_writes):
        ticker.return_value.history.side_effect = OSError("provider secret")
        for endpoint in (
            main.market_summary, main.automatic_signal_tracker, main.ai_execution_engine,
            main.test_open_buy, main.test_open_sell,
            main.test_close_position,
        ):
            with self.subTest(endpoint=endpoint.__name__):
                self.assert_unavailable(endpoint)
        for mock in engines_and_writes[:-1]:
            mock.assert_not_called()

    @patch("app.main.hong_kong_today", return_value=date(2026, 8, 24))
    @patch("yfinance.Ticker")
    def test_todays_partial_bar_is_excluded_by_hong_kong_date(self, ticker, _clock):
        bars = daily_bars()
        today = bars.iloc[-1:].set_axis(
            pd.DatetimeIndex(["2026-08-23T16:00:00Z"])
        ).assign(Open=100, Close=100, High=110, Low=90)
        ticker.return_value.history.return_value = pd.concat(
            [bars.tz_convert("UTC"), today]
        )
        summary = main.market_summary()
        self.assertEqual(summary["price"], "25,059.00")
        self.assertEqual(summary["last_update"], "2026-08-21")
        self.assertIs(summary["paper_mark_eligible"], False)

    @patch("app.main.hong_kong_today", return_value=date(2026, 8, 29))
    @patch("yfinance.Ticker")
    def test_stale_future_and_naive_data_are_unavailable(self, ticker, _clock):
        bars = daily_bars()
        future = bars.iloc[-1:].set_axis(
            pd.DatetimeIndex(["2026-08-30"], tz="Asia/Hong_Kong")
        )
        for data in (bars, pd.concat([bars, future]), bars.tz_localize(None)):
            ticker.return_value.history.return_value = data
            self.assert_unavailable(main.market_summary)

    @patch("app.main.hong_kong_today", return_value=date(2026, 8, 23))
    @patch("app.main.load_open_position", return_value={"entry_price": 25000})
    @patch("app.main.save_trade_journal_entry")
    @patch("app.main.save_open_position")
    @patch("app.main.clear_open_position")
    @patch("app.main.run_automatic_signal_tracker")
    @patch("app.main.generate_live_signal")
    @patch("yfinance.Ticker")
    def test_valid_reference_data_cannot_mutate_paper_positions(self, ticker, *mocks):
        ticker.return_value.history.return_value = daily_bars()
        for endpoint in (
            main.automatic_signal_tracker, main.test_open_buy,
            main.test_open_sell, main.test_close_position,
        ):
            with self.assertRaisesRegex(HTTPException, "No eligible paper mark"):
                endpoint()
        for mock in mocks[:-2]:
            mock.assert_not_called()

    @patch("yfinance.Ticker")
    @patch("app.open_position_manager.load_open_position", return_value={
        "symbol": "HK50", "signal": "BUY", "entry_price": 25000
    })
    def test_open_position_identity_is_readable_without_any_feed_mark(self, _position, ticker):
        result = main.open_position()
        self.assertEqual(result["symbol"], "HK50")
        self.assertEqual(result["entry_price"], 25000)
        self.assertEqual(result["mark_status"], "UNAVAILABLE")
        self.assertIsNone(result["current_price"])
        self.assertIsNone(result["unrealised_return"])
        ticker.assert_not_called()

    @patch("yfinance.Ticker")
    def test_candles_keep_real_utc_timestamp_without_live_claim(self, ticker):
        ticker.return_value.history.return_value = daily_bars().iloc[:1]
        result = main.get_candles()
        self.assertEqual(result["data_purpose"], "indicative_reference")
        self.assertEqual(result["timezone"], "UTC")
        self.assertEqual(result["candles"][0]["time"], "2026-05-31T16:00:00Z")

    @patch("yfinance.Ticker")
    def test_invalid_or_unavailable_candles_fail_closed(self, ticker):
        ticker.return_value.history.return_value = daily_bars().assign(High=1)
        with self.assertRaisesRegex(HTTPException, "Indicative index candles unavailable") as invalid:
            main.get_candles()
        self.assertEqual(invalid.exception.status_code, 503)
        ticker.return_value.history.side_effect = OSError("private provider error")
        with self.assertRaisesRegex(HTTPException, "Indicative index candles unavailable") as outage:
            main.get_candles()
        self.assertEqual(outage.exception.status_code, 503)
