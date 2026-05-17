import os
import json
from langchain_community.document_loaders import TextLoader, JSONLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma
from dotenv import load_dotenv

load_dotenv()

# Initialize Embeddings
# We use HuggingFace embeddings which run locally for free!
embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
vectorstore_dir = "data/chroma_db"

def ingest_documents():
    print("Ingesting documents...")
    doc_dir = "data/docs"
    metadata_file = os.path.join(doc_dir, "metadata.json")
    
    with open(metadata_file, "r") as f:
        doc_metadata = json.load(f)
        
    text_splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50)
    
    all_chunks = []
    
    for filename in os.listdir(doc_dir):
        if filename.endswith(".txt"):
            loader = TextLoader(os.path.join(doc_dir, filename))
            docs = loader.load()
            chunks = text_splitter.split_documents(docs)
            
            roles = doc_metadata.get(filename, {}).get("allowed_roles", [])
            for chunk in chunks:
                chunk.metadata["source"] = filename
                # In Chroma, we can filter by lists using $in, or we can store roles as a comma-separated string for simplicity
                # For basic Chroma filtering with `$in`, metadata values should be primitive. 
                # Better yet, store multiple bools or a joined string if simple.
                # Let's store roles as a comma-separated string, or just add them as separate keys.
                chunk.metadata["allowed_roles"] = ",".join(roles) 
                # Note: For robust RBAC in production, specialized vector DBs like Qdrant/Milvus have native array intersections.
                # Here we will implement a custom retriever step that uses the RBAC rules.
            
            all_chunks.extend(chunks)
            
    if all_chunks:
        Chroma.from_documents(documents=all_chunks, embedding=embeddings, persist_directory=vectorstore_dir, collection_name="enterprise_docs")
        print(f"Ingested {len(all_chunks)} document chunks.")

def ingest_logs():
    print("Ingesting logs...")
    log_file = "data/logs/audit_logs.json"
    
    with open(log_file, "r") as f:
        logs = json.load(f)
    
    from langchain_core.documents import Document
    
    log_docs = []
    for log in logs:
        content = f"[{log['timestamp']}] {log['level']} ({log['service']}): {log['message']}"
        metadata = {
            "source": "audit_logs",
            "type": "log",
            "allowed_roles": ",".join(log['allowed_roles'])
        }
        log_docs.append(Document(page_content=content, metadata=metadata))
        
    if log_docs:
        Chroma.from_documents(documents=log_docs, embedding=embeddings, persist_directory=vectorstore_dir, collection_name="enterprise_logs")
        print(f"Ingested {len(log_docs)} logs.")

if __name__ == "__main__":
    if not os.path.exists("data"):
        print("Data directory not found. Please run generate_data.py first.")
        exit(1)
        
    if not os.getenv("GROQ_API_KEY"):
        print("Warning: GROQ_API_KEY not found in environment.")
        
    ingest_documents()
    ingest_logs()
    print("Ingestion complete.")
