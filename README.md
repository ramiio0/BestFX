# BestFX

BestFX proves execution quality against a sealed, multi-venue quote book instead of a favorable quote selected after the customer trade.

## Execution mandate

The supervisor publishes the desk policy, then a mandate fixes pair, side, quantity, and observation terms. Distinct venue operators occupy seats before contributing quotes, preventing one desk identity from manufacturing an entire market.

## Seal, reveal, settle

Each venue seals a commitment before revealing price and source. GenLayer excludes unsupported sources; the contract calculates the median benchmark, adverse slippage, and rebate units from the remaining reveals and the customer fill. AI never chooses the benchmark or performs the rebate arithmetic.

The contract has **11 public methods: 8 writes and 3 reads**. Its writes publish policy, open a mandate, occupy seats, seal and reveal quotes, record the fill, compute the band, and settle quality. Views return the quote book, settlement, and execution policy.

## Benchmark book

The public finance page at `/` leads into a compact execution book at `/app`. Venue seats, commitments, reveals, fill data, benchmark output, wallet status, and explorer evidence remain in one dense instrument. There is no decorative contract route, method selector, or hash-based workflow navigation.

## Control evidence

The current live check published the execution policy and read `PUBLISHED` from the deployed contract. Tests cover all eleven methods, distinct venue roles, reveal integrity, route policy, source-hash pinning, connected-wallet signing, and consensus finality.

To inspect locally:

```powershell
npm install
npm run typecheck
npm test
npm run test:studionet
npm run build
npm run dev
```

Open `http://localhost:4415/`.

## Verified statement

| Proof | Value |
| --- | --- |
| Studionet contract | `0x55cF16b642cd24651db1A7f62B2De058Ca6D2169` |
| Market-supervisor wallet | `0x349463f7Ff084442260102aFDec083DC61Ebe1B9` |
| Deployment transaction | `0xe64cd026a30c622c04638c7d1164b05dcff37e93cf8099101e2aa9e96fea1ad8` |
| Source hash | `5b2f6cd3908221fc4edcb473d6a405ff67113ac7df528018f005ee13998cd4a8` |
| Network | GenLayer Studionet, chain `61999` |
| Status | `smoke_verified` |
