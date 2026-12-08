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

## What this is

Paper Desk is a **paper-only** desk for US stock options. Market data enters the strategy layer on one channel. **A, the rule strategy**, opens when its conditions fire. **B, the AI strategy**, decides on its own from prices and structure. Both paths go through **unified order entry** (same underlying: first arrival wins; the only path that writes Paper) into **position management**. **Rolling AI evolution** uses the snapshot from the decision moment and the outcome, including cases that never opened. After a person confirms and a shadow check passes, it writes back a new rule or tunes an existing one.

The running Paper desk follows this closed loop and builds against it. Live is off. It does not connect to a real account.

This repository open-sources a synthetic hard-check and Paper-ledger demo. Real strategies, market feeds, and broker wiring are not in this tree.

## System architecture

> This is the architecture the running Paper desk follows and builds against. This repository open-sources the synthetic hard-check and Paper-ledger demo from that loop.

```mermaid
flowchart LR
    MD["Market data in"] --> SL
    subgraph SL["Strategy layer"]
      direction TB
      A["A Rule strategy<br/>open when conditions fire"]
      B["B AI strategy<br/>decides from prices and structure"]
    end
    SL --> U["Unified order entry<br/>same underlying, first arrival wins<br/>only path that writes Paper"]
    U --> P["Position management<br/>take-profit, stop, and rule close"]
    P --> E["Rolling AI evolution<br/>decision-time snapshot, incl. no open<br/>confirm and shadow check, then write back"]
    E -.->|write-back add · tune| A
```

<p align="center">
  <img src="assets/framework.png" width="420" alt="Paper Desk system architecture">
</p>

One channel: market data into the strategy layer, then unified order entry, position management, and rolling AI evolution. The dashed line is the strategy write-back (add · tune). It takes effect after a person confirms it and a shadow check passes.

## What the code in this repo is

The code in this repository is the hard-check and write-to-Paper demo: a trade is proposed, it passes the checks, it is written to the book, and a later quote shows the profit or loss. The demo uses synthetic data and toy strategies. Real strategies, market feeds, and broker wiring are not in this repository.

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
2. One toy strategy proposes a trade: buy the call. Its worst loss is the price paid, 1.35. The second strategy abstains, as it always does.
3. Two checks run. One checks the data is complete. One checks the worst loss is a clear number. Then a final gate. All pass.
4. The trade is written to the book once, at 1.35.
5. The second quote marks it at 1.10. On paper, the trade is down. Nothing real was bought.

Run the tests with `python -m pytest`. There are 12. They check more than the happy path: a missing price, old data, a failed check, and the same trade sent twice.

There is also a static web page in `web/index.html`. Open it in a browser. It shows this demo as a page.

## The code, file by file

| File | What it does |
| --- | --- |
| `paper_desk/ingest.py` | Reads quotes. Rejects any quote with a missing field. |
| `paper_desk/proposals.py` | The two toy strategies. One proposes, one abstains. |
| `paper_desk/arms.py` | The two checks: one for complete data, one for a clear worst loss. |
| `paper_desk/risk.py` | The last gate before a trade is written. Any failed check means no. |
| `paper_desk/writer.py` | Writes an approved trade to the book. It refuses to write the same trade twice. |
| `paper_desk/ledger.py` | The book. Every event is kept, with its reason. |
| `paper_desk/accounting.py` | Paper profit and loss. A trade with no later quote stays unmarked. |
| `paper_desk/flow_data.py` | Loads the made-up sample file. Checks that it is labeled synthetic. |
| `paper_desk/demo.py` | Runs the demo above and prints the report. |
| `sample/synthetic_flow.json` | The made-up quotes used by the demo and the tests. |
| `tests/test_pipeline.py` | The 12 tests. |
| `assets/framework.png` | Diagram of the system architecture. |

## The safety rules

- **Paper only.** Every trade here is a paper trade. The code has no way to reach a real account.
- **When in doubt, stop.** Missing data, old data, or a failed check means nothing is recorded.
- **No invented prices.** If a quote has no price, the desk does not make one up.
- **Write once.** The same trade cannot enter the book twice.

## What this repository publishes

- **Public code:** a synthetic hard-check and Paper-ledger demo, with toy strategies.
- **Running system:** the closed loop in the diagram above. Paper only. Live is off. No real account.
- **Not in this repository:** real strategies and their settings, live market feeds, and broker wiring.

## What is not in this repo

- the real trading strategies and their settings;
- any live market data feed;
- any broker connection.

## License

MIT
