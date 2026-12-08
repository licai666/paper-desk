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

This is a public demo of an auto-trading system for US stock options. The real system runs in private. It only uses a practice account with fake money. It never places real orders. It reads prices and trade signals. It follows its strategies. Then it opens a trade or skips. Before each trade, it runs safety checks. It writes down every trade. The next day, it checks its notes against the broker's notes. The code here shows only a small part. It uses fake data and a toy strategy.

## How the real system works

```mermaid
flowchart LR
    A["1. Get data<br/>option prices, GEX map, odd trades, signals from Discord"] --> B["2. Decide by strategy<br/>open a practice trade, or skip and say why"]
    B --> C["3. Safety checks<br/>check the data, the prices, the worst loss; then send the order"]
    C --> D["4. Log and reconcile<br/>log each trade; next day, check with the broker; stop if wrong"]
    D --> E["5. Review<br/>keep the strategies that work; drop the rest"]
```

## What the code in this repo is

The code demos one small stretch in the middle: a trade is proposed, it passes safety checks, it goes into the book, and a later quote shows the profit or loss.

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
3. Two checks run. One checks the data is complete. One checks the worst loss is a clear number. Then a final risk gate. All pass.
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

## The safety rules

- **Paper only.** Every trade here is a paper trade. The code has no way to reach a real account.
- **When in doubt, stop.** Missing data, old data, or a failed check means nothing is recorded.
- **No invented prices.** If a quote has no price, the desk does not make one up.
- **Write once.** The same trade cannot enter the book twice.

## How the demo differs from the real system

- **Data**: the demo uses fake data. The real system uses real prices and real signals.
- **Strategies**: the demo uses a toy strategy. The real strategies are not public.
- **Steps**: the demo is one small stretch in the middle. The real system also watches open positions and sends a daily report. The demo does not.

## What is not in this repo

- the real trading strategies and their settings;
- any live market data feed;
- any broker connection.

## License

MIT
