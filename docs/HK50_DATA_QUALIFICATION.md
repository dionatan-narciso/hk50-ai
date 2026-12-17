# HK50 data qualification gate

Status: source desk review and draft coverage protocol, 17 December 2026 (Auckland). No market records have been downloaded, licensed, qualified or used in a new performance run for this decision.

## Instrument decision

Treat Yahoo `^HSI` as the Hang Seng cash-index reference only. It is not an executable mark, a CFD quote, a futures fill, or proof of availability at a decision timestamp. Keep existing frozen `^HSI` experiments on their original definitions and evidence.

Use **HKEX Mini-Hang Seng Index futures (MHI)** as the proposed, separately labelled *execution research benchmark*, not as a claim about an intended broker product. [HKEX contract specifications](https://www.hkex.com.hk/products/listed-derivatives/equity-index/hang-seng-index-%28hsi%29/mini-hang-seng-index-futures?sc_lang=en) identify MHI, a multiplier of HKD 10 per point and a one-point minimum move. Record the exact expiry and applicable rules rather than using a generic HK50 symbol or filling on a back-adjusted series. An actual broker product remains unidentified; if a CFD is later selected, it needs its own bid/ask history, session, quote and financing assumptions. Do not mix its results with MHI or cash-index results.

## Source disposition

| Source | What it can establish | Status |
| --- | --- | --- |
| [Yahoo via yfinance](https://github.com/ranaroussi/yfinance#readme) | Existing indicative HSI research context; actual hourly dates, gaps and candle semantics must be measured, not assumed from the request window. | Research history only. Upstream describes the Yahoo API as intended for personal use. Commercial ingestion, derivative use and redistribution not established. |
| [HKEX Historical Full Book Non-SOM CSV, CFBD-NSOM](https://data.hkex.com.hk/catalog/dataset/c712edce763911ef953342323a43f021) | Official candidate for contract-level trades and order events, including corrections. Catalog lists coverage from December 2014; this is catalog-level coverage, not measured MHI or bid/ask completeness. | Paid/licence-gated; not authorised for acquisition. Before any use, confirm MHI sample coverage, ability to reconstruct quotes, licence scope and cost. |
| [HKEX derivative daily statistics](https://data.hkex.com.hk/catalog/dataset/ae6b176c7deb48bc97b2b59b0f24fafa) | Potential independent contract/day reconciliation after access and rights are verified. | Daily statistics cannot validate intraday spread, order or fill timing. No acquisition. |

A publicly visible product description is not a licence for automated collection, cloud storage, sharing or publishing. No verified no-cost, use-permitted intraday MHI execution feed has been found. Do not download restricted data, start a subscription, or put market records in this repository. Refer to [HKEX historical data licensing options](https://www.hkex.com.hk/global/exchange/faq/market-data/getting-market-data/historical-data?sc_lang=en) and retain the applicable terms privately before enabling a provider.

## Evidence required before scoring a strategy

1. Freeze a manifest outside the public repository: provider and dataset ID, permitted use and terms version, instrument and expiry mapping, requested and observed UTC ranges, acquisition timestamp, source/schema version, file hash, raw row counts and corrections, official calendar version and dataset owner. Save immutable source files only in a location approved by its licence.
2. Predeclare a small coverage audit before seeing returns: ordinary days, overnight boundary, half-day/holiday, and expiry/roll. Anchor timestamps to [HKEX derivatives sessions](https://www.hkex.com.hk/Services/Trading-hours-and-Severe-Weather-Arrangements/Trading-Hours/Derivatives-Market?sc_lang=en). Verify provider trade date versus event time, bar availability time, duplicates, partial intervals, invalid OHLC, crossed quotes, missing segments and exception counts. Do not forward-fill a missing executable quote.
3. Use actual expiry quotes, with a predeclared roll and next eligible quote strictly after signal availability. Report spread, slippage, exchange/broker fees, rollover and margin/currency assumptions separately. Do not report net performance if a required cost is unknown; label scenarios as estimates.
4. Keep original discovery and withheld windows untouched. Compare with no-trade and a fixed, simple baseline under identical execution assumptions. If data fails qualification or sample size is insufficient, report that instead of rerunning newly chosen windows.

The offline manifest preflight below is implemented. The next qualification step is a separate, returns-blind coverage and quote audit. Reuse existing raw-bar audit components; do not change earlier frozen evidence.

## Offline manifest preflight

From the repository root, run `python backend/scripts/preflight_research_data.py MANIFEST ARTIFACT --use signal-research`
(or use `execution-research` for a separately identified listed contract).
Version 1 JSON requires:

- `version`: integer `1`; `sha256`: lowercase SHA-256 of the local artifact.
- `source`: `provider`, `dataset_id`, `dataset_version` and `manifest_owner`.
- `instrument`: `symbol` and `kind` (`cash-index` or `listed-future`); for execution research,
  also `venue` and `contract_id` for a specific contract.
- `rights`: `status` of `review_recorded`, `terms_version`, a private `review_reference` and
  `uses` listing the covered research purpose(s).

Exit 0 and `preflight_passed` mean the manifest's declarations are internally consistent and
the local SHA-256 matches. Exit 1 blocks the preflight and reports a reason. This does not
verify the source or rights declarations, qualify a dataset, approve publishing, or validate
calendar, quotes, timestamps, costs or strategy results. Keep actual manifests and datasets
outside this public repository. Synthetic inputs and failure cases live in the CLI tests.


## Coverage and quote audit protocol

**Status: proposed; no windows, datasets or fills have been qualified.** Before accessing records, independently verify permitted use and storage for the specific source and dataset. Freeze the provider schema, contract identifiers and expiries, coverage date ranges, calendar revision, exclusions, sample rules and roll rule in a private manifest. A preflight pass is not permission or coverage evidence.

| Required case | Evidence to retain before scoring |
| --- | --- |
| Ordinary trading day | Expected continuous segments and known breaks, first/last valid quote per segment, and any missing source sequence ranges. |
| Overnight boundary | UTC event and availability times alongside the provider's trading date and Hong Kong local date; validate dates around local midnight against the recorded assignment rule. |
| Shortened or closed session | Applicable exchange notice or calendar entry. A scheduled closure is not a missing record; an unexplained open segment is a gap. |
| Expiry and roll | Exact front and next contract IDs, expiry-specific close, and independent quote coverage on both sides of the frozen roll. Do not combine prices from different expiries into a fill. |

Use the [HKEX derivatives trading hours](https://www.hkex.com.hk/Services/Trading-hours-and-Severe-Weather-Arrangements/Trading-Hours/Derivatives-Market?sc_lang=en) and the applicable date-specific notices, rather than assuming today's calendar applies to historical samples. For each required case, record expected versus observed segments, event and sequence counts, duplicates/cancellations, invalid or crossed quotes, and each unresolved gap. A gap is not repaired with prices from another segment or the index. Keep all failed cases and their reason codes.

**Quote eligibility:** Require a contract-level, positive bid and ask in valid tick increments, positive displayed size, an uncrossed market and documented event order. Select the first eligible observation strictly after both signal availability and the frozen order-arrival assumption, in the same continuous session and within the frozen wait limit. If the quote is absent, stale, ambiguous at the timestamp resolution, or has insufficient displayed size for the simulated order, record no fill. Do not assume that a trade print or candle is a quote, or that displayed size guarantees a fill. Buy-at-ask/sell-at-bid is a conservative starting model relative to mid-price, not an assurance of execution; slippage, fees and rollover remain separate inputs.

**Gate:** Require evidence for all four cases and zero unresolved critical ambiguities in the windows proposed for scoring. Missing rights, unclear sequence/timestamp semantics, a failed case, or unspecified execution assumptions keeps the gate closed. Synthetic fixtures may exercise these decisions; they cannot resolve the licensed-feed gate. Freeze numeric wait and staleness limits before looking at returns, justified by timestamp precision and intended paper workflow. Retain those settings, denominators and reason counts even when the gate blocks the run.

### Synthetic half-day regression

The boundary fixtures use 28 January 2025, when HKEX published a
[cash half-day](https://www.hkex.com.hk/-/media/HKEX-Market/Services/Circulars-and-Notices/Participant-and-Members-Circulars/SEHK/2024/ce_SEHK_CT_063_2024.pdf#page=2)
and [shortened stock-index futures hours](https://www.hkex.com.hk/-/media/HKEX-Market/Services/Circulars-and-Notices/Participant-and-Members-Circulars/HKFE/2024/MO_DT_278_24_e.pdf#page=2).
The [expiry schedule](https://www.hkex.com.hk/-/media/HKEX-Market/Services/Circulars-and-Notices/Participant-and-Members-Circulars/HKFE/2024/MO_DT_114_24_e.pdf#page=5)
separates January's last trading day (27 January) from its final settlement
(28 January). A synthetic 03:30–04:30 UTC cash interval crosses the 04:00
[continuous cash close](https://www.hkex.com.hk/Global/Exchange/FAQ/Securities-Market/Trading?sc_lang=en); the relevant futures session ends later. This does not
diagnose a provider's missing bar or establish the meaning of its timestamp.

From `backend/`, run `python -m unittest discover -s tests -p 'test_research_boundaries.py'`.
The offline probes check declared continuous-session and single-observation
boundaries. They do not ingest data, reconstruct order books, verify quote-event
freshness, select the first observation, model fills or produce returns. Wait
limits, prices, order sizes and contract IDs in the fixtures are synthetic.

### Signal expiry across session boundaries

The conservative research default is **no carryover**: signal availability,
assumed order arrival and the quote observation must belong to the same
continuous session segment. A lunch break or overnight closure requires a fresh
eligible signal in the new segment. The probe does not link signals to contract
rolls; a research run must enforce that separately. A change in the UTC
calendar date does not itself end a documented continuous segment.

The offline probe requires a positive maximum signal age and checks it at both
order arrival and quote availability, separately from the post-order wait.
An observation exactly at the age limit can qualify only if it still meets
the strict after-order and before-session-close rules. This policy is exercised
with synthetic limits only. An actual research run must freeze the live-data
interpretation and limits before scoring; this probe does not establish event
freshness, select a quote or place orders.
