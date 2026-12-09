# Paper Desk (Public Demo)

This is the public demo of my personal U.S. options trading system. The live system connects to a brokerage paper account and contains my real strategies and parameters, so its source is not public. This demo re-implements the same workflow and the same rules on real market data — options trading, AI decisions, and rolling evolution end to end — with a verification report you can reproduce with a single command.

In short: it trades **options**, not stocks. The underlying is the S&P 500 ETF (SPY). Four strategies buy SPY calls and puts in a paper account — long only, they buy to open and never sell to open — while the system handles bookkeeping, reconciliation, post-trade review and evolution, and produces a final report.

Scope: this demo covers the options side only. My system also trades stocks (sector rotation); the public evidence for that side lives in [us-sector-rotation](https://github.com/licai666/us-sector-rotation) — a real-data backtest, a database, and an independent re-implementation that reproduces it. For the stock side, see that repository; this one covers options.

Languages: [简体中文](README.md) · [繁體中文](README.zh-Hant.md)

## Run It in One Command

Requirements: Python 3.11 or newer. Nothing to install, no network access, no accounts or API keys.

```bash
python -m paper_desk
```

It takes about 10 seconds and writes `report.html` next to the code. There is no randomness and no clock dependence: whoever runs it, on whatever machine, gets a byte-for-byte identical report.

## How It Works

![System Architecture](framework.en.png)

1. **Market data**: real SPY options chains, 2022–2025 — daily end-of-day extracts with actual bid/ask quotes, volume, open interest, implied volatility and Delta.
2. **Four strategies put in orders**: three rule-based strategies (Trend: buy calls into strength; Pullback: buy calls after a sharp dip; Defense: buy puts into a sell-off) plus one AI strategy (how it decides is covered under Honest Notes below). Each submits its orders daily.
3. **Pre-trade hard checks**: every order passes a gate first — enough cash, no duplicate position, actual volume that day. Fail any check and the order is blocked on the spot; it never reaches execution.
4. **Simulated fills and bookkeeping**: buys fill at the day's ask and sells at the day's bid, so the spread is paid in full; a $0.65 commission is charged per contract. Every fill is booked, positions are marked to market daily, and exits follow the rules. At the end of each period, all cash flows are replayed and reconciled against the ledger.
5. **Review and evolution**: at each quarter-end, the AI acts as coach — it reads the scorecards and proposes improvements. Every proposal is first shadow-validated by re-running the quarters that had already ended when it was proposed (the total must improve, no single quarter may get worse, and the trade count must not collapse). Anything that makes results worse is vetoed; only what passes is written back into the rules — and the vetoed proposals are documented in the report too.
6. **The comparison**: a no-AI version (the original rules, frozen) and a with-AI version (AI strategy + quarter-by-quarter evolution) run side by side over the same four years. The only differences are the strategy mix and the AI's involvement, and the report attributes the gap item by item — how much the AI strategy earned, how much the evolution earned, and how much is a funding-allocation effect.

## Headline Results (all figures produced by the program; full detail in [the report](https://licai666.github.io/paper-desk/report.html))

One comparison runs through the whole report: **no AI vs. with AI** — same starting rules, same money ($100,000 per quarter; the no-AI version splits it across three strategies, the with-AI version across four), same four years of market data (2022–2025, each quarter starting fresh).

- No AI (three rule-based strategies, original rules, frozen): **+$48,536 over four years** (the sum of 16 independent quarters — +48.5% of one quarter's capital, not a compounded four-year return).
- With AI (same start, plus the AI strategy and the AI coach's rolling quarterly evolution): **+$64,917** (+64.9% on the same basis) — $16,381 more.
- Where the extra came from: the AI strategy ran $25,000 and made +$28,308, the best-performing slice of capital in the system. The coach's evolution added +$2,269 for the rule strategies in an equal-capital re-run ($25,000 per strategy) (5 of 45 proposals adopted, all in the first five quarters), mostly by losing less in down quarters — about $5,700 less lost across 2022Q4, 2023Q1 and 2023Q3 combined. In the last three years not a single proposal passed validation; adoptions and rejections are all recorded in the ledger.
- A separate comparison (hand-tuned rules): diagnosing the rulebook piece by piece and rebuilding it (Delta-based strike selection, a trailing take-profit, a drawdown brake) lifted the four-year result from +$4,815 to +$24,425 on a year-by-year basis — a different route from AI evolution, documented in the report's appendix.

- Risk metrics (computed on the stitched daily P&L, same basis as the report): no-AI Sharpe 0.62, max drawdown -47.7%, per-trade win rate 42.9%; with-AI Sharpe 0.92, max drawdown -38.3%, win rate 42.8%.

**How these numbers are computed** (three different bases — do not mix them):

| Figure | Basis |
|---|---|
| +48,536 / +64,917 | Main basis: $100,000 of capital per quarter, 16 quarters run independently and summed; the percentage is the total divided by $100,000 |
| +34,340 | The no-AI version recomputed at $25,000 per strategy ($75,000 total); see the report |
| +4,815 → +24,425 | Hand-tuned comparison: $100,000 per year, four years summed |
| +28,308 / +2,269 | Attribution: what the AI strategy's slice of capital earned / what coaching added at equal capital; the rest of the $16,381 gap is a funding-allocation effect |

What the verification report looks like (or [read the full report online](https://licai666.github.io/paper-desk/report.html) — no download needed):

![Verification Report Screenshot](report-preview.png)

## What Makes the Original System Serious (the demo runs on the same rules)

The demo is a teaching simplification, but the rules it runs on come from a complete system that runs unattended on my machine. Its real weight is in the points below — each one has a corresponding simplified implementation in this demo:

![The live system's console, strategy tab](console.jpg)

*The live system's console (SPXW butterfly strategy tab, light theme). Two calibres sit side by side on one page: legacy realized +2,660.34 is money actually settled from real broker fills; the settlement-derived cumulative is a separate estimate, shown even when it is negative.*

- **A self-built market-data gateway**: all market data flows through one gateway first — the full live options chain, tick trades with Greeks, order-book quotes and order flow (pushed in ~50 ms) — and every strategy reads from the gateway only, never from ad-hoc sources; broker data runs in parallel for reconciliation and pre-order price checks. The demo's market-data step is the simplified version of this gateway.
- **A single order gateway**: strategies can only *propose* orders; exactly one module in the system can actually send an order to the broker. Before anything is sent, an order must pass a chain of hard checks — funds, duplicates/conflicts, contract validity, data freshness — and any failure blocks the order on the spot and leaves a record. Double orders and rogue orders are excluded by structure, not by care.
- **Stale data means no trading**: if market data has not updated within the set window, the system refuses to decide on old data. Missing a trade beats betting on a stale price.
- **The ledger trusts broker evidence only**: every fill is booked from the broker's own confirmation. A separate read-only reconciliation compares the ledger against broker records item by item; a mismatch raises an alarm and is never "fixed" automatically. The whole ledger can be rebuilt by replaying fill cash flows from scratch.
- **AI rule changes must pass shadow validation first**: every improvement the AI coach proposes is re-run over the data available before it was proposed — the total must improve, no quarter may get worse, and trade count may not collapse — before it is written back. This rule exists to block fake progress such as "trade less, lose less"; the demo report's 5 adoptions out of 45 proposals is its real output.
- **It runs itself**: the original follows the US market session automatically — signals, decisions, orders, bookkeeping, review — with no one watching a screen and clicking. The demo compresses that daily routine into one re-runnable command.
- **A dozen-plus strategies in parallel, each with a lifecycle**: the original runs more than a dozen strategies side by side (rule-based, AI and external-signal), new ones go straight into the paper account and are judged on real fills, and persistent laggards are retired. Evolution means retirement as well as tuning.

The original connects to a broker paper account and contains the live strategies and parameters, so — as is standard in this industry — its source is not public. To see how it operates, the demo's process and report are enough: the rules are the same set.

## Design Decisions

**Why buy options only, never sell them?**
A buyer can lose at most the premium paid — risk is capped. A seller's exposure is far larger. The live system's rule is buy-only, and this demo keeps that discipline.

**Why a trailing take-profit instead of a fixed one?**
Selling at a fixed +50% cuts big trend winners in half. Piece-by-piece ablation showed that dropping the fixed target, exiting only after a 35% pullback from the position's peak, and loosening the stop-loss to −60% as a pure floor lifted the four-year total from +$11,272 to +$24,425. A spot-price stop and a volatility filter were each tested on their own too; stacked on top of the trailing exit they conflicted, so they were left out — every part has to earn its place individually.

**Why must evolution pass shadow validation first?**
An improvement that sounds right in a review is not necessarily an improvement. It gets re-run first; if results get worse, it is vetoed. The validation also carries an anti-gaming clause: slash the budget until no contract is affordable and the P&L becomes zero, which looks like "no losses" — so adoption also requires the trade count not to collapse. Proposals the AI makes for itself face exactly the same gate. No privileges.

**Why is reconciliation read-only — reporting discrepancies instead of fixing them?**
Reconciliation exists to find where the ledger and the positions disagree and to surface it for a human to handle. If it quietly edited the ledger itself, the source of an error could never be traced. The live system adopted this rule after a design review; the demo keeps it unchanged.

## Honest Notes

**What is real:**

- The SPY options chains are real historical data: a public GitHub dataset (a mirror of the Dubach options dataset, MIT-licensed), full end-of-day chains. The repository ships a slimmed extract only — expiries 20–50 days out, strikes within ±8% of spot, two-sided quotes required — stored as `.csv.gz`, about 13 MB for the four years, decompressed on the fly at runtime. In numbers: **673,433 rows** of options data (232,356 in 2022 / 127,132 in 2023 / 152,454 in 2024 / 161,491 in 2025, covering 991 trading days); 1,254 rows of SPY daily bars (2021-12-08 to 2026-12-07); AI decisions based on point-in-time snapshots on 386 decision days.
- SPY daily bars come from Yahoo Finance; the underlying closes inside the options data match the daily bars on spot checks.
- Every figure in the report is produced by actually running the program, and is reported as it came out — losing years and failed evolution attempts are never edited away.

**What is a demo:**

- The AI strategy's decisions are replayed. During production, a real AI (Codex) judged point-in-time snapshots on each decision day (Mondays and Thursdays) — buy a call / buy a put / stay out, each with a one-line reason. Snapshots contain only data available that day. The decisions ship as files in this repository and are replayed at runtime, which is why no API key is needed. The snapshot format and a sample are documented in `data/ai_snapshots_说明.md`; the raw proposal records are in `data/rolling_q3.json`.
- The coach's evolution proposals work the same way: generated by the AI during production from each period's real scorecards, with proposals and validation outcomes archived in `data/rolling*.json` and re-checked at runtime.
- All four strategies are simplified teaching versions. They exist to demonstrate the workflow and the evolution mechanism, not to represent the live system's real strategies. Inputs the live system uses — GEX, options order flow — have no free, reproducible historical source, so they are out of scope for this demo.

## How This Maps to the Live System

Which part of the live system each step of this demo corresponds to, and where the rules came from: [docs/对应表.md](docs/对应表.md). How the authenticity claims can be checked: [docs/真实性说明.md](docs/真实性说明.md). Source material: [docs/证据页.md](docs/证据页.md). Common questions, answered in one place: [docs/问答备忘.md](docs/问答备忘.md).
