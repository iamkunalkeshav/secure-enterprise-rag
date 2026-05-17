import os
import json
import sqlite3
from langchain_groq import ChatGroq
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma
from langchain_community.utilities import SQLDatabase
from langchain_community.agent_toolkits import create_sql_agent
from langchain_core.prompts import PromptTemplate
from langchain_core.runnables import RunnablePassthrough
from langchain_core.output_parsers import StrOutputParser
from langchain_community.tools.sql_database.tool import QuerySQLDataBaseTool
from dotenv import load_dotenv

load_dotenv()

class EnterpriseRAGSystem:
    def __init__(self):
        self.llm = ChatGroq(model="llama-3.3-70b-versatile", temperature=0)
        self.embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
        self.vectorstore_dir = "data/chroma_db"
        
        # Load RBAC
        with open("data/rbac.json", "r") as f:
            self.rbac = json.load(f)
            
        # Initialize Vector Stores
        self.doc_store = Chroma(persist_directory=self.vectorstore_dir, collection_name="enterprise_docs", embedding_function=self.embeddings)
        self.log_store = Chroma(persist_directory=self.vectorstore_dir, collection_name="enterprise_logs", embedding_function=self.embeddings)
        
        # Initialize SQL DB
        self.db = SQLDatabase.from_uri("sqlite:///data/db/enterprise.db")
        
    def get_user_roles(self, user_email):
        return self.rbac.get(user_email, {}).get("roles", [])
        
    def route_query(self, query):
        """Intelligent routing based on query intent."""
        prompt = PromptTemplate.from_template("""
        Given the user query, determine the best data source to answer it.
        Available sources:
        1. 'docs': For policies, guidelines, architecture, general text documents.
        2. 'sql': For structured data like employees, salaries, departments, sales figures.
        3. 'logs': For server errors, audit trails, system events.
        
        Query: {query}
        
        Respond ONLY with one of the source names (docs, sql, logs).
        """)
        chain = prompt | self.llm | StrOutputParser()
        return chain.invoke({"query": query}).strip().lower()

    def filter_docs_by_rbac(self, docs, user_roles):
        """Post-retrieval filtering for simplicity in Chroma. 
        In production, this should be pre-filtering using VectorDB native metadata filters."""
        filtered = []
        for doc in docs:
            doc_roles = doc.metadata.get("allowed_roles", "").split(",")
            # If any of the user's roles match the document's allowed roles, grant access
            if any(role in doc_roles for role in user_roles):
                filtered.append(doc)
        return filtered

    def query(self, user_email, query):
        print(f"\n--- Processing query for {user_email} ---")
        user_roles = self.get_user_roles(user_email)
        if not user_roles:
            return "Error: User not found or has no roles assigned."
            
        print(f"User Roles: {user_roles}")
        
        source = self.route_query(query)
        print(f"Query routed to: {source.upper()}")
        
        if source == "sql":
            print(f"Executing Text-to-SQL for {user_email}...")
            
            # 1. Get Schema
            schema = self.db.get_table_info()
            
            # 2. Generate SQL with RBAC instructions
            rbac_context = f"User Roles: {', '.join(user_roles)}. "
            if 'admin' in user_roles or 'hr_manager' in user_roles:
                rbac_context += "ROLE: ADMIN/HR. You have UNRESTRICTED access. Do NOT add access_level filters. Query the full dataset."
            else:
                rbac_context += "ROLE: EMPLOYEE. STRICT RBAC: You are ONLY allowed to see records where access_level = 'general'. You MUST include a WHERE clause (e.g., JOIN employees e ON s.employee_id = e.id WHERE e.access_level = 'general') to enforce this. Do not show any other data."
            
            sql_gen_prompt = PromptTemplate.from_template("""
            You are a SQL query generator. Generate a SINGLE valid SQLite query.
            Return ONLY the SQL code. No explanation, no multiple statements.
            
            Schema:
            {schema}
            
            RBAC Rules:
            {rbac_context}
            
            User Question: {question}
            
            SQL:""")
            
            sql_gen_chain = sql_gen_prompt | self.llm | StrOutputParser()
            generated_sql = sql_gen_chain.invoke({
                "schema": schema, 
                "rbac_context": rbac_context, 
                "question": query
            })
            
            # Clean up generated SQL
            generated_sql = generated_sql.replace("```sql", "").replace("```", "").strip()
            
            # Requirement 2: Log exact SQL
            print(f"[SQL EXECUTED by {user_email}]: {generated_sql}")
            
            try:
                # 3. Execute SQL
                execute_query = QuerySQLDataBaseTool(db=self.db)
                query_result = execute_query.invoke(generated_sql)
                
                # 4. Generate grounded answer
                answer_prompt = PromptTemplate.from_template("""
                You are an enterprise assistant. Answer the user's question based on the SQL result.
                User roles: {roles}
                Question: {question}
                SQL Executed: {sql}
                SQL Result: {result}
                """)
                answer_chain = answer_prompt | self.llm | StrOutputParser()
                return answer_chain.invoke({
                    "roles": user_roles,
                    "question": query, 
                    "sql": generated_sql, 
                    "result": query_result
                })
            except Exception as e:
                return f"Failed to execute SQL query: {e}"
                
        elif source == "docs":
            print("Retrieving from Document Vector Store...")
            # Retrieve top 10, then filter by RBAC (Hybrid approach)
            raw_docs = self.doc_store.similarity_search(query, k=10)
            secure_docs = self.filter_docs_by_rbac(raw_docs, user_roles)
            
            if not secure_docs:
                return "You do not have permission to view the documents related to this query or no documents found."
                
            context = "\n\n".join([f"[Source: {d.metadata.get('source', 'unknown')}]\n{d.page_content}" for d in secure_docs[:3]])
            
        elif source == "logs":
            print("Retrieving from Log Vector Store...")
            raw_docs = self.log_store.similarity_search(query, k=10)
            secure_docs = self.filter_docs_by_rbac(raw_docs, user_roles)
            
            if not secure_docs:
                return "You do not have permission to view these logs."
                
            context = "\n\n".join([d.page_content for d in secure_docs[:5]])
            
        else:
            return "Unable to determine the appropriate data source."

        # Generation step (Grounded Generation)
        prompt = PromptTemplate.from_template("""
        You are an enterprise AI assistant. Answer the user's query ONLY using the provided context.
        If the answer is not present in the context, say "I don't have enough information to answer this based on the retrieved documents."
        Do not hallucinate. Include citations [Source: filename] when providing facts.
        
        Context:
        {context}
        
        Query: {query}
        
        Answer:
        """)
        
        chain = prompt | self.llm | StrOutputParser()
        answer = chain.invoke({"context": context, "query": query})
        return answer

if __name__ == "__main__":
    if not os.getenv("GROQ_API_KEY"):
        print("Please set GROQ_API_KEY to run the agent.")
        exit(1)
        
    rag = EnterpriseRAGSystem()
    
    # Test cases
    print(rag.query("alice@enterprise.com", "What is the net profit margin in Q1?"))
    print(rag.query("charlie@enterprise.com", "What is the net profit margin in Q1?")) # Should be denied (Charlie is just employee)
    print(rag.query("bob@enterprise.com", "What database are we using in the new architecture?"))
    print(rag.query("alice@enterprise.com", "How many employees are in the Engineering department?"))
