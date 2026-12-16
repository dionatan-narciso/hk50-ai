# HK50 data qualification gate

Status: source and instrument desk review, 16 December 2026 (Auckland). No market records have been downloaded, licensed, qualified or used in a new performance run for this decision.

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

Next no-cost implementation: an offline manifest and fixture validation harness, with explicit rights and data-quality failures. Reuse existing audit components before adding code; synthetic test results validate software only, not a trading edge.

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
