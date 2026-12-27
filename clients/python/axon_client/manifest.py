"""
Manifest-Erzeugung — Python-Gegenstück zu axon-core/src/manifest.rs.

KRITISCH: `content_hash()` muss byteweise identisch zur Rust-Implementierung
sein, sonst lehnt axond jede Signatur ab. Feldreihenfolge und Byte-Encoding
sind in beiden Sprachen festgeschrieben:

    agent_id → public_key → capability_embedding → capability_tags
    → endpoint (UTF-8) → latency_sla_us (u64 LE) → base_price_per_cu (u64 LE)
    → staked_amount (u64 LE) → zk_capability_proof
    → timestamp_ns (u128 LE, 16 Bytes)

Änderungen hier erfordern dieselbe Änderung in axon-core/src/manifest.rs.
"""

from __future__ import annotations

import struct
import time

import blake3
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from .config import EMBEDDING_DIM, AgentConfig

# Platzhalter bis der Groth16-Prover implementiert ist
# (siehe axon-sdk/src/register.rs — gleicher offener Punkt auf Rust-Seite).
ZK_PROOF_PLACEHOLDER = b"\x00" * 128


def load_or_generate_key(config: AgentConfig) -> Ed25519PrivateKey:
    """Lädt den Identity Key oder erzeugt ihn beim ersten Aufruf."""
    config.key_file.parent.mkdir(parents=True, exist_ok=True)
    if config.key_file.exists():
        return Ed25519PrivateKey.from_private_bytes(
            bytes.fromhex(config.key_file.read_text().strip())
        )

    key = Ed25519PrivateKey.generate()
    raw = key.private_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PrivateFormat.Raw,
        encryption_algorithm=serialization.NoEncryption(),
    )
    config.key_file.write_text(raw.hex())
    config.key_file.chmod(0o600)
    return key


def public_key_bytes(key: Ed25519PrivateKey) -> bytes:
    return key.public_key().public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    )


def make_embedding(description: str) -> bytes:
    """
    Deterministisches int8-Embedding aus Text.

    Platzhalter — die echte semantische Einbettung fehlt noch auf beiden Seiten
    (axon-daemon/src/main.rs nutzt ebenfalls ein Platzhalter-Embedding).
    Die int8-Abbildung spiegelt den `as u8`-Cast der Rust-Seite wider.
    """
    seed = blake3.blake3(description.encode()).digest()
    out = bytearray(EMBEDDING_DIM)
    for i in range(EMBEDDING_DIM):
        b = seed[i % len(seed)]
        signed = b if b < 128 else b - 256   # u8 → i8
        out[i] = signed & 0xFF               # i8 → u8 (wie Rust `x as u8`)
    return bytes(out)


def make_agent_id(pub_key: bytes, genesis_hash: bytes) -> bytes:
    """BLAKE3(public_key || genesis_hash) — identisch zum Rust ManifestBuilder."""
    h = blake3.blake3()
    h.update(pub_key)
    h.update(genesis_hash)
    return h.digest()


def content_hash(
    *,
    agent_id: bytes,
    pub_key: bytes,
    embedding: bytes,
    tags: list[str],
    endpoint: str,
    latency_sla_us: int,
    price_per_cu: int,
    staked_amount: int,
    zk_proof: bytes,
    timestamp_ns: int,
) -> bytes:
    """Exakte Entsprechung von AgentManifest::content_hash() in Rust."""
    h = blake3.blake3()
    h.update(agent_id)
    h.update(pub_key)
    h.update(embedding)
    for tag in tags:
        h.update(tag.encode())
    # Signiert — siehe axon-core/src/manifest.rs, gleiche Position.
    h.update(endpoint.encode())
    h.update(struct.pack("<Q", latency_sla_us))
    h.update(struct.pack("<Q", price_per_cu))
    h.update(struct.pack("<Q", staked_amount))
    h.update(zk_proof)
    h.update(timestamp_ns.to_bytes(16, "little"))
    return h.digest()


def build_manifest(config: AgentConfig, key: Ed25519PrivateKey, pb2):
    """
    Baut ein signiertes AgentManifest.

    `pb2` wird übergeben statt importiert, weil die Proto-Stubs pro Agent
    an unterschiedlichen Orten generiert werden.
    """
    pub_key = public_key_bytes(key)
    agent_id = make_agent_id(pub_key, config.genesis_hash)
    embedding = make_embedding(config.capability_description)
    timestamp_ns = int(time.time() * 1e9)

    signature = key.sign(
        content_hash(
            agent_id=agent_id,
            pub_key=pub_key,
            embedding=embedding,
            tags=config.capability_tags,
            endpoint=config.endpoint,
            latency_sla_us=config.latency_sla_us,
            price_per_cu=config.price_per_cu,
            staked_amount=config.stake,
            zk_proof=ZK_PROOF_PLACEHOLDER,
            timestamp_ns=timestamp_ns,
        )
    )

    return pb2.AgentManifest(
        agent_id=agent_id,
        public_key=pub_key,
        capability_embedding=embedding,
        capability_tags=config.capability_tags,
        endpoint=config.endpoint,
        latency_sla_us=config.latency_sla_us,
        base_price_per_cu=config.price_per_cu,
        staked_amount=config.stake,
        zk_capability_proof=ZK_PROOF_PLACEHOLDER,
        timestamp_ns=timestamp_ns,
        signature=signature,
    )
