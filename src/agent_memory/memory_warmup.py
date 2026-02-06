import os
import json
import hashlib
from datetime import datetime, timezone
from pathlib import Path
from .redis_client import set_key, redis_client
from .embeddings import get_embedding
from .config import settings


# ---------- helpers ----------

def read_file(path: Path) -> str:
    print(f"DEBUG: Attempting to read {path}")
    if not path.exists():
        print(f"Warning: File not found: {path}")
        return ""
    content = path.read_text(encoding="utf-8")
    print(f"Read {len(content)} chars from {path.name}")
    return content


def compact(text: str, max_lines: int = 25) -> str:
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    return "\n".join(lines[:max_lines])


def estimate_tokens(text: str) -> int:
    return max(1, int(len(text) / 4))


def chunk_text(text: str, source: str, chunk_size: int = 500):
    chunks = []
    current_chunk = []
    current_length = 0
    current_header = ""

    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue

        if line.startswith("#"):
            if current_chunk:
                full_text = "\n".join(current_chunk)
                chunks.append({
                    "text": full_text,
                    "source": source,
                    "id": hashlib.sha256(full_text.encode("utf-8")).hexdigest(),
                    "tokens": estimate_tokens(full_text)
                })
                current_chunk = []
                current_length = 0
            current_header = line
            continue

        if current_header:
            if not current_chunk or current_chunk[0] != current_header:
                current_chunk.append(current_header)
                current_length += len(current_header)

        if current_length + len(line) > chunk_size and current_chunk:
            full_text = "\n".join(current_chunk)
            chunks.append({
                "text": full_text,
                "source": source,
                "id": hashlib.sha256(full_text.encode("utf-8")).hexdigest(),
                "tokens": estimate_tokens(full_text)
            })
            current_chunk = []
            current_length = 0
            if current_header:
                current_chunk.append(current_header)
                current_length += len(current_header)

        current_chunk.append(line)
        current_length += len(line)

    if current_chunk:
        full_text = "\n".join(current_chunk)
        chunks.append({
            "text": full_text,
            "source": source,
            "id": hashlib.sha256(full_text.encode("utf-8")).hexdigest(),
            "tokens": estimate_tokens(full_text)
        })

    return chunks


def scan_codebase():
    modules = {}
    if not settings.project_root.exists():
        return modules

    for root, _, files in os.walk(settings.project_root):
        if any(skip in root for skip in [".git", "node_modules", "__pycache__", ".idea"]):
            continue
        folder = Path(root).name
        for f in files:
            if f.endswith((".java", ".py", ".ts", ".js")):
                modules.setdefault(folder, []).append(f)
    return modules


def parse_current_state(text: str):
    sections = {
        "implemented": [],
        "known_issues": [],
        "next_steps": [],
        "summary": []
    }
    current = None
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        lower = line.lower()
        if "implemented" in lower and line.startswith("#"):
            current = "implemented"
        elif "known" in lower and line.startswith("#"):
            current = "known_issues"
        elif "next" in lower and line.startswith("#"):
            current = "next_steps"
        elif current:
            sections[current].append(line.lstrip("- ").strip())
        else:
            sections["summary"].append(line)
    return sections


# ---------- vector ingestion ----------

def source_type_from_path(path: Path) -> str:
    ext = path.suffix.lower()
    if ext in [".md"]:
        return "doc"
    if ext in [".py", ".java", ".ts", ".js"]:
        return "code"
    if ext in [".yaml", ".yml", ".toml", ".json"]:
        return "config"
    return "other"


