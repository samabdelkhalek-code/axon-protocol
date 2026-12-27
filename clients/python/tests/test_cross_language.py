"""
Sichert zu, dass der Python-Client denselben signierten Hash erzeugt wie Rust.

Derselbe Testvektor steht in axon-core/src/manifest.rs
(`cross_language_hash_vector`). Weichen beide Seiten voneinander ab, lehnt
axond jede Registrierung mit "Invalid manifest signature" ab — ein Fehler,
der sonst erst im Betrieb auffaellt.

Ausfuehren:
    pip install blake3 cryptography grpcio pytest
    pytest clients/python/tests/
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from axon_client.config import EMBEDDING_DIM, MAX_ENDPOINT_LENGTH, AgentConfig
from axon_client.manifest import content_hash

# Muss identisch zu EXPECTED in axon-core/src/manifest.rs sein.
RUST_HASH = "ec9ecf733e290f3d8b6dfce9b158d2925d653c3467712099b4f3b2ae720fcdfc"


def test_content_hash_matches_rust():
    digest = content_hash(
        agent_id=bytes([7] * 32),
        pub_key=bytes([9] * 32),
        embedding=bytes([3] * EMBEDDING_DIM),
        tags=["invoice", "rechnung"],
        endpoint="https://invoice.alpen-huettentouren.de",
        latency_sla_us=2_000_000,
        price_per_cu=500,
        staked_amount=10_000_000_000,
        zk_proof=bytes(128),
        timestamp_ns=1767225600000000000,
    )
    assert digest.hex() == RUST_HASH, (
        "Wire-Format weicht von Rust ab — axond wuerde jede Signatur ablehnen"
    )


def test_endpoint_changes_the_hash():
    """Beweist, dass der Endpoint tatsaechlich signiert wird."""
    args = dict(
        agent_id=bytes(32),
        pub_key=bytes(32),
        embedding=bytes(EMBEDDING_DIM),
        tags=["x"],
        latency_sla_us=1,
        price_per_cu=1,
        staked_amount=1,
        zk_proof=bytes(128),
        timestamp_ns=1,
    )
    a = content_hash(endpoint="https://a.example.com", **args)
    b = content_hash(endpoint="https://b.example.com", **args)
    assert a != b, "Endpoint fliesst nicht in den Hash ein — umleitbar!"


# ── Endpoint-Validierung (spiegelt endpoint_is_acceptable in Rust) ───────────

def _config(endpoint: str) -> AgentConfig:
    return AgentConfig(
        name="test",
        key_file=Path("/tmp/axon-test.key"),
        capability_description="test agent",
        capability_tags=["test"],
        price_per_cu=100,
        endpoint=endpoint,
    )


def test_https_endpoint_is_accepted():
    assert _config("https://agent.example.com").endpoint


def test_localhost_http_is_accepted_for_development():
    assert _config("http://localhost:8080").endpoint
    assert _config("http://127.0.0.1:8080").endpoint


def test_remote_plaintext_http_is_rejected():
    for bad in ("http://agent.example.com", "ftp://agent.example.com", "agent.example.com"):
        try:
            _config(bad)
        except ValueError:
            continue
        raise AssertionError(f"unsicherer Endpoint wurde akzeptiert: {bad}")


def test_missing_endpoint_is_rejected():
    try:
        _config("")
    except ValueError:
        return
    raise AssertionError("leerer Endpoint wurde akzeptiert")


def test_overlong_endpoint_is_rejected():
    try:
        _config("https://" + "a" * MAX_ENDPOINT_LENGTH + ".example.com")
    except ValueError:
        return
    raise AssertionError("zu langer Endpoint wurde akzeptiert")
