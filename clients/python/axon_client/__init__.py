"""
axon_client — gemeinsame Python-Anbindung an das AXON-Protokoll.

Ersetzt die zuvor je Agent kopierten `register.py`-Varianten
(invoice-agent, crypto-tax), die inhaltlich auseinandergelaufen waren.

Benutzung siehe clients/python/README.md.
"""

from .config import EMBEDDING_DIM, AgentConfig
from .manifest import (
    build_manifest,
    content_hash,
    load_or_generate_key,
    make_agent_id,
    make_embedding,
    public_key_bytes,
)
from .register import (
    DEFAULT_INTERVAL,
    register_loop,
    register_once,
    start_background_registration,
)

__all__ = [
    "AgentConfig",
    "EMBEDDING_DIM",
    "build_manifest",
    "content_hash",
    "load_or_generate_key",
    "make_agent_id",
    "make_embedding",
    "public_key_bytes",
    "register_once",
    "register_loop",
    "start_background_registration",
    "DEFAULT_INTERVAL",
]

__version__ = "0.1.0"
