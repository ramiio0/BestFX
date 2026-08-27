# BestFX

BestFX is a GenLayer execution-quality desk for sealed multi-venue FX quote books. It proves which venues supplied the benchmark, whether the customer fill stayed inside its mandate, and how much GEN is owed when execution exceeds the agreed tolerance.

## Trust model

The supervisor registers each venue before it can participate. A venue record binds:

- a unique venue code;
- one operator wallet;
- an external publisher identity;
- an HTTPS source prefix controlled by that publisher.

The policy separately pins the trusted clock authority and execution-receipt authority. Validators independently fetch every clock, quote, fill, and policy record and require exact agreement on the fields that affect the benchmark or rebate.

## Execution lifecycle

1. The customer opens a mandate fixing pair, side, maximum fill units, and tolerance.
2. A fetched clock record anchors the opening and scheduled close in Unix seconds.
3. Distinct registered venue operators occupy seats and seal canonical SHA-256 commitments.
4. The customer closes commitments with a second trusted-time record. Reveals are impossible before this transition.
5. Each operator reveals the exact price, liquidity, time, URL, digest, and nonce committed earlier.
6. The execution authority attests the fill from its registered source; the customer references that receipt instead of retyping fill values.
7. Validators re-fetch all records. The contract calculates the median benchmark deterministically.
8. Settlement computes adverse slippage and either finishes within band or creates a GEN rebate.

## Units and value conservation

- `notional_units`, `fill_units`, and `liquidity_units`: base-currency minor units.
- `price_micros`: quote-currency micros per one base unit.
- `base_unit_scale`: minor units in one base-currency unit.
- `rebate_atto_per_base_unit`: GEN atto paid for one base unit at 100% excess.
- `rebate_atto`: native GEN atto, where `10^18 atto = 1 GEN`.

The exact formula is:

```text
rebate_atto = fill_units × rebate_atto_per_base_unit × excess_bps
              ÷ (base_unit_scale × 10,000)
```

Pool funds come from payable GEN deposits. If liquidity is insufficient, the rebate remains `REBATE_QUEUED`; after a top-up, `activate_queued_rebate` reserves it. `claim_rebate` transfers GEN before clearing either the customer credit or pool accounting, so a failed transfer stays retryable.

## Public contract surface

The contract exposes 15 writes and 3 views.

Writes cover policy publication, venue registration, pool funding, mandate creation, trusted-window anchoring, venue seating, sealing, commitment closure, revealing, fill attestation, fill selection, benchmark computation, settlement, queued-rebate activation, and rebate claim.

Views return the quote book, settlement/accounting record, and policy/unit definitions.

## Run locally

```powershell
npm install
npm run typecheck
npm test
npm run test:direct
npm run build
npm run dev
```

Open `http://localhost:4415/`. The browser write client uses the connected injected-wallet provider and waits for GenLayer finality.

## Validation

- GenVM lint: PASS
- Direct adversarial contract tests: 4/4 PASS
- Repository/source tests: 4/4 PASS
- TypeScript typecheck: PASS
- Frontend production build: PASS
- StudioNet lifecycle: 19/19 state-changing calls finalized with `MAJORITY_AGREE` and `SUCCESS`
- Final state: `REBATE_PAID`
- Final pool and reserved accounting: `0 / 0` after the transfer

The direct suite covers unauthorized venues, reveal-before-close, duplicate venue quotes, wrong commitment fields, stale observations, oversized fills, changed authority evidence, insufficient liquidity, queued recovery, failed transfers, and value conservation.

## StudioNet deployment

| Proof | Value |
| --- | --- |
| Contract | [`0x61957cd3bd3EA5335f270dee6e191775911aC00A`](https://explorer-studio.genlayer.com/address/0x61957cd3bd3EA5335f270dee6e191775911aC00A) |
| Contract source SHA-256 | `e2e2b96dcbf69d0ee7a33ea3bea4cf25e2c23a5d49dc455fb3baa678a652caf2` |
| Network | GenLayer StudioNet, chain `61999` |

Transaction-level lifecycle evidence is kept outside the repository.
