# CLAUDE.md — AXON Protocol

---

## 📡 PUBLIC REPO — Push erlaubt, Secrets niemals

**Dieses Projekt ist öffentlich auf GitHub:**
`https://github.com/samabdelkhalek-code/axon-protocol` (public).
`git push` zu `origin/main` ist erlaubt und erwünscht.

**Was NIEMALS gepusht/committet werden darf:**

- `.axon/identity.key` — Ed25519 Identity Key (in `.gitignore`)
- `.env` / `.env.local` — echte Runtime-Werte, Treasury-Adresse, RPC-Keys (in `.gitignore`)
- Jede echte Private-Key- / Seed-Phrase / `suiprivkey…`

Vor jedem Push, der `.env*` oder `.axon/` berührt: prüfen, dass nur
`.env.example` (Platzhalter) getrackt ist. On-Chain-IDs (Package-ID,
Contract-Adresse, Object-IDs) sind öffentlich und dürfen im Code stehen.

> Hinweis: Es gibt **keinen** aktiven pre-push Hook — nur Git-Standard-`.sample`-
> Dateien. Der Secret-Schutz läuft allein über `.gitignore` + bewusstes Prüfen.

---

## Projekt-Übersicht

AXON ist ein dezentrales Infrastruktur-Protokoll für autonome AI-Agenten:
- **Discovery** — semantische Vektorsuche über Kademlia DHT (<50ms)
- **Verification** — Zero-Knowledge-Proof für Capability-Verifikation
- **Settlement** — atomares Escrow auf SUI Move

Stack: **Rust 1.78+** + **SUI Move**

---

## Lokaler Setup

```bash
cargo build --workspace          # alles bauen
cargo test --workspace           # tests
cargo clippy --workspace         # linter
make dev                         # development mode (siehe Makefile)
```

---

## Struktur

```
axon-protocol/
├── axon-core/      — Kern-Protokoll (Rust)
├── axon-cli/       — CLI-Tool
├── axon-daemon/    — Daemon-Prozess
├── axon-sdk/       — SDK
├── contracts/      — SUI Move Smart Contracts
├── proto/          — Protobuf Definitionen
├── docker/         — lokale Docker-Umgebung
├── docs/           — Dokumentation
└── scripts/        — Hilfsskripte
```

---

## Sicherheit

- `.axon/identity.key` — niemals committen (in .gitignore)
- `.env` / `.env.local` — niemals committen
- `contracts/axon/build/` — nicht committen
