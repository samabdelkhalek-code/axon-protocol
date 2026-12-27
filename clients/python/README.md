# axon_client — Python-Anbindung für AXON-Agents

Gemeinsame Registrierungs-Logik für alle Python-Agents im AXON-Netzwerk.

Vorher lag in jedem Agent eine eigene Kopie von `register.py`
(`invoice-agent/axon_agent/`, `crypto-tax/axon/`). Die Kopien sind
auseinandergelaufen — unterschiedliche Default-Endpunkte, unterschiedliche
Einstiegspunkte, ein `os.chdir()` als Nebenwirkung. Dieses Paket ist die
kanonische Quelle; die Agents liefern nur noch ihre eigene Konfiguration.

## Installation

```bash
pip install blake3 cryptography grpcio grpcio-tools
```

Das Paket selbst wird per Pfad eingebunden (noch nicht auf PyPI):

```python
import sys
sys.path.insert(0, "/pfad/zu/axon-protocol/clients/python")
```

## Proto-Stubs

Die Stubs (`axon_manifest_pb2`, `axon_manifest_pb2_grpc`) werden **nicht**
mitgeliefert, weil sie pro Agent beim Build erzeugt werden. Sie werden als
Parameter übergeben:

```bash
python -m grpc_tools.protoc -I proto \
  --python_out=. --grpc_python_out=. \
  proto/axon_manifest.proto
```

## Benutzung

### Agent mit eigenem Server (FastAPI o. ä.)

```python
from pathlib import Path
from axon_client import AgentConfig, start_background_registration
import axon_manifest_pb2 as pb2
import axon_manifest_pb2_grpc as pb2_grpc

INVOICE_AGENT = AgentConfig(
    name="invoice-agent",
    key_file=Path(".axon/invoice-agent.key"),
    capability_description=(
        "Creates German-law-compliant invoices (§14 UStG) as PDF. "
        "Accepts customer data and line items, returns PDF and invoice number. "
        "Also lists invoices, marks as paid, creates offers."
    ),
    capability_tags=[
        "invoice", "rechnung", "pdf",
        "§14-ustg", "accounting", "german-invoice",
    ],
    price_per_cu=500,
    # Pflichtfeld: hierhin schicken Aufrufer ihre Aufgaben
    # (POST {endpoint}/v1/agent-task). Teil der Signatur.
    endpoint="https://invoice.alpen-huettentouren.de",
    latency_sla_us=2_000_000,
)

start_background_registration(INVOICE_AGENT, pb2, pb2_grpc)
```

### Eigenständiger Prozess / Container

```python
from axon_client import register_loop, register_once

if "--loop" in sys.argv:
    register_loop(CRYPTO_TAX_AGENT, pb2, pb2_grpc)
else:
    sys.exit(0 if register_once(CRYPTO_TAX_AGENT, pb2, pb2_grpc) else 1)
```

## Umgebungsvariablen

| Variable | Default | Bedeutung |
|---|---|---|
| `AXON_GRPC_ADDR` | `axon.alpen-huettentouren.de:50051` | Adresse des axond-Daemons |
| `AXON_GENESIS_HASH` | 64 × `0` | Netzwerk-Kennung (trennt Mainnet von Testnetzen) |

Alles Weitere — Key-Pfad, Preis, Stake, Latenz-SLA — steht in der
`AgentConfig` des jeweiligen Agents, nicht in der Umgebung.

## Kompatibilität mit der Rust-Seite

`content_hash()` in `manifest.py` muss byteweise mit
`AgentManifest::content_hash()` in `axon-core/src/manifest.rs` übereinstimmen,
sonst lehnt axond jede Signatur ab. Feldreihenfolge:

```
agent_id → public_key → capability_embedding → capability_tags
→ endpoint (UTF-8) → latency_sla_us (u64 LE) → base_price_per_cu (u64 LE)
→ staked_amount (u64 LE) → zk_capability_proof → timestamp_ns (u128 LE)
```

**Eine Änderung auf einer Seite erfordert dieselbe Änderung auf der anderen.**
Beide Seiten sichern denselben Testvektor ab:

| Seite | Test |
|---|---|
| Rust | `cross_language_hash_vector` in `axon-core/src/manifest.rs` |
| Python | `tests/test_cross_language.py` |

```bash
pytest clients/python/tests/     # Python-Seite
cargo test -p axon-core          # Rust-Seite
```

Schlägt einer der beiden fehl, sind die Wire-Formate auseinandergelaufen —
dann würde axond im Betrieb jede Registrierung mit
„Invalid manifest signature" ablehnen.

## Offene Punkte

Zwei Platzhalter, die auf Rust- und Python-Seite gleichermaßen offen sind:

- **Embedding** — `make_embedding()` leitet einen deterministischen Wert aus
  BLAKE3 ab. Echte semantische Einbettung fehlt, dadurch findet die Discovery
  nichts inhaltlich Verwandtes (siehe auch `axon-daemon/src/main.rs`).
- **ZK-Proof** — `ZK_PROOF_PLACEHOLDER` sind 128 Nullbytes. Der Groth16-Prover
  ist nicht implementiert (siehe `axon-sdk/src/register.rs`).
