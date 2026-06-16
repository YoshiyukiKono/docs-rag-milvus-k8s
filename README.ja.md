
# docs-rag-milvus-k8s

[English](README.md) | 日本語

Kubernetes 上で動く、Milvus 中心の最小 RAG 実装です。

このリポジトリは、Markdown 文書を読み込み、見出しベースでチャンク化し、Embedding を生成し、Milvus に登録し、FastAPI 経由で検索できるところまでを確認するための MVP です。

## これは何か

このリポジトリは、以下の流れを最小構成で実装しています。

```text
Markdown 文書
  ↓
見出しベースでチャンク分割
  ↓
BGE Embedding 生成
  ↓
Milvus にベクトル登録
  ↓
FastAPI から検索
  ↓
関連チャンクを返す
````

現時点では、LLM による自然文回答生成までは行いません。
まずは「文書を Milvus に入れて、意味検索できる」ことを確認するための実験です。

## 主な構成要素

* **Milvus**
  ベクトルデータベースです。文書チャンクの Embedding を保存し、質問に近いチャンクを検索します。

* **FastAPI**
  検索APIを提供します。`/ingest` で文書登録、`/query` で検索します。

* **sentence-transformers / BGE**
  Markdownの本文と質問文をベクトルに変換します。デフォルトでは `BAAI/bge-small-en-v1.5` を使います。

* **Docker**
  FastAPIアプリケーションをコンテナ化します。

* **Kubernetes**
  Milvus、RAG API、文書投入Jobを動かします。

* **Makefile**
  よく使うコマンドを短く実行できるようにまとめています。

## このMVPでやること

* Markdown文書の読み込み
* Markdown見出しに基づくチャンク分割
* Embedding生成
* Milvus collection作成
* Milvusへの文書登録
* FastAPIによる検索API
* Kubernetes Jobによるサンプル文書投入

## このMVPではまだやらないこと

以下は将来の拡張候補です。

* PDFからMarkdownへの変換
* 章要約・節要約の生成
* 日本語翻訳レイヤー
* Ollama / OpenAI などによる回答生成
* MinIOへの成果物保存
* 非同期DAG実行
* ArgoCD対応
* 複数文書・複数コレクション管理

## 前提条件

以下が必要です。

* Kubernetes クラスタ
* kubectl
* Helm 3
* Docker
* デフォルト StorageClass
* kind（ローカルで試す場合）

## リポジトリ構成

```text
app/
  main.py              FastAPIアプリ本体
  chunker.py           Markdown見出しベースのチャンク分割
  ingest_once.py       Kubernetes Job用の文書投入処理
  requirements.txt     Python依存ライブラリ

sample_docs/
  suse-ai-mini.md      サンプル文書

deploy/
  helm/
    values-milvus-standalone.yaml
  k8s/
    00-namespace.yaml  Namespace作成
    10-app.yaml        API Deployment / Service
    20-ingest-job.yaml 文書投入Job

scripts/
  build-kind-load.sh   kind向けDocker image load補助
  query.sh             APIへの検索リクエスト

Dockerfile             APIコンテナ定義
Makefile               よく使う操作のショートカット
README.md              英語README
README.ja.md           日本語README
```

## kindで試す

ローカルに kind クラスタを作って試す場合です。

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

`make query` により、Rancherに関する検索リクエストが送られます。
JSON形式で、関連する文書チャンクが返れば成功です。

## 既存のK3s / RKE2クラスタで試す

まずDocker imageをビルドし、自分のレジストリへpushします。

```bash
docker build -t ghcr.io/YOUR_USER/docs-rag-milvus-k8s:dev .
docker push ghcr.io/YOUR_USER/docs-rag-milvus-k8s:dev
```

次に、以下のファイル内のimage名を自分のものに変更します。

```text
deploy/k8s/10-app.yaml
deploy/k8s/20-ingest-job.yaml
```

その後、Kubernetesへデプロイします。

```bash
kubectl apply -f deploy/k8s/00-namespace.yaml

helm repo add zilliztech https://zilliztech.github.io/milvus-helm/ || true
helm repo update

helm upgrade --install milvus zilliztech/milvus \
  -n docs-rag \
  -f deploy/helm/values-milvus-standalone.yaml

kubectl apply -f deploy/k8s/10-app.yaml

kubectl -n docs-rag wait \
  --for=condition=ready pod \
  -l app=docs-rag-api \
  --timeout=300s

kubectl apply -f deploy/k8s/20-ingest-job.yaml

kubectl -n docs-rag wait \
  --for=condition=complete job/docs-rag-ingest \
  --timeout=600s
