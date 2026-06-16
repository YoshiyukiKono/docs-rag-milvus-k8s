# docs-rag-milvus-k8s

Milvus-centered RAG MVP that runs on Kubernetes.

This repository is intentionally small: it proves the full path from Markdown documents to chunking, embeddings, Milvus indexing, and query-time retrieval. It is designed as a weekend MVP for a future `Document Intelligence Runtime`.

## What this MVP does

```text
Markdown docs
  ↓ heading-based chunker
sentence-transformers / BGE embedding
  ↓
Milvus collection
  ↓
FastAPI query endpoint
  ↓
extractive RAG-style answer with retrieved source chunks
```

The default corpus is `sample_docs/suse-ai-mini.md`.

## What this MVP deliberately does not do yet

- PDF-to-Markdown conversion
- chapter/section synopsis generation
- Japanese translation layer
- Ollama/OpenAI answer synthesis
- MinIO artifact storage
- async DAG execution
- ArgoCD packaging

Those are next steps after the Milvus path is proven.

## Prerequisites

- Kubernetes cluster
- Helm 3
- Docker
- A default StorageClass
- Optional: `kind` for local testing

Milvus is deployed through the official Helm chart repository now hosted at `https://zilliztech.github.io/milvus-helm/`.

## Quick start on kind

```bash
kind create cluster --name docs-rag
make kind-load
make milvus
kubectl -n docs-rag get pods
make app
make wait
make ingest
make query
```

Expected result: JSON output containing retrieved chunks about Rancher or Milvus.

## Quick start on an existing K3s/RKE2 cluster

Build and push the image to your registry:

```bash
docker build -t ghcr.io/YOUR_USER/docs-rag-milvus-k8s:dev .
docker push ghcr.io/YOUR_USER/docs-rag-milvus-k8s:dev
```

Edit `deploy/k8s/10-app.yaml` and `deploy/k8s/20-ingest-job.yaml` to use your image.

Then:

```bash
kubectl apply -f deploy/k8s/00-namespace.yaml
helm repo add zilliztech https://zilliztech.github.io/milvus-helm/ || true
helm repo update
helm upgrade --install milvus zilliztech/milvus \
  -n docs-rag \
  -f deploy/helm/values-milvus-standalone.yaml

kubectl apply -f deploy/k8s/10-app.yaml
kubectl -n docs-rag wait --for=condition=ready pod -l app=docs-rag-api --timeout=300s
kubectl apply -f deploy/k8s/20-ingest-job.yaml
kubectl -n docs-rag wait --for=condition=complete job/docs-rag-ingest --timeout=600s
./scripts/query.sh "What is the role of Milvus in this MVP?"
```

## API

Port-forward:

```bash
kubectl -n docs-rag port-forward svc/docs-rag-api 18080:8080
```

Ingest:

```bash
curl -s http://localhost:18080/ingest \
  -H 'Content-Type: application/json' \
  -d '{"reset": true}' | jq
```

Query:

```bash
curl -s http://localhost:18080/query \
  -H 'Content-Type: application/json' \
  -d '{"question":"What is the role of Rancher?", "top_k":3}' | jq
```

## Collection schema

Milvus collection: `docs_rag_mvp`

Fields:

- `id`: primary key
- `vector`: FLOAT_VECTOR, 384 dimensions
- `document_id`
- `heading_path`
- `source_path`
- `text`

The default embedding model is `BAAI/bge-small-en-v1.5`, which emits 384-dimensional vectors.

## Repository layout

```text
app/
  main.py              FastAPI + Milvus + embedding
  chunker.py           Markdown heading-based chunker
  ingest_once.py       Kubernetes Job entrypoint
  requirements.txt
sample_docs/
  suse-ai-mini.md      tiny built-in corpus
deploy/
  helm/
    values-milvus-standalone.yaml
  k8s/
    00-namespace.yaml
    10-app.yaml
    20-ingest-job.yaml
scripts/
  build-kind-load.sh
  query.sh
Dockerfile
Makefile
```

## Next steps

Recommended next iteration:

1. Add `pdfs/` input and `marker` or `pymupdf4llm` conversion.
2. Add `chapter_synopsis` and `section_synopsis` nodes as searchable records.
3. Add optional Ollama answer synthesis.
4. Store raw/normalized/chunked artifacts in MinIO.
5. Package as ArgoCD Application.
