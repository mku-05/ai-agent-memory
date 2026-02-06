import json
import numpy as np
import redis
from .config import settings

redis_client = redis.Redis(
    host=settings.redis_host,
    port=settings.redis_port,
    db=settings.redis_db,
    decode_responses=True
)

redis_binary = redis.Redis(
    host=settings.redis_host,
    port=settings.redis_port,
    db=settings.redis_db,
    decode_responses=False
)


def get_key(key: str) -> str | None:
    return redis_client.get(key)


def set_key(key: str, value: str, ttl_seconds: int | None = None) -> None:
    if ttl_seconds:
        redis_client.setex(key, ttl_seconds, value)
    else:
        redis_client.set(key, value)


def delete_key(key: str) -> None:
    redis_client.delete(key)


def store_vector(key: str, vector: list[float], metadata: dict):
    vec_bytes = np.array(vector, dtype=np.float32).tobytes()
    redis_binary.set(f"{key}:vec", vec_bytes)
    redis_client.set(f"{key}:meta", json.dumps(metadata))


def search_vectors(query_vector: list[float], top_k: int = 3) -> list[dict]:
    keys = redis_client.keys("memory:chunk:*:meta")
    results = []

    q_vec = np.array(query_vector, dtype=np.float32)
    q_norm = np.linalg.norm(q_vec)

    if q_norm == 0:
        return []

    for meta_key in keys:
        base_key = meta_key.replace(":meta", "")
        vec_key = f"{base_key}:vec"

        vec_bytes = redis_binary.get(vec_key)
        if not vec_bytes:
            continue

        d_vec = np.frombuffer(vec_bytes, dtype=np.float32)
        d_norm = np.linalg.norm(d_vec)
        if d_norm == 0:
            continue

        score = np.dot(q_vec, d_vec) / (q_norm * d_norm)

        results.append({
            "score": float(score),
            "key": base_key,
            "metadata": json.loads(redis_client.get(meta_key))
        })

    results.sort(key=lambda x: x["score"], reverse=True)
    return results[:top_k]
