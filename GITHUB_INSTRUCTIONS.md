# 🚀 How to Push this Project to GitHub

This guide provides step-by-step instructions to initialize Git, create a repository on GitHub, and push your **Enterprise RAG Intelligence System** securely.

---

## 📋 Step 1: Create a GitHub Repository

1. Go to your GitHub profile and click the **"+"** icon in the top-right corner, then select **"New repository"**.
2. Fill in the following details:
   * **Repository Name:** `secure-enterprise-rag` (or `enterprise-rag-intelligence`)
   * **Description:** `A secure Enterprise RAG pipeline with multi-agent query routing (SQL, ChromaDB), strict Role-Based Access Control (RBAC), and grounded citations using LangChain and Groq.`
   * **Public/Private:** Choose **Private** (recommended to protect database schemas and setup details) or **Public**.
   * **Initialize this repository with:** **Do NOT select** "Add a README file", "Add .gitignore", or "Choose a license". We have already created custom, optimized versions of these files locally!
3. Click **"Create repository"**.

---

## 💻 Step 2: Initialize Git and Push Locally

Open your terminal in the project directory (`/Users/kunalkeshav/enterpriseRagIntelli`) and run the following commands sequentially:

### 1. Initialize Git Repository
```bash
git init
```

### 2. Verify Your `.gitignore` is Active
Run the status command to ensure your local databases (`data/`), secrets (`.env`), and python caches (`venv/`, `__pycache__/`) are ignored:
```bash
git status
```
*You should only see files like `rag.py`, `ingest.py`, `generate_data.py`, `requirements.txt`, `.gitignore`, `README.md`, and `.env.example` marked as untracked.*

### 3. Stage and Commit Your Files
```bash
git add .
git commit -m "feat: initial commit of secure enterprise RAG system with RBAC"
```

### 4. Rename default branch to `main`
```bash
git branch -M main
```

### 5. Link Local Repository to GitHub
Copy the remote URL from your newly created GitHub repository page (HTTPS or SSH) and add it:

**HTTPS Method (Standard):**
```bash
git remote add origin https://github.com/YOUR_GITHUB_USERNAME/secure-enterprise-rag.git
```

**SSH Method (If configured):**
```bash
git remote add origin git@github.com:YOUR_GITHUB_USERNAME/secure-enterprise-rag.git
```

### 6. Push to GitHub
```bash
git push -u origin main
```

---

## 🛠️ Troubleshooting & Authentication

### 1. "git: command not found"
If you get a command not found error, Git might not be installed or configured in your system path.
* **On macOS (Homebrew):** Run `brew install git`
* **On macOS (Xcode Command Line Tools):** Run `xcode-select --install`

### 2. HTTPS Push Fails (Authentication Required)
GitHub no longer accepts account passwords for command-line authentication. You must use a **Personal Access Token (PAT)** or SSH keys.
* **Create a PAT:** Go to GitHub -> Settings -> Developer Settings -> Personal Access Tokens -> Tokens (classic) -> Generate new token. Tick the `repo` scope.
* **Use the PAT:** When prompted for a password in the terminal, paste your generated PAT instead.
