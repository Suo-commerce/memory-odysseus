<!-- Generation Timestamp: 2026-06-03T18:45:00Z -->

<div align="center">

# ✦ Astral Core Memory for Odysseus

**Your Odysseus agent stores everything. Astral Core teaches it what matters.**

Surprise-gated learning · Offline-first · No API keys · Fleet sync

[![Works Offline](https://img.shields.io/badge/works-offline-00BFFF?style=flat-square)](https://orbitalfortress.com)
[![No API Key](https://img.shields.io/badge/API%20keys-none%20required-22D3A7?style=flat-square)](https://orbitalfortress.com)
[![MCP Native](https://img.shields.io/badge/MCP-native-7C8DFF?style=flat-square)](https://modelcontextprotocol.io)
[![License: MIT](https://img.shields.io/badge/license-MIT-yellow?style=flat-square)](./LICENSE)

[Install in 2 minutes](#-quick-start) · [How it works](#-how-it-works) · [Comparison](#-comparison) · [Fleet sync](#-fleet-sync-optional)

</div>

---

## The Problem

Odysseus ships with ChromaDB for memory. It stores every conversation turn.
After a few weeks, your agent's memory fills with noise — old facts, duplicate
preferences, outdated decisions. Search results degrade. The agent surfaces
irrelevant context. You start over.

## The Fix

Astral Core is a memory engine that **decides what to remember**. It plugs
into Odysseus as an MCP server — zero code changes, two-minute setup.

- A **surprise gate** evaluates every incoming memory. Already known? Skipped.
  Genuinely novel? Stored and assigned a tier.
- Memories that prove useful get **promoted**. Memories never retrieved
  naturally **decay**. Your corpus stays clean without manual maintenance.
- A **Dreamer** runs periodic consolidation — finding contradictions, merging
  near-duplicates, strengthening cross-session connections.
- An in-process **cross-encoder reranker** (ONNX, no API call) re-scores
  search results for precision that vector similarity alone can't match.

The result: fewer memories, better recall, an agent that gets sharper over time.

---

## ⚡ Quick Start

### Prerequisites

- [Odysseus](https://github.com/pewdiepie-archdaemon/odysseus) installed and running
- [Astral Core](https://github.com/Suo-commerce/astralcore/releases) binary downloaded

### Step 1 — Add MCP Config

Add to your Odysseus MCP settings (Settings → MCP Servers):

```json
{
  "mcpServers": {
    "astral-core": {
      "type": "local",
      "command": "./astral-core",
      "args": ["mcp", "--data-dir", "./data/astral/"],
      "enabled": true
    }
  }
}
```

### Step 2 — Install the Agent Skill

```bash
cp skills/astral-memory.md /path/to/odysseus/skills/
```

### Step 3 — Restart Odysseus

```bash
docker compose restart odysseus
```

That's it. Your agent now has 11 memory tools powered by Astral Core.

### Or use the setup script

```bash
git clone https://github.com/Suo-commerce/memory-odysseus.git
cd memory-odysseus
python astral_odysseus_setup.py
```

The script auto-detects both installations, generates config, installs the
skill file, and checks for existing ChromaDB data to import.

---

## 🔧 How It Works

Astral Core connects to Odysseus via [MCP](https://modelcontextprotocol.io)
(Model Context Protocol) — the open standard for connecting AI assistants
to external tools. Odysseus already speaks MCP natively.

```
┌──────────────────────────────────┐
│           ODYSSEUS               │
│   Agent · Chat · Research        │
│              │                   │
│         MCP Router               │
│   web │ file │ memory │ MCP      │
└──────────────┬───────────────────┘
               │ stdio (JSON-RPC 2.0)
               ▼
┌──────────────────────────────────┐
│        ASTRAL CORE MCP           │
│                                  │
│  recall · store · briefing       │
│  forget · search · debug         │
│  stats · diary · dream           │
│                                  │
│  Surprise gate → HOPE matrix     │
│  → Tier lifecycle → Reranker     │
│  → Dreamer consolidation         │
│                                  │
│  Optional: → Orbital Fortress    │
│              (fleet sync)        │
└──────────────────────────────────┘
```

Both systems run locally. Nothing leaves your machine.

---

## 📊 Comparison

### Odysseus Default (ChromaDB) vs Astral Core

| Capability | ChromaDB (default) | Astral Core |
|------------|-------------------|-------------|
| **Write strategy** | Store everything | Surprise-gated — only novel information stored |
| **Memory lifecycle** | Flat (no tiers) | 5-tier promotion: working → fast → slow → deep → dormant |
| **Contradiction handling** | None — old and new coexist | Dreamer detects contradictions, marks old facts with validity dates |
| **Duplicate prevention** | None | Delta Rule matrix predicts known embeddings — duplicates never stored |
| **Consolidation** | Manual delete | Automatic Dreamer cycles: merge, prune, strengthen connections |
| **Retrieval quality** | Vector similarity | Hybrid search + BM25 + ONNX cross-encoder reranking |
| **Session context** | None | ≤200 token briefing card injected at session start |
| **Explainability** | Score only | `debug_state` explains why a memory is in its current tier |
| **Multi-device sync** | Export/import JSON | Encrypted fleet sync via Orbital Fortress |
| **Offline** | ✅ | ✅ |
| **API keys required** | None | None |

### vs Other Memory Solutions

| Provider | Write intelligence | Offline | Fleet sync | Benchmarked |
|----------|-------------------|---------|------------|-------------|
| ChromaDB (Odysseus default) | Store all | ✅ | ❌ | No |
| Mem0 | Basic dedup | ❌ (cloud) | ❌ | No |
| Hindsight | Store all | ❌ (API key) | ❌ | 64.1% BEAM |
| Honcho | Session-based | ❌ (cloud) | ❌ | 64.9% BEAM |
| **Astral Core** | **Surprise-gated** | **✅** | **✅** | **63.2% BEAM** ¹ |

¹ BEAM v18, pre-HyDE. Active development targeting 70%+.  
Benchmark scores: LongMemEval 94.2% R@5 · LoCoMo 91.4% S-R@5.

---

## 🧠 The 11 Tools Your Agent Gets

### Memory Operations
| Tool | What it does |
|------|-------------|
| `recall(query)` | Semantic search across all memories with cross-encoder reranking |
| `store_memory(text, category?)` | Store through the surprise gate — duplicates auto-filtered |
| `search_context(query, source?)` | Scoped search by source or project |
| `forget(memory_id)` | Soft-delete a memory (dormant tier) |

### Session Context
| Tool | What it does |
|------|-------------|
| `briefing()` | ≤200 token summary of what the agent should know right now |
| `session_diary(agent_id?)` | Read diary entries from previous sessions |

### Lifecycle & Debugging
| Tool | What it does |
|------|-------------|
| `memory_stats()` | Tier counts, category health, system status |
| `debug_state(memory_id)` | Human-readable explanation of why a memory is where it is |
| `consolidation_log()` | Recent tier transitions and Dreamer activity |

### System
| Tool | What it does |
|------|-------------|
| `memory_status()` | Health check, embedding backend status |
| `dream_run(dry_run?)` | Trigger a Dreamer consolidation cycle |

The included [agent skill](./skills/astral-memory.md) teaches your Odysseus
agent when and how to use each tool effectively.

---

## 📥 Import Existing Memories

Already have memories in Odysseus? Import them into Astral Core. The surprise
gate automatically filters duplicates — only genuinely novel information is kept.

```bash
# Preview what would be imported
python astral_odysseus_setup.py --import-chromadb --dry-run

# Run the import
python astral_odysseus_setup.py --import-chromadb
```

Both memory systems can coexist. Use ChromaDB for Odysseus's built-in skills
and quick facts. Use Astral Core for long-term knowledge that benefits from
intelligent lifecycle management.

---

## 🌐 Fleet Sync (Optional)

Run Astral Core on multiple machines? Orbital Fortress syncs important
memories across your fleet.

- Only high-value memories sync (surprise ≥ 0.75, utility ≥ 0.50)
- AES-256-GCM encrypted in transit
- PII gateway filters sensitive content before sync
- Fleet groups with invite-based membership
- Ed25519 hash-chained audit trail (Sovereign Witness)

Fleet sync is entirely optional. Astral Core works perfectly as a
standalone local memory engine with no network access.

[Learn more at orbitalfortress.com →](https://orbitalfortress.com)

---

## 🔒 Privacy

Astral Core is local-first by architecture, not by policy.

- All data stored on your machine in `./data/astral/`
- All embeddings computed locally (ONNX, no API calls)
- All reranking done in-process (no external services)
- No telemetry, no analytics, no phone-home
- Fleet sync is opt-in and encrypted end-to-end
- You can export or delete all data at any time

Astral Core never sees, stores, or transmits your data unless you
explicitly configure fleet sync — and even then, a PII gateway
scrubs sensitive content before transmission.

---

## 🐳 Docker Compose

If you run Odysseus via Docker Compose, add Astral Core as a service:

```yaml
services:
  astral-core:
    image: ghcr.io/suo-commerce/astral-core:latest
    volumes:
      - ./data/astral:/data
    command: ["serve", "--port", "8090"]
    ports:
      - "8090:8090"
    restart: unless-stopped
```

Then use the Docker MCP config:

```bash
python astral_odysseus_setup.py --config-only --docker
```

---

## 🔍 Verify Your Setup

```bash
python astral_odysseus_setup.py --verify
```

```
  ✓ Astral Core binary: /usr/local/bin/astral-core (v2.8.0)
  ✓ Astral Core API: Healthy on port 8090
  ✓ Odysseus directory: /home/user/odysseus
  ✓ Skill file: /home/user/odysseus/skills/astral-memory.md
  ✓ MCP config: astral-core registered in settings.json
  ✓ ChromaDB data: Found at data/chroma/ — available for import

  Result: 6/6 checks passed
```

---

## 🔗 Cross-Platform Memory

Astral Core is the same memory engine across multiple AI platforms.
Switch agents without losing your memories.

| Platform | Plugin | Status |
|----------|--------|--------|
| **Odysseus** | This repo | ✅ Available |
| **Hermes Agent** | [memory-hermes](https://github.com/Suo-commerce/memory-hermes) | ✅ Available |
| **OpenClaw** | [memory-openclaw](https://github.com/Suo-commerce/memory-openclaw) | ✅ Available |
| **Claude Code** | Built-in MCP | ✅ Available |
| **Cursor** | Built-in MCP | ✅ Available |
| **Any MCP client** | Universal MCP config | ✅ Available |

One memory. Every agent. Zero migration.

---

## 📁 Repository Structure

```
memory-odysseus/
├── README.md                     ← You are here
├── LICENSE                       ← MIT
├── pyproject.toml                ← pip install astral-memory-odysseus
├── astral_odysseus_setup.py      ← Setup + config generator + import
├── skills/
│   └── astral-memory.md          ← Agent skill instructions
├── importers/
│   └── chromadb_import.py        ← Deep ChromaDB import utility
├── docs/
│   └── STRATEGY.md               ← Integration architecture (internal)
└── .github/
    └── workflows/
        └── ci.yml                ← Lint + smoke test
```

---

## 🤝 Contributing

Issues, PRs, and skill improvements are welcome. If you've built
something cool with Astral Core + Odysseus, open a discussion —
we'd love to feature it.

---

## 📄 License

MIT — same as Odysseus. Use it however you want.

---

<div align="center">

**Astral Core Memory**  
Local-first AI memory that decides what matters.

[orbitalfortress.com](https://orbitalfortress.com) · [Astral Core](https://github.com/Suo-commerce/astralcore) · [Suocommerce](https://suocommerce.com)

*Talk. Close. Come back. It remembers.*

</div>
