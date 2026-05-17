# 🛡️ Enterprise RAG Intelligence System

[![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/downloads/)
[![LangChain](https://img.shields.io/badge/framework-LangChain-orange.svg)](https://github.com/langchain-ai/langchain)
[![VectorDB](https://img.shields.io/badge/VectorDB-Chroma-green.svg)](https://github.com/chroma-core/chroma)
[![LLM](https://img.shields.io/badge/LLM-Groq%20%2F%20Llama%203.3-red.svg)](https://groq.com/)
[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

A production-grade, secure **Enterprise Retrieval-Augmented Generation (RAG)** pipeline. This repository showcases an agentic system designed to securely retrieve and synthesize information from multiple corporate data silos (Unstructured Wiki Documents, Structured SQL Databases, and JSON Audit Logs) while strictly enforcing **Role-Based Access Control (RBAC)** at the model and query layers.

---

## 🌟 Key Capabilities

*   🚦 **Intelligent Query Routing:** Uses a high-performance LLM router (`llama-3.3-70b-versatile` via Groq) to parse natural language intent and route queries to the correct database (SQL), vector store (ChromaDB docs), or log analyzer (ChromaDB audit logs).
*   🔐 **Strict Row-Level & Metadata RBAC:**
    *   **Vector Retrieval:** Employs post-retrieval metadata verification to strictly filter out document chunks or log entries that do not match the user's role authorization.
    *   **SQL Databases:** Intercepts and injects RBAC-guided parameters during text-to-SQL generation. Standard employees are automatically restricted to rows with `access_level = 'general'`, while Administrators/HR Managers get full database access.
*   🔍 **Grounded Generation & Citations:** The generator is strongly constrained to avoid hallucination. Answers include file-level source citations `[Source: filename.txt]` and are backed exclusively by verified retrieval payloads.
*   ⚡ **Lightning-Fast local Embeddings:** Leverages HuggingFace's `all-MiniLM-L6-v2` embeddings running completely locally and cost-free, paired with ChromaDB.

---

## 📐 System Architecture

The following diagram illustrates how user queries are processed, securely routed, filtered via RBAC, and synthesized:

```mermaid
graph TD
    User([User Context: Email & Roles]) --> Query[User Query]
    Query --> Router{LLM Query Router}
    
    %% Router decisions
    Router -->|docs: policies/wiki| DocRetriever[Doc Vector Store Chroma]
    Router -->|logs: error/audit| LogRetriever[Log Vector Store Chroma]
    Router -->|sql: employees/sales| SQLGen[SQL Query Gen + RBAC Prompt]
    
    %% Doc retrieval flow
    DocRetriever --> DocRBAC{Post-Retrieval RBAC Filter}
    DocRBAC -->|Allowed Chunks| Generator[Grounded LLM Generator]
    DocRBAC -->|Denied| DeniedDoc[Access Denied Response]
    
    %% Log retrieval flow
    LogRetriever --> LogRBAC{Post-Retrieval RBAC Filter}
    LogRBAC -->|Allowed Logs| Generator
    LogRBAC -->|Denied| DeniedLog[Access Denied Response]
    
    %% SQL retrieval flow
    SQLGen --> SQLFilter[Inject Row-Level Access Filter]
    SQLFilter --> SQLite[(SQLite Database)]
    SQLite --> SQLResult[SQL Results]
    SQLResult --> Generator
    
    %% Synthesis
    Generator --> Citations[Grounded Answer + Citations]
```

---

## 📂 Project Structure

```
├── data/                    # Generated dynamically (ignored in Git)
│   ├── docs/                # Plaintext corporate wiki documents
│   ├── db/                  # SQLite database (employees & sales tables)
│   ├── logs/                # JSON structured audit logs
│   ├── chroma_db/           # Chroma vector store persistent files
│   └── rbac.json            # User email to organizational role mappings
├── .env.example             # Template for API keys
├── .gitignore               # Excludes secrets, local DBs, and python caches
├── generate_data.py         # Script to generate rich, deterministic synthetic datasets
├── ingest.py                # Pipeline to chunk, embed, and upload docs/logs to ChromaDB
├── rag.py                   # Main intelligence agent (Router, SQL Agent, RBAC retriever, Generator)
└── requirements.txt         # Project dependencies
```

---

## 🚀 Setup & Execution

### 1. Prerequisites & Installation

Clone the repository and initialize a virtual environment:

```bash
# Clone the repository
git clone https://github.com/your-username/secure-enterprise-rag.git
cd secure-enterprise-rag

# Create and activate virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Configure Environment

Create a `.env` file by copying the template and adding your [Groq API Key](https://console.groq.com/keys):

```bash
cp .env.example .env
```

Open `.env` and fill in your credential:
```env
GROQ_API_KEY=gsk_your_actual_groq_api_key_here
```

### 3. Initialize & Populate the System

Run the pipeline sequentially to construct your enterprise datasets and compile your vector databases.

```bash
# Step A: Synthesize documents, SQL tables, audit logs, and RBAC policies
python generate_data.py

# Step B: Parse, chunk, and embed documents & logs into local ChromaDB
python ingest.py
```

### 4. Run the Secure Agent

Execute the core RAG script to trigger predefined test cases that demonstrate both intelligent routing and access control:

```bash
python rag.py
```

---

## 🔒 RBAC Demonstrations in Action

The active system demonstrates secure multi-role queries out of the box:

### Test Case 1: Unstructured Docs (HR/Admin Access vs. Employee Access)
*   **Alice** (Roles: `admin`, `hr_manager`) queries: *"What is the employee termination procedure?"*
    *   **Result:** Alice receives a detailed step-by-step breakdown cited from `[Source: Employee_Termination_Procedure.txt]`.
*   **Bob** (Roles: `engineering`, `employee`) queries: *"What is the employee termination procedure?"*
    *   **Result:** Bob receives an access restriction message: *"You do not have permission to view the documents related to this query..."*

### Test Case 2: Structured SQL (Row-Level Security)
*   **Alice** (Roles: `admin`) asks: *"What is the salary of our employees?"*
    *   **Result:** The system generates an unrestricted query, listing salaries across all hierarchy levels.
*   **Charlie** (Roles: `employee`) asks: *"What is the salary of our employees?"*
    *   **Result:** The system dynamically appends a row-level SQL safety constraint `WHERE access_level = 'general'`. Charlie is only shown non-confidential average parameters.

---

## 🛠️ Built With

*   **[LangChain](https://github.com/langchain-ai/langchain):** Orchestrator for pipelines, PromptTemplates, and output parser chains.
*   **[Groq Cloud](https://console.groq.com):** Ultrafast inference leveraging `llama-3.3-70b-versatile` for high-reasoning query routing and final context-grounded synthesis.
*   **[ChromaDB](https://github.com/chroma-core/chroma):** AI-native open-source vector database storing text embeddings.
*   **[HuggingFace (SentenceTransformers)](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2):** `all-MiniLM-L6-v2` dense vector model producing 384-dimensional semantic arrays locally.
*   **[SQLite](https://sqlite.org/index.html):** Local, zero-config relational engine powering structured enterprise tables.
