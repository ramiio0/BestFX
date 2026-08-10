export const contractSurface = {
  layout: "quiet financial benchmark",
  composition: "benchmark-benchmark-book",
  reference: "Finsyc financial benchmark system",
  methods: [
  {
    "name": "publish_execution_policy",
    "readonly": false
  },
  {
    "name": "open_execution_mandate",
    "readonly": false
  },
  {
    "name": "occupy_venue_seat",
    "readonly": false
  },
  {
    "name": "seal_venue_quote",
    "readonly": false
  },
  {
    "name": "reveal_venue_quote",
    "readonly": false
  },
  {
    "name": "record_customer_fill",
    "readonly": false
  },
  {
    "name": "compute_benchmark_band",
    "readonly": false
  },
  {
    "name": "settle_execution_quality",
    "readonly": false
  },
  {
    "name": "read_quote_book",
    "readonly": true
  },
  {
    "name": "read_execution_settlement",
    "readonly": true
  },
  {
    "name": "read_execution_policy",
    "readonly": true
  }
]
} as const;