def ingest_vectors(
    text: str,
    source_file: str,
    source_path: Path,
    errors: list[str]
) -> set[str]:
    if not text:
        return set()

    print(f"   Vectorizing {source_file}...")
    chunks = chunk_text(text, source_file)
    seen_keys: set[str] = set()

    for chunk in chunks:
        key = f"memory:chunk:{chunk['id']}"
        seen_keys.add(key)
        vec_exists = redis_client.exists(f"{key}:vec")
        metadata = {
            "text": chunk["text"],
            "source": source_file,
            "tokens": chunk["tokens"],
            "updated_at": source_path.stat().st_mtime,
            "hash": chunk["id"],
            "source_type": source_type_from_path(source_path)
        }

        if vec_exists:
            redis_client.set(f"{key}:meta", json.dumps(metadata))
            continue

        vector = get_embedding(chunk["text"])
        if vector is None:
            errors.append(f"Embedding failed for {source_file}")
            continue

        from .redis_client import store_vector
        store_vector(key, vector, metadata)

    print(f"     Stored {len(chunks)} vector chunks for {source_file}")
    return seen_keys


def clear_old_vectors(current_keys: set[str]):
    meta_keys = redis_client.keys("memory:chunk:*:meta")
    stale_keys = []
    for meta_key in meta_keys:
        base_key = meta_key.replace(":meta", "")
        if base_key not in current_keys:
            stale_keys.extend([f"{base_key}:meta", f"{base_key}:vec"])
    if stale_keys:
        redis_client.delete(*stale_keys)
        print(f"Cleared {int(len(stale_keys) / 2)} stale vector entries")


# ---------- warmup ----------

def warmup():
    print("Redis memory warm-up started")
    errors: list[str] = []

    proj_memory_path = settings.project_root / "PROJECT_MEMORY.md"
    agent_rules_path = settings.project_root / "AGENT_RULES.md"
    proj_memory = read_file(proj_memory_path)
    agent_rules = read_file(agent_rules_path)

    decisions_path = settings.project_root / "docs/DECISIONS.md"
    if not decisions_path.exists():
        decisions_path = settings.project_root / "DECISIONS.md"
    decisions = read_file(decisions_path)

    current_state_path = settings.project_root / "CURRENT_STATE.md"
    current_state_text = read_file(current_state_path)

    set_key("memory:project:summary", compact(proj_memory))
    set_key("memory:project:constraints", compact(agent_rules))
    set_key("memory:project:decisions", compact(decisions))

    if current_state_text:
        state = parse_current_state(current_state_text)
        set_key("memory:current_state:summary", compact("\n".join(state["summary"])))
        set_key("memory:current_state:implemented", "\n".join(state["implemented"]))
        set_key("memory:current_state:known_issues", "\n".join(state["known_issues"]))
        set_key("memory:current_state:next_steps", "\n".join(state["next_steps"]))

    print("\nStarting Vector Ingestion...")
    current_keys: set[str] = set()
    current_keys |= ingest_vectors(proj_memory, "PROJECT_MEMORY.md", proj_memory_path, errors)
    current_keys |= ingest_vectors(agent_rules, "AGENT_RULES.md", agent_rules_path, errors)
    current_keys |= ingest_vectors(decisions, "DECISIONS.md", decisions_path, errors)
    current_keys |= ingest_vectors(current_state_text, "CURRENT_STATE.md", current_state_path, errors)

    code_map = scan_codebase()
    set_key("memory:code:modules", json.dumps(code_map, indent=2), ttl_seconds=86400)

    sources = []
    for path in [proj_memory_path, agent_rules_path, decisions_path, current_state_path]:
        if not path.exists():
            continue
        content = path.read_text(encoding="utf-8")
        sources.append({
            "source": path.name,
            "path": str(path),
            "mtime": path.stat().st_mtime,
            "hash": hashlib.sha256(content.encode("utf-8")).hexdigest()
        })

    set_key("memory:meta:last_refresh", datetime.now(timezone.utc).isoformat())
    set_key("memory:meta:errors", json.dumps(errors))
    set_key("memory:meta:sources", json.dumps(sources))

    if not errors:
        clear_old_vectors(current_keys)
    else:
        print("Skipped stale vector cleanup due to embedding errors")

    print("\nRedis memory warm-up completed")


if __name__ == "__main__":
    warmup()
