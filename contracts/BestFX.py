# { "Depends": "py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6" }

from genlayer import *
from dataclasses import dataclass
import hashlib
import json


@gl.evm.contract_interface
class _Payee:
    class View:
        pass

    class Write:
        pass


@allow_storage
@dataclass
class ExecutionPolicy:
    policy_name: str
    policy_url: str
    policy_sha256: str
    trusted_time_prefix: str
    trusted_time_authority: str
    fill_source_prefix: str
    fill_authority: Address
    fill_authority_id: str
    max_window_seconds: u256
    min_venues: u256
    base_unit_scale: u256
    rebate_atto_per_base_unit: u256
    published: bool


@allow_storage
@dataclass
class VenueRegistryEntry:
    venue_code: str
    operator: Address
    publisher_id: str
    source_prefix: str
    active: bool


@allow_storage
@dataclass
class FXMandate:
    mandate_id: str
    customer: Address
    pair: str
    side: str
    notional_units: u256
    tolerance_bps: u256
    state: str
    opened_at: u256
    scheduled_close_at: u256
    commitments_closed_at: u256
    time_open_url: str
    time_open_sha256: str
    time_close_url: str
    time_close_sha256: str
    venue_count: u256
    commitment_count: u256
    reveal_count: u256
    fill_receipt_id: str
    fill_price_micros: u256
    fill_units: u256
    fill_executed_at: u256
    benchmark_micros: u256
    slippage_bps: u256
    rebate_atto: u256


@allow_storage
@dataclass
class VenueSeat:
    seat_key: str
    mandate_id: str
    venue_code: str
    operator: Address
    quote_id: str


@allow_storage
@dataclass
class QuoteEnvelope:
    quote_key: str
    mandate_id: str
    quote_id: str
    venue_code: str
    operator: Address
    commitment_sha256: str
    state: str
    price_micros: u256
    liquidity_units: u256
    observed_at: u256
    source_url: str
    source_sha256: str


@allow_storage
@dataclass
class FillReceipt:
    receipt_id: str
    mandate_id: str
    customer: Address
    fill_price_micros: u256
    fill_units: u256
    executed_at: u256
    source_url: str
    source_sha256: str
    used: bool


