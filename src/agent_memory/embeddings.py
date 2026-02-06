import requests
from .config import settings


def get_embedding(text: str) -> list[float] | None:
    """
    Generates an embedding vector using Ollama.
    """
    url = f"{settings.ollama_host}/api/embeddings"
    payload = {
        "model": settings.ollama_model,
        "prompt": text
    }

    try:
        response = requests.post(url, json=payload)
        response.raise_for_status()
        data = response.json()
        return data["embedding"]
    except requests.exceptions.RequestException as e:
        print(f"Error calling Ollama: {e}")
        return None
