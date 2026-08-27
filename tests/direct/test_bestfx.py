import hashlib
import json
from pathlib import Path


CONTRACT = str(Path(__file__).resolve().parents[2] / "contracts" / "BestFX.py")
GEN = 10**18
POLICY_NAME = "BestFX authenticated execution policy"
POLICY_URL = "https://evidence.test/policy/v3"
TIME_PREFIX = "https://evidence.test/time/"
FILL_PREFIX = "https://evidence.test/fills/"
VENUE_A_PREFIX = "https://evidence.test/venues/a/"
VENUE_B_PREFIX = "https://evidence.test/venues/b/"


def canonical(data: dict) -> str:
    return json.dumps(data, separators=(",", ":"), sort_keys=True)


def sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def addr(account) -> str:
    raw = account.as_bytes if hasattr(account, "as_bytes") else bytes(account)
    return "0x" + raw.hex()


def commitment(mandate_id, quote_id, venue_code, operator, price, liquidity, observed, url, digest, nonce):
    return sha256(
        canonical(
            {
                "liquidity_units": liquidity,
                "mandate_id": mandate_id,
                "nonce": nonce,
                "observed_at": observed,
                "operator": operator.lower(),
                "price_micros": price,
                "quote_id": quote_id,
                "source_sha256": digest,
                "source_url": url,
                "venue_code": venue_code,
            }
        )
    )


def deploy(direct_vm, direct_deploy, direct_alice):
    direct_vm.sender = direct_alice
    direct_vm.value = 0
    return direct_deploy(CONTRACT)


def configure(contract, direct_alice, direct_charlie):
    policy_body = canonical({"policy_name": POLICY_NAME, "version": 3})
    contract.publish_execution_policy(
        POLICY_NAME,
        POLICY_URL,
        sha256(policy_body),
        TIME_PREFIX,
        "BESTFX-CLOCK",
        FILL_PREFIX,
        addr(direct_alice),
        "BESTFX-EXECUTION",
        120,
        2,
        1_000_000,
        GEN,
    )
    contract.register_venue("VENUE-A", addr(direct_alice), "VENUE-A-PUBLISHER", VENUE_A_PREFIX)
    contract.register_venue("VENUE-B", addr(direct_charlie), "VENUE-B-PUBLISHER", VENUE_B_PREFIX)
    return policy_body


def records(customer: str, mandate_id="mandate-1", *, fill_units=100_000, fill_price=1_105_000):
    opened = canonical(
        {
            "authority_id": "BESTFX-CLOCK",
            "closes_at": 2_120,
            "mandate_id": mandate_id,
            "opened_at": 2_000,
            "record_type": "QUOTE_WINDOW_OPEN",
        }
    )
    closed = canonical(
        {
            "authority_id": "BESTFX-CLOCK",
            "closed_at": 2_060,
            "mandate_id": mandate_id,
            "record_type": "QUOTE_WINDOW_CLOSE",
        }
    )
    quote_a = canonical(
        {
            "liquidity_units": 100_000,
            "mandate_id": mandate_id,
            "observed_at": 2_030,
            "pair": "EUR/USD",
            "price_micros": 1_100_000,
            "publisher_id": "VENUE-A-PUBLISHER",
            "quote_id": "quote-a",
            "record_type": "VENUE_QUOTE",
            "venue_code": "VENUE-A",
        }
    )
    quote_b = canonical(
        {
            "liquidity_units": 100_000,
            "mandate_id": mandate_id,
            "observed_at": 2_032,
            "pair": "EUR/USD",
            "price_micros": 1_100_200,
            "publisher_id": "VENUE-B-PUBLISHER",
            "quote_id": "quote-b",
            "record_type": "VENUE_QUOTE",
            "venue_code": "VENUE-B",
        }
    )
    fill = canonical(
        {
            "authority_id": "BESTFX-EXECUTION",
            "customer": customer.lower(),
            "executed_at": 2_050,
            "fill_price_micros": fill_price,
            "fill_units": fill_units,
            "mandate_id": mandate_id,
            "pair": "EUR/USD",
            "receipt_id": "fill-1",
            "record_type": "FILL_RECEIPT",
            "side": "BUY",
        }
    )
    return opened, closed, quote_a, quote_b, fill


def mock_records(direct_vm, policy_body, opened, closed, quote_a, quote_b, fill):
    direct_vm.mock_web(r".*policy/v3.*", {"status": 200, "body": policy_body})
    direct_vm.mock_web(r".*time/open.*", {"status": 200, "body": opened})
    direct_vm.mock_web(r".*time/close.*", {"status": 200, "body": closed})
    direct_vm.mock_web(r".*venues/a/quote-a.*", {"status": 200, "body": quote_a})
    direct_vm.mock_web(r".*venues/b/quote-b.*", {"status": 200, "body": quote_b})
    direct_vm.mock_web(r".*fills/fill-1.*", {"status": 200, "body": fill})


