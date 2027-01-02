"""Dense (Gemini) and sparse (keyword) vectors."""
import hashlib
import os
import re
from collections import Counter
from functools import lru_cache

from google import genai
from google.genai import types
from qdrant_client.models import SparseVector

DIMENSIONS = 768
STOPWORDS = set("a an and are as at by for from in is it its of on or the to with".split())


@lru_cache(maxsize=1)
def gemini() -> genai.Client:
    return genai.Client(api_key=os.environ["GEMINI_API_KEY"])


def embed(texts: list[str], task: str) -> list[list[float]]:
    model = os.getenv("GEMINI_EMBED_MODEL", "gemini-embedding-001")
    vectors = []
    for start in range(0, len(texts), 100):  # API batch limit
        response = gemini().models.embed_content(
            model=model, contents=texts[start:start + 100],
            config=types.EmbedContentConfig(task_type=task,
                                            output_dimensionality=DIMENSIONS))
        vectors += [e.values for e in response.embeddings]
    return vectors


@lru_cache(maxsize=200)
def embed_query(text: str) -> list[float]:
    return embed([text], "RETRIEVAL_QUERY")[0]


def sparse(text: str) -> SparseVector:
    """Word counts with hashed ids. Qdrant applies the IDF weighting."""
    words = [w for w in re.findall(r"[a-z0-9&]+", text.lower()) if w not in STOPWORDS]
    counts = Counter(int(hashlib.md5(w.encode()).hexdigest()[:7], 16) for w in words)
    return SparseVector(indices=list(counts), values=[float(c) for c in counts.values()])
