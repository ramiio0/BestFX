export type FieldType = "str" | "u256" | "bool";
export type FieldSpec = { name: string; label: string; type: FieldType };
export type WriteAction = { name: string; label: string; description: string; fields: readonly FieldSpec[]; valueField?: string };
export type ReadAction = { name: string; label: string; fields: readonly FieldSpec[] };

export const appSpec = {
  "brand": "BestFX",
  "kicker": "Independent execution quality",
  "headline": "Price the fill against the whole market.",
  "description": "Commit venue quotes before reveal, record the customer fill, and use GenLayer to compute a sourced benchmark band for defensible best-execution settlement.",
  "workspace": "Benchmark book",
  "workspaceCopy": "A clean execution desk for policy, sealed quotes, reveals, fills, benchmark computation, and quality settlement.",
  "primary": "Open benchmark book",
  "reference": "Finsyc financial benchmark system",
  "design": "quiet financial benchmark",
  "mediaType": "video",
  "media": "/reference/finsyc-flow.mp4",
  "mediaAlt": "Animated financial interface flow",
  "steps": [
    [
      "POLICY",
      "Publish the rules",
      "Set quote age and venue-count requirements."
    ],
    [
      "BOOK",
      "Reveal the market",
      "Seal venue commitments before their sourced reveal."
    ],
    [
      "BAND",
      "Settle execution",
      "Compare the customer fill to a validator-built band."
    ]
  ],
  "stats": [
    [
      "10",
      "execution writes"
    ],
    [
      "Commit",
      "then reveal"
    ],
    [
      "Sourced",
      "benchmark band"
    ]
  ]
} as const;

export const writeActions = [
  {
    "name": "publish_execution_policy",
    "label": "Publish policy",
    "description": "Set the desk's public execution standard.",
    "fields": [
      {
        "name": "policy_name",
        "label": "Policy name",
        "type": "str"
      },
      {
        "name": "source_url",
        "label": "Policy source URL",
        "type": "str"
      },
      {
        "name": "source_sha256",
        "label": "Policy source SHA-256",
        "type": "str"
      },
      {
        "name": "max_quote_age_seconds",
        "label": "Maximum quote age",
        "type": "u256"
      },
      {
        "name": "min_venues",
        "label": "Minimum venues",
        "type": "u256"
      }
    ]
  },
  {
    "name": "fund_rebate_pool",
    "label": "Fund rebate pool",
    "description": "Attach GEN that can be reserved and paid as execution-quality rebates.",
    "valueField": "attached_value",
    "fields": [
      {
        "name": "attached_value",
        "label": "Attached GEN wei",
        "type": "u256"
      }
    ]
  },
  {
    "name": "open_execution_mandate",
    "label": "Open mandate",
    "description": "Create a customer execution window.",
    "fields": [
      {
        "name": "mandate_id",
        "label": "Mandate ID",
        "type": "str"
      },
      {
        "name": "pair",
        "label": "Currency pair",
        "type": "str"
      },
      {
        "name": "side",
        "label": "Side: buy or sell",
        "type": "str"
      },
      {
        "name": "notional_units",
        "label": "Notional units",
        "type": "u256"
      },
      {
        "name": "tolerance_bps",
        "label": "Tolerance bps",
        "type": "u256"
      },
      {
        "name": "opened_at",
        "label": "Opened Unix time",
        "type": "u256"
      }
    ]
  },
  {
    "name": "occupy_venue_seat",
    "label": "Add venue",
    "description": "Reserve a venue seat in the quote book.",
    "fields": [
      {
        "name": "mandate_id",
        "label": "Mandate ID",
        "type": "str"
      },
      {
        "name": "venue_code",
        "label": "Venue code",
        "type": "str"
      }
    ]
  },
  {
    "name": "seal_venue_quote",
    "label": "Seal quote",
    "description": "Commit a venue quote before reveal.",
    "fields": [
      {
        "name": "mandate_id",
        "label": "Mandate ID",
        "type": "str"
      },
      {
        "name": "quote_id",
        "label": "Quote ID",
        "type": "str"
      },
      {
        "name": "commitment_ref",
        "label": "Commitment reference",
        "type": "str"
      }
    ]
  },
  {
    "name": "reveal_venue_quote",
    "label": "Reveal quote",
    "description": "Reveal price, liquidity, time, and public source.",
    "fields": [
      {
        "name": "mandate_id",
        "label": "Mandate ID",
        "type": "str"
      },
      {
        "name": "quote_id",
        "label": "Quote ID",
        "type": "str"
      },
      {
        "name": "commitment_echo",
        "label": "Commitment echo",
        "type": "str"
      },
      {
        "name": "price_micros",
        "label": "Price micros",
        "type": "u256"
      },
      {
        "name": "liquidity_units",
        "label": "Liquidity units",
        "type": "u256"
      },
      {
        "name": "observed_at",
        "label": "Observed Unix time",
        "type": "u256"
      },
      {
        "name": "source_url",
        "label": "Quote source URL",
        "type": "str"
      },
      {
        "name": "source_sha256",
        "label": "Quote source SHA-256",
        "type": "str"
      },
      {
        "name": "nonce",
        "label": "Reveal nonce",
        "type": "str"
      }
    ]
  },
  {
    "name": "record_customer_fill",
    "label": "Record fill",
    "description": "Attach the executed customer fill.",
    "fields": [
      {
        "name": "mandate_id",
        "label": "Mandate ID",
        "type": "str"
      },
      {
        "name": "fill_price_micros",
        "label": "Fill price micros",
        "type": "u256"
      },
      {
        "name": "fill_units",
        "label": "Fill units",
        "type": "u256"
      },
      {
        "name": "receipt_url",
        "label": "Receipt URL",
        "type": "str"
      },
      {
        "name": "receipt_sha256",
        "label": "Receipt SHA-256",
        "type": "str"
      }
    ]
  },
  {
    "name": "compute_benchmark_band",
    "label": "Compute benchmark",
    "description": "Ask validators to build the sourced market band.",
    "fields": [
      {
        "name": "mandate_id",
        "label": "Mandate ID",
        "type": "str"
      }
    ]
  },
  {
    "name": "settle_execution_quality",
    "label": "Settle quality",
    "description": "Finalize execution quality against the band.",
    "fields": [
      {
        "name": "mandate_id",
        "label": "Mandate ID",
        "type": "str"
      }
    ]
  },
  {
    "name": "claim_rebate",
    "label": "Claim rebate",
    "description": "Transfer the reserved rebate to the customer without clearing credit on failed payout.",
    "fields": [
      {
        "name": "mandate_id",
        "label": "Mandate ID",
        "type": "str"
      }
    ]
  }
] as const satisfies readonly WriteAction[];
export const readActions = [
  {
    "name": "read_quote_book",
    "label": "Quote book",
    "fields": [
      {
        "name": "mandate_id",
        "label": "Mandate ID",
        "type": "str"
      }
    ]
  },
  {
    "name": "read_execution_settlement",
    "label": "Execution settlement",
    "fields": [
      {
        "name": "mandate_id",
        "label": "Mandate ID",
        "type": "str"
      }
    ]
  },
  {
    "name": "read_execution_policy",
    "label": "Execution policy",
    "fields": []
  }
] as const satisfies readonly ReadAction[];
