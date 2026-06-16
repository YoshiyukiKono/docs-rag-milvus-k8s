from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from pymilvus import MilvusClient, DataType
from sentence_transformers import SentenceTransformer

from chunker import chunk_markdown

MILVUS_URI = os.getenv("MILVUS_URI", "http://milvus:19530")
COLLECTION = os.getenv("MILVUS_COLLECTION", "docs_rag_mvp")
EMBED_MODEL = os.getenv("EMBED_MODEL", "BAAI/bge-small-en-v1.5")
DOCS_DIR = Path(os.getenv("DOCS_DIR", "/data/docs"))
DIM = int(os.getenv("EMBED_DIM", "384"))

app = FastAPI(title="docs-rag-milvus-k8s", version="0.1.0")
model: SentenceTransformer | None = None
client: MilvusClient | None = None


class QueryRequest(BaseModel):
    question: str
    top_k: int = 5


class IngestRequest(BaseModel):
    docs_dir: str | None = None
    reset: bool = False


def get_model() -> SentenceTransformer:
    global model
    if model is None:
        model = SentenceTransformer(EMBED_MODEL)
    return model


def get_client() -> MilvusClient:
    global client
    if client is None:
        client = MilvusClient(uri=MILVUS_URI)
    return client


def ensure_collection(reset: bool = False) -> None:
    c = get_client()
    if reset and c.has_collection(COLLECTION):
        c.drop_collection(COLLECTION)
    if c.has_collection(COLLECTION):
        return

    schema = MilvusClient.create_schema(auto_id=False, enable_dynamic_field=True)
    schema.add_field(field_name="id", datatype=DataType.VARCHAR, is_primary=True, max_length=256)
    schema.add_field(field_name="vector", datatype=DataType.FLOAT_VECTOR, dim=DIM)
    schema.add_field(field_name="document_id", datatype=DataType.VARCHAR, max_length=256)
    schema.add_field(field_name="heading_path", datatype=DataType.VARCHAR, max_length=1024)
    schema.add_field(field_name="source_path", datatype=DataType.VARCHAR, max_length=1024)
    schema.add_field(field_name="text", datatype=DataType.VARCHAR, max_length=8192)

    index_params = c.prepare_index_params()
    index_params.add_index(
        field_name="vector",
        index_type="AUTOINDEX",
        metric_type="COSINE",
    )
    c.create_collection(collection_name=COLLECTION, schema=schema, index_params=index_params)


def embed(texts: list[str]) -> list[list[float]]:
    m = get_model()
    vectors = m.encode(texts, normalize_embeddings=True).tolist()
    return vectors


@app.get("/healthz")
def healthz() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/ingest")
def ingest(req: IngestRequest) -> dict[str, Any]:
    docs_dir = Path(req.docs_dir) if req.docs_dir else DOCS_DIR
    if not docs_dir.exists():
        raise HTTPException(status_code=404, detail=f"docs_dir not found: {docs_dir}")
    ensure_collection(reset=req.reset)

    md_files = sorted(docs_dir.rglob("*.md"))
    if not md_files:
        raise HTTPException(status_code=400, detail=f"no markdown files found under {docs_dir}")

    all_rows: list[dict[str, Any]] = []
    for md in md_files:
        chunks = chunk_markdown(md)
        if not chunks:
            continue
        vectors = embed([ch.text for ch in chunks])
        for ch, vec in zip(chunks, vectors):
            all_rows.append(
                {
                    "id": ch.chunk_id,
                    "vector": vec,
                    "document_id": ch.document_id,
                    "heading_path": ch.heading_path[:1024],
                    "source_path": ch.source_path[:1024],
                    "text": ch.text[:8192],
                }
            )

    if all_rows:
        get_client().insert(collection_name=COLLECTION, data=all_rows)
    return {"collection": COLLECTION, "files": len(md_files), "chunks": len(all_rows)}


@app.post("/query")
def query(req: QueryRequest) -> dict[str, Any]:
    ensure_collection(reset=False)
    qv = embed([req.question])[0]
    results = get_client().search(
        collection_name=COLLECTION,
        data=[qv],
        limit=req.top_k,
        output_fields=["document_id", "heading_path", "source_path", "text"],
        search_params={"metric_type": "COSINE"},
    )
    hits = []
    for hit in results[0]:
        entity = hit.get("entity", {})
        hits.append(
            {
                "score": hit.get("distance"),
                "document_id": entity.get("document_id"),
                "heading_path": entity.get("heading_path"),
                "source_path": entity.get("source_path"),
                "text": entity.get("text"),
            }
        )

    # MVP: extractive answer. Replace this with Ollama/OpenAI later.
    answer = "\n\n".join(
        f"[{i+1}] {h['heading_path']}\n{h['text'][:700]}" for i, h in enumerate(hits)
    )
    return {"question": req.question, "answer": answer, "hits": hits}
