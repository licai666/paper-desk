# Architecture

Paper Desk is a paper-only US options desk with fail-closed gates. This note describes the control flow at a high level: ingest, ledger, proposals, risk, a single paper writer, and accounting.

It is the design behind the demo in this repository. The runnable path is demo mode, and the only input shipped here is a synthetic sample. The tree has no host paths, no broker account identifiers, no account values, no chat tokens, and no runtime logs.

## Flow

```mermaid
flowchart TD
  feed[Flow Data adapter] --> ingest[Ingest]
  ingest --> ledger[Ledger]
  ledger --> families[Strategy families]
  families --> proposals[Proposals]
  proposals --> risk[Risk gates]
  armA[Arm A] --> risk
  armB[Arm B] --> risk
  risk -->|accept| writer[Paper writer]
  risk -->|reject| ledger
  writer --> ledger
  writer --> accounting[Accounting]
  accounting --> ledger
```

Risk calls the paper writer only when every gate accepts. Otherwise the ledger records a rejection and the writer is not called.

## Components

| Piece | Module | Role |
| --- | --- | --- |
| Ingest | `paper_desk.ingest` | Accept a stamped snapshot, or record a gap |
| Flow Data adapter | `paper_desk.flow_data` | Read a local synthetic file in demo mode |
| Ledger | `paper_desk.ledger` | Append-only system of record |
| Proposals | `paper_desk.proposals` | Family suggestions, not orders |
| Arms | `paper_desk.arms` | Arm A and Arm B |
| Risk | `paper_desk.risk` | Fail-closed gates |
| Paper writer | `paper_desk.writer` | The only writer of a paper fill |
| Accounting | `paper_desk.accounting` | Premium and marks |

### Ingest and Flow Data

Flow Data is a third-party dealer-GEX / unusual-flow API. In this repository the adapter is `paper_desk.flow_data`, and demo mode reads only a local file labeled synthetic. `paper_desk.ingest` keeps a snapshot only when the required fields are present, and it keeps the source and the observation time.

If the feed is silent, stale, or incomplete, ingest records a gap. Downstream stages treat a gap as a failed gate. They do not interpolate, reuse an older print, or accept a number proposed by an arm.

### Ledger

`paper_desk.ledger` appends events. The public event classes are:

- `snapshot`
- `proposal`
- `decision`
- `paper_fill`
- `accounting_entry`

Events are immutable. A correction is a new event that points at the earlier one. The ledger does not live in a personal notes file and it is not a broker statement.

### Proposals

A strategy family builds a proposal from one snapshot. The proposal names a defined-risk options structure, the snapshot it used, and a max-loss expression. Several families may propose. None of them open a session to a broker, and none of them write a fill.

The demo ships two sample families and no private strategy rules.

### Risk

`paper_desk.risk` is fail-closed. The default decision is reject. A proposal is eligible for the writer only when every gate below passes.

| Gate | Pass condition |
| --- | --- |
| Mode | Paper mode is explicitly on, and live mode is off |
| Freshness | The snapshot is inside the configured freshness window |
| Completeness | Required feed fields are present |
| Arms | Arm A and Arm B both accepted this proposal on this snapshot |
| Defined risk | The proposal states a max loss |
| Single write | The writer has not already recorded this proposal id |

There is no override that turns a rejection into a live order. An arm's rationale is stored with the decision. The rationale is not a price.

### Paper writer

`paper_desk.writer` is the only component that records a `paper_fill`. It keys the fill on the proposal id. Repeating an accepted proposal does not create a second fill.

The writer does not select a broker route. Live routing is not wired in this scaffold.

### Accounting

`paper_desk.accounting` records the premium from the fill. A mark is taken only from a later snapshot for the same contract. If that snapshot has no bid, the item stays unmarked. Accounting does not estimate one and does not produce an account figure.

## Judgment arms

Arm A and Arm B are the only judgment arms. Each one sees the same proposal and the same snapshot and returns its own accept or reject, plus a short rationale.

- Both accepts are required.
- One rejection, or a missing arm, fails closed.
- The arms do not write the ledger's fill events.
- The arms do not invent quotes.

The desk does not brand either arm with a model-vendor product name.

## Walls

- **Paper only.** The book is a paper ledger.
- **Live off.** The scaffold has no broker session and no order router. A later outbound formatter, `paper-dispatch`, is not part of this tree, and it must not be able to place a live order.
- **Fail closed.** Incomplete inputs reject.
- **No invented prices.** Missing numbers stay missing.

## Demo mode

`python -m paper_desk` runs the pipeline on `sample/synthetic_flow.json`. That file is labeled `synthetic`. Every record is labeled `SYNTHETIC`. The quotes are made up. Demo mode clocks the run at the entry snapshot so the sample stays reproducible, and it does not read a wall clock or a network.

The earliest complete snapshot is the entry. A later snapshot for the same contract is a mark only. Two sample families run: `debit_family` may propose, and `abstain_family` reviews and abstains. Arm A and Arm B are local checks in the demo. They are not external model calls.

## Absent on purpose

The public tree does not include:

- Credentials, API keys, or chat-platform tokens
- Broker account identifiers or statement exports
- Absolute paths under a home directory
- Local runtime directories or log dumps
- Personal chronicles or account-value history
- Performance tables or live-trading claims
- Vendor marketing names for Flow Data
- Private strategy rules. The demo ships two sample families only

Those items stay out of the repository. The check before any copy is [scrub-checklist.md](scrub-checklist.md). Names are locked in [../BRAND.md](../BRAND.md).
