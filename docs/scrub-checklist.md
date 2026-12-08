# Scrub checklist

Run this before anything moves from a private working tree into `paper-desk`. The public tree is a scaffold. If an item below is present, do not commit it.

Retired product names, vendor names, and arm names are listed here by class. The literals themselves are not spelled in this repository. See [../BRAND.md](../BRAND.md) for the replacement.

## Secrets

- [ ] No `.env`, `.env.local`, or other environment files with values
- [ ] No private keys, certificates, or password databases (`*.pem`, `*.key`, `*.p12`, `*.kdbx`)
- [ ] No API keys, bearer tokens, or webhook URLs that embed a secret
- [ ] No chat-platform bot tokens or application credentials
- [ ] No `secrets/` or `credentials/` directories

## Accounts and personal data

- [ ] No broker account identifiers, including the form of a `U` followed by digits
- [ ] No statement exports, account-value snapshots, or open-book dumps
- [ ] No fill journals that identify a person or an account
- [ ] No personal chronicles, including diaries timestamped in CST
- [ ] No names, home cities, or other details that identify a private operator

## Paths and local state

- [ ] No absolute paths under a home directory, and no tilde path that points at a workstation
- [ ] No copy of a private live checkout
- [ ] No local runtime directories
- [ ] No `*.log` dumps, `*.pid` files, or local database files (`*.sqlite`, `*.db`)
- [ ] No screenshots of an account window or a logged-in terminal

## Names that must not ship

- [ ] No CJK marketing name for the structure-data vendor
- [ ] No one-word romanization of that vendor, and no `docs.` host on that romanization
- [ ] No English vendor name made by joining the words night and watch
- [ ] No legacy three-letter desk acronym, alone or followed by NEXT
- [ ] No package slug formed by that acronym, a hyphen, and `next`
- [ ] No legacy outbound identifier formed by joining `rewrite` and `sendhost` with a hyphen (the public name is `paper-dispatch`)
- [ ] No judgment-arm or model-product name other than Arm A and Arm B
- [ ] No product, adapter, or arm title other than Paper Desk, `paper-desk`, `paper_`, and Flow Data
- [ ] No non-Latin glyphs in `assets/logo.svg` or on the static page

## Narrative

- [ ] Copy stays paper-only. Live routing is described as off.
- [ ] No track record, no returns, and no invented account size
- [ ] No live quote and no account figure. Made-up demo quotes belong only in `sample/` and are labeled synthetic
- [ ] Flow Data is described only as a third-party dealer-GEX / unusual-flow API

## Files and directories to leave behind

- `.env` and `.env.*`
- `secrets/`, `credentials/`
- local runtime directories and `logs/`
- `chronicle/`, `chronicles/`, `diary/`, `diaries/`
- `statements/`, `fills-export/`, `book-export/`
- Broker statement files and local market-data caches
- Any archive of a private working tree

A clean public diff contains the scaffold, the synthetic demo, the tests, the brand note, this checklist, the logo, and the static page.
