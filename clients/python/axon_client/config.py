"""
Agent-Konfiguration für die AXON-Registrierung.

Jeder Agent liefert nur seine eigene Identität und Fähigkeitsbeschreibung —
die Krypto- und Protokoll-Logik ist in `manifest.py` einmalig implementiert.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

# Muss mit EMBEDDING_DIM in axon-core/src/manifest.rs übereinstimmen.
EMBEDDING_DIM = 768


@dataclass(frozen=True)
class AgentConfig:
    """Alles, was einen Agent im AXON-Netzwerk ausmacht."""

    # ── Identität ─────────────────────────────────────────────────────────────
    name: str
    """Kurzname für Logs, z. B. "invoice-agent"."""

    key_file: Path
    """Pfad zum Ed25519 Identity Key. Wird beim ersten Lauf erzeugt."""

    # ── Fähigkeiten ───────────────────────────────────────────────────────────
    capability_description: str
    """Freitext — Grundlage des Capability-Embeddings für die Discovery."""

    capability_tags: list[str]
    """Schlagworte für die Tag-basierte Suche."""

    # ── Wirtschaftliche Parameter ─────────────────────────────────────────────
    price_per_cu: int
    """Preis in picoSUI pro Compute Unit."""

    stake: int = 10_000_000_000
    """Hinterlegter Stake in picoSUI (Performance-Bond)."""

    latency_sla_us: int = 2_000_000
    """Zugesagte maximale Antwortzeit in Mikrosekunden."""

    # ── Erreichbarkeit ────────────────────────────────────────────────────────
    endpoint: str = ""
    """Öffentliche URL des Agents (nur für Logs/Anzeige)."""

    grpc_addr: str = field(
        default_factory=lambda: os.getenv(
            "AXON_GRPC_ADDR", "axon.alpen-huettentouren.de:50051"
        )
    )
    """Adresse des axond-Daemons."""

    genesis_hash: bytes = field(
        default_factory=lambda: bytes.fromhex(
            os.getenv("AXON_GENESIS_HASH", "0" * 64)
        )
    )
    """Netzwerk-Kennung — trennt Mainnet von Testnetzen."""

    def __post_init__(self) -> None:
        if len(self.genesis_hash) != 32:
            raise ValueError(
                f"genesis_hash muss 32 Bytes sein, ist {len(self.genesis_hash)}"
            )
        if not self.capability_tags:
            raise ValueError("capability_tags darf nicht leer sein")
        if self.price_per_cu < 0:
            raise ValueError("price_per_cu darf nicht negativ sein")
