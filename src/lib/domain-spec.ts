export type FieldType = "str" | "u256" | "bool";
export type FieldSpec = { name: string; label: string; type: FieldType };
export type WriteAction = { name: string; label: string; description: string; fields: readonly FieldSpec[]; valueField?: string };
export type ReadAction = { name: string; label: string; fields: readonly FieldSpec[] };

const s = (name: string, label: string): FieldSpec => ({ name, label, type: "str" });
const n = (name: string, label: string): FieldSpec => ({ name, label, type: "u256" });

export const appSpec = {
  brand: "BestFX",
  kicker: "Authenticated execution quality",
  headline: "Prove the fill against a closed venue book.",
  description: "Registered venues seal quotes, a trusted clock closes commitments, and validators independently fetch venue and fill records before GEN rebates are reserved or paid.",
  workspace: "Benchmark book",
  workspaceCopy: "A role-aware execution desk for venue registration, trusted time, sealed commitments, authenticated fills, deterministic benchmarks, and recoverable rebates.",
  primary: "Open benchmark book",
  reference: "Finsyc financial benchmark system",
  design: "quiet financial benchmark",
  mediaType: "video",
  media: "/reference/finsyc-flow.mp4",
  mediaAlt: "Animated financial interface flow",
  steps: [
    ["AUTH", "Register the sources", "Bind operators, publishers, time, and fill authority."],
    ["SEAL", "Close before reveal", "Every reveal opens only after the trusted close record."],
    ["PAY", "Reserve real GEN", "Rebates use explicit atto units and recover after top-up."],
  ],
  stats: [["15", "lifecycle writes"], ["Closed", "commit phase"], ["GEN atto", "rebate unit"]],
} as const;

export const writeActions = [
  {
    name: "publish_execution_policy", label: "Publish policy",
    description: "Pin policy, clock, fill authority, unit scale, and rebate conversion.",
    fields: [
      s("policy_name", "Policy name"), s("policy_url", "Policy URL"), s("policy_sha256", "Policy SHA-256"),
      s("trusted_time_prefix", "Trusted time URL prefix"), s("trusted_time_authority", "Clock authority ID"),
      s("fill_source_prefix", "Fill source URL prefix"), s("fill_authority", "Fill authority wallet"),
      s("fill_authority_id", "Fill authority ID"), n("max_window_seconds", "Maximum window seconds"),
      n("min_venues", "Minimum venues"), n("base_unit_scale", "Base minor units per unit"),
      n("rebate_atto_per_base_unit", "GEN atto per base unit"),
    ],
  },
  {
    name: "register_venue", label: "Register venue",
    description: "Supervisor binds a venue code to its operator, publisher, and evidence source.",
    fields: [s("venue_code", "Venue code"), s("operator", "Operator wallet"), s("publisher_id", "Publisher identity"), s("quote_source_prefix", "Quote source URL prefix")],
  },
  {
    name: "fund_rebate_pool", label: "Fund rebate pool",
    description: "Deposit real GEN used for reserved execution rebates.", valueField: "attached_value",
    fields: [n("attached_value", "Attached GEN atto")],
  },
  {
    name: "open_execution_mandate", label: "Open mandate",
    description: "Customer fixes pair, side, maximum units, and tolerance.",
    fields: [s("mandate_id", "Mandate ID"), s("pair", "Currency pair"), s("side", "BUY or SELL"), n("notional_units", "Maximum base minor units"), n("tolerance_bps", "Tolerance bps")],
  },
  {
    name: "anchor_quote_window", label: "Anchor quote window",
    description: "Fetch a trusted clock record instead of accepting a client timestamp.",
    fields: [s("mandate_id", "Mandate ID"), s("source_url", "Clock open record URL"), s("source_sha256", "Clock record SHA-256")],
  },
  {
    name: "occupy_venue_seat", label: "Join venue seat",
    description: "Only the operator registered for this venue can join.",
    fields: [s("mandate_id", "Mandate ID"), s("venue_code", "Venue code")],
  },
  {
    name: "seal_venue_quote", label: "Seal quote",
    description: "Commit the canonical SHA-256 of every later reveal field.",
    fields: [s("mandate_id", "Mandate ID"), s("quote_id", "Quote ID"), s("commitment_sha256", "Commitment SHA-256")],
  },
  {
    name: "close_commitments", label: "Close commitments",
    description: "Customer closes the book using a validator-fetched clock record.",
    fields: [s("mandate_id", "Mandate ID"), s("source_url", "Clock close record URL"), s("source_sha256", "Clock record SHA-256")],
  },
  {
    name: "reveal_venue_quote", label: "Reveal quote",
    description: "Reveal only after closure and only from the venue's registered source.",
    fields: [s("mandate_id", "Mandate ID"), s("quote_id", "Quote ID"), n("price_micros", "Quote micros per base unit"), n("liquidity_units", "Executable base minor units"), n("observed_at", "Trusted observation time"), s("source_url", "Venue quote record URL"), s("source_sha256", "Venue record SHA-256"), s("nonce", "Commitment nonce")],
  },
  {
    name: "attest_fill_receipt", label: "Attest fill receipt",
    description: "The registered execution authority independently binds the exact fill.",
    fields: [s("receipt_id", "Receipt ID"), s("mandate_id", "Mandate ID"), s("customer", "Customer wallet"), n("fill_price_micros", "Fill price micros"), n("fill_units", "Fill base minor units"), n("executed_at", "Execution time"), s("source_url", "Fill record URL"), s("source_sha256", "Fill record SHA-256")],
  },
  {
    name: "record_customer_fill", label: "Accept attested fill",
    description: "Customer selects an authority-attested receipt; values cannot be retyped.",
    fields: [s("mandate_id", "Mandate ID"), s("receipt_id", "Attested receipt ID")],
  },
  {
    name: "compute_benchmark_band", label: "Compute benchmark",
    description: "Validators re-fetch policy, fill, and every venue record before median calculation.",
    fields: [s("mandate_id", "Mandate ID")],
  },
  {
    name: "settle_execution_quality", label: "Settle quality",
    description: "Apply the explicit atto-denominated rebate formula and reserve funds if available.",
    fields: [s("mandate_id", "Mandate ID")],
  },
  {
    name: "activate_queued_rebate", label: "Activate queued rebate",
    description: "Reserve a previously queued rebate after the pool is topped up.",
    fields: [s("mandate_id", "Mandate ID")],
  },
  {
    name: "claim_rebate", label: "Claim rebate",
    description: "Transfer GEN before credit or pool accounting is cleared.",
    fields: [s("mandate_id", "Mandate ID")],
  },
] as const satisfies readonly WriteAction[];

export const readActions = [
  { name: "read_quote_book", label: "Quote book", fields: [s("mandate_id", "Mandate ID")] },
  { name: "read_execution_settlement", label: "Settlement", fields: [s("mandate_id", "Mandate ID")] },
  { name: "read_execution_policy", label: "Policy and units", fields: [] },
] as const satisfies readonly ReadAction[];
