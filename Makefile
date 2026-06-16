IMAGE ?= docs-rag-milvus-k8s:dev
NS ?= docs-rag

build:
	docker build -t $(IMAGE) .

kind-load: build
	kind load docker-image $(IMAGE)

namespace:
	kubectl apply -f deploy/k8s/00-namespace.yaml

milvus: namespace
	helm repo add zilliztech https://zilliztech.github.io/milvus-helm/ || true
	helm repo update
	helm upgrade --install milvus zilliztech/milvus -n $(NS) -f deploy/helm/values-milvus-standalone.yaml

app:
	kubectl apply -f deploy/k8s/10-app.yaml

wait:
	kubectl -n $(NS) wait --for=condition=ready pod -l app=docs-rag-api --timeout=300s

ingest:
	kubectl -n $(NS) delete job docs-rag-ingest --ignore-not-found=true
	kubectl apply -f deploy/k8s/20-ingest-job.yaml
	kubectl -n $(NS) wait --for=condition=complete job/docs-rag-ingest --timeout=600s

query:
	./scripts/query.sh "What is the role of Rancher?"

clean:
	kubectl delete -f deploy/k8s/20-ingest-job.yaml --ignore-not-found=true
	kubectl delete -f deploy/k8s/10-app.yaml --ignore-not-found=true
	helm uninstall milvus -n $(NS) || true
