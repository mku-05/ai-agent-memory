# AgentMemory

AgentMemory is a local context service for AI agents. It ingests curated project docs, stores compact state in Redis, and exposes token-aware retrieval endpoints so agents fetch only the most relevant context without wasting tokens.

## Why this exists

Agents burn time and money when they re-scan repositories or pull excessive context. This service keeps a fast, structured “current state” and a semantic index so each agent call is focused and cheap.

## Key capabilities

- Structured state endpoints (`/memory/core`, `/memory/current`)
- Token-aware semantic retrieval (`/memory/retrieve`)
- Task-aware context (`/memory/task`)
- Health and freshness reporting (`/memory/status`)

## Project structure

```
src/
  agent_memory/
    config.py
    current_state_writer.py
    embeddings.py
    memory_service.py
    memory_warmup.py
    redis_client.py
    watcher.py
run.py
docker-compose.yaml
AGENT_INSTRUCTIONS.md
scripts/
  init_instructions.py
```

## Requirements

- Python 3.11+
- Redis (via `docker-compose.yaml`)
- Ollama (local) for embeddings

## Install

```
python -m pip install -e .
```

## Configuration

Settings are required via `config.local` and can be overridden by environment variables.
If `AGENT_MEMORY_CONFIG` is set, it points to a different config file path.

| Variable | Default                                                           | Description |
| --- |-------------------------------------------------------------------| --- |
| `PROJECT_ROOT` | `C:/Users/username/IdeaProjects/project-name/agent_instructions/` | Folder containing project instructions and state docs |
| `REDIS_HOST` | `localhost`                                                       | Redis host |
| `REDIS_PORT` | `6380`                                                            | Redis port |
| `REDIS_DB` | `0`                                                               | Redis DB index |
| `OLLAMA_HOST` | `http://localhost:11434`                                          | Ollama base URL |
| `OLLAMA_MODEL` | `nomic-embed-text`                                                | Embedding model |

Example `config.local` (see `config.local.example`):
```
project_root: "C:/Users/user-name/IdeaProjects/project-name/agent_instructions/"
redis_host: "localhost"
redis_port: 6380
redis_db: 0
ollama_host: "http://localhost:11434"
ollama_model: "nomic-embed-text"
```

## Instruction files (required for every target project)

Each target project must have these files in its instructions folder (e.g., `agent_instructions/`):
- `PROJECT_MEMORY.md`
- `AGENT_RULES.md`
- `DECISIONS.md`
- `CURRENT_STATE.md`

You can generate them automatically:
```
python scripts/init_instructions.py --root C:\path\to\your\project\agent_instructions
```

Or create them manually using these templates.

`PROJECT_MEMORY.md`
```
# Project Memory

## Project Goal
- What is this project and why does it exist?

## Users / Stakeholders
- Who uses this and what do they care about?

## Architecture Overview
- High-level components and how they interact.

## Key Workflows
- Critical flows the system must support.

## Constraints
- Non-negotiable constraints (performance, compliance, etc).

## Glossary
- Domain-specific terms and definitions.
```

`AGENT_RULES.md`
```
# Agent Rules

## Non-Negotiables
- Things an agent must never do.

## Coding Standards
- Languages, frameworks, patterns to follow.

## Safety / Security
- Data handling rules, secrets, access.

## Testing Expectations
- Required test types or coverage.

## Tooling / Commands
- Preferred tools or commands.
```

`DECISIONS.md`
```
# Architectural Decisions

## Decision Log
- Date:
- Decision:
- Context:
- Alternatives Considered:
- Tradeoffs:
- Outcome:
```

`CURRENT_STATE.md`
```
# Current State

## Implemented
- What is already built and working.

## Known Issues
- Bugs, gaps, or limitations.

## Next Steps
- Concrete tasks to do next.
```

## Running

1. Start Redis
```
docker compose up -d
```

2. Start Ollama and ensure the model is available
```
ollama pull nomic-embed-text
```

3. Warm up memory (ingest docs + build vectors)
```
python -m agent_memory.memory_warmup
```

4. Run the API
```
python run.py
```
or
```
python -m agent_memory
```

5. Optional: Watch for doc changes and auto-refresh
```
python -m agent_memory.watcher
```

## API overview

### `GET /memory/status`
Returns freshness and ingestion health.

### `GET /memory/core`
Returns compact project goal and constraints.

### `GET /memory/current`
Returns implemented, known issues, and next steps.

### `GET /memory/search?q=...`
Basic semantic search (top 3).

### `GET /memory/retrieve`
Token-aware retrieval.

Query params:
- `task` (required)
- `max_tokens` (default 800)
- `min_score` (default 0.25)
- `sources` (optional, repeatable)
- `freshness_days` (optional)

### `GET /memory/task?task=...`
Hybrid response: relevant context + current state.

## Recommended agent usage

1. Call `/memory/status`
2. If fresh and healthy, call `/memory/retrieve` with a strict `max_tokens`
3. If stale, request a refresh or run warmup

## Notes

- Embedding failures are surfaced in `/memory/status` and do not insert zero vectors.
- Redis search is brute-force; it is fast for small corpora (<10k chunks).
