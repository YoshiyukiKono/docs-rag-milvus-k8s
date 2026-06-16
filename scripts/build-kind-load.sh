#!/usr/bin/env bash
set -euo pipefail
IMAGE=${IMAGE:-docs-rag-milvus-k8s:dev}
docker build -t "$IMAGE" .
if command -v kind >/dev/null 2>&1; then
  kind load docker-image "$IMAGE"
else
  echo "kind not found; image built locally only. Push the image or load it into your cluster manually."
fi
