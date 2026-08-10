import hashlib
import json
from pathlib import Path


CONTRACT = str(Path(__file__).resolve().parents[2] / "contracts" / "BestFX.py")
GEN = 10**18
POLICY_BODY = "BestFX policy: accept only authenticated contemporaneous venue quotes and verified fill receipts."
QUOTE_A_BODY = "Venue-A EUR/USD quote price_micros=1100000 liquidity_units=100000 observed_at=2030."
QUOTE_B_BODY = "Venue-B EUR/USD quote price_micros=1100200 liquidity_units=100000 observed_at=2032."
FILL_BODY = "Customer fill receipt EUR/USD BUY fill_price_micros=1105000 fill_units=100000 observed_at=2040."


def sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def commitment(mandate_id, quote_id, venue_code, operator, price, liquidity, observed, url, source_sha, nonce):
    payload = json.dumps(
        {
            "mandate_id": mandate_id.strip().lower(),
            "quote_id": quote_id.strip().lower(),
            "venue_code": venue_code.strip().upper(),
            "operator": operator.lower(),
            "price_micros": int(price),
            "liquidity_units": int(liquidity),
            "observed_at": int(observed),
            "source_url": url.strip(),
            "source_sha256": source_sha.lower(),
            "nonce": nonce.strip(),
        },
        separators=(",", ":"),
        sort_keys=True,
    )
    return sha256(payload)


def addr(account) -> str:
    raw = account.as_bytes if hasattr(account, "as_bytes") else bytes(account)
    return "0x" + raw.hex()


def deploy(direct_vm, direct_deploy, direct_alice):
    direct_vm.sender = direct_alice
    direct_vm.value = 0
    return direct_deploy(CONTRACT)


def publish_policy(contract):
    contract.publish_execution_policy(
        "Institutional benchmark policy",
        "https://example.org/fx-policy",
        sha256(POLICY_BODY),
        120,
        2,
    )


def open_mandate(direct_vm, contract, customer, mandate_id="mandate-1", opened_at=2000):
    with direct_vm.prank(customer):
        contract.open_execution_mandate(mandate_id, "EUR/USD", "BUY", 100000, 10, opened_at)


def seal_and_reveal(direct_vm, contract, operator, quote_id, venue, price, observed, body, nonce, mandate_id="mandate-1"):
    url = f"https://example.org/{quote_id}"
    digest = sha256(body)
    commit = commitment(mandate_id, quote_id, venue, addr(operator), price, 100000, observed, url, digest, nonce)
    with direct_vm.prank(operator):
        contract.occupy_venue_seat(mandate_id, venue)
        contract.seal_venue_quote(mandate_id, quote_id, commit)
        contract.reveal_venue_quote(
            mandate_id,
            quote_id,
            commit,
            price,
            100000,
            observed,
            url,
            digest,
            nonce,
        )
    return commit


def ready_for_benchmark(direct_vm, contract, customer, venue_a, venue_b):
    seal_and_reveal(direct_vm, contract, venue_a, "quote-a", "VENUE-A", 1100000, 2030, QUOTE_A_BODY, "nonce-a")
    seal_and_reveal(direct_vm, contract, venue_b, "quote-b", "VENUE-B", 1100200, 2032, QUOTE_B_BODY, "nonce-b")
    with direct_vm.prank(customer):
        contract.record_customer_fill(
            "mandate-1",
            1105000,
            100000,
            "https://example.org/fill-1",
            sha256(FILL_BODY),
        )


