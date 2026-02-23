# n8n RAG Pipeline

![n8n](https://img.shields.io/badge/n8n-Workflow_Automation-ff6d5a?logo=n8n&logoColor=white)
![GCP](https://img.shields.io/badge/Google_Cloud-Event--Driven-4285f4?logo=googlecloud&logoColor=white)
![Pinecone](https://img.shields.io/badge/Pinecone-Vector_DB-000000?logo=pinecone)
![HuggingFace](https://img.shields.io/badge/HuggingFace-Embeddings-ffd21e?logo=huggingface&logoColor=black)
![Python](https://img.shields.io/badge/Python-3.12-3776ab?logo=python&logoColor=white)
![Tests](https://img.shields.io/badge/Tests-Passing-10b981?logo=pytest)
![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)

> **Upload a PDF → vectors appear in Pinecone.** Fully automated, zero human intervention.

Production-grade, event-driven document vectorization pipeline built with **n8n**, **Google Cloud**, **HuggingFace**, and **Pinecone**. Upload a PDF to a GCS bucket → Cloud Function fires → n8n extracts text, chunks it, generates embeddings, and upserts vectors into Pinecone — with a `.vectors.json` archive saved back to GCS.

```
PDF Upload → GCS → Cloud Function → n8n → Extract → Chunk → Embed → Pinecone
                                                                  ↘ Archive → GCS
```

![Pipeline Architecture](docs/images/pipeline_architecture.png)

---

## Key Features

| Feature | Description |
|---------|-------------|
| **Event-Driven** | GCS upload triggers automatic processing via Eventarc + Cloud Function |
| **10-Node Pipeline** | Webhook → Filter → Normalize → Download → Extract → Split → Embed → Upsert → Log → Archive |
| **4 Embedding Providers** | HuggingFace (active), OpenAI, Vertex AI, Ollama — all pre-wired, swap in one click |
| **Anti-Loop Protection** | Dual filter prevents `.vectors.json` archives from re-triggering the pipeline |
| **Dual Cloud Functions** | Node.js 22 + Python 3.12 — choose based on team preference |
| **Standalone Chunker** | CLI tool with recursive splitting, configurable overlap, JSON/text output |
| **Import-Ready Workflow** | Drop the JSON into n8n, configure credentials, activate — pipeline runs |
| **Tested & CI/CD** | pytest suite + GitHub Actions pipeline validates on every push |

---

## Architecture

```
┌──────────────┐   object.finalize    ┌──────────────────┐    POST webhook     ┌──────────────────────────────────────────┐
│              │ ───────────────────→  │                  │ ──────────────────→  │              n8n Workflow                 │
│  GCS Bucket  │                      │  Cloud Function   │                     │                                          │
│  (PDF upload)│                      │  (notifyN8N)      │                     │  Webhook → IF → Get PDF → Extract Text   │
│              │ ←─────────────────── │                  │                     │  → Chunk → Embed → Pinecone Upsert      │
│              │   .vectors.json      └──────────────────┘                     │  → Archive .vectors.json → GCS          │
└──────────────┘                                                               └──────────────────────────────────────────┘
```

### Pipeline Stages

| # | Stage | n8n Node | What It Does |
|---|-------|----------|--------------|
| 1 | **Trigger** | Webhook (POST) | Receives event from Cloud Function with file metadata |
| 2 | **Filter** | IF | Accepts only `.pdf`; rejects `.vectors.json` to prevent loops |
| 3 | **Normalize** | Edit Fields | Extracts `bucket` and `name` into clean fields |
| 4 | **Download** | GCS Get Object | Fetches the PDF binary from Cloud Storage |
| 5 | **Extract** | Extract from File | Converts PDF binary to raw text |
| 6 | **Load & Split** | Document Loader + Text Splitter | 2000-char chunks with 200-char overlap |
| 7 | **Embed** | HuggingFace Inference | 384-dim vectors via `all-MiniLM-L6-v2` |
| 8 | **Store** | Pinecone Vector Store | Upserts vectors + metadata into `rag-minilm-384` index |
| 9 | **Log** | Edit Fields1 | Records status, chunk count, source filename |
| 10 | **Archive** | Code → Convert → GCS | Saves `.vectors.json` back to the bucket |

![n8n Workflow — Live Pipeline](docs/images/n8n_workflow_demo.png)

*The complete vectorization workflow running on [agihive.app.n8n.cloud](https://agihive.app.n8n.cloud)*

---

## Project Structure

```
n8n-rag-pipeline/
├── README.md
├── LICENSE
├── .env.example                              # Environment variables template
├── .gitignore
│
├── cloud-function/                           # GCS → n8n event bridge
│   ├── index.js                              # Cloud Function — Node.js 22
│   ├── main.py                               # Cloud Function — Python 3.12
│   ├── package.json                          # Node.js dependencies
│   └── requirements.txt                      # Python dependencies
│
├── workflow/
│   └── n8n-vectorization-workflow.json        # ⬇ Import directly into n8n
│
├── scripts/
│   └── chunker.py                            # Standalone text chunker (CLI + library)
│
├── tests/
│   ├── test_chunker.py                       # Chunker unit + CLI tests
│   └── test_cloud_function.py                # Cloud Function logic tests
│
├── docs/
│   ├── architecture.md                       # Architecture deep-dive & ADRs
│   ├── embedding-alternatives.md             # Embedding providers & vector DB guide
│   └── images/
│       ├── pipeline_architecture.png          # Architecture visualization
│       ├── engineering_quality.png            # Capabilities overview
│       ├── n8n_workflow_demo.png              # n8n Editor screenshot
│       └── gcs_bucket_demo.png               # GCS bucket screenshot
│
└── .github/
    └── workflows/
        └── ci.yml                            # CI: test + lint + validate
```

![Engineering Quality](docs/images/engineering_quality.png)

---

## Quick Start

### 1. Deploy the Cloud Function

```bash
cd cloud-function/

# Node.js version
gcloud functions deploy notifyN8N \
  --gen2 --runtime=nodejs22 --region=europe-west1 \
  --source=. --entry-point=notifyN8N \
  --trigger-event-filters="type=google.cloud.storage.object.v1.finalized" \
  --trigger-event-filters="bucket=YOUR_BUCKET_NAME"

# OR Python version
gcloud functions deploy gcs-to-n8n \
  --gen2 --runtime=python312 --region=europe-west1 \
  --source=. --entry-point=gcs_to_n8n \
  --trigger-event-filters="type=google.cloud.storage.object.v1.finalized" \
  --trigger-event-filters="bucket=YOUR_BUCKET_NAME"
```

### 2. Import the n8n Workflow

1. Open your n8n instance → **Workflows → Import from File**
2. Select `workflow/n8n-vectorization-workflow.json`
3. Configure credentials for GCS, HuggingFace, and Pinecone (see [Credentials Setup](#credentials-setup))
4. Activate the workflow

### 3. Test

```bash
gsutil cp your-document.pdf gs://YOUR_BUCKET_NAME/
```

Within seconds: PDF processed → vectors in Pinecone → `.vectors.json` archive appears alongside the original.

![GCS Bucket — Processed Files](docs/images/gcs_bucket_demo.png)

*The `for_vectorization` bucket showing processed files: source PDF → generated `.vectors.json` archive.*

---

## Cloud Function

Two implementations provided — use **one or the other**. They do the same thing.

| Function | Language | Source |
|----------|----------|--------|
| `notifyN8N` | Node.js 22 (ES Modules) | `cloud-function/index.js` |
| `gcs-to-n8n` | Python 3.12 | `cloud-function/main.py` |

Both are triggered by GCS `object.finalize` events, forward file metadata to the n8n webhook, and include output-file filtering to prevent infinite loops.

---

## n8n Workflow — Node by Node

> **Import-ready:** The `workflow/n8n-vectorization-workflow.json` is the actual exported workflow. Import directly into n8n and replace credential IDs with your own.

### Webhook Trigger
Receives HTTP POST from Cloud Function containing file metadata (`bucket`, `name`, `contentType`, `size`).

### IF — Filter
Passes only `.pdf` files and blocks `.vectors.json` to prevent infinite re-processing loops. The second condition is the critical anti-loop guard.

### Edit Fields → GCS Get Object → Extract from File
Normalizes fields, downloads PDF binary from GCS, converts to raw text.

### Pinecone Vector Store Insert + Sub-Nodes

The core AI stage connects three sub-nodes:

- **Embeddings HuggingFace Inference** — `all-MiniLM-L6-v2`, 384-dim vectors
- **Default Data Loader** — loads text with start_index metadata
- **Recursive Character Text Splitter** — 2000 chunk size, 200 overlap

### Pre-Wired Alternative Embedding Nodes

| Node | Provider | When to Use |
|------|----------|-------------|
| **OpenAI Embeddings** | `text-embedding-3-small` | Industry standard, highest quality |
| **Embeddings Google Vertex** | `text-embedding-004` | Already on GCP, data stays in Google perimeter |
| **Embeddings Ollama** | Self-hosted | Full privacy, zero API cost |

### Archive Stage
JavaScript Code node collects all chunks → Convert to File → GCS Create Object saves `.vectors.json` back to the bucket.

---

## Credentials Setup

### HuggingFace API Token
1. Go to [huggingface.co](https://huggingface.co) → **Settings → Access Tokens**
2. Create a **Read** token, name it `n8n-embeddings`
3. In n8n: **Settings → Credentials → HuggingFace API** → paste token

### Pinecone Index
Create with **manual configuration** (not integrated inference):

| Setting | Value | Why |
|---------|-------|-----|
| **Dimensions** | `384` | Matches `all-MiniLM-L6-v2` output |
| **Metric** | `cosine` | Best for semantic similarity |
| **Integrated inference** | Disabled | We handle embeddings externally |

### Google Cloud Storage
1. Create service account → grant `roles/storage.objectAdmin` on your bucket
2. Download JSON key file
3. In n8n: **Credentials → Google Cloud Storage (OAuth2)** → upload key

---

## IAM & Permissions

| Component | Service Account | Roles |
|-----------|----------------|-------|
| **Cloud Function** | Compute Engine default SA | `eventarc.eventReceiver`, `run.invoker` |
| **Eventarc SA** | `service-{NUM}@gcp-sa-eventarc.iam.gserviceaccount.com` | `eventarc.eventReceiver` (project-level) |
| **n8n — GCS** | n8n service account | `storage.objectAdmin` |
| **Deployment** | Your user or CI account | `cloudfunctions.developer`, `cloudbuild.builds.editor` |

### Critical: Eventarc Permission

```bash
gcloud projects add-iam-policy-binding YOUR_PROJECT_ID \
  --member="serviceAccount:service-YOUR_PROJECT_NUMBER@gcp-sa-eventarc.iam.gserviceaccount.com" \
  --role="roles/eventarc.eventReceiver"
```

### Required APIs

Enable in **APIs & Services**: Cloud Functions, Cloud Run, Eventarc, Cloud Storage, Artifact Registry, Cloud Build.

---

## Standalone Chunker

The `scripts/chunker.py` is a fully independent CLI tool and importable library.

```bash
# CLI usage
python scripts/chunker.py --input document.txt --chunk-size 2000 --overlap 200
python scripts/chunker.py --input doc.txt --output chunks.json
cat document.txt | python scripts/chunker.py --chunk-size 1000

# As library
from scripts.chunker import recursive_split
chunks = recursive_split(text, chunk_size=2000, overlap=200)
```

---

## Embedding Providers Comparison

| Provider | Model | Dims | Cost | Best For |
|----------|-------|------|------|----------|
| **HuggingFace** *(active)* | `all-MiniLM-L6-v2` | 384 | Free | Development, moderate usage |
| **OpenAI** *(pre-wired)* | `text-embedding-3-small` | 1536 | ~$0.02/1M tokens | Production, highest quality |
| **Google Vertex** *(pre-wired)* | `text-embedding-004` | 768 | ~$0.025/1M chars | GCP-native, data sovereignty |
| **Ollama** *(pre-wired)* | `nomic-embed-text` | 768 | Free | Self-hosted, full privacy |

> **Switching providers requires recreating the Pinecone index** with new dimensions.

For deep-dive including MTEB scores and migration paths, see [`docs/embedding-alternatives.md`](docs/embedding-alternatives.md).

---

## Testing

```bash
# Install test dependencies
pip install pytest requests functions-framework

# Run all tests
pytest tests/ -v

# Run specific test
pytest tests/test_chunker.py -v
```

---

## Production Recommendations

| Component | Recommendation | Rationale |
|-----------|---------------|-----------|
| **Embedding** | Migrate to **Vertex AI** (`text-embedding-004`) | Zero egress cost, data stays within Google perimeter |
| **Vector DB** | Stay on **Pinecone** | Managed, serverless, zero-ops |
| **Chunking** | Keep Text Splitter node or Python Code | Python gives more control over metadata |
| **ML in Python?** | **Don't.** | Loading `sentence-transformers` in n8n Cloud will OOM-kill the instance |

---

## Troubleshooting

| Symptom | Cause | Fix |
|---------|-------|-----|
| Cloud Function doesn't fire | Eventarc misconfigured | Verify trigger = `object.finalized`, bucket name exact match |
| `403 Forbidden` on GCS | Missing IAM roles | Grant `objectViewer`/`objectAdmin` to n8n SA |
| Infinite loop | `.vectors.json` re-triggers pipeline | Ensure IF node filters out `.vectors.json` |
| Empty embeddings | HuggingFace rate limit | Check token validity, switch to Vertex AI |
| Pinecone upsert fails | Dimension mismatch | Index dims must match model output (384 for MiniLM) |
| n8n OOM crash | ML model in Code node | Never load `sentence-transformers` in n8n |

---

## Roadmap

- [ ] DOCX and TXT file support (additional extractors)
- [ ] Batch processing mode for bulk uploads
- [ ] Terraform/Pulumi IaC for GCP infrastructure
- [ ] Vector deduplication (skip already-processed files)
- [ ] Prometheus metrics endpoint for Cloud Function
- [ ] Retry logic with exponential backoff
- [ ] Multi-namespace routing based on file path

---

## Contributing

Contributions welcome — especially: DOCX/TXT support, additional vector DB integrations, batch processing mode, and Terraform/Pulumi IaC for the GCP infrastructure.

## License

[MIT](LICENSE)

**Author:** Lasha Amashukeli
