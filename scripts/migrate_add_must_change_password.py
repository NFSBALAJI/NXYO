#!/usr/bin/env python3
"""
Migration script to add must_change_password column to users table if not present.
Run this script once to update your database schema.
"""
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent.parent / "data" / "chat_history.db"

conn = sqlite3.connect(str(DB_PATH))
cursor = conn.cursor()

# Check if column exists
cursor.execute("PRAGMA table_info(users)")
columns = [row[1] for row in cursor.fetchall()]

if "must_change_password" not in columns:
    print("Adding must_change_password column to users table...")
    cursor.execute("ALTER TABLE users ADD COLUMN must_change_password INTEGER DEFAULT 1")
    conn.commit()
    print("Column added successfully.")
else:
    print("Column must_change_password already exists.")

conn.close()
