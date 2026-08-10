import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const deployment = JSON.parse(fs.readFileSync(path.join(root, "deployment.json"), "utf8"));

test("BestFX V2 schema is available on Studionet", async () => {
  const response = await fetch(deployment.rpcUrl, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ jsonrpc: "2.0", id: 1, method: "gen_getContractSchema", params: [deployment.contractAddress] }) });
  assert.equal(response.ok, true);
  const payload = await response.json();
  assert.equal(payload.error, undefined);
  const text = JSON.stringify(payload.result);
  assert.match(text, /publish_execution_policy/);
  assert.match(text, /fund_rebate_pool/);
  assert.match(text, /open_execution_mandate/);
  assert.match(text, /occupy_venue_seat/);
  assert.match(text, /seal_venue_quote/);
  assert.match(text, /reveal_venue_quote/);
  assert.match(text, /record_customer_fill/);
  assert.match(text, /compute_benchmark_band/);
  assert.match(text, /settle_execution_quality/);
  assert.match(text, /claim_rebate/);
  assert.match(text, /read_quote_book/);
  assert.match(text, /read_execution_settlement/);
  assert.match(text, /read_execution_policy/);
});
