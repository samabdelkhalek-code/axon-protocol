"""
Registrierung eines Agents beim axond-Daemon.

Zwei Betriebsarten:
  * `start_background_registration()` — Thread neben einer laufenden App
    (FastAPI, Flask …). Blockiert nicht.
  * `register_loop()` — blockierender Dauerlauf für eigenständige Prozesse
    und Container-Entrypoints.

Manifeste laufen ab, deshalb muss zyklisch neu registriert werden.
"""

from __future__ import annotations

import logging
import threading
import time

import grpc

from .config import AgentConfig
from .manifest import build_manifest, load_or_generate_key

logger = logging.getLogger("axon_client")

DEFAULT_INTERVAL = 300
"""Sekunden zwischen zwei Registrierungen."""

RPC_TIMEOUT = 10


def register_once(config: AgentConfig, pb2, pb2_grpc) -> bool:
    """
    Einmalige Registrierung. Gibt True zurück, wenn axond das Manifest annimmt.

    Wirft nicht — Netzwerk- und Protokollfehler werden geloggt und als False
    gemeldet, damit ein Registrierungs-Loop nicht an einem Ausfall stirbt.
    """
    try:
        key = load_or_generate_key(config)
        manifest = build_manifest(config, key, pb2)

        with grpc.insecure_channel(config.grpc_addr) as channel:
            stub = pb2_grpc.DiscoveryServiceStub(channel)
            response = stub.PublishManifest(
                pb2.PublishManifestRequest(manifest=manifest),
                timeout=RPC_TIMEOUT,
            )

        if response.accepted:
            logger.info(
                "%s registriert | id=%s… | %d picoSUI/CU | %s",
                config.name,
                manifest.agent_id.hex()[:16],
                config.price_per_cu,
                config.endpoint or config.grpc_addr,
            )
            return True

        logger.warning(
            "%s: axond hat das Manifest abgelehnt — %s",
            config.name,
            response.reason,
        )
        return False

    except grpc.RpcError as e:
        logger.error(
            "%s: Registrierung fehlgeschlagen (%s) — %s",
            config.name,
            e.code(),
            e.details(),
        )
        return False
    except Exception:
        logger.exception("%s: unerwarteter Fehler bei der Registrierung", config.name)
        return False


def register_loop(
    config: AgentConfig, pb2, pb2_grpc, interval: int = DEFAULT_INTERVAL
) -> None:
    """Blockierender Dauerlauf — registriert alle `interval` Sekunden neu."""
    logger.info(
        "AXON-Registrierung gestartet für %s (Intervall %ds, Daemon %s)",
        config.name,
        interval,
        config.grpc_addr,
    )
    while True:
        register_once(config, pb2, pb2_grpc)
        time.sleep(interval)


def start_background_registration(
    config: AgentConfig, pb2, pb2_grpc, interval: int = DEFAULT_INTERVAL
) -> threading.Thread:
    """
    Startet die Registrierung in einem Daemon-Thread und kehrt sofort zurück.

    Für Agents, die bereits einen eigenen Server betreiben.
    """
    thread = threading.Thread(
        target=register_loop,
        args=(config, pb2, pb2_grpc, interval),
        daemon=True,
        name=f"axon-registration-{config.name}",
    )
    thread.start()
    return thread
