import json
import time
from fastapi import FastAPI, Query, HTTPException
from .redis_client import get_key, search_vectors
from .embeddings import get_embedding

app = FastAPI(title="Local Agent Memory Service")


def safe(key: str) -> str:
    return get_key(key) or ""


def safe_json(key: str, default):
    raw = get_key(key)
    if not raw:
        return default
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return default


def estimate_tokens(text: str) -> int:
    return max(1, int(len(text) / 4))


def build_context(
    task: str,
    max_tokens: int,
    min_score: float,
    sources: list[str] | None,
    freshness_days: int | None,
    top_k: int = 10,
):
    query_vec = get_embedding(task)
    if query_vec is None:
        raise HTTPException(status_code=503, detail="Embedding service unavailable")

    results = search_vectors(query_vec, top_k=top_k)
    now = time.time()
    selected = []
    total_tokens = 0
    per_source_counts: dict[str, int] = {}

    for r in results:
        score = r["score"]
        if score < min_score:
            continue

        meta = r["metadata"] or {}
        source = meta.get("source")

        if sources and source not in sources:
            continue

        updated_at = meta.get("updated_at")
        if freshness_days is not None and updated_at:
            if now - float(updated_at) > freshness_days * 86400:
                continue

        tokens = meta.get("tokens") or estimate_tokens(meta.get("text", ""))
        if source:
            count = per_source_counts.get(source, 0)
            if count >= 2:
                continue

        if total_tokens + tokens > max_tokens:
            continue

        selected.append({
            "text": meta.get("text", ""),
            "source": source,
            "score": score,
            "tokens": tokens,
            "updated_at": updated_at,
            "hash": meta.get("hash"),
            "source_type": meta.get("source_type"),
        })
        total_tokens += tokens
        if source:
            per_source_counts[source] = per_source_counts.get(source, 0) + 1

    return selected, total_tokens


@app.get("/memory/core")
def memory_core():
    return {
        "project_goal": safe("memory:project:summary"),
        "non_negotiables": safe("memory:project:constraints"),
    }


@app.get("/memory/current")
def memory_current():
    return {
        "implemented": safe("memory:current_state:implemented"),
        "known_issues": safe("memory:current_state:known_issues"),
        "next_steps": safe("memory:current_state:next_steps"),
    }


@app.get("/memory/status")
def memory_status():
    return {
        "last_refresh": safe("memory:meta:last_refresh"),
        "sources": safe_json("memory:meta:sources", []),
        "errors": safe_json("memory:meta:errors", []),
    }


@app.get("/memory/search")
def memory_search(q: str = Query(..., description="The query to search for")):
    query_vec = get_embedding(q)
    if query_vec is None:
        raise HTTPException(status_code=503, detail="Embedding service unavailable")

    results = search_vectors(query_vec, top_k=3)
    return {
        "query": q,
        "matches": [
            {
                "text": r["metadata"].get("text", ""),
                "source": r["metadata"].get("source"),
                "score": r["score"]
            }
            for r in results
        ]
    }


@app.get("/memory/retrieve")
def memory_retrieve(
    task: str = Query(..., description="Short task description"),
    max_tokens: int = Query(800, ge=1, le=4000),
    min_score: float = Query(0.25, ge=0.0, le=1.0),
    sources: list[str] | None = Query(None),
    freshness_days: int | None = Query(None, ge=1, le=3650),
):
    context_blocks, total_tokens = build_context(
        task=task,
        max_tokens=max_tokens,
        min_score=min_score,
        sources=sources,
        freshness_days=freshness_days,
        top_k=10,
    )
    return {
        "task": task,
        "total_tokens": total_tokens,
        "context_blocks": context_blocks,
        "status": memory_status(),
    }


@app.get("/memory/task")
def memory_task(task: str = Query(..., description="Short task description")):
    context_blocks, total_tokens = build_context(
        task=task,
        max_tokens=800,
        min_score=0.25,
        sources=None,
        freshness_days=None,
        top_k=6,
    )

    context_text = "\n---\n".join([
        f"From {c['source']}:\n{c['text']}"
        for c in context_blocks
    ])

    return {
        "relevant_context": context_text,
        "context_blocks": context_blocks,
        "total_tokens": total_tokens,
        "known_issues": safe("memory:current_state:known_issues"),
        "next_steps": safe("memory:current_state:next_steps"),
        "status": memory_status(),
    }


@app.get("/health")
def health():
    return {"status": "ok"}
