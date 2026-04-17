import sqlite3
import json
from datetime import datetime
from typing import Optional, Dict, Any

DB_PATH = "crew_history.db"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS remediations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            task_type TEXT, -- 'issue' or 'pr'
            task_id TEXT,   -- number (e.g., '101')
            status TEXT,    -- 'RUNNING', 'SUCCESS', 'BLOCKED', 'ERROR'
            report TEXT,    -- The final markdown summary
            logs TEXT,      -- The agent thought stream
            pr_url TEXT,    -- Link to the created PR
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()

def log_remediation(task_type: str, task_id: str, status: str, report: str = "", logs: str = "", pr_url: str = ""):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    # Check if we already have a record for this task to update it or create new
    cursor.execute("INSERT INTO remediations (task_type, task_id, status, report, logs, pr_url) VALUES (?, ?, ?, ?, ?, ?)",
                   (task_type, task_id, status, report, logs, pr_url))
    conn.commit()
    conn.close()

def get_last_remediation(task_type: str, task_id: str) -> Optional[Dict[str, Any]]:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("""
        SELECT * FROM remediations 
        WHERE task_type = ? AND task_id = ? 
        ORDER BY timestamp DESC LIMIT 1
    """, (task_type, task_id))
    row = cursor.fetchone()
    conn.close()
    if row:
        return dict(row)
    return None

def get_all_history():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM remediations ORDER BY timestamp DESC")
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

# Initialize on import
init_db()
