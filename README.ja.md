
## docs-rag-milvus

 Document Intelligence 実験プロジェクトです。

本プロジェクトは、PDFや技術文書を構造化された知識として取り込み、Milvusを利用した検索型AI（RAG）の基盤を構築することを目的としています。

最初のMVPとして、以下の機能を実装しています。

* PDF / Markdown 文書の取り込み
* Markdown見出しベースのチャンク分割
* Embedding生成
* Milvusへの登録
* 類似検索
* FastAPIによる検索API

将来的には以下を検討しています。

* 章要約（Chapter Synopsis）
* 節要約（Section Synopsis）
* 用語辞書（Glossary）
* 多言語対応
* MinIO連携
* SlurmによるGPUオフロード
* Knowledge Graph化

---

## アーキテクチャ

```text
Markdown
    ↓
Chunking
    ↓
Embedding
    ↓
Milvus
    ↓
Retriever
    ↓
API
```

本MVPでは、シンプルなRAG構成を採用しています。

将来的には、

```text
Document Tree
    ↓
Chapter Synopsis
    ↓
Section Synopsis
    ↓
Chunk
```

という階層的な知識表現を追加する予定です。

---

## 前提条件

以下の環境を想定しています。

* Kubernetes 1.30+
* kubectl
* Helm 3
* Python 3.11+

動作確認環境

* Harvester
* Rancher
* K3s

---

## クイックスタート

### Milvusのデプロイ

```bash
helm repo add milvus https://zilliztech.github.io/milvus-helm/
helm repo update

helm install milvus milvus/milvus \
  -n milvus \
  --create-namespace
```

Milvus Podが起動していることを確認します。

```bash
kubectl get pods -n milvus
```

---

### APIのデプロイ

```bash
kubectl apply -f kubernetes/
```

確認

```bash
kubectl get pods
```

---

### サンプルデータ投入

```bash
python scripts/ingest.py \
  samples/sample.md
```

---

### 検索

```bash
curl \
  "http://localhost:8000/search?q=What is Rancher?"
```

---

## ディレクトリ構成

```text
app/
  FastAPI application

scripts/
  Ingest and utility scripts

kubernetes/
  Deployment manifests

samples/
  Sample documents

README.md
```

---

## 今後のロードマップ

### Phase 1

* Markdown → Milvus
* 基本検索

### Phase 2

* PDF → Markdown
* Marker連携

### Phase 3

* Chapter Synopsis
* Section Synopsis

### Phase 4

* Knowledge Graph
* Cross-document retrieval

### Phase 5

* Slurm GPU Backend
* Distributed Embedding

---

# Research Fabric Labとの関係

本プロジェクトは Research Fabric Lab における

> 「文書を知識として扱う」

ための最初の実験です。

一般的なRAGシステムの構築を目的とするものではなく、

* 技術文書
* 数学書
* OSSドキュメント
* 研究ノート

を対象とした、Document Intelligence Runtime の基礎検証として位置付けています。

