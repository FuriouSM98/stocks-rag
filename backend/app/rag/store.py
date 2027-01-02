"""Store articles in Qdrant. Each article is embedded only once."""
import os
import uuid
from datetime import datetime
from functools import lru_cache

from qdrant_client import QdrantClient, models

from app.rag.embed import DIMENSIONS, embed, sparse

COLLECTION = "news"


@lru_cache(maxsize=1)
def qdrant() -> QdrantClient:
    client = QdrantClient(url=os.environ["QDRANT_URL"],
                          api_key=os.environ["QDRANT_API_KEY"], timeout=30)
    setup(client)
    return client


def setup(client: QdrantClient) -> None:
    if client.collection_exists(COLLECTION):
        return
    client.create_collection(
        COLLECTION,
        vectors_config={"dense": models.VectorParams(
            size=DIMENSIONS, distance=models.Distance.COSINE)},
        sparse_vectors_config={"sparse": models.SparseVectorParams(
            modifier=models.Modifier.IDF)})
    client.create_payload_index(COLLECTION, "ticker", models.PayloadSchemaType.KEYWORD)
    client.create_payload_index(COLLECTION, "timestamp", models.PayloadSchemaType.FLOAT)


def text_of(article: dict) -> str:
    return f"{article['title']}. {article['summary']}".strip()


def index(ticker: str, articles: list[dict]) -> int:
    """Embed and save only unseen articles. Returns how many were added."""
    by_id = {str(uuid.uuid5(uuid.NAMESPACE_URL, ticker + a["url"])): a for a in articles}
    if not by_id:
        return 0
    seen = {str(p.id) for p in qdrant().retrieve(COLLECTION, list(by_id), with_payload=False)}
    new = {i: a for i, a in by_id.items() if i not in seen}
    if not new:
        return 0
    texts = [text_of(a) for a in new.values()]
    vectors = embed(texts, "RETRIEVAL_DOCUMENT")
    qdrant().upsert(COLLECTION, [
        models.PointStruct(
            id=i, vector={"dense": vector, "sparse": sparse(text)},
            payload={**a, "ticker": ticker,
                     "timestamp": datetime.fromisoformat(a["published"]).timestamp()})
        for (i, a), text, vector in zip(new.items(), texts, vectors)])
    return len(new)
