# Embedding Providers & Vector Database Guide

## Embedding Providers Comparison

The pipeline ships with **four embedding nodes pre-wired** — swap by connecting a different one to the Pinecone Vector Store node in the n8n workflow editor.

### Free / Open Source

| Provider | Model | Dims | Cost | Strengths | Limitations |
|----------|-------|------|------|-----------|-------------|
| **HuggingFace** *(active)* | `all-MiniLM-L6-v2` | 384 | Free | Zero cost, thousands of models, good quality | Rate limits on free tier, cold start latency |
| **Ollama** *(pre-wired)* | `nomic-embed-text` | 768 | Free | Full privacy, self-hosted, no API dependency | Requires dedicated server with GPU |

### Paid / Production-Grade

| Provider | Model | Dims | Cost | Best For |
|----------|-------|------|------|----------|
| **OpenAI** *(pre-wired)* | `text-embedding-3-small` | 1536 | ~$0.02/1M tokens | Industry standard, highest quality, easiest integration |
| **Google Vertex AI** *(pre-wired)* | `text-embedding-004` | 768 | ~$0.025/1M chars | Already on GCP, data stays in Google perimeter |
| **Cohere** | `embed-english-v3.0` | 1024 | ~$0.10/1M tokens | Enterprise search, domain-specific fine-tuning |

### Switching Providers

1. Open the n8n workflow editor
2. Disconnect the current embedding node from Pinecone Vector Store
3. Connect one of the pre-wired alternatives
4. Configure the credential for the new provider
5. **Important:** Recreate the Pinecone index with the new dimension count

> **Migration note:** You cannot mix vectors of different dimensionality in the same Pinecone index. When switching from MiniLM (384-dim) to OpenAI (1536-dim), create a new index.

---

## Vector Databases Comparison

### Purpose-Built vs SQL

| Aspect | SQL (PostgreSQL + pgvector) | Vector DB (Pinecone, Qdrant, Weaviate) |
|--------|---------------------------|---------------------------------------|
| **Search type** | Keyword matching (B-Tree, GIN, Full-Text) | Semantic similarity (HNSW, IVF, cosine) |
| **Example** | `"tasty apple"` → finds `"apple"` NOT `"fruit"` | `"tasty apple"` → finds `"sweet fruit"` AND `"pear"` |
| **Built-in embedding** | No — requires external function | Often yes (Pinecone Inference, Weaviate text2vec) |
| **Scale** | Good for structured + vector hybrid queries | Optimized for billions of vectors, sub-ms recall |

### Vector DB Options

| Database | Type | Hosting | Best For |
|----------|------|---------|----------|
| **Pinecone** *(used)* | Managed | Cloud | Zero-ops, serverless, production RAG |
| **Qdrant** | Self-hosted / Cloud | Both | Advanced filtering, on-premise privacy |
| **Weaviate** | Self-hosted / Cloud | Both | Multimodal search, built-in vectorizers |
| **ChromaDB** | Self-hosted | Local | Prototyping, local development |
| **Milvus** | Self-hosted / Cloud | Both | Enterprise scale, GPU acceleration |
| **pgvector** | Extension | PostgreSQL | Hybrid queries, existing Postgres infrastructure |

### Why Pinecone for This Pipeline?

Pinecone was chosen because it is fully managed (zero infrastructure), has native n8n integration via the LangChain node, and provides a generous free tier for development. The serverless architecture aligns with the event-driven design of the pipeline.

### When to Consider Alternatives

- **Privacy requirements:** Qdrant or Weaviate (self-hosted)
- **Existing PostgreSQL:** pgvector extension
- **Local prototyping:** ChromaDB
- **Enterprise scale:** Milvus with GPU acceleration
