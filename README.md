<p align="center">
  <img src="assets/logo.svg" width="80" alt="Paper Desk logo">
</p>

<h1 align="center">Paper Desk</h1>

<p align="center"><b>English</b> | <a href="README.zh-CN.md">中文</a></p>

<p align="center">
  <img src="https://img.shields.io/badge/python-3.11%2B-3776AB?logo=python&logoColor=white" alt="Python 3.11+">
  <img src="https://img.shields.io/badge/license-MIT-green" alt="License: MIT">
  <img src="https://img.shields.io/badge/tests-12%20passing-brightgreen" alt="Tests: 12 passing">
</p>

<p align="center"><b>A small practice trading desk for US options: strategies suggest a trade, two checkers must both agree, and only then is the trade written into a paper record.</b></p>

Paper Desk is paper-only. It has no connection to a broker and never places a real order. The demo runs on a small sample file of made-up data, clearly labeled synthetic, and needs no network.

## Screenshots

**Web page** (`web/index.html`)

![Paper Desk web page](assets/screenshot.png)

**Demo in the terminal** (`python -m paper_desk`)

![Demo output in the terminal](assets/terminal.png)

## What it does

- Reads option quotes from a small synthetic sample file.
- Lets sample strategies suggest a trade. A suggestion is not an order.
- Asks two checkers, Arm A and Arm B, to review each suggestion. Both must say yes.
- Writes an approved trade into a paper record, once.
- Compares the trade with a later quote to show a paper profit or loss.

## How it works

![Flow: data comes in, strategies suggest, two checkers approve, paper record, profit or loss](assets/flow.png)

```mermaid
flowchart LR
  A[1. Data comes in] --> B[2. Strategies suggest]
  B --> C[3. Two checkers approve]
  C --> D[4. Paper record]
  D --> E[5. Profit or loss]
```

1. **Data comes in.** The demo reads quotes from `sample/synthetic_flow.json`. If a quote is missing, it is skipped, not filled in.
2. **Strategies suggest.** Sample strategies look at the first quote and may suggest a trade.
3. **Two checkers approve.** Arm A and Arm B each check the suggestion. If either one says no, or a check cannot run, nothing is recorded.
4. **Paper record.** One recorder writes each approved trade into the paper book, and only once.
5. **Profit or loss.** The trade is compared with a later quote for the same option. If there is no later quote, the trade stays unmarked.

More detail: [docs/architecture.md](docs/architecture.md).

## Framework

| Folder / file | What it does |
| --- | --- |
| `paper_desk/` | The Python code: read data, suggest, check, record, compare |
| `sample/` | The synthetic sample data used by the demo |
| `web/` | A simple static page that explains the desk |
| `tests/` | 12 tests that check the steps above |
| `assets/` | Logo, flow chart and screenshots |
| `docs/` | A short walkthrough and a checklist for keeping private data out |

Flow Data, the data source this desk is built around, is a third-party dealer-GEX / unusual-flow API. This repository does not call it; the demo reads the local synthetic file instead.

## How to run it

```bash
python -m pip install -e ".[dev]"
python -m paper_desk
python -m pytest
```

You should see the output shown in the terminal picture above: one paper fill and one mark from a later synthetic quote.

## License

MIT. See [LICENSE](LICENSE).
