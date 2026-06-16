# SUSE AI Mini Guide

## Overview

SUSE AI can be understood as an enterprise AI platform direction that brings together Kubernetes, Rancher-based management, application delivery, observability, and curated AI components. In this MVP document, the goal is not to reproduce official documentation, but to provide a small corpus for testing Milvus-based retrieval.

## Rancher Role

Rancher provides a management plane for Kubernetes clusters. In an AI platform scenario, Rancher can help operate clusters that host model serving, vector databases, pipelines, and observability components.

## Application Collection

SUSE Application Collection provides curated software artifacts that can be deployed into Kubernetes environments. In an AI-oriented stack, components such as vector databases, model-serving runtimes, and supporting services can be packaged and delivered through this model.

## Milvus Role

Milvus is a vector database. It stores embeddings generated from text chunks, images, or other unstructured data. For RAG, Milvus is used to retrieve chunks semantically close to a user query.

## MVP Architecture

The MVP architecture contains a FastAPI application, a sentence-transformers embedding model, and a Milvus collection. Markdown documents are chunked by heading, embedded, and inserted into Milvus. Queries are embedded and searched against the same collection.

## Future Work

Future iterations can add chapter synopsis nodes, section synopsis nodes, PDF-to-Markdown conversion, Ollama-based answer generation, OpenAI integration, MinIO artifact storage, and Kubernetes-native workflow execution.
