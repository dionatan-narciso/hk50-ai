# Market data and paper validation priorities

This work builds on the existing React terminal, FastAPI backend, strategy plugins,
paper journal, replay and frozen forward out-of-sample (OOS) architecture. It does not
enable real trading or establish profitability.

1. **Remove the misleading feed fallback.** Failed or invalid daily index bars now
   return HTTP 503; dependent decisions and writes do not run on substitute prices.
   Successful responses identify the provider, symbol, interval and daily bar date,
   not a real-time quote or known exchange session. The dashboard displays an
   unavailable state rather than carrying forward a price or a decision during a
   reported failure. Other dashboard endpoints and unknown/stale or incomplete
   exchange sessions are not certified by this change.
2. **Prove feed coverage and data rights before relying on research.** Measure actual
   1-hour history returned versus the requested 1-year window; inventory gaps,
   session/holiday rules, revisions, partial bars and provider outages. An HSI
   index reference is not a broker fill or a futures contract. Pin the research
   instrument, timezone, bar-close availability, and execution proxy. The
   [yfinance README](https://github.com/ranaroussi/yfinance#readme) warns that the
   Yahoo Finance API is intended for personal use. Verify collection and
   commercial-use rights before depending on any source. Compare coverage/licensing
   with [HKEX historical products](https://www.hkex.com.hk/global/exchange/faq/market-data/getting-market-data/historical-data?sc_lang=en);
   no purchase is contemplated here.
3. **Build on the existing frozen OOS evidence ladder.** Preserve non-overlapping
   batches; verify the replay only sees information available by decision time and
   that fills occur after signals. Compare pre-registered candidates with a simple
   baseline, including spreads, commissions, slippage and instrument-specific
   costs. Track sample size, net expectancy, drawdown and uncertainty; do not
   promote inconclusive candidates or retune on withheld observations.
4. **Paper-test only after repeatable OOS results.** Separate paper and replay state,
   record feed freshness and every simulated fill, and compare with assumptions.
   Independently test whether there is a paying customer for the product. Treat
   reliability, operating cost, simulation performance and real-world revenue as
   separate measures. Keep production and real transactions out of scope.

### Daily reference acceptance policy

Hong Kong local dates govern the daily reference display. Reject missing timezone,
duplicate/future dates and malformed prior-day bars; omit the current Hong Kong
day altogether because it may be partial. The seven-calendar-day ceiling fails
closed on prolonged staleness, but does not certify the expected latest session,
exchange holidays, completeness or provider freshness. No daily index reference
may open, close, or automatically mark a paper position. Research signals and
read-only views may use the eligible display bar as reference, not as a fill.
Explicit user-input simulation is outside this guard. The hourly chart separately
validates plotted candle structure, keeps timestamps in UTC, and clears invalid or
unavailable responses. It remains indicative, with no completeness or freshness
guarantee. Open paper positions retain identity without a current mark or P&L.

### Instrument and data qualification

See [the HK50 data qualification gate](docs/HK50_DATA_QUALIFICATION.md) for the
proposed MHI benchmark, source restrictions and evidence required before scoring.
An offline manifest preflight is available. The next step is to test the draft
coverage and quote protocol with synthetic fixtures; real-data scoring is blocked
until dataset rights, exact contracts and coverage evidence are independently verified.
