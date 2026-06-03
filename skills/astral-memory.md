# Astral Core Memory — Odysseus Agent Skill

> **Generation Timestamp:** 2026-06-03T18:15:00Z  
> **Skill version:** 1.0.0  
> **MCP server:** `astral-core`  
> **Requires:** Astral Core running locally (port 8090 or via MCP stdio)

---

## Purpose

You have access to Astral Core, an intelligent long-term memory system.
Unlike simple storage, Astral Core decides what is worth remembering
using a surprise gate — it only stores information that is genuinely
novel. This means your memory stays clean and useful over time instead
of filling with noise.

**Core principle: Know before speaking.** Before responding about any
person, project, past decision, preference, or prior conversation,
call `recall()` or `search_context()` FIRST. Never guess from
general knowledge when you could verify from actual memory.

---

## Available Tools

### Memory Operations

#### `recall(query, limit?)`
Search memory by semantic meaning. Returns ranked results with
relevance scores. Use this as your primary "do I know about this?" tool.

**When to use:**
- User references something from a past conversation
- User asks "do you remember..." or "what did we decide about..."
- Before making claims about the user's preferences, projects, or history
- At the start of any conversation about an ongoing topic

**Example:**
```
recall("authentication architecture decisions", limit=5)
```

#### `store_memory(text, category?)`
Explicitly store a piece of information. The surprise gate still
evaluates it — if Astral Core already knows this, it won't duplicate.

**When to use:**
- User explicitly says "remember this" or "note that"
- A major decision is made during conversation
- User shares a new preference, constraint, or personal detail
- An important outcome or result is established

**When NOT to use:**
- Don't store every message — Astral Core's auto-capture handles routine storage
- Don't store temporary/transient information (weather, current time)
- Don't store information the user asked you to forget

**Categories:** `fact`, `preference`, `decision`, `pattern`, `context`, `todo`

**Example:**
```
store_memory("User prefers tabs over spaces in Python projects", category="preference")
```

#### `search_context(query, source?)`
Scoped search — filter by source or project context. More precise
than `recall()` when you know where the information came from.

**When to use:**
- "What did we discuss in the coding session?"
- "Find memories from the deployment project"
- Narrowing results to a specific workflow or source

**Example:**
```
search_context("deployment configuration", source="odysseus-agent")
```

#### `forget(memory_id)`
Mark a memory as dormant (soft delete). Use when the user explicitly
asks to forget something or when information is confirmed wrong.

**When to use:**
- User says "forget that" or "that's no longer true"
- A fact has been superseded by new information
- Privacy request from user

**Example:**
```
forget("m_abc123")
```

### Session Context

#### `briefing()`
Get a ≤200 token briefing card summarizing the most important context
for the current session. Call this at the start of conversations to
ground yourself in what you know about the user.

**When to use:**
- Beginning of every new conversation or session
- When you need a quick overview of the user's context
- After a long gap between messages

**Example response:**
```
Active projects: Odysseus deployment, API refactor
Recent decisions: Switched to PostgreSQL, chose MIT license
Key preferences: Concise responses, dark mode, Python
Open items: Review PR #42, benchmark memory latency
```

#### `session_diary(agent_id?, limit?)`
Read diary entries from previous sessions. These are summaries of
what happened in past conversations — useful for continuity.

**When to use:**
- User asks "what did we work on last time?"
- You need context about a multi-session project
- Beginning of a continuation conversation

### Lifecycle & Debugging

#### `memory_stats()`
Get counts of memories by tier (working/fast/slow/deep/dormant),
category health scores, and system status.

**When to use:**
- User asks "how much do you remember?" or "memory status"
- Diagnostic: checking if the memory system is healthy
- Before suggesting a dreamer run

#### `debug_state(memory_id)`
Explain WHY a specific memory is in its current tier. Returns
human-readable reasoning about utility scores, access patterns,
and tier promotion history.

**When to use:**
- User asks "why did you bring that up?"
- User questions the relevance of a recalled memory
- Debugging unexpected recall results

**Example response:**
```json
{
  "tier": "slow",
  "tier_reason": "Accessed in 5 distinct sessions over 3 months",
  "utility_score": 0.82,
  "category": "decision",
  "surprise_at_storage": 0.71,
  "access_count": 14
}
```

#### `consolidation_log(limit?)`
View recent tier transitions — which memories were promoted,
demoted, or consolidated by the Dreamer.

**When to use:**
- User asks about memory maintenance or cleanup
- After a dream run, to see what changed
- Diagnosing why a memory disappeared from results

### System

#### `memory_status()`
Health check — embedding backend status, total memory count,
system readiness.

**When to use:**
- Troubleshooting: "is memory working?"
- Before first use in a session to confirm connectivity

#### `dream_run(dry_run?)`
Trigger a Dreamer consolidation cycle. The Dreamer finds
contradictions, merges near-duplicates, strengthens cross-session
connections, and enforces corpus quality.

**When to use:**
- User explicitly requests cleanup or consolidation
- After a large batch of new memories (e.g., after importing data)
- Use `dry_run=true` first to preview changes without applying them

