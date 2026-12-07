# AccuKnox AI Security Engineer Trainee — Submission Response Worksheet

> [!IMPORTANT]
> Before exporting this document to Word/PDF under your name (`<Your_Full_Name>.pdf` / `.docx`), personalize the sections marked **`[YOUR INPUT REQUIRED]`**, rewrite the technical explanations in your own words, and replace `<YOUR_GITHUB_REPO_URL>` after pushing this repository to GitHub.

---

## Problem Statement 1 — Code & Database Links

1. **API Data Retrieval & Storage (Books → SQLite)**
   - Implementation: [`problem_1_api_sqlite/books_api.py`](../problem_1_api_sqlite/books_api.py), [`problem_1_api_sqlite/database.py`](../problem_1_api_sqlite/database.py), [`problem_1_api_sqlite/config.py`](../problem_1_api_sqlite/config.py)
   - Live Open Library API verified (`10` records fetched and stored in `database/books.db`).

2. **Data Processing & Visualization (Student Scores → Bar Chart)**
   - Implementation: [`problem_2_visualization/student_scores.py`](../problem_2_visualization/student_scores.py), [`problem_2_visualization/api_client.py`](../problem_2_visualization/api_client.py), [`problem_2_visualization/visualization.py`](../problem_2_visualization/visualization.py)
   - Generated chart: `charts/student_scores.png` (Overall Average: `84.69`, Highest: `96.00`, Lowest: `68.00`).

3. **CSV Data Import to Database (Users CSV → SQLite)**
   - Implementation: [`problem_3_csv_database/csv_import.py`](../problem_3_csv_database/csv_import.py), [`problem_3_csv_database/database.py`](../problem_3_csv_database/database.py), [`problem_3_csv_database/validators.py`](../problem_3_csv_database/validators.py)
   - Verified with `data/users.csv` (`5` inserted, `1` duplicate, `2` invalid logged to `data/rejected_rows.csv`).

4. **Link to Most Complex Python Code**
   - **`[YOUR INPUT REQUIRED]`**: Replace with your GitHub link (for example, `<YOUR_GITHUB_REPO_URL>/blob/main/problem_3_csv_database/csv_import.py` or a more complex Python module from your portfolio).

5. **Link to Most Complex Database Code**
   - **`[YOUR INPUT REQUIRED]`**: Replace with your GitHub link (for example, `<YOUR_GITHUB_REPO_URL>/blob/main/problem_1_api_sqlite/database.py` or a more complex schema/query module from your portfolio).

---

## Problem Statement — Assignment 2

### 1. Self-Rating (`A` = code independently, `B` = code under supervision, `C` = little/no understanding)

**`[YOUR INPUT REQUIRED — Select A, B, or C honestly for each]`**

| Area | Rating (`A` / `B` / `C`) | Notes / Evidence |
| --- | --- | --- |
| **LLM** | `[A / B / C]` | e.g., API integration, prompt engineering, RAG pipelines |
| **Deep Learning** | `[A / B / C]` | e.g., PyTorch / neural network training & inference |
| **AI** | `[A / B / C]` | e.g., agentic workflows, evaluation, AI security |
| **ML** | `[A / B / C]` | e.g., scikit-learn, data preprocessing, metrics |

---

### 2. Key Architectural Components of an LLM-Based Chatbot

An enterprise-ready LLM chatbot separates **user interaction**, **context retrieval**, **safety guardrails**, and **model inference** into distinct layers so the system remains accurate, auditable, and resilient against prompt injection or data leakage.

```mermaid
flowchart LR
    U["User / Client UI"] --> GW["API Gateway & Auth\n(Rate Limit, RBAC)"]
    GW --> IG["Input Guardrails\n(PII Redaction, Prompt-Injection Filter)"]
    IG --> ORC["Orchestrator\n(Prompt Builder + Conversation Memory)"]
    ORC --> RET["Retriever\n(Embedding Model + Vector DB)"]
    RET --> ORC
    ORC --> LLM["LLM Inference\n(Hosted API or Local Model)"]
    LLM --> OG["Output Guardrails\n(Schema Check, Grounding, Secret Scan)"]
    OG --> U
    ORC --> OBS["Observability & Audit Logs\n(Latency, Tokens, Security Events)"]
```

