# Architecture & Design Decisions

## System Overview

The n8n RAG Pipeline is an event-driven document vectorization system that converts uploaded PDFs into searchable vector embeddings, stored in Pinecone for Retrieval-Augmented Generation (RAG) queries.

```
User → GCS (upload PDF) → Eventarc → Cloud Function → n8n Webhook
                                                          │
                                    ┌─────────────────────┘
                                    ▼
                              IF (filter PDFs)
                                    │
                              Edit Fields (normalize)
                                    │
                              GCS Get Object (download)
                                    │
                              Extract from File (PDF → text)
                                    │
                              Text Splitter (2000c / 200 overlap)
                                    │
                              HuggingFace Embeddings (384-dim)
                                    │
                         ┌──────────┴──────────┐
                         ▼                      ▼
                   Pinecone Upsert        Archive to GCS
                   (rag-minilm-384)       (.vectors.json)
```

---

## Architecture Decision Records

### ADR-001: n8n as Orchestration Layer

**Status:** Accepted

**Context:** Need a workflow engine to orchestrate the multi-step vectorization pipeline without custom server code.

**Decision:** Use n8n Cloud as the orchestration layer rather than building a custom Python/Node.js service.

**Rationale:**
- Visual workflow editor accelerates development and debugging
- Built-in LangChain nodes for embedding, splitting, and vector store operations
- Native GCS integration with OAuth2 credentials
- Zero infrastructure to manage (n8n Cloud)
- Easy to swap embedding providers by reconnecting nodes
- Non-developers can understand and modify the pipeline

**Trade-offs:**
- Less control over error handling compared to custom code
- ML library limitations (no `sentence-transformers` in n8n runtime)
- Vendor dependency on n8n Cloud availability

---

### ADR-002: Cloud Function as Event Bridge

**Status:** Accepted

**Context:** n8n cannot directly subscribe to GCS bucket events. Need a bridge between GCS and the n8n webhook.

**Decision:** Deploy a lightweight Cloud Function (Gen2) that forwards GCS `object.finalized` events to the n8n webhook.

**Rationale:**
- Minimal code (~30 lines), single responsibility
- Scale-to-zero (pay only per invocation)
- Native Eventarc integration for GCS events
- Dual implementation (Node.js + Python) for team flexibility
- Gen2 functions run on Cloud Run, inheriting its scaling model

---

### ADR-003: HuggingFace as Default Embedding Provider

**Status:** Accepted

**Context:** Need embeddings for the vectorization pipeline. Multiple providers available with different trade-offs.

**Decision:** Default to HuggingFace Inference API (`all-MiniLM-L6-v2`, 384-dim) with three pre-wired alternatives.

**Rationale:**
- Zero cost for moderate usage (no API billing)
- Good quality for general-purpose RAG (384-dim captures semantic similarity well)
- Thousands of alternative models available on HuggingFace Hub
- Pre-wired alternatives (OpenAI, Vertex AI, Ollama) enable easy migration
- 384-dim vectors are storage-efficient (vs 1536-dim for OpenAI)

**Migration path:** When ready for production, switch to Vertex AI (`text-embedding-004`) to keep data within Google perimeter and eliminate cross-cloud egress.

---

### ADR-004: Pinecone as Vector Database

**Status:** Accepted

**Context:** Need a vector database for storing and querying embeddings.

**Decision:** Use Pinecone with manual configuration (no integrated inference) and cosine similarity metric.

**Rationale:**
- Fully managed, serverless (no infrastructure to maintain)
- Native n8n integration via LangChain node
- Cosine similarity is the standard metric for semantic search
- Namespace isolation supports multi-tenant or multi-document organization
- Free tier sufficient for development and testing

---

### ADR-005: Anti-Loop Pattern via IF Node

**Status:** Accepted

**Context:** The pipeline writes `.vectors.json` back to the same GCS bucket, which triggers the Cloud Function again, creating an infinite processing loop.

**Decision:** Implement a dual-filter IF node that checks file extension AND rejects `.vectors.json` files.

**Rationale:**
- Defense in depth: filter at both Cloud Function level AND n8n workflow level
- IF node is the first processing step, rejecting loops immediately
- No wasted compute on downstream nodes for output files
- Pattern is visible in the workflow editor for easy understanding
