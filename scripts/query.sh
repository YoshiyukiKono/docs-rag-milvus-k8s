#!/usr/bin/env bash
set -euo pipefail
QUESTION=${1:-"What is the role of Milvus in this MVP?"}
kubectl -n docs-rag port-forward svc/docs-rag-api 18080:8080 >/tmp/docs-rag-portforward.log 2>&1 &
PF_PID=$!
trap 'kill $PF_PID 2>/dev/null || true' EXIT
sleep 2
curl -s http://localhost:18080/query \
  -H 'Content-Type: application/json' \
  -d "{\"question\": \"$QUESTION\", \"top_k\": 3}" | python -m json.tool