```

検索します。

```bash
./scripts/query.sh "What is the role of Milvus in this MVP?"
```

## Makefileの説明

このリポジトリでは、操作を簡単にするために `make` コマンドを用意しています。

### build

```bash
make build
```

Docker imageをビルドします。

内部では以下を実行します。

```bash
docker build -t docs-rag-milvus-k8s:dev .
```

### kind-load

```bash
make kind-load
```

Docker imageをビルドし、kindクラスタに読み込ませます。
kindはローカルDocker imageをそのまま参照できないため、この操作が必要です。

### namespace

```bash
make namespace
```

`docs-rag` Namespaceを作成します。

### milvus

```bash
make milvus
```

Helmを使ってMilvusをデプロイします。

使用するvaluesは以下です。

```text
deploy/helm/values-milvus-standalone.yaml
```

このMVPでは、Milvusをstandalone構成で動かします。
本番構成ではなく、検証用の軽量構成です。

### app

```bash
make app
```

FastAPIアプリケーションをKubernetesへデプロイします。

対象ファイルは以下です。

```text
deploy/k8s/10-app.yaml
```

### wait

```bash
make wait
```

API PodがReadyになるまで待ちます。

### ingest

```bash
make ingest
```

サンプル文書をMilvusへ登録するKubernetes Jobを実行します。

対象ファイルは以下です。

```text
deploy/k8s/20-ingest-job.yaml
```

既存Jobがあれば削除してから再実行します。

### query

```bash
make query
```

サンプル検索を実行します。

内部では以下のような問い合わせを行います。

```text
What is the role of Rancher?
```

### clean

```bash
make clean
```

API、ingest Job、Milvusを削除します。

## Dockerfileの役割

`Dockerfile` は、FastAPIアプリケーションをKubernetesで動かすためのコンテナimageを作ります。

このimageには以下が含まれます。

* FastAPIアプリ
* Markdown chunker
* Milvus client
* sentence-transformers
* BGE embedding modelを利用するための依存関係

Kubernetes上では、このDocker imageを使って以下の2種類の処理を動かします。

```text
1. docs-rag-api
   常駐するFastAPIサーバ

2. docs-rag-ingest
   サンプル文書をMilvusに登録する一回限りのJob
```

同じimageをAPIとJobで使い回すことで、MVPをシンプルにしています。

## APIの使い方

まずport-forwardします。

```bash
kubectl -n docs-rag port-forward svc/docs-rag-api 18080:8080
```

### 文書投入

```bash
curl -s http://localhost:18080/ingest \
  -H 'Content-Type: application/json' \
  -d '{"reset": true}' | jq
```

`reset: true` を指定すると、既存collectionを作り直してから文書を投入します。

### 検索

```bash
curl -s http://localhost:18080/query \
  -H 'Content-Type: application/json' \
  -d '{"question":"What is the role of Rancher?", "top_k":3}' | jq
```

`top_k` は、関連チャンクを何件返すかを指定します。

## Milvus collection

デフォルトのcollection名は以下です。

```text
docs_rag_mvp
```

主なフィールドは以下です。

```text
id            primary key
vector        384次元のFLOAT_VECTOR
document_id   文書ID
heading_path  Markdown見出し階層
source_path   元ファイルパス
text          チャンク本文
```

デフォルトのEmbeddingモデルは以下です。

```text
BAAI/bge-small-en-v1.5
```

このモデルは384次元のベクトルを生成します。

## このリポジトリの位置づけ

このリポジトリは、Research Fabric Labから生まれた実験ですが、Research Fabric Lab専用ではありません。

Research Fabric Lab固有の以下には依存しません。

* CRD
* App of Apps
* MinIO bucket
* lab.localドメイン
* 特定のHarvester構成
* 特定のRancher構成

任意のKubernetesクラスタで動かせる、独立したMVPとして管理します。

## 今後の発展案

次の段階では、以下を追加すると面白いです。

1. PDF入力対応
   `marker` や `pymupdf4llm` を使い、PDFをMarkdown化する。

2. 章要約・節要約
   本文チャンクだけでなく、章や節の自然言語要約も検索対象にする。

3. 日本語読解レイヤー
   原文は英語で保持し、日本語の読書メモ・要約・用語辞書を派生データとして持つ。

4. LLM回答生成
   Milvusで取得したチャンクをOllamaやOpenAIに渡し、自然文回答を生成する。

5. MinIO連携
   raw PDF、Markdown、chunks JSON、embedding結果をartifactとして保存する。

6. GPU / Slurm連携
   Embeddingや要約生成をGPUノードまたはSlurm backendへオフロードする。


