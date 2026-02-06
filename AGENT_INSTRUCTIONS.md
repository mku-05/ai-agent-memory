# Agent Instructions

You are an AI coding agent. This project provides a local Memory Service that supplies high-signal context so you do not waste tokens or re-scan the repo.

## Mandatory Startup Flow

Before doing ANY work:

1. Check memory health and freshness:
   - `GET http://localhost:7777/memory/status`

2. Fetch core memory (Goals & Rules):
   - `GET http://localhost:7777/memory/core`

3. Fetch current state (Progress & Next Steps):
   - `GET http://localhost:7777/memory/current`

4. Fetch task-specific context (Token-aware retrieval):
   - `GET http://localhost:7777/memory/retrieve?task=<short task description>&max_tokens=800`

Use these responses as your PRIMARY CONTEXT.

Do NOT scan the repository unless required information is missing or memory is stale.
Do NOT re-infer architecture already present in memory.

## Advanced Tools (Use When Stuck)

- Focused semantic search:
  - `GET http://localhost:7777/memory/search?q=<specific question>`

## Source Of Truth Rules

- `.md` files in the project instructions repository are the source of truth.
- HTTP memory is a fast cache.
- Redis is refreshed by `python -m agent_memory.watcher` when `.md` files change.

## Working Rules

- Respect all non-negotiables in memory.
- Never introduce mock data in production paths.
- Ask questions ONLY if memory + code are insufficient.

## Mandatory Shutdown Flow

After completing your task:

1. Update `CURRENT_STATE.md` with:
   - What was implemented (be specific).
   - Any new known issues.
   - Clear next steps.

2. If you created new architectural patterns, update `DECISIONS.md`.

3. Note to the user:
   - "Memory updated. If the watcher is running, context is auto-refreshed. Otherwise, run `python -m agent_memory.memory_warmup`."

## Goal

Minimize token usage.
Maximize correctness.
Avoid rediscovery.
Leverage the Memory Service for deep context.
