# Paper Desk

Paper-only US options multi-family desk with fail-closed gates.

Paper Desk is a small quant-dev portfolio project: a paper book for US options, with a single writer and gates that fail closed. Strategy families may propose. Risk may reject. Nothing in this repository submits a live order, and nothing here is a performance record.

Flow Data is the desk's name for a third-party dealer-GEX / unusual-flow API. The code in this repo does not call that API. Demo mode reads a local synthetic sample instead.

## Architecture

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

1. **Ingest.** A snapshot is kept only when the quote and the feed readings are present. A gap stays a gap. The desk does not invent a price.
2. **Ledger.** Snapshots, family actions, arm views, decisions, paper fills, and accounting entries are appended.
3. **Proposals.** `debit_family` can suggest one defined-risk debit. `abstain_family` reviews and abstains. A proposal is not an order.
4. **Arms.** Arm A and Arm B each accept or reject. Both accepts are required.
5. **Risk.** Paper mode must be on, live mode must be off, the snapshot must be inside the freshness window, and the max loss must be defined. The default is reject.
6. **Paper writer.** One writer records a proposal id once.
7. **Accounting.** The fill stores the synthetic premium. A mark is copied from a later synthetic quote for the same contract. If there is no later quote, the fill stays unmarked.

The longer note is [docs/architecture.md](docs/architecture.md). Names are locked in [BRAND.md](BRAND.md).

## Demo mode

The bundled input is synthetic and labeled as such.

- File: `sample/synthetic_flow.json`
- `dataset` is `synthetic`
- Every snapshot `label` is `SYNTHETIC`
- The contract root `SYN` and the quotes are made up
- The file is not a live feed, not an account, and not a performance record

Demo mode clocks the run at the entry snapshot, so the sample does not go stale, and it does not open a network connection. The earliest snapshot is the entry. A later snapshot for the same contract is used only as a mark.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
python -m paper_desk
```

You should see `Dataset: SYNTHETIC SAMPLE`, one paper fill, and a mark taken from the second synthetic quote. Passing any other path still requires that file to be labeled synthetic:

```bash
python -m paper_desk sample/synthetic_flow.json
```

## Tests

The tests cover the synthetic sample, a missing ask, an unlabeled record, a non-synthetic file, a remote path, live mode, a stale snapshot, a missing arm, a missing max loss, a duplicate write, and an unmarked fill.

```bash
python -m pytest
```

## Walls

- **Paper only.** Fills are ledger events.
- **Live off.** There is no broker session and no order router. Asking ingest to leave demo mode raises an error.
- **Fail closed.** A missing field or a failed check means no paper fill.
- **No invented prices.** Arms, families, and accounting do not supply a number the file did not contain.

## Layout

```text
.
├── BRAND.md
├── LICENSE
├── README.md
├── assets/
│   └── logo.svg
├── docs/
│   ├── architecture.md
│   └── scrub-checklist.md
├── paper_desk/
├── pyproject.toml
├── sample/
│   └── synthetic_flow.json
├── tests/
│   └── test_pipeline.py
└── web/
    ├── index.html
    └── styles.css
```

The static page is `web/index.html`. The check before copying anything in from a private tree is [docs/scrub-checklist.md](docs/scrub-checklist.md).

## License

MIT. See [LICENSE](LICENSE).