| Component | High-Level Responsibility |
| --- | --- |
| **1. API Gateway & Auth** | Authenticates users, enforces role-based access control (RBAC), and applies rate/token quotas to prevent abuse. |
| **2. Input Guardrails** | Validates input length, detects prompt-injection patterns, and masks sensitive PII/secrets before sending text to the LLM. |
| **3. Conversation Memory** | Stores recent turns (short-term sliding window or summarized session state) so multi-turn questions retain context without overflowing the context window. |
| **4. Knowledge Ingestion & Retriever (RAG)** | Chunks trusted documents, generates embeddings, and retrieves top-$k$ relevant passages from a vector database with metadata/ACL filtering. |
| **5. Prompt Orchestrator** | Combines system instructions, retrieved context (clearly delimited as untrusted/reference data), and conversation history into a structured prompt. |
| **6. LLM Inference Layer** | Calls the underlying foundation model with strict timeouts, retry/fallback policies, and deterministic parameters (e.g., low temperature for factual tasks). |
| **7. Output Guardrails** | Validates structured output (JSON schema), checks for hallucinated citations or leaked system prompts, and sanitizes output before rendering. |
| **8. Observability & Audit Logging** | Records latency, token usage, retrieval scores, and security blocks (without logging raw secrets or unmasked PII). |

---

### 3. Vector Databases & Selection for a Hypothetical Problem

#### What Is a Vector Database?
A **vector database** is a specialized storage and indexing engine designed to store high-dimensional numerical arrays (**embeddings**—typically 384 to 3,072 floats generated by an embedding model) alongside structured metadata and raw text. Unlike traditional relational databases that match exact strings or numeric ranges (`WHERE title = ...`), a vector database uses **Approximate Nearest Neighbor (ANN)** indexes (such as **HNSW** or **IVF-PQ**) and similarity metrics (**cosine similarity**, **dot product**, or **Euclidean distance**) to retrieve semantically similar items in milliseconds.

#### Hypothetical Problem: *Enterprise Security Policy & CVE Triage Assistant*
Suppose an AI Security team needs an internal chatbot that answers engineer questions across **500,000+ security advisories, Kubernetes/cloud misconfiguration policies, and internal runbooks**, where:
- Engineers frequently search using exact CVE IDs (`CVE-2024-3094`) **and** natural-language descriptions (*"how to mitigate unauthenticated SSRF in Python services"*).
- Access must respect team permissions (e.g., `visibility = "internal"` vs. `"restricted"`).
- Data cannot leave the organization's VPC.

#### Chosen Vector Database: **Qdrant** (or **PostgreSQL + `pgvector`** for smaller footprints)
For this problem, **Qdrant** is a strong choice because:
1. **Payload Filtering Before/During HNSW Search**: Qdrant natively combines ANN vector search with strict metadata filtering (`tenant_id`, `classification_level`, `severity`) without losing recall, enforcing document-level access control at query time.
2. **Hybrid Search (Dense + Sparse Vectors)**: Supports combining semantic dense embeddings with sparse/keyword vectors (BM25/SPLADE), which is critical in security when queries contain exact identifiers like `CVE-2024-3094` or `PRAGMA foreign_keys`.
3. **Self-Hosted & Memory-Efficient**: Runs inside a private VPC via Docker/Kubernetes and supports scalar/binary quantization to reduce RAM usage at 500k+ vectors.

*(Alternative note: If the team already operates PostgreSQL and the corpus is under ~1M chunks, `pgvector` minimizes operational overhead by keeping relational RBAC tables and vector embeddings in one ACID database.)*

---

## Problem Statement — Assignment 3

1. **Link to a Project You Are Proud Of**:
   - **`[YOUR INPUT REQUIRED]`**: Paste your GitHub/demo link (e.g., your **AI Radiology & Lab Correlation / Discrepancy Detection** project repository).

2. **3 Lines on Why It's Hard**:
   - **`[YOUR INPUT REQUIRED]`**: Summarize the 3 hardest engineering/security challenges you solved (example structure below—replace with your real project specifics):
     - *Line 1 (Data/Parsing difficulty)*: Extracting and normalizing noisy, unstructured domain data reliably across inconsistent formats.
     - *Line 2 (AI/Correlation reliability)*: Grounding LLM outputs to structured evidence while preventing hallucinated conclusions and handling missing fields.
     - *Line 3 (Security/Validation)*: Enforcing strict input validation, safe file handling, and deterministic error recovery without exposing sensitive data.

---

## Final Pre-Submission Checklist

- [ ] Push `accuknox-python-assignment` to GitHub (`git init`, `git add .`, `git commit`, `git push`).
- [ ] Fill in `[YOUR INPUT REQUIRED]` fields above (self-ratings, GitHub links, Assignment 3 project link & 3 lines).
- [ ] Export your final responses as `<Your_Name>.pdf` or `<Your_Name>.docx` (or Google Drive link with view access).
- [ ] Attach your latest resume.