class BestFX(gl.Contract):
    supervisor: Address
    policy: ExecutionPolicy
    venues: TreeMap[str, VenueRegistryEntry]
    mandates: TreeMap[str, FXMandate]
    mandate_order: DynArray[str]
    venue_seats: TreeMap[str, VenueSeat]
    venue_at: TreeMap[str, str]
    operator_seated: TreeMap[str, bool]
    quotes: TreeMap[str, QuoteEnvelope]
    quote_at: TreeMap[str, str]
    fill_receipts: TreeMap[str, FillReceipt]
    used_evidence: TreeMap[str, bool]
    benchmark_reports: TreeMap[str, str]
    settlement_receipts: TreeMap[str, str]
    rebate_pool_atto: u256
    reserved_rebates_atto: u256
    rebate_credits_atto: TreeMap[str, u256]

    def __init__(self):
        self.supervisor = gl.message.sender_address
        self.policy = ExecutionPolicy(
            policy_name="",
            policy_url="",
            policy_sha256="",
            trusted_time_prefix="",
            trusted_time_authority="",
            fill_source_prefix="",
            fill_authority=gl.message.sender_address,
            fill_authority_id="",
            max_window_seconds=u256(0),
            min_venues=u256(0),
            base_unit_scale=u256(0),
            rebate_atto_per_base_unit=u256(0),
            published=False,
        )
        self.rebate_pool_atto = u256(0)
        self.reserved_rebates_atto = u256(0)

    def _actor(self) -> str:
        return str(gl.message.sender_address).lower()

    def _sha256_hex(self, text: str) -> str:
        return hashlib.sha256(text.encode("utf-8", "ignore")).hexdigest()

    def _clean_sha256(self, digest: str) -> str:
        value = digest.strip().lower()
        if len(value) != 64:
            raise gl.vm.UserError("SHA-256 digest must contain 64 hexadecimal characters")
        for ch in value:
            if ch not in "0123456789abcdef":
                raise gl.vm.UserError("SHA-256 digest must be hexadecimal")
        return value

    def _require_https_prefix(self, url: str, prefix: str, label: str) -> None:
        if not url.startswith("https://") or not prefix.startswith("https://"):
            raise gl.vm.UserError(label + " must use HTTPS")
        if not url.startswith(prefix):
            raise gl.vm.UserError(label + " is outside the registered authority source")

    def _fetch_verified_text(self, url: str, expected_sha256: str, label: str) -> str:
        if not url.startswith("https://"):
            raise gl.vm.UserError(label + " URL must use HTTPS")
        body = str(gl.nondet.web.render(url, mode="text"))
        if self._sha256_hex(body) != self._clean_sha256(expected_sha256):
            raise gl.vm.UserError(label + " SHA-256 mismatch")
        return body

    def _consensus_json(self, url: str, expected_sha256: str, label: str) -> dict:
        def produce():
            body = self._fetch_verified_text(url, expected_sha256, label)
            parsed = json.loads(body)
            if not isinstance(parsed, dict):
                raise gl.vm.UserError(label + " must be a JSON object")
            return parsed

        def compare(leader_result: gl.vm.Result) -> bool:
            if not isinstance(leader_result, gl.vm.Return):
                return False
            leader = leader_result.calldata
            follower = produce()
            if not isinstance(leader, dict):
                return False
            return json.dumps(leader, separators=(",", ":"), sort_keys=True) == json.dumps(
                follower, separators=(",", ":"), sort_keys=True
            )

        return gl.vm.run_nondet_unsafe(produce, compare)

    def _evidence_key(self, url: str, digest: str) -> str:
        return self._sha256_hex(url.strip() + "|" + self._clean_sha256(digest))

    def _consume_evidence(self, url: str, digest: str) -> None:
        key = self._evidence_key(url, digest)
        if self.used_evidence.get(key, False):
            raise gl.vm.UserError("Evidence record was already consumed")
        self.used_evidence[key] = True

    def _record_str(self, record: dict, key: str) -> str:
        return str(record.get(key, "")).strip()

    def _record_int(self, record: dict, key: str) -> int:
        value = record.get(key, -1)
        if isinstance(value, bool):
            return -1
        try:
            return int(value)
        except (TypeError, ValueError):
            return -1

    def _parse_address(self, value: str, label: str) -> Address:
        text = value.strip()
        if len(text) != 42 or not text.startswith("0x"):
            raise gl.vm.UserError(label + " must be a 20-byte 0x address")
        return Address(text)

    def _mandate(self, mandate_id: str) -> FXMandate:
        key = mandate_id.strip().lower()
        if key == "" or key not in self.mandates:
            raise gl.vm.UserError("Unknown execution mandate")
        return self.mandates[key]

    def _quote(self, mandate_id: str, quote_id: str) -> QuoteEnvelope:
        key = mandate_id.strip().lower() + "::" + quote_id.strip().lower()
        if key not in self.quotes:
            raise gl.vm.UserError("Unknown quote envelope")
        return self.quotes[key]

    def _venue(self, venue_code: str) -> VenueRegistryEntry:
        key = venue_code.strip().upper()
        if key not in self.venues or not self.venues[key].active:
            raise gl.vm.UserError("Venue is not active in the authenticated registry")
        return self.venues[key]

    def _commitment_hash(
        self,
        mandate_id: str,
        quote_id: str,
        venue_code: str,
        operator: str,
        price_micros: u256,
        liquidity_units: u256,
        observed_at: u256,
        source_url: str,
        source_sha256: str,
        nonce: str,
    ) -> str:
        payload = json.dumps(
            {
                "liquidity_units": int(liquidity_units),
                "mandate_id": mandate_id.strip().lower(),
                "nonce": nonce.strip(),
                "observed_at": int(observed_at),
                "operator": operator.lower(),
                "price_micros": int(price_micros),
                "quote_id": quote_id.strip().lower(),
                "source_sha256": self._clean_sha256(source_sha256),
                "source_url": source_url.strip(),
                "venue_code": venue_code.strip().upper(),
            },
            separators=(",", ":"),
            sort_keys=True,
        )
        return self._sha256_hex(payload)

    def _mandate_view(self, row: FXMandate) -> dict:
        return {
            "mandate_id": row.mandate_id,
            "customer": str(row.customer),
            "pair": row.pair,
            "side": row.side,
            "notional_units": int(row.notional_units),
            "tolerance_bps": int(row.tolerance_bps),
            "state": row.state,
            "opened_at": int(row.opened_at),
            "scheduled_close_at": int(row.scheduled_close_at),
            "commitments_closed_at": int(row.commitments_closed_at),
            "venue_count": int(row.venue_count),
            "commitment_count": int(row.commitment_count),
            "reveal_count": int(row.reveal_count),
            "fill_receipt_id": row.fill_receipt_id,
            "fill_price_micros": int(row.fill_price_micros),
            "fill_units": int(row.fill_units),
            "fill_executed_at": int(row.fill_executed_at),
            "benchmark_micros": int(row.benchmark_micros),
            "slippage_bps": int(row.slippage_bps),
            "rebate_atto": int(row.rebate_atto),
            "units": {
                "notional_and_fill": "base minor units",
                "price": "quote micros per base unit",
                "rebate_and_pool": "GEN atto (10^-18 GEN)",
            },
        }

    @gl.public.write
    def publish_execution_policy(
        self,
        policy_name: str,
        policy_url: str,
        policy_sha256: str,
        trusted_time_prefix: str,
        trusted_time_authority: str,
        fill_source_prefix: str,
        fill_authority: str,
        fill_authority_id: str,
        max_window_seconds: u256,
        min_venues: u256,
        base_unit_scale: u256,
        rebate_atto_per_base_unit: u256,
    ) -> None:
        if gl.message.sender_address != self.supervisor:
            raise gl.vm.UserError("Only the supervisor may publish the execution policy")
        if self.policy.published:
            raise gl.vm.UserError("Execution policy is immutable")
        name = policy_name.strip()
        clock_id = trusted_time_authority.strip()
        execution_id = fill_authority_id.strip()
        if len(name) < 5 or len(name) > 120:
            raise gl.vm.UserError("Policy name must contain 5 to 120 characters")
        self._require_https_prefix(policy_url, policy_url, "Policy URL")
        self._require_https_prefix(trusted_time_prefix, trusted_time_prefix, "Time source prefix")
        self._require_https_prefix(fill_source_prefix, fill_source_prefix, "Fill source prefix")
        if len(clock_id) < 3 or len(execution_id) < 3:
            raise gl.vm.UserError("Authority identifiers are required")
        if int(max_window_seconds) == 0 or int(min_venues) < 2:
            raise gl.vm.UserError("A positive window and at least two venues are required")
        if int(base_unit_scale) == 0 or int(rebate_atto_per_base_unit) == 0:
            raise gl.vm.UserError("Rebate unit conversion must be explicit and positive")
        self.policy = ExecutionPolicy(
            policy_name=name,
            policy_url=policy_url.strip(),
            policy_sha256=self._clean_sha256(policy_sha256),
            trusted_time_prefix=trusted_time_prefix.strip(),
            trusted_time_authority=clock_id,
            fill_source_prefix=fill_source_prefix.strip(),
            fill_authority=self._parse_address(fill_authority, "Fill authority"),
            fill_authority_id=execution_id,
            max_window_seconds=max_window_seconds,
            min_venues=min_venues,
            base_unit_scale=base_unit_scale,
            rebate_atto_per_base_unit=rebate_atto_per_base_unit,
            published=True,
        )

    @gl.public.write
    def register_venue(
        self,
        venue_code: str,
        operator: str,
        publisher_id: str,
        quote_source_prefix: str,
    ) -> None:
        if gl.message.sender_address != self.supervisor:
            raise gl.vm.UserError("Only the supervisor may register authenticated venues")
        code = venue_code.strip().upper()
        publisher = publisher_id.strip()
        if len(code) < 2 or len(code) > 20:
            raise gl.vm.UserError("Venue code is invalid")
        if len(publisher) < 3 or len(publisher) > 120:
            raise gl.vm.UserError("Venue publisher identity is invalid")
        self._require_https_prefix(quote_source_prefix, quote_source_prefix, "Venue source prefix")
        self.venues[code] = VenueRegistryEntry(
            venue_code=code,
            operator=self._parse_address(operator, "Venue operator"),
            publisher_id=publisher,
            source_prefix=quote_source_prefix.strip(),
            active=True,
        )

    @gl.public.write.payable
    def fund_rebate_pool(self) -> None:
        amount = int(gl.message.value)
        if amount <= 0:
            raise gl.vm.UserError("Attach GEN to fund the rebate pool")
        self.rebate_pool_atto = u256(int(self.rebate_pool_atto) + amount)

    @gl.public.write
    def open_execution_mandate(
        self,
        mandate_id: str,
        pair: str,
        side: str,
        notional_units: u256,
        tolerance_bps: u256,
    ) -> None:
        if not self.policy.published:
            raise gl.vm.UserError("Publish the execution policy first")
        key = mandate_id.strip().lower()
        currency_pair = pair.strip().upper()
        direction = side.strip().upper()
        if len(key) < 3 or len(key) > 64 or key in self.mandates:
            raise gl.vm.UserError("Mandate ID is invalid or already used")
        if len(currency_pair) != 7 or currency_pair[3] != "/":
            raise gl.vm.UserError("Currency pair must use AAA/BBB format")
        if direction not in ["BUY", "SELL"]:
            raise gl.vm.UserError("Side must be BUY or SELL")
        if int(notional_units) == 0 or int(tolerance_bps) > 5000:
            raise gl.vm.UserError("Notional and tolerance are outside policy")
        self.mandates[key] = FXMandate(
            mandate_id=key,
            customer=gl.message.sender_address,
            pair=currency_pair,
            side=direction,
            notional_units=notional_units,
            tolerance_bps=tolerance_bps,
            state="AWAITING_TRUSTED_WINDOW",
            opened_at=u256(0),
            scheduled_close_at=u256(0),
            commitments_closed_at=u256(0),
            time_open_url="",
            time_open_sha256="",
            time_close_url="",
            time_close_sha256="",
            venue_count=u256(0),
            commitment_count=u256(0),
            reveal_count=u256(0),
            fill_receipt_id="",
            fill_price_micros=u256(0),
            fill_units=u256(0),
            fill_executed_at=u256(0),
            benchmark_micros=u256(0),
            slippage_bps=u256(0),
            rebate_atto=u256(0),
        )
        self.mandate_order.append(key)

    @gl.public.write
    def anchor_quote_window(self, mandate_id: str, source_url: str, source_sha256: str) -> None:
        mandate = self._mandate(mandate_id)
        if mandate.customer != gl.message.sender_address or mandate.state != "AWAITING_TRUSTED_WINDOW":
            raise gl.vm.UserError("Only the customer may anchor an unopened mandate")
        self._require_https_prefix(source_url, self.policy.trusted_time_prefix, "Time evidence")
        record = self._consensus_json(source_url, source_sha256, "time-open evidence")
        opened_at = self._record_int(record, "opened_at")
        closes_at = self._record_int(record, "closes_at")
        if (
            self._record_str(record, "record_type") != "QUOTE_WINDOW_OPEN"
            or self._record_str(record, "authority_id") != self.policy.trusted_time_authority
            or self._record_str(record, "mandate_id").lower() != mandate.mandate_id
            or opened_at <= 0
            or closes_at <= opened_at
            or closes_at - opened_at > int(self.policy.max_window_seconds)
        ):
            raise gl.vm.UserError("Trusted time record does not authorize this quote window")
        self._consume_evidence(source_url, source_sha256)
        mandate.opened_at = u256(opened_at)
        mandate.scheduled_close_at = u256(closes_at)
        mandate.time_open_url = source_url.strip()
        mandate.time_open_sha256 = self._clean_sha256(source_sha256)
        mandate.state = "COMMITMENT_OPEN"
        self.mandates[mandate.mandate_id] = mandate

    @gl.public.write
    def occupy_venue_seat(self, mandate_id: str, venue_code: str) -> None:
        mandate = self._mandate(mandate_id)
        venue = self._venue(venue_code)
        actor_key = mandate.mandate_id + "::" + self._actor()
        seat_key = mandate.mandate_id + "::" + venue.venue_code
        if mandate.state != "COMMITMENT_OPEN":
            raise gl.vm.UserError("Venue enrollment is closed")
        if venue.operator != gl.message.sender_address:
            raise gl.vm.UserError("Caller is not the venue's registered operator")
        if seat_key in self.venue_seats:
            raise gl.vm.UserError("Venue already occupies a seat")
        if self.operator_seated.get(actor_key, False):
            raise gl.vm.UserError("One operator may occupy only one venue seat")
        self.venue_seats[seat_key] = VenueSeat(
            seat_key=seat_key,
            mandate_id=mandate.mandate_id,
            venue_code=venue.venue_code,
            operator=gl.message.sender_address,
            quote_id="",
        )
        self.venue_at[mandate.mandate_id + "::" + str(int(mandate.venue_count))] = venue.venue_code
        self.operator_seated[actor_key] = True
        mandate.venue_count += u256(1)
        self.mandates[mandate.mandate_id] = mandate

    @gl.public.write
    def seal_venue_quote(self, mandate_id: str, quote_id: str, commitment_sha256: str) -> None:
        mandate = self._mandate(mandate_id)
        quote = quote_id.strip().lower()
        commitment = self._clean_sha256(commitment_sha256)
        actor_key = mandate.mandate_id + "::" + self._actor()
        if mandate.state != "COMMITMENT_OPEN":
            raise gl.vm.UserError("Quote commitments are closed")
        if not self.operator_seated.get(actor_key, False):
            raise gl.vm.UserError("Operator does not hold an authenticated venue seat")
        if len(quote) < 3 or len(quote) > 64:
            raise gl.vm.UserError("Quote ID is invalid")
        quote_key = mandate.mandate_id + "::" + quote
        if quote_key in self.quotes:
            raise gl.vm.UserError("Quote ID is already used")
        venue_code = ""
        for slot in range(int(mandate.venue_count)):
            candidate = self.venue_at[mandate.mandate_id + "::" + str(slot)]
            seat = self.venue_seats[mandate.mandate_id + "::" + candidate]
            if seat.operator == gl.message.sender_address:
                if seat.quote_id != "":
                    raise gl.vm.UserError("This venue already sealed a quote")
                venue_code = candidate
                seat.quote_id = quote
                self.venue_seats[seat.seat_key] = seat
                break
        if venue_code == "":
            raise gl.vm.UserError("Venue seat could not be resolved")
        self.quotes[quote_key] = QuoteEnvelope(
            quote_key=quote_key,
            mandate_id=mandate.mandate_id,
            quote_id=quote,
            venue_code=venue_code,
            operator=gl.message.sender_address,
            commitment_sha256=commitment,
            state="SEALED",
            price_micros=u256(0),
            liquidity_units=u256(0),
            observed_at=u256(0),
            source_url="",
            source_sha256="",
        )
        mandate.commitment_count += u256(1)
        self.mandates[mandate.mandate_id] = mandate

    @gl.public.write
    def close_commitments(self, mandate_id: str, source_url: str, source_sha256: str) -> None:
        mandate = self._mandate(mandate_id)
        if mandate.customer != gl.message.sender_address or mandate.state != "COMMITMENT_OPEN":
            raise gl.vm.UserError("Only the customer may close an open commitment book")
        if int(mandate.commitment_count) < int(self.policy.min_venues):
            raise gl.vm.UserError("Not enough authenticated venues committed quotes")
        self._require_https_prefix(source_url, self.policy.trusted_time_prefix, "Time evidence")
        record = self._consensus_json(source_url, source_sha256, "time-close evidence")
        closed_at = self._record_int(record, "closed_at")
        if (
            self._record_str(record, "record_type") != "QUOTE_WINDOW_CLOSE"
            or self._record_str(record, "authority_id") != self.policy.trusted_time_authority
            or self._record_str(record, "mandate_id").lower() != mandate.mandate_id
            or closed_at < int(mandate.opened_at)
            or closed_at > int(mandate.scheduled_close_at)
        ):
            raise gl.vm.UserError("Trusted time record does not close this commitment book")
        self._consume_evidence(source_url, source_sha256)
        mandate.commitments_closed_at = u256(closed_at)
        mandate.time_close_url = source_url.strip()
        mandate.time_close_sha256 = self._clean_sha256(source_sha256)
        mandate.state = "REVEAL_OPEN"
        self.mandates[mandate.mandate_id] = mandate

    @gl.public.write
    def reveal_venue_quote(
        self,
        mandate_id: str,
        quote_id: str,
        price_micros: u256,
        liquidity_units: u256,
        observed_at: u256,
        source_url: str,
        source_sha256: str,
        nonce: str,
    ) -> None:
        mandate = self._mandate(mandate_id)
        quote = self._quote(mandate.mandate_id, quote_id)
        if mandate.state != "REVEAL_OPEN":
            raise gl.vm.UserError("Reveals require a closed commitment phase")
        if quote.operator != gl.message.sender_address or quote.state != "SEALED":
            raise gl.vm.UserError("Only the seated operator may reveal this quote")
        venue = self._venue(quote.venue_code)
        self._require_https_prefix(source_url, venue.source_prefix, "Quote evidence")
        source_digest = self._clean_sha256(source_sha256)
        expected = self._commitment_hash(
            mandate.mandate_id,
            quote.quote_id,
            quote.venue_code,
            str(quote.operator),
            price_micros,
            liquidity_units,
            observed_at,
            source_url,
            source_digest,
            nonce,
        )
        if expected != quote.commitment_sha256:
            raise gl.vm.UserError("Reveal fields do not match the sealed cryptographic commitment")
        if int(price_micros) == 0 or int(liquidity_units) < int(mandate.notional_units):
            raise gl.vm.UserError("Quote price or executable liquidity is insufficient")
        if int(observed_at) < int(mandate.opened_at) or int(observed_at) > int(mandate.commitments_closed_at):
            raise gl.vm.UserError("Quote observation is outside the trusted quote window")
        quote.price_micros = price_micros
        quote.liquidity_units = liquidity_units
        quote.observed_at = observed_at
        quote.source_url = source_url.strip()
        quote.source_sha256 = source_digest
        quote.state = "REVEALED"
        self.quotes[quote.quote_key] = quote
        self.quote_at[mandate.mandate_id + "::" + str(int(mandate.reveal_count))] = quote.quote_id
        mandate.reveal_count += u256(1)
        self.mandates[mandate.mandate_id] = mandate

    @gl.public.write
    def attest_fill_receipt(
        self,
        receipt_id: str,
        mandate_id: str,
        customer: str,
        fill_price_micros: u256,
        fill_units: u256,
        executed_at: u256,
        source_url: str,
        source_sha256: str,
    ) -> None:
        if gl.message.sender_address != self.policy.fill_authority:
            raise gl.vm.UserError("Only the registered execution authority may attest fills")
        mandate = self._mandate(mandate_id)
        receipt = receipt_id.strip().lower()
        if receipt == "" or receipt in self.fill_receipts:
            raise gl.vm.UserError("Fill receipt ID is invalid or already attested")
        customer_address = self._parse_address(customer, "Fill customer")
        if customer_address != mandate.customer:
            raise gl.vm.UserError("Fill receipt customer does not match the mandate")
        self._require_https_prefix(source_url, self.policy.fill_source_prefix, "Fill evidence")
        record = self._consensus_json(source_url, source_sha256, "fill receipt evidence")
        if (
            self._record_str(record, "record_type") != "FILL_RECEIPT"
            or self._record_str(record, "authority_id") != self.policy.fill_authority_id
            or self._record_str(record, "receipt_id").lower() != receipt
            or self._record_str(record, "mandate_id").lower() != mandate.mandate_id
            or self._record_str(record, "customer").lower() != str(customer_address).lower()
            or self._record_str(record, "pair").upper() != mandate.pair
            or self._record_str(record, "side").upper() != mandate.side
            or self._record_int(record, "fill_price_micros") != int(fill_price_micros)
            or self._record_int(record, "fill_units") != int(fill_units)
            or self._record_int(record, "executed_at") != int(executed_at)
        ):
            raise gl.vm.UserError("Authenticated fill record does not match the attestation")
        if int(fill_price_micros) == 0 or int(fill_units) == 0:
            raise gl.vm.UserError("Fill price and units must be positive")
        if int(fill_units) > int(mandate.notional_units):
            raise gl.vm.UserError("Fill units exceed the execution mandate")
        if int(executed_at) < int(mandate.opened_at) or int(executed_at) > int(mandate.scheduled_close_at):
            raise gl.vm.UserError("Fill execution is outside the trusted mandate window")
        self._consume_evidence(source_url, source_sha256)
        self.fill_receipts[receipt] = FillReceipt(
            receipt_id=receipt,
            mandate_id=mandate.mandate_id,
            customer=customer_address,
            fill_price_micros=fill_price_micros,
            fill_units=fill_units,
            executed_at=executed_at,
            source_url=source_url.strip(),
            source_sha256=self._clean_sha256(source_sha256),
            used=False,
        )

    @gl.public.write
    def record_customer_fill(self, mandate_id: str, receipt_id: str) -> None:
        mandate = self._mandate(mandate_id)
        receipt_key = receipt_id.strip().lower()
        if mandate.customer != gl.message.sender_address or mandate.state != "REVEAL_OPEN":
            raise gl.vm.UserError("Only the customer may record a fill after reveals open")
        if int(mandate.reveal_count) < int(self.policy.min_venues):
            raise gl.vm.UserError("Not enough authenticated venues revealed quotes")
        if receipt_key not in self.fill_receipts:
            raise gl.vm.UserError("Fill must be pre-attested by the execution authority")
        receipt = self.fill_receipts[receipt_key]
        if receipt.used or receipt.mandate_id != mandate.mandate_id or receipt.customer != mandate.customer:
            raise gl.vm.UserError("Fill receipt is used or bound to another mandate")
        receipt.used = True
        self.fill_receipts[receipt_key] = receipt
        mandate.fill_receipt_id = receipt.receipt_id
        mandate.fill_price_micros = receipt.fill_price_micros
        mandate.fill_units = receipt.fill_units
        mandate.fill_executed_at = receipt.executed_at
        mandate.state = "SOURCE_REVIEW"
        self.mandates[mandate.mandate_id] = mandate

    @gl.public.write
    def compute_benchmark_band(self, mandate_id: str) -> None:
        mandate = self._mandate(mandate_id)
        if mandate.state != "SOURCE_REVIEW":
            raise gl.vm.UserError("Mandate is not ready for authenticated source review")
        policy_record = self._consensus_json(
            self.policy.policy_url, self.policy.policy_sha256, "policy evidence"
        )
        if self._record_str(policy_record, "policy_name") != self.policy.policy_name:
            raise gl.vm.UserError("Published policy source does not match the on-chain policy")
        receipt = self.fill_receipts[mandate.fill_receipt_id]
        fill_record = self._consensus_json(
            receipt.source_url, receipt.source_sha256, "fill receipt evidence"
        )
        if (
            self._record_str(fill_record, "authority_id") != self.policy.fill_authority_id
            or self._record_int(fill_record, "fill_price_micros") != int(mandate.fill_price_micros)
            or self._record_int(fill_record, "fill_units") != int(mandate.fill_units)
        ):
            raise gl.vm.UserError("Fill evidence changed after authority attestation")
        prices = []
        accepted_quote_ids = []
        for slot in range(int(mandate.reveal_count)):
            quote_id = self.quote_at[mandate.mandate_id + "::" + str(slot)]
            quote = self._quote(mandate.mandate_id, quote_id)
            venue = self._venue(quote.venue_code)
            record = self._consensus_json(
                quote.source_url, quote.source_sha256, "venue quote evidence"
            )
            if (
                self._record_str(record, "record_type") != "VENUE_QUOTE"
                or self._record_str(record, "publisher_id") != venue.publisher_id
                or self._record_str(record, "mandate_id").lower() != mandate.mandate_id
                or self._record_str(record, "quote_id").lower() != quote.quote_id
                or self._record_str(record, "venue_code").upper() != quote.venue_code
                or self._record_str(record, "pair").upper() != mandate.pair
                or self._record_int(record, "price_micros") != int(quote.price_micros)
                or self._record_int(record, "liquidity_units") != int(quote.liquidity_units)
                or self._record_int(record, "observed_at") != int(quote.observed_at)
            ):
                raise gl.vm.UserError("Authenticated venue quote does not match its reveal")
            prices.append(int(quote.price_micros))
            accepted_quote_ids.append(quote.quote_id)
        if len(prices) < int(self.policy.min_venues):
            raise gl.vm.UserError("Too few authenticated venue quotes remain")
        prices.sort()
        middle = len(prices) // 2
        benchmark = (
            (prices[middle - 1] + prices[middle]) // 2
            if len(prices) % 2 == 0
            else prices[middle]
        )
        report = {
            "accepted_quote_ids": accepted_quote_ids,
            "benchmark_micros": benchmark,
            "high_micros": prices[len(prices) - 1],
            "low_micros": prices[0],
            "source_authentication": "registry-bound HTTPS records independently fetched by validators",
        }
        self.benchmark_reports[mandate.mandate_id] = json.dumps(
            report, separators=(",", ":"), sort_keys=True
        )
        mandate.benchmark_micros = u256(benchmark)
        mandate.state = "SETTLEMENT_READY"
        self.mandates[mandate.mandate_id] = mandate

    @gl.public.write
    def settle_execution_quality(self, mandate_id: str) -> None:
        mandate = self._mandate(mandate_id)
        if mandate.customer != gl.message.sender_address or mandate.state != "SETTLEMENT_READY":
            raise gl.vm.UserError("Only the customer may settle the measured execution")
        benchmark = int(mandate.benchmark_micros)
        fill = int(mandate.fill_price_micros)
        adverse = max(0, fill - benchmark) if mandate.side == "BUY" else max(0, benchmark - fill)
        slippage_bps = (adverse * 10000) // benchmark
        excess_bps = max(0, slippage_bps - int(mandate.tolerance_bps))
        numerator = (
            int(mandate.fill_units)
            * int(self.policy.rebate_atto_per_base_unit)
            * excess_bps
        )
        denominator = int(self.policy.base_unit_scale) * 10000
        rebate = numerator // denominator
        mandate.slippage_bps = u256(slippage_bps)
        mandate.rebate_atto = u256(rebate)
        if rebate > 0:
            available = int(self.rebate_pool_atto) - int(self.reserved_rebates_atto)
            if rebate > available:
                mandate.state = "REBATE_QUEUED"
            else:
                self.rebate_credits_atto[mandate.mandate_id] = u256(rebate)
                self.reserved_rebates_atto = u256(
                    int(self.reserved_rebates_atto) + rebate
                )
                mandate.state = "REBATE_DUE"
        else:
            mandate.state = "WITHIN_BAND"
        self.settlement_receipts[mandate.mandate_id] = json.dumps(
            {
                "benchmark_micros": benchmark,
                "excess_bps": excess_bps,
                "fill_price_micros": fill,
                "mandate_id": mandate.mandate_id,
                "rebate_atto": rebate,
                "rebate_formula": "fill_units * rebate_atto_per_base_unit * excess_bps / (base_unit_scale * 10000)",
                "slippage_bps": slippage_bps,
                "tolerance_bps": int(mandate.tolerance_bps),
            },
            separators=(",", ":"),
            sort_keys=True,
        )
        self.mandates[mandate.mandate_id] = mandate

    @gl.public.write
    def activate_queued_rebate(self, mandate_id: str) -> None:
        mandate = self._mandate(mandate_id)
        if mandate.state != "REBATE_QUEUED":
            raise gl.vm.UserError("Mandate has no queued rebate")
        amount = int(mandate.rebate_atto)
        available = int(self.rebate_pool_atto) - int(self.reserved_rebates_atto)
        if amount <= 0 or amount > available:
            raise gl.vm.UserError("Rebate pool still cannot reserve this queued rebate")
        self.rebate_credits_atto[mandate.mandate_id] = u256(amount)
        self.reserved_rebates_atto = u256(int(self.reserved_rebates_atto) + amount)
        mandate.state = "REBATE_DUE"
        self.mandates[mandate.mandate_id] = mandate

    @gl.public.write
    def claim_rebate(self, mandate_id: str) -> None:
        mandate = self._mandate(mandate_id)
        if mandate.customer != gl.message.sender_address or mandate.state != "REBATE_DUE":
            raise gl.vm.UserError("Only the customer may claim a due rebate")
        amount = (
            int(self.rebate_credits_atto[mandate.mandate_id])
            if mandate.mandate_id in self.rebate_credits_atto
            else 0
        )
        if amount <= 0:
            raise gl.vm.UserError("No rebate credit is reserved")
        _Payee(mandate.customer).emit_transfer(value=u256(amount))
        self.rebate_credits_atto[mandate.mandate_id] = u256(0)
        self.reserved_rebates_atto = u256(int(self.reserved_rebates_atto) - amount)
        self.rebate_pool_atto = u256(int(self.rebate_pool_atto) - amount)
        mandate.state = "REBATE_PAID"
        self.mandates[mandate.mandate_id] = mandate

    @gl.public.view
    def read_quote_book(self, mandate_id: str) -> dict:
        mandate = self._mandate(mandate_id)
        quotes = []
        for slot in range(int(mandate.reveal_count)):
            quote_id = self.quote_at[mandate.mandate_id + "::" + str(slot)]
            quote = self._quote(mandate.mandate_id, quote_id)
            quotes.append(
                {
                    "liquidity_units": int(quote.liquidity_units),
                    "observed_at": int(quote.observed_at),
                    "price_micros": int(quote.price_micros),
                    "quote_id": quote.quote_id,
                    "source_sha256": quote.source_sha256,
                    "state": quote.state,
                    "venue_code": quote.venue_code,
                }
            )
        return {"mandate": self._mandate_view(mandate), "quotes": quotes}

    @gl.public.view
    def read_execution_settlement(self, mandate_id: str) -> dict:
        mandate = self._mandate(mandate_id)
        return {
            "accounting": {
                "available_rebate_atto": int(self.rebate_pool_atto)
                - int(self.reserved_rebates_atto),
                "rebate_pool_atto": int(self.rebate_pool_atto),
                "reserved_rebates_atto": int(self.reserved_rebates_atto),
            },
            "benchmark": json.loads(self.benchmark_reports[mandate.mandate_id])
            if mandate.mandate_id in self.benchmark_reports
            else None,
            "mandate": self._mandate_view(mandate),
            "rebate_credit_atto": int(self.rebate_credits_atto[mandate.mandate_id])
            if mandate.mandate_id in self.rebate_credits_atto
            else 0,
            "settlement": json.loads(self.settlement_receipts[mandate.mandate_id])
            if mandate.mandate_id in self.settlement_receipts
            else None,
        }

    @gl.public.view
    def read_execution_policy(self) -> dict:
        return {
            "base_unit_scale": int(self.policy.base_unit_scale),
            "fill_authority": str(self.policy.fill_authority),
            "fill_authority_id": self.policy.fill_authority_id,
            "mandate_count": len(self.mandate_order),
            "max_window_seconds": int(self.policy.max_window_seconds),
            "min_venues": int(self.policy.min_venues),
            "policy_name": self.policy.policy_name,
            "published": self.policy.published,
            "rebate_atto_per_base_unit": int(self.policy.rebate_atto_per_base_unit),
            "rebate_pool_atto": int(self.rebate_pool_atto),
            "reserved_rebates_atto": int(self.reserved_rebates_atto),
            "trusted_time_authority": self.policy.trusted_time_authority,
            "units": {
                "base_unit_scale": "minor units per one base currency unit",
                "price_micros": "quote currency micros per one base currency unit",
                "rebate_atto": "GEN atto, where 10^18 atto = 1 GEN",
            },
        }
