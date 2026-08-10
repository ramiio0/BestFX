import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const read = (file) => fs.readFileSync(path.join(root, file), "utf8");
const contract = read("contracts/BestFX.py");
const experience = read("src/components/benchmark-experience.tsx");
const landing = read("src/components/bestfx-landing.tsx");
const live = read("src/lib/live-contract.ts");
const spec = read("src/lib/domain-spec.ts");
const deployment = JSON.parse(read("deployment.json"));

test("the V2 contract surface is fully represented", () => {
  const publicNames = [...contract.matchAll(/@gl\.public\.(?:write|view)\s+def ([a-z0-9_]+)\(/g)].map((match) => match[1]);
  assert.equal(publicNames.length, 13);
  for (const name of publicNames) assert.match(spec, new RegExp(`["']${name}["']`));
  assert.ok(["deployed_verified_v2", "smoke_verified", "review_fixed_verified"].includes(deployment.status));
  assert.equal(deployment.sourceHash, "fa25f5108fc9292414a88adfae8592f58b5fcc74bad4342cc3ac59cae083d993");
  assert.match(deployment.contractAddress, /^0x[0-9a-fA-F]{40}$/);
});

test("review-requested safeguards are tracked in source", () => {
  assert.match(contract, /source_sha256/);
  assert.match(contract, /_commitment_hash/);
  assert.match(contract, /Fill units exceed the execution mandate/);
  assert.match(contract, /fund_rebate_pool/);
  assert.match(contract, /claim_rebate/);
  assert.match(contract, /reserved_rebates_units/);
  assert.match(contract, /quote is outside|Quote is outside/i);
});

test("the app is one complete English route", () => {
  const appRoot = path.join(root, "src", "app");
  const pages = [];
  const visit = (directory) => { for (const entry of fs.readdirSync(directory, { withFileTypes: true })) { const target = path.join(directory, entry.name); if (entry.isDirectory()) visit(target); else if (entry.name === "page.tsx") pages.push(target); } };
  visit(appRoot);
  assert.deepEqual(
    pages.map((page) => path.relative(appRoot, page)).sort(),
    [path.join("app", "page.tsx"), "page.tsx"],
  );
  assert.doesNotMatch(experience, /["'`]\/contract["'`]/);
  assert.doesNotMatch(experience, /\?mode=/);
  assert.match(experience, /className="[^"]*brand" href="(?:\.\.\/|\.\/|\/)"/);
  assert.doesNotMatch(experience, /aria-label="Primary navigation"/);
  assert.doesNotMatch(experience, /href=["'`]#/);
  assert.doesNotMatch(landing, /<nav/);
});

test("wallet, source reference, and finality are explicit", () => {
  assert.match(experience, /ConnectButton/);
  assert.ok((experience + "\n" + spec).includes("Finsyc financial benchmark system"));
  assert.match(live, /TransactionStatus\.FINALIZED/);
  assert.match(live, /MAJORITY_AGREE/);
  assert.match(live, /value/);
  assert.match(spec, /fund_rebate_pool/);
  assert.match(spec, /claim_rebate/);
  assert.doesNotMatch(`${experience}\n${live}`, new RegExp(["private" + "Key", "mne" + "monic", "seed" + "Phrase"].join("|")));
});
