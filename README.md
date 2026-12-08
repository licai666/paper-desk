<p align="center">
  <img src="assets/logo.svg" width="72" alt="Paper Desk logo">
</p>

<h1 align="center">Paper Desk</h1>

<p align="center"><b>English</b> | <a href="README.zh-CN.md">中文</a></p>

<p align="center">
  <img src="https://img.shields.io/badge/python-3.11%2B-3776AB?logo=python&logoColor=white" alt="Python 3.11+">
  <img src="https://img.shields.io/badge/license-MIT-green" alt="License: MIT">
  <img src="https://img.shields.io/badge/tests-12%20passing-brightgreen" alt="Tests: 12 passing">
</p>

**Paper Desk is a practice trading desk for US options. It can record paper trades. It cannot place a real order.**

Software strategies suggest trades here. A suggestion is not an order. Two checkers must both say yes first. Only then is the trade written into a paper book, one time only. Later quotes show the paper profit or loss.

There is no broker connection. There is no live data feed. The demo runs offline, on a small file of made-up quotes.

![The Paper Desk web page](assets/screenshot.png)

## How it works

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

## What is not in this repo

This repo is a skeleton. It shows the shape of a safe trading desk, with toy strategies and fake data. These parts stay private, on purpose:

- the real trading strategies and their settings;
- any live market data feed;
- any broker connection.

## Background

Paper Desk is the public skeleton of a larger paper-trading system that runs in private. The private system uses the same shape: propose, check twice, record once, settle on paper. Only the skeleton is public, so other people can read the safety design and run it.

## License

MIT
