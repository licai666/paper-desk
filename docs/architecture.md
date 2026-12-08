# How Paper Desk works

Paper Desk is a small practice trading desk for US options. It is paper-only: it has no connection to a broker and never places a real order. This page walks through the five steps in plain words.

![Flow: data comes in, strategies suggest, two checkers approve, paper record, profit or loss](../assets/flow.png)

```mermaid
flowchart LR
  A[1. Data comes in] --> B[2. Strategies suggest]
  B --> C[3. Two checkers approve]
  C --> D[4. Paper record]
  D --> E[5. Profit or loss]
```

## The five steps

1. **Data comes in.** The demo reads `sample/synthetic_flow.json`, a small file of made-up quotes labeled synthetic. Each entry has an option, a bid, an ask and the time it was seen. If something is missing, the entry is skipped and noted as a gap. Nothing is filled in or guessed.
2. **Strategies suggest.** Two sample strategies look at the first quote. `debit_family` may suggest buying one option at the ask. `abstain_family` always passes. A suggestion is only an idea, not an order.
3. **Two checkers approve.** Arm A checks that the quote is complete. Arm B checks that the most the trade can lose is known. Both must say yes. A "no", or a missing checker, stops the suggestion. The same step also confirms that the quote is recent and that paper mode is on.
4. **Paper record.** One recorder writes each approved trade into the paper book. If the same suggestion comes back, it is not written a second time. The paper book only adds new lines; earlier lines are not changed.
5. **Profit or loss.** The trade's price is the ask from the first quote. It is compared with a later quote for the same option. If there is no later quote, the trade stays unmarked.

## Where each step lives in the code

| Step | File | In one phrase |
| --- | --- | --- |
| 1. Data comes in | `paper_desk/flow_data.py`, `paper_desk/ingest.py` | Read the synthetic file and keep only complete entries |
| 2. Strategies suggest | `paper_desk/proposals.py` | Sample strategies suggest or pass |
| 3. Two checkers approve | `paper_desk/arms.py`, `paper_desk/risk.py` | Arm A and Arm B, plus the other yes/no checks |
| 4. Paper record | `paper_desk/writer.py`, `paper_desk/ledger.py` | One recorder, each trade written once |
| 5. Profit or loss | `paper_desk/accounting.py` | Compare with a later quote, or leave unmarked |
| Runs the demo | `paper_desk/demo.py` | Connects the five steps and prints the result |

## About the data

Flow Data, the data source this desk is built around, is a third-party dealer-GEX / unusual-flow API. This repository does not call it. The demo reads only the local synthetic file, and does not use the network.

The demo also sets its clock to the time of the first quote, so the sample never looks old and the result is the same every time you run it.

## What is not in this repository

No keys, no broker accounts, no account values, no positions, no private strategy rules, and no performance figures. The checklist used before adding anything is [scrub-checklist.md](scrub-checklist.md).
