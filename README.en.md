<p align="center">
  <img src="assets/logo.svg" width="72" alt="Paper Desk logo">
</p>

<h1 align="center">Paper Desk</h1>

<p align="center"><a href="README.md">简体中文</a> | <b>English</b> | <a href="README.zh-Hant.md">繁體中文</a></p>

<p align="center">
  <img src="https://img.shields.io/badge/python-3.11%2B-3776AB?logo=python&logoColor=white" alt="Python 3.11+">
  <img src="https://img.shields.io/badge/license-MIT-green" alt="License: MIT">
  <img src="https://img.shields.io/badge/tests-12%20passing-brightgreen" alt="Tests: 12 passing">
</p>

**Paper Desk is a practice trading desk for US options. It can record paper trades. It cannot place a real order.**

It is the public skeleton of a larger paper-trading system. That system runs in private and has more parts. See "How this maps to the real system" below. This repo keeps only the core stretch: a strategy suggests a trade, checks pass, the trade enters a paper book.

A suggestion is not an order. Two checkers must both say yes first. Only then is the trade written into the book, one time only. Later quotes show the paper profit or loss.

There is no broker connection. There is no live data feed. The demo runs offline, on a small file of made-up quotes.

![The Paper Desk web page](assets/screenshot.png)

## The demo's flow

This is the flow of the demo program in this repo. It is a short version, not the whole real system:

```mermaid
flowchart LR
    A["1. A quote comes in<br/>from a small made-up sample file"] --> B["2. A strategy suggests a trade<br/>a suggestion is not an order"]
    B --> C{"3. Checker A<br/>is the data complete?"}
    C -->|No| X["Nothing is recorded"]
    C -->|Yes| D{"4. Checker B<br/>is the worst loss clear?"}
    D -->|No| X
    D -->|Yes| E["5. The trade is written<br/>to the paper book, once"]
    E --> F["6. A later quote arrives<br/>paper profit or loss is marked"]
```

The idea is simple: no single program can act alone. Every step can stop the trade. A missing price is never guessed.

## Run the demo

You need Python 3.11 or newer. There are no packages to install.

```bash
git clone https://github.com/licai666/paper-desk.git
cd paper-desk
python -m paper_desk
```

The demo prints this:

```text
Paper Desk demo
Dataset: SYNTHETIC SAMPLE
File: synthetic_flow.json
Gaps: 0
Family debit_family: propose
Family abstain_family: abstain
Risk debit_family:syn-001: accept (all checks passed)
Paper fill debit_family:syn-001 SYN-20260619-C-100 limit 1.35 (SYNTHETIC)
Mark debit_family:syn-001: 1.10 from syn-002 (synthetic quote)
Live routing is off. No account figure is computed.
```

What just happened, in plain words:

1. The sample file holds two made-up quotes for one fake call option. Bid 1.20, ask 1.35. Fifteen minutes later: bid 1.10, ask 1.25.
2. One sample strategy proposes a trade: buy the call. Its worst loss is the price paid, 1.35. The second strategy abstains, as it always does.
3. Checker A confirms the data is complete. Checker B confirms the worst loss is a clear number. The risk gate passes.
4. The trade is written to the paper book once, at 1.35.
5. The second quote marks it at 1.10. On paper, the trade is down. Nothing real was bought.

Run the tests with `python -m pytest`. There are 12. They check the safety rules, not just the happy path: a missing price, old data, a checker saying no, and the same trade sent twice.

There is also a static web page in `web/index.html`. Open it in a browser. It shows the same desk as a page.

## The code, file by file

| File | What it does |
| --- | --- |
| `paper_desk/ingest.py` | Reads quotes. Rejects any quote with a missing field. |
| `paper_desk/proposals.py` | The two sample strategies. One proposes, one abstains. |
| `paper_desk/arms.py` | Checker A and Checker B. |
| `paper_desk/risk.py` | The last gate before a trade is written. Any failed check means no. |
| `paper_desk/writer.py` | Writes an approved trade. It refuses to write the same trade twice. |
| `paper_desk/ledger.py` | The paper book. Every event is kept, with its reason. |
| `paper_desk/accounting.py` | Paper profit and loss. A trade with no later quote stays unmarked. |
| `paper_desk/flow_data.py` | Loads the made-up sample file. Checks that it is labeled synthetic. |
| `paper_desk/demo.py` | Runs the demo above and prints the report. |
| `sample/synthetic_flow.json` | The made-up quotes used by the demo and the tests. |
| `tests/test_pipeline.py` | The 12 tests. |

## The safety rules

- **Paper only.** Every trade here is a paper trade. The code has no way to reach a broker.
- **When in doubt, stop.** Missing data, old data, or a failed check means nothing is recorded.
- **No invented prices.** If a quote has no price, the desk does not make one up.
- **Write once.** The same trade cannot enter the book twice.

## How this maps to the real system

First, how one trade moves through the real system. This is the shape only, no strategy details:

Market data, gamma exposure (GEX) heatmaps and outside signals are collected first. They are stored as snapshots, unchanged, each with its time. Four AI judges read the snapshots on their own. Each one checks how fresh every field is. Old data may not be used as if it were fresh. A judge ends with one of two outputs: a plan with trigger conditions, or a clear note that says "no update this round". When a plan triggers, the execution step asks for a fresh quote first. Then it sends the order to the paper account and waits for the fill receipt. A separate step watches open positions: take profit, stop loss, expiry. Every state change goes into the ledger as its own line. Old lines are never overwritten. The next day, the ledger is checked line by line against the broker's paper account records. If they do not match, the system stops and opens no new trades. A daily report goes out that night. Review results feed the strategy life cycle: a new strategy is tested on paper first, it may trade only after it passes, and it is retired when it runs badly.

The mapping:

| In this demo | In the real system |
| --- | --- |
| `ingest` reads a sample file | Collection: raw data from three sources (market data, broker API, signal tools) stored as snapshots |
| A sample strategy proposes | The judgment step: four AI judges plus a library of approved strategy versions; output is a conditional plan or an explicit no-update |
| Checker A, Checker B, the risk gate | Freshness checks inside judgment, plus several gates before execution (the demo shrinks these into three small checks) |
| The writer writes once | Execution: fresh quote, order sent, fill receipt awaited; one single order entry point, no duplicate orders |
| A later quote marks the profit or loss | Part of the ledger step (the real system also reconciles against broker records the next day) |
| (not in the demo) | Position management, next-day reconciliation, the daily report, review and evolution, strategy testing / promotion / retirement |

So this demo stands for one short stretch in the middle of the real system. Do not take it for the whole picture.

## What is not in this repo

This repo is a skeleton. The strategies are toys and the data is fake. These parts stay private, on purpose:

- the real trading strategies and their settings;
- any live market data feed;
- any broker connection.

## License

MIT
