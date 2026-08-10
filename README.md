# BestFX

BestFX is a GenLayer execution-quality app for checking a customer FX fill against a sealed, multi-venue quote book. Instead of accepting a single favorable quote after the trade, the contract uses committed venue evidence, pinned source digests, and deterministic benchmark arithmetic.

Live app: https://ramiio0.github.io/BestFX/

## How It Works

The supervisor publishes the execution policy and funds the rebate pool. A mandate fixes the pair, side, quantity, and quote window. Venue operators occupy distinct seats, seal quote commitments, then reveal price, liquidity, timestamp, source URL, source digest, and nonce.

GenLayer validators fetch the pinned policy, quote sources, and fill receipt before settlement. The contract excludes invalid quotes, computes the median benchmark, measures adverse slippage, reserves eligible rebates, and lets the customer claim the reserved amount.

## Contract Surface

The contract exposes 13 public methods: 10 writes and 3 reads.

Writes cover policy publication, rebate funding, mandate opening, venue seating, quote sealing and reveal, fill recording, benchmark computation, settlement, and rebate claims. Reads expose the quote book, settlement, and policy state.

## Frontend

The app is a Next.js static export with two routes:

| Route | Purpose |
| --- | --- |
| `/` | Finance landing page and benchmark preview |
| `/app/` | Connected-wallet execution-quality workspace |

GitHub Pages builds with `GITHUB_PAGES=true`, exports to `out`, and serves the project under `/BestFX/`.

## Commands

```powershell
npm install --legacy-peer-deps
npm run typecheck
npm test
npm run build
npm run dev
```

Direct GenLayer contract tests are present and can be run where the Python test environment is available:

```powershell
npm run test:direct
```

## Deployment

| Field | Value |
| --- | --- |
| Network | GenLayer Studionet, chain `61999` |
| Contract | `0xAA4Af2CEd7DB73ADa561eB48098b3136438A3485` |
| Source hash | `fa25f5108fc9292414a88adfae8592f58b5fcc74bad4342cc3ac59cae083d993` |
| Status | Verified deployment |