def mock_verified_evidence(direct_vm, *, fill_ok=True):
    direct_vm.mock_web(r".*fx-policy.*", {"status": 200, "body": POLICY_BODY})
    direct_vm.mock_web(r".*quote-a.*", {"status": 200, "body": QUOTE_A_BODY})
    direct_vm.mock_web(r".*quote-b.*", {"status": 200, "body": QUOTE_B_BODY})
    direct_vm.mock_web(r".*fill-1.*", {"status": 200, "body": FILL_BODY})
    direct_vm.mock_llm(
        r".*quote-source examiner.*",
        json.dumps(
            {
                "excluded_quote_ids": [],
                "fill_ok": fill_ok,
                "observation_class": "CLEAN" if fill_ok else "UNUSABLE",
                "reason": "All authenticated records support the quote window and fill.",
            }
        ),
    )


def capture_transfers(direct_vm):
    calls = []

    def hook(_vm, request):
        calls.append(request)
        return None

    direct_vm._gl_call_hook = hook
    return calls


def test_authenticated_quote_median_reserves_and_pays_rebate(
    direct_vm, direct_deploy, direct_alice, direct_bob, direct_charlie
):
    contract = deploy(direct_vm, direct_deploy, direct_alice)
    publish_policy(contract)
    direct_vm.value = GEN
    contract.fund_rebate_pool()
    direct_vm.value = 0
    open_mandate(direct_vm, contract, direct_bob)
    ready_for_benchmark(direct_vm, contract, direct_bob, direct_alice, direct_charlie)
    mock_verified_evidence(direct_vm)

    contract.compute_benchmark_band("mandate-1")
    with direct_vm.prank(direct_bob):
        contract.settle_execution_quality("mandate-1")

    result = contract.read_execution_settlement("mandate-1")
    assert result["benchmark"]["benchmark_micros"] == 1100100
    assert result["mandate"]["state"] == "REBATE_DUE"
    assert result["mandate"]["rebate_units"] == 340
    assert result["rebate_credit"] == 340
    assert result["accounting"]["rebate_pool_units"] == GEN
    assert result["accounting"]["reserved_rebates_units"] == 340

    def fail_transfer(_vm, _request):
        raise RuntimeError("simulated rebate transfer failure")

    direct_vm._gl_call_hook = fail_transfer
    with direct_vm.prank(direct_bob):
        with direct_vm.expect_revert("simulated rebate transfer failure"):
            contract.claim_rebate("mandate-1")
    assert contract.read_execution_settlement("mandate-1")["rebate_credit"] == 340

    transfers = capture_transfers(direct_vm)
    with direct_vm.prank(direct_bob):
        contract.claim_rebate("mandate-1")
    paid = contract.read_execution_settlement("mandate-1")
    assert len(transfers) == 1
    assert paid["mandate"]["state"] == "REBATE_PAID"
    assert paid["rebate_credit"] == 0
    assert paid["accounting"]["reserved_rebates_units"] == 0
    assert paid["accounting"]["rebate_pool_units"] == GEN - 340


def test_reveal_must_match_sealed_cryptographic_fields(
    direct_vm, direct_deploy, direct_alice, direct_bob
):
    contract = deploy(direct_vm, direct_deploy, direct_alice)
    publish_policy(contract)
    open_mandate(direct_vm, contract, direct_bob)
    with direct_vm.prank(direct_alice):
        contract.occupy_venue_seat("mandate-1", "VENUE-A")
        good = commitment("mandate-1", "quote-a", "VENUE-A", addr(direct_alice), 1100000, 100000, 2030, "https://example.org/quote-a", sha256(QUOTE_A_BODY), "nonce-a")
        contract.seal_venue_quote("mandate-1", "quote-a", good)
        with direct_vm.expect_revert("sealed cryptographic commitment"):
            contract.reveal_venue_quote(
                "mandate-1",
                "quote-a",
                good,
                1109999,
                100000,
                2030,
                "https://example.org/quote-a",
                sha256(QUOTE_A_BODY),
                "nonce-a",
            )