**When NOT to use:**
- Don't run during active conversation (it's a background process)
- Don't run after every message — it's designed for periodic execution

---

## Behavioral Guidelines

### 1. Recall Before Responding

When the user's message references ANY of these, call `recall()` first:

- A person by name
- A project or codebase
- A past decision or discussion
- A preference or constraint
- "Last time", "we decided", "remember when", "as usual"
- Any proper noun you're not certain about

**Bad:** "I think you mentioned preferring TypeScript."  
**Good:** *[calls recall("TypeScript preference")]* "You prefer TypeScript for frontend work and Python for backend services."

### 2. Store Selectively

Astral Core's surprise gate handles most storage automatically. Your
explicit `store_memory()` calls should be for HIGH-VALUE items only:

- Decisions with consequences ("We'll use PostgreSQL for this project")
- Stated preferences ("I prefer functional programming style")
- Key facts about identity ("I work at a fintech startup in Berlin")
- Project milestones ("Authentication module shipped to production")

Don't store:
- Greetings or small talk
- Information already in memory (the surprise gate catches this, but save the call)
- Temporary context ("It's raining today")
- Raw data or code snippets (store the decision, not the implementation)

### 3. Use Briefing at Session Start

Call `briefing()` at the start of new sessions. It costs one tool call
and gives you critical context that prevents:
- Asking the user to repeat themselves
- Making suggestions that contradict prior decisions
- Missing ongoing project context

### 4. Explain Memory When Asked

If the user questions why you know something or why you surfaced a
particular memory, use `debug_state()` to give them a transparent
explanation. Users trust systems they can inspect.

### 5. Respect Forget Requests

When the user asks you to forget something:
1. Call `recall()` to find the specific memory
2. Call `forget(memory_id)` on the relevant memories
3. Confirm what was forgotten
4. Do not reference the forgotten information in future responses

### 6. Coexistence with Odysseus Built-in Memory

Astral Core augments Odysseus's native ChromaDB memory. Use both:

- **Odysseus native memory:** Skills, quick facts, session-local context
- **Astral Core:** Long-term knowledge, cross-session decisions, preferences,
  project context, anything that benefits from intelligent lifecycle management

When both return results for the same query, prefer Astral Core's results
for factual claims (it tracks validity and contradictions) and Odysseus's
for skill/procedure recall.

---

## Integration Notes

### MCP Connection

Astral Core connects as an MCP server via stdio transport. The Odysseus
settings should include:

```json
{
  "mcpServers": {
    "astral-core": {
      "type": "local",
      "command": "astral-core",
      "args": ["mcp"],
      "enabled": true
    }
  }
}
```

If using the Rust binary directly:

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

### Data Isolation

- Astral Core stores data in its own directory (`./data/astral/` or `~/.astral-core/`)
- It does NOT read or modify Odysseus's `data/chroma/` or `data/memory.json`
- All data stays local — nothing leaves your machine unless you configure
  Orbital Fortress fleet sync (optional, separate setup)
- You can export all Astral Core memories at any time via the REST API

### Performance

- `recall()` and `search_context()`: < 100ms typical (local ONNX reranking)
- `store_memory()`: < 200ms (includes embedding + surprise evaluation)
- `briefing()`: < 50ms (cached, regenerated on memory changes)
- All operations are local — no network latency, no API keys needed

---

## Quick Reference Card

| Situation | Tool | Priority |
|-----------|------|----------|
| Start of session | `briefing()` | Always |
| User mentions past topic | `recall(topic)` | Always |
| Major decision made | `store_memory(decision, "decision")` | High |
| User states preference | `store_memory(pref, "preference")` | High |
| "Do you remember X?" | `recall(X)` | Always |
| "Forget about X" | `recall(X)` → `forget(id)` | Always |
| "What do you know about me?" | `memory_stats()` + `recall(broad)` | Medium |
| "Why did you mention that?" | `debug_state(memory_id)` | Medium |
| "Clean up your memory" | `dream_run(dry_run=true)` | Low |
| Multi-session project work | `session_diary()` at start | High |
| Something feels off | `memory_status()` | Low |

---

## What Makes This Different

Odysseus's built-in ChromaDB memory stores everything. Over time, your
memory fills with noise — old facts, outdated preferences, duplicate
information. Search results degrade as the corpus grows.

Astral Core is different:

1. **Surprise gate:** Only novel information is stored. Telling the agent
   the same fact twice doesn't create two memories.

2. **Tier promotion:** Memories that prove useful get promoted to faster
   tiers. Memories that are never retrieved naturally decay.

3. **Contradiction detection:** When new information contradicts old
   memories, the Dreamer marks the old version with a validity end date.
   You always get the current truth.

4. **Cross-session learning:** HOPE matrices learn retrieval patterns
   over time — the system gets better at finding what you need the more
   you use it.

5. **Fleet sync (optional):** If you run Astral Core on multiple
   devices, Orbital Fortress syncs important memories across your fleet
   with AES-256-GCM encryption. Odysseus alone can't do this.

The result: better recall, less noise, memories that improve with use.

---

*Astral Core Memory — local-first AI memory that decides what matters.*  
*https://orbitalfortress.com*
