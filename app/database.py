import sqlite3
import json
import logging
from typing import Dict, Any, Optional, List
from datetime import datetime

logger = logging.getLogger(__name__)

DB_PATH = "workflow_engine.db"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Graphs table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS graphs (
        id TEXT PRIMARY KEY,
        definition TEXT NOT NULL,
        created_at TEXT NOT NULL
    )
    ''')
    
    # Runs table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS runs (
        id TEXT PRIMARY KEY,
        graph_id TEXT NOT NULL,
        state TEXT NOT NULL,
        status TEXT NOT NULL,
        logs TEXT,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL,
        FOREIGN KEY (graph_id) REFERENCES graphs (id)
    )
    ''')
    
    conn.commit()
    conn.close()

def save_graph(graph_id: str, definition: Dict[str, Any]):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "INSERT OR REPLACE INTO graphs (id, definition, created_at) VALUES (?, ?, ?)",
        (graph_id, json.dumps(definition), datetime.now().isoformat())
    )
    conn.commit()
    conn.close()

def load_graph_def(graph_id: str) -> Optional[Dict[str, Any]]:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT definition FROM graphs WHERE id = ?", (graph_id,))
    row = cursor.fetchone()
    conn.close()
    if row:
        return json.loads(row[0])
    return None

def save_run(run_id: str, graph_id: str, state: Dict[str, Any], status: str, logs: List[str]):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    now = datetime.now().isoformat()
    
    # Check if exists to determine created_at (or just use INSERT OR REPLACE with generic created_at if new)
    # We'll simplest approach: UPSERT logic
    cursor.execute("SELECT created_at FROM runs WHERE id = ?", (run_id,))
    row = cursor.fetchone()
    if row:
        created_at = row[0]
    else:
        created_at = now

    cursor.execute(
        "INSERT OR REPLACE INTO runs (id, graph_id, state, status, logs, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (run_id, graph_id, json.dumps(state), status, json.dumps(logs), created_at, now)
    )
    conn.commit()
    conn.close()

def load_run(run_id: str) -> Optional[Dict[str, Any]]:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT id, graph_id, state, status, logs, created_at, updated_at FROM runs WHERE id = ?", (run_id,))
    row = cursor.fetchone()
    conn.close()
    
    if row:
        return {
            "id": row[0],
            "graph_id": row[1],
            "state": json.loads(row[2]),
            "status": row[3],
            "logs": json.loads(row[4]) if row[4] else [],
            "created_at": row[5],
            "updated_at": row[6]
        }
    return None

def get_graph_runs(graph_id: str, limit: int = 10) -> List[Dict[str, Any]]:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, status, created_at, updated_at FROM runs WHERE graph_id = ? ORDER BY created_at DESC LIMIT ?",
        (graph_id, limit)
    )
    rows = cursor.fetchall()
    conn.close()
    
    return [
        {"id": r[0], "status": r[1], "created_at": r[2], "updated_at": r[3]}
        for r in rows
    ]