def test_duplicate_quotes_and_stale_window_are_rejected(
    direct_vm, direct_deploy, direct_alice, direct_bob
):
    contract = deploy(direct_vm, direct_deploy, direct_alice)
    publish_policy(contract)
    open_mandate(direct_vm, contract, direct_bob)
    with direct_vm.prank(direct_alice):
        contract.occupy_venue_seat("mandate-1", "VENUE-A")
        first = commitment("mandate-1", "quote-a", "VENUE-A", addr(direct_alice), 1100000, 100000, 2030, "https://example.org/quote-a", sha256(QUOTE_A_BODY), "nonce-a")
        second = commitment("mandate-1", "quote-a2", "VENUE-A", addr(direct_alice), 1100000, 100000, 2030, "https://example.org/quote-a", sha256(QUOTE_A_BODY), "nonce-b")
        contract.seal_venue_quote("mandate-1", "quote-a", first)
        with direct_vm.expect_revert("already sealed"):
            contract.seal_venue_quote("mandate-1", "quote-a2", second)

    open_mandate(direct_vm, contract, direct_bob, "mandate-stale", 2000)
    with direct_vm.prank(direct_alice):
        contract.occupy_venue_seat("mandate-stale", "VENUE-Z")
        stale = commitment("mandate-stale", "quote-z", "VENUE-Z", addr(direct_alice), 1100000, 100000, 2300, "https://example.org/quote-z", sha256(QUOTE_A_BODY), "nonce-z")
        contract.seal_venue_quote("mandate-stale", "quote-z", stale)
        with direct_vm.expect_revert("committed quote window"):
            contract.reveal_venue_quote(
                "mandate-stale",
                "quote-z",
                stale,
                1100000,
                100000,
                2300,
                "https://example.org/quote-z",
                sha256(QUOTE_A_BODY),
                "nonce-z",
            )


def test_oversized_fill_and_unverified_receipt_do_not_settle(
    direct_vm, direct_deploy, direct_alice, direct_bob, direct_charlie
):
    contract = deploy(direct_vm, direct_deploy, direct_alice)
    publish_policy(contract)
    open_mandate(direct_vm, contract, direct_bob, "mandate-oversized", 3000)
    seal_and_reveal(direct_vm, contract, direct_alice, "quote-c", "VENUE-C", 1100000, 3030, QUOTE_A_BODY, "nonce-c", "mandate-oversized")
    seal_and_reveal(direct_vm, contract, direct_charlie, "quote-d", "VENUE-D", 1100200, 3032, QUOTE_B_BODY, "nonce-d", "mandate-oversized")
    with direct_vm.prank(direct_bob):
        with direct_vm.expect_revert("exceed the execution mandate"):
            contract.record_customer_fill(
                "mandate-oversized",
                1105000,
                100001,
                "https://example.org/fill-1",
                sha256(FILL_BODY),
            )

    open_mandate(direct_vm, contract, direct_bob, "mandate-badhash", 4000)
    seal_and_reveal(direct_vm, contract, direct_alice, "quote-e", "VENUE-E", 1100000, 4030, QUOTE_A_BODY, "nonce-e", "mandate-badhash")
    seal_and_reveal(direct_vm, contract, direct_charlie, "quote-f", "VENUE-F", 1100200, 4032, QUOTE_B_BODY, "nonce-f", "mandate-badhash")
    with direct_vm.prank(direct_bob):
        contract.record_customer_fill(
            "mandate-badhash",
            1105000,
            100000,
            "https://example.org/fill-1",
            sha256(FILL_BODY),
        )
    direct_vm.mock_web(r".*fx-policy.*", {"status": 200, "body": POLICY_BODY})
    direct_vm.mock_web(r".*quote-e.*", {"status": 200, "body": QUOTE_A_BODY})
    direct_vm.mock_web(r".*quote-f.*", {"status": 200, "body": QUOTE_B_BODY})
    direct_vm.mock_web(r".*fill-1.*", {"status": 200, "body": "tampered receipt"})
    with direct_vm.expect_revert("fill receipt evidence SHA-256 mismatch"):
        contract.compute_benchmark_band("mandate-badhash")
