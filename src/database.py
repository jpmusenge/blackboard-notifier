import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, List
from contextlib import contextmanager

from .models import CourseUpdate

class Database:
    # SQLite database for storing updates and state
    def __init__(self, db_file: str = 'blackboard_data.db'):
        self.db_file = db_file
        self._init_db()
    
    @contextmanager
    def get_connection(self):
        # context manager for database connections
        conn = sqlite3.connect(self.db_file)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()
    
    def _init_db(self):
        # initialize database tables
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS updates (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    hash TEXT UNIQUE,
                    course_id TEXT,
                    course_name TEXT,
                    update_type TEXT,
                    title TEXT,
                    description TEXT,
                    timestamp TEXT,
                    url TEXT,
                    due_date TEXT,
                    notified INTEGER DEFAULT 0,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS state (
                    key TEXT PRIMARY KEY,
                    value TEXT,
                    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            ''')
    
    def save_update(self, update: CourseUpdate) -> bool:
        # save an update. Returns True if new, False if duplicate
        with self.get_connection() as conn:
            cursor = conn.cursor()
            try:
                cursor.execute('''
                    INSERT INTO updates (hash, course_id, course_name, update_type, 
                                        title, description, timestamp, url, due_date, notified)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    update.get_hash(),
                    update.course_id,
                    update.course_name,
                    update.update_type,
                    update.title,
                    update.description,
                    update.timestamp,
                    update.url,
                    update.due_date,
                    1 if update.notified else 0
                ))
                return True
            except sqlite3.IntegrityError:
                return False
    
    def mark_as_notified(self, update_hash: str):
        # mark an update as notified
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('UPDATE updates SET notified = 1 WHERE hash = ?', (update_hash,))
    
    def update_state(self, key: str, value: str):
        # update a state value
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT OR REPLACE INTO state (key, value, updated_at)
                VALUES (?, ?, ?)
            ''', (key, value, datetime.now().isoformat()))
    
    def get_state(self, key: str) -> Optional[str]:
        # get a state value
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT value FROM state WHERE key = ?', (key,))
            row = cursor.fetchone()
            return row['value'] if row else None