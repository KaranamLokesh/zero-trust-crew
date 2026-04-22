import sqlite3
import json
import os
from datetime import datetime
from typing import Optional, Dict, Any, List

DB_PATH = "crew_history.db"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS projects (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE,
            local_path TEXT,
            github_repo TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS remediations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_name TEXT, -- Links back to projects table
            task_type TEXT, -- 'issue' or 'pr'
            task_id TEXT,   -- number (e.g., '101')
            status TEXT,    -- 'RUNNING', 'SUCCESS', 'BLOCKED', 'ERROR'
            report TEXT,    -- The final markdown summary
            logs TEXT,      -- The agent thought stream
            pr_url TEXT,    -- Link to the created PR
            evaluation TEXT, -- JSON string containing agent evaluation metrics
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Check if project_name column exists in remediations (for backward compatibility if user already has db)
    cursor.execute("PRAGMA table_info(remediations)")
    columns = [col[1] for col in cursor.fetchall()]
    if "project_name" not in columns:
        cursor.execute("ALTER TABLE remediations ADD COLUMN project_name TEXT")
    if "evaluation" not in columns:
        cursor.execute("ALTER TABLE remediations ADD COLUMN evaluation TEXT")
        
    conn.commit()
    conn.close()

# --- Project Management ---

def register_project(name: str, local_path: str, github_repo: str):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        INSERT OR REPLACE INTO projects (name, local_path, github_repo) 
        VALUES (?, ?, ?)
    """, (name, os.path.abspath(local_path), github_repo))
    conn.commit()
    conn.close()

def get_projects() -> List[Dict[str, Any]]:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM projects ORDER BY name")
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def delete_project(name: str):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM projects WHERE name = ?", (name,))
    conn.commit()
    conn.close()

# --- Remediation Logging ---

def log_remediation(task_type: str, task_id: str, status: str, project_name: str = "default", report: str = "", logs: str = "", pr_url: str = "", evaluation: str = ""):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO remediations (project_name, task_type, task_id, status, report, logs, pr_url, evaluation) 
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (project_name, task_type, task_id, status, report, logs, pr_url, evaluation))
    conn.commit()
    conn.close()

def get_last_remediation(task_type: str, task_id: str, project_name: str = "default") -> Optional[Dict[str, Any]]:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("""
        SELECT * FROM remediations 
        WHERE task_type = ? AND task_id = ? AND project_name = ?
        ORDER BY timestamp DESC LIMIT 1
    """, (task_type, task_id, project_name))
    row = cursor.fetchone()
    conn.close()
    if row:
        return dict(row)
    return None

def get_all_history(project_name: Optional[str] = None):
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    if project_name:
        cursor.execute("SELECT * FROM remediations WHERE project_name = ? ORDER BY timestamp DESC", (project_name,))
    else:
        cursor.execute("SELECT * FROM remediations ORDER BY timestamp DESC")
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

# Initialize on import
init_db()
