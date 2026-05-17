import os
import json
import sqlite3
import random
from datetime import datetime, timedelta
import faker

# Initialize Faker
fake = faker.Faker()
faker.Faker.seed(42)
random.seed(42)

# Ensure directories exist
os.makedirs("data/docs", exist_ok=True)
os.makedirs("data/db", exist_ok=True)
os.makedirs("data/logs", exist_ok=True)

# 1. Generate RBAC Mappings
rbac_mappings = {
    "alice@enterprise.com": {"roles": ["admin", "hr_manager"]},
    "bob@enterprise.com": {"roles": ["engineering", "employee"]},
    "charlie@enterprise.com": {"roles": ["employee"]}
}
with open("data/rbac.json", "w") as f:
    json.dump(rbac_mappings, f, indent=4)

# 2. Generate Documents (Text format for simplicity)
docs = [
    {
        "filename": "HR_Policy_2026.txt",
        "content": "HR Policy 2026. Employees are entitled to 20 days of paid leave per year. The company matched 401k up to 5%. Remote work is allowed 3 days a week.",
        "allowed_roles": ["employee", "hr_manager", "admin"]
    },
    {
        "filename": "Q1_Financial_Report.txt",
        "content": "Q1 Financial Report. Total revenue was $5.2 million. Net profit margin was 18%. Major expenses were marketing ($1.2M) and R&D ($2M).",
        "allowed_roles": ["admin"]
    },
    {
        "filename": "Architecture_V2.txt",
        "content": "System Architecture V2. The new platform uses a microservices approach with Kubernetes. The database is PostgreSQL. The API gateway is Kong.",
        "allowed_roles": ["engineering", "admin"]
    },
    {
        "filename": "Employee_Termination_Procedure.txt",
        "content": "Termination Procedure. Step 1: Revoke all access tokens. Step 2: Conduct exit interview. Step 3: Issue final paycheck within 48 hours.",
        "allowed_roles": ["hr_manager", "admin"]
    }
]

for doc in docs:
    filepath = os.path.join("data/docs", doc["filename"])
    with open(filepath, "w") as f:
        # We will embed the text, but the metadata needs to be associated in the ingestion step.
        # Here we just write the text. The ingestion script will read a metadata file or we can write a metadata file.
        f.write(doc["content"])

# Also save a metadata registry for docs
doc_metadata = {doc["filename"]: {"allowed_roles": doc["allowed_roles"]} for doc in docs}
with open("data/docs/metadata.json", "w") as f:
    json.dump(doc_metadata, f, indent=4)

# 3. Generate SQLite Database
db_path = "data/db/enterprise.db"
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

cursor.execute('DROP TABLE IF EXISTS employees')
cursor.execute('DROP TABLE IF EXISTS sales')

cursor.execute('''
CREATE TABLE IF NOT EXISTS employees (
    id INTEGER PRIMARY KEY,
    name TEXT,
    department TEXT,
    salary INTEGER,
    access_level TEXT
)
''')
cursor.execute('DELETE FROM employees') # clear if exists

departments = ["Engineering", "Sales", "HR", "Marketing"]
access_levels = ["general", "private", "confidential"]
for _ in range(50):
    cursor.execute('INSERT INTO employees (name, department, salary, access_level) VALUES (?, ?, ?, ?)',
                   (fake.name(), random.choice(departments), random.randint(60000, 150000), random.choice(access_levels)))

cursor.execute('''
CREATE TABLE IF NOT EXISTS sales (
    id INTEGER PRIMARY KEY,
    employee_id INTEGER,
    amount REAL,
    date TEXT
)
''')
cursor.execute('DELETE FROM sales')
for _ in range(100):
    emp_id = random.randint(1, 50)
    amount = round(random.uniform(500, 5000), 2)
    date_str = fake.date_between(start_date='-1y', end_date='today').isoformat()
    cursor.execute('INSERT INTO sales (employee_id, amount, date) VALUES (?, ?, ?)', (emp_id, amount, date_str))

conn.commit()
conn.close()

# 4. Generate JSON Logs
logs = []
for _ in range(100):
    level = random.choices(["INFO", "WARNING", "ERROR", "CRITICAL"], weights=[0.7, 0.15, 0.1, 0.05])[0]
    log = {
        "timestamp": fake.date_time_between(start_date="-30d", end_date="now").isoformat(),
        "level": level,
        "service": random.choice(["auth-service", "payment-api", "user-db", "frontend-app"]),
        "message": fake.sentence(nb_words=6),
        "allowed_roles": ["engineering", "admin"]
    }
    logs.append(log)

with open("data/logs/audit_logs.json", "w") as f:
    json.dump(logs, f, indent=4)

print("Data generation complete. Datasets created in data/")
