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

This system uses AI to make trading decisions for US stock options. Most trading programs follow fixed rules. They buy at one number and sell at another. This one is different. An AI reads the data and makes a plan. It must write down its reasons. But one AI is not enough. A second AI looks at the same data on its own. It cannot see the first AI's answer. The plan passes only if both agree. Then the program runs hard checks. If any check fails, no order goes out. It uses a practice account only. The money is fake. It never places real orders. The real system runs in private. This public repo holds only a small demo of the hard-check step, with fake data and a toy strategy.

## How the real system works

```mermaid
flowchart LR
    A["1. Get data<br/>option prices, GEX maps, unusual trades, Discord signals"] --> B["2. An AI decides<br/>it reads the data and charts, makes a plan, gives reasons"]
    B --> C["3. A second AI reviews<br/>it judges the same data alone, without seeing the first answer; both must agree"]
    C --> D["4. Hard checks<br/>fresh data, full prices, worst loss, plan still valid"]
    D --> E["5. Order and log<br/>only then does the order go to the practice account; every trade is logged"]
    E --> F["6. Reconcile and review<br/>next day, match the log to the broker; stop if they differ; keep what works, drop what fails"]
```

## What the code in this repo is

The code demos step 4, the hard checks: a trade is proposed, it passes the checks, it goes into the book, and a later quote shows the profit or loss. The AI decision and the second AI's review are not in the demo.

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
- **AI decisions**: the demo has no AI in it, only program checks. In the real system, an AI makes the call, and a second AI reviews it on its own.

## What is not in this repo

- the real trading strategies and their settings;
- any live market data feed;
- any broker connection.

## License

MIT
