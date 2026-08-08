import json
from pathlib import Path


CONTRACT = str(Path(__file__).resolve().parents[2] / "contracts" / "BestFX.py")


def test_supported_quote_median_drives_rebate(
    direct_vm,
    direct_deploy,
    direct_alice,
    direct_bob,
    direct_charlie,
):
    direct_vm.sender = direct_alice
    contract = direct_deploy(CONTRACT)
    contract.publish_execution_policy(
        "Institutional benchmark policy",
        "https://example.org/fx-policy",
        120,
        2,
    )
    with direct_vm.prank(direct_bob):
        contract.open_execution_mandate(
            "mandate-1", "EUR/USD", "BUY", 100000, 10, 2000
        )
    contract.occupy_venue_seat("mandate-1", "VENUE-A")
    contract.seal_venue_quote("mandate-1", "quote-a", "commit-a-2027")
    contract.reveal_venue_quote(
        "mandate-1",
        "quote-a",
        "commit-a-2027",
        1100000,
        100000,
        2030,
        "https://example.org/quote-a",
    )
    with direct_vm.prank(direct_charlie):
        contract.occupy_venue_seat("mandate-1", "VENUE-B")
        contract.seal_venue_quote("mandate-1", "quote-b", "commit-b-2027")
        contract.reveal_venue_quote(
            "mandate-1",
            "quote-b",
            "commit-b-2027",
            1100200,
            100000,
            2032,
            "https://example.org/quote-b",
        )
    with direct_vm.prank(direct_bob):
        contract.record_customer_fill(
            "mandate-1",
            1105000,
            100000,
            "https://example.org/fill-1",
        )

    direct_vm.mock_web(
        r".*fx-policy.*",
        {"status": 200, "body": "Use independently supported contemporaneous quotes."},
    )
    direct_vm.mock_web(
        r".*quote-a.*",
        {"status": 200, "body": "EUR/USD 1.100000 size 100000 at 2030."},
    )
    direct_vm.mock_web(
        r".*quote-b.*",
        {"status": 200, "body": "EUR/USD 1.100200 size 100000 at 2032."},
    )
    direct_vm.mock_llm(
        r".*quote-source examiner.*",
        json.dumps(
            {
                "excluded_quote_ids": [],
                "observation_class": "CLEAN",
                "reason": "Both venue sources support their reveals.",
            }
        ),
    )
    contract.compute_benchmark_band("mandate-1")
    with direct_vm.prank(direct_bob):
        contract.settle_execution_quality("mandate-1")

    result = contract.read_execution_settlement("mandate-1")
    assert result["benchmark"]["benchmark_micros"] == 1100100
    assert result["mandate"]["state"] == "REBATE_DUE"
    assert result["mandate"]["rebate_units"] > 0


def test_commitment_echo_is_required(
    direct_vm,
    direct_deploy,
    direct_alice,
    direct_bob,
):
    import pytest

    direct_vm.sender = direct_alice
    contract = direct_deploy(CONTRACT)
    contract.publish_execution_policy(
        "Institutional benchmark policy",
        "https://example.org/fx-policy-2",
        60,
        2,
    )
    with direct_vm.prank(direct_bob):
        contract.open_execution_mandate(
            "mandate-2", "GBP/USD", "SELL", 20000, 15, 3000
        )
    contract.occupy_venue_seat("mandate-2", "VENUE-X")
    contract.seal_venue_quote("mandate-2", "quote-x", "sealed-reference")
    with pytest.raises(Exception):
        contract.reveal_venue_quote(
            "mandate-2",
            "quote-x",
            "wrong-reference",
            1250000,
            20000,
            3010,
            "https://example.org/quote-x",
        )
