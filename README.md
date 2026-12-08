# Paper Desk

**A paper-trading desk for US options that cannot place a real order — built to show how automated strategies can be allowed to act without being allowed to act unsafely.**

Strategies may only *suggest* trades. Two independent checkers must both approve a suggestion. Only then is it written — exactly once — into a paper ledger, where its profit or loss is tracked against later quotes.

No broker connection. No live data. No real orders. The demo runs offline on a small file of made-up (synthetic) quotes.

## Why this exists

This is the public, runnable skeleton of a larger private paper-trading system. The point is not the strategies — the sample ones here are deliberately trivial. The point is the safety shape around them:

- **Fail closed.** Missing or incomplete data means "no trade", never "trade anyway".
- **Two keys, not one.** A proposal needs two independent approvals, each checking a different thing.
- **Write once.** An approved trade is recorded exactly once; replaying the same input cannot duplicate it.
- **Everything is auditable.** Every suggestion, approval, rejection and fill lands in the ledger with its reason.

## How it works

1. **Ingest** — quotes are read and checked for completeness. In the demo they come from `sample/synthetic_flow.json`; the field names mirror a dealer gamma-exposure (GEX) / unusual-flow feed.
2. **Propose** — sample strategy "families" look at a quote and either propose a trade or abstain. A proposal is not an order.
3. **Check** — Arm A verifies the data is complete and synthetic-only. Arm B verifies the trade's maximum loss is defined. Both must say yes.
4. **Risk gate** — a final check confirms the proposal still matches the quote it was based on.
5. **Write once** — the approved trade is written to the paper ledger a single time.
6. **Settle on paper** — a later quote is compared with the entry to show the paper profit or loss.

## Run it

Requires Python 3.11+. No third-party packages.

```bash
python -m paper_desk        # terminal demo on the synthetic sample
python -m pytest            # 12 tests
```

There is also a static web view in `web/index.html` — open it in a browser to see the desk's state presented as a page.

## What's inside

| File | What it does, in one line |
| --- | --- |
| `paper_desk/ingest.py` | Reads quotes, rejects incomplete ones |
| `paper_desk/proposals.py` | The sample strategies: propose or abstain |
| `paper_desk/arms.py` | The two checkers, Arm A and Arm B |
| `paper_desk/risk.py` | Final risk gate before anything is written |
| `paper_desk/ledger.py` | The paper record of everything that happened |
| `paper_desk/writer.py` | Writes an approved trade once, and only once |
| `paper_desk/accounting.py` | Paper profit/loss bookkeeping |
| `paper_desk/flow_data.py` | Loads the synthetic sample file |
| `paper_desk/demo.py` | Wires it all together for the terminal demo |
| `sample/synthetic_flow.json` | Made-up quotes used by the demo and tests |
| `tests/test_pipeline.py` | End-to-end tests of the whole pipeline |

## What is deliberately not here

- The real trading strategies and their parameters
- Any live market-data feed
- Any broker integration or code that could place an order

This repository is a framework and safety-pattern demonstration. The working system it is modeled on stays private.

## License

MIT