def prepare_book(direct_vm, contract, supervisor, customer, venue_b, policy_body, *, fund=0):
    opened, closed, quote_a, quote_b, fill = records(addr(customer))
    mock_records(direct_vm, policy_body, opened, closed, quote_a, quote_b, fill)
    if fund:
        direct_vm.value = fund
        contract.fund_rebate_pool()
        direct_vm.value = 0
    with direct_vm.prank(customer):
        contract.open_execution_mandate("mandate-1", "EUR/USD", "BUY", 100_000, 10)
        contract.anchor_quote_window(
            "mandate-1", TIME_PREFIX + "open", sha256(opened)
        )
    urls = [VENUE_A_PREFIX + "quote-a", VENUE_B_PREFIX + "quote-b"]
    bodies = [quote_a, quote_b]
    operators = [supervisor, venue_b]
    venues = ["VENUE-A", "VENUE-B"]
    prices = [1_100_000, 1_100_200]
    observed = [2_030, 2_032]
    nonces = ["nonce-a", "nonce-b"]
    for i in range(2):
        quote_id = f"quote-{'a' if i == 0 else 'b'}"
        digest = sha256(bodies[i])
        sealed = commitment(
            "mandate-1", quote_id, venues[i], addr(operators[i]), prices[i], 100_000,
            observed[i], urls[i], digest, nonces[i]
        )
        with direct_vm.prank(operators[i]):
            contract.occupy_venue_seat("mandate-1", venues[i])
            contract.seal_venue_quote("mandate-1", quote_id, sealed)
    with direct_vm.prank(customer):
        contract.close_commitments(
            "mandate-1", TIME_PREFIX + "close", sha256(closed)
        )
    for i in range(2):
        quote_id = f"quote-{'a' if i == 0 else 'b'}"
        with direct_vm.prank(operators[i]):
            contract.reveal_venue_quote(
                "mandate-1", quote_id, prices[i], 100_000, observed[i],
                urls[i], sha256(bodies[i]), nonces[i]
            )
    contract.attest_fill_receipt(
        "fill-1", "mandate-1", addr(customer), 1_105_000, 100_000, 2_050,
        FILL_PREFIX + "fill-1", sha256(fill)
    )
    with direct_vm.prank(customer):
        contract.record_customer_fill("mandate-1", "fill-1")
    return opened, closed, quote_a, quote_b, fill


def capture_transfers(direct_vm):
    calls = []

    def hook(_vm, request):
        calls.append(request)
        return None

    direct_vm._gl_call_hook = hook
    return calls


def test_authenticated_full_lifecycle_and_atomic_rebate(
    direct_vm, direct_deploy, direct_alice, direct_bob, direct_charlie
):
    contract = deploy(direct_vm, direct_deploy, direct_alice)
    policy = configure(contract, direct_alice, direct_charlie)
    prepare_book(direct_vm, contract, direct_alice, direct_bob, direct_charlie, policy, fund=GEN)
    contract.compute_benchmark_band("mandate-1")
    with direct_vm.prank(direct_bob):
        contract.settle_execution_quality("mandate-1")
    result = contract.read_execution_settlement("mandate-1")
    assert result["benchmark"]["benchmark_micros"] == 1_100_100
    assert result["mandate"]["state"] == "REBATE_DUE"
    assert result["mandate"]["rebate_atto"] == 340_000_000_000_000
    assert result["rebate_credit_atto"] == 340_000_000_000_000

    def fail_transfer(_vm, _request):
        raise RuntimeError("simulated transfer failure")

    direct_vm._gl_call_hook = fail_transfer
    with direct_vm.prank(direct_bob):
        with direct_vm.expect_revert("simulated transfer failure"):
            contract.claim_rebate("mandate-1")
    assert contract.read_execution_settlement("mandate-1")["rebate_credit_atto"] == 340_000_000_000_000
    transfers = capture_transfers(direct_vm)
    with direct_vm.prank(direct_bob):
        contract.claim_rebate("mandate-1")
    paid = contract.read_execution_settlement("mandate-1")
    assert len(transfers) == 1
    assert paid["mandate"]["state"] == "REBATE_PAID"
    assert paid["accounting"]["rebate_pool_atto"] == GEN - 340_000_000_000_000
    assert paid["accounting"]["reserved_rebates_atto"] == 0


def test_unauthorized_venue_and_reveal_before_close_are_rejected(
    direct_vm, direct_deploy, direct_alice, direct_bob, direct_charlie
):
    contract = deploy(direct_vm, direct_deploy, direct_alice)
    policy = configure(contract, direct_alice, direct_charlie)
    opened, closed, quote_a, quote_b, fill = records(addr(direct_bob))
    mock_records(direct_vm, policy, opened, closed, quote_a, quote_b, fill)
    with direct_vm.prank(direct_bob):
        contract.open_execution_mandate("mandate-1", "EUR/USD", "BUY", 100_000, 10)
        contract.anchor_quote_window("mandate-1", TIME_PREFIX + "open", sha256(opened))
        with direct_vm.expect_revert("registered operator"):
            contract.occupy_venue_seat("mandate-1", "VENUE-A")
    digest = sha256(quote_a)
    sealed = commitment(
        "mandate-1", "quote-a", "VENUE-A", addr(direct_alice), 1_100_000,
        100_000, 2_030, VENUE_A_PREFIX + "quote-a", digest, "nonce-a"
    )
    with direct_vm.prank(direct_alice):
        contract.occupy_venue_seat("mandate-1", "VENUE-A")
        contract.seal_venue_quote("mandate-1", "quote-a", sealed)
        with direct_vm.expect_revert("closed commitment phase"):
            contract.reveal_venue_quote(
                "mandate-1", "quote-a", 1_100_000, 100_000, 2_030,
                VENUE_A_PREFIX + "quote-a", digest, "nonce-a"
            )
        with direct_vm.expect_revert("already sealed"):
            contract.seal_venue_quote("mandate-1", "quote-a2", "0" * 64)


def test_wrong_commitment_stale_quote_and_oversized_fill_are_rejected(
    direct_vm, direct_deploy, direct_alice, direct_bob, direct_charlie
):
    contract = deploy(direct_vm, direct_deploy, direct_alice)
    policy = configure(contract, direct_alice, direct_charlie)
    opened, closed, quote_a, quote_b, _ = records(addr(direct_bob))
    _, _, _, _, oversized_fill = records(addr(direct_bob), fill_units=100_001)
    mock_records(direct_vm, policy, opened, closed, quote_a, quote_b, oversized_fill)
    with direct_vm.prank(direct_bob):
        contract.open_execution_mandate("mandate-1", "EUR/USD", "BUY", 100_000, 10)
        contract.anchor_quote_window("mandate-1", TIME_PREFIX + "open", sha256(opened))
    for operator, venue, qid in [
        (direct_alice, "VENUE-A", "quote-a"),
        (direct_charlie, "VENUE-B", "quote-b"),
    ]:
        with direct_vm.prank(operator):
            contract.occupy_venue_seat("mandate-1", venue)
            contract.seal_venue_quote("mandate-1", qid, "0" * 64)
    with direct_vm.prank(direct_bob):
        contract.close_commitments("mandate-1", TIME_PREFIX + "close", sha256(closed))
    with direct_vm.prank(direct_alice):
        with direct_vm.expect_revert("sealed cryptographic commitment"):
            contract.reveal_venue_quote(
                "mandate-1", "quote-a", 1_100_001, 100_000, 2_030,
                VENUE_A_PREFIX + "quote-a", sha256(quote_a), "wrong"
            )
    with direct_vm.prank(direct_charlie):
        with direct_vm.expect_revert("sealed cryptographic commitment"):
            contract.reveal_venue_quote(
                "mandate-1", "quote-b", 1_100_200, 100_000, 2_061,
                VENUE_B_PREFIX + "quote-b", sha256(quote_b), "wrong"
            )
    with direct_vm.expect_revert("exceed the execution mandate"):
        contract.attest_fill_receipt(
            "fill-1", "mandate-1", addr(direct_bob), 1_105_000, 100_001, 2_050,
            FILL_PREFIX + "fill-1", sha256(oversized_fill)
        )


def test_queued_rebate_recovers_after_top_up_and_conserves_value(
    direct_vm, direct_deploy, direct_alice, direct_bob, direct_charlie
):
    contract = deploy(direct_vm, direct_deploy, direct_alice)
    policy = configure(contract, direct_alice, direct_charlie)
    prepare_book(direct_vm, contract, direct_alice, direct_bob, direct_charlie, policy)
    contract.compute_benchmark_band("mandate-1")
    with direct_vm.prank(direct_bob):
        contract.settle_execution_quality("mandate-1")
    queued = contract.read_execution_settlement("mandate-1")
    assert queued["mandate"]["state"] == "REBATE_QUEUED"
    assert queued["rebate_credit_atto"] == 0
    with direct_vm.expect_revert("still cannot reserve"):
        contract.activate_queued_rebate("mandate-1")
    amount = queued["mandate"]["rebate_atto"]
    direct_vm.value = amount
    contract.fund_rebate_pool()
    direct_vm.value = 0
    contract.activate_queued_rebate("mandate-1")
    due = contract.read_execution_settlement("mandate-1")
    assert due["rebate_credit_atto"] == amount
    assert due["accounting"]["rebate_pool_atto"] == amount
    assert due["accounting"]["reserved_rebates_atto"] == amount
    transfers = capture_transfers(direct_vm)
    with direct_vm.prank(direct_bob):
        contract.claim_rebate("mandate-1")
    paid = contract.read_execution_settlement("mandate-1")
    assert len(transfers) == 1
    assert paid["accounting"]["rebate_pool_atto"] == 0
    assert paid["accounting"]["reserved_rebates_atto"] == 0
