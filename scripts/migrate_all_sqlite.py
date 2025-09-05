#!/usr/bin/env python3
"""
Unified SQLite migration script.

This script consolidates all known schema adjustments for the SQLite database
into a single, idempotent migration. It will:

- Ensure required tables exist (chat_history, users, lawfirm)
- Ensure users table has columns: schema, role DEFAULT 'user', must_change_password DEFAULT 1, lawfirm_id (nullable)
- Ensure foreign key on users(lawfirm_id) references lawfirm(id) ON DELETE SET NULL
- Ensure index on users(lawfirm_id)
- Migrate lawfirm.logo -> lawfirm.logo_path and remove legacy logo column

Safe to run multiple times; it applies only missing changes.
"""

import os
import sys
import sqlite3

# Ensure backend is importable
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.database.sqlite_db import SQLiteDB
from backend.logging.logging_config import get_component_logger


logger = get_component_logger("migrate_all_sqlite")


def _column_exists(conn: sqlite3.Connection, table: str, column: str) -> bool:
    cursor = conn.execute(f"PRAGMA table_info({table})")
    columns = [row[1] for row in cursor.fetchall()]
    return column in columns


def _table_exists(conn: sqlite3.Connection, table: str) -> bool:
    cursor = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name=?", (table,)
    )
    return cursor.fetchone() is not None


def _ensure_tables(db: SQLiteDB) -> None:
    # Creates chat_history, users, and lawfirm if they don't exist yet
    logger.info("Ensuring base tables exist")
    db.create_tables()


def _ensure_users_basic_columns(db: SQLiteDB) -> None:
    conn = db.connection
    # schema
    if not _column_exists(conn, "users", "schema"):
        logger.info("Adding users.schema column")
        conn.execute("ALTER TABLE users ADD COLUMN schema TEXT")

    # role
    if not _column_exists(conn, "users", "role"):
        logger.info("Adding users.role column with default 'user'")
        conn.execute("ALTER TABLE users ADD COLUMN role TEXT DEFAULT 'user'")
        # backfill NULLs if any rows exist
        conn.execute("UPDATE users SET role = 'user' WHERE role IS NULL")

    # must_change_password
    if not _column_exists(conn, "users", "must_change_password"):
        logger.info("Adding users.must_change_password column with default 1")
        conn.execute(
            "ALTER TABLE users ADD COLUMN must_change_password INTEGER DEFAULT 1"
        )

    # lawfirm_id
    if not _column_exists(conn, "users", "lawfirm_id"):
        logger.info("Adding users.lawfirm_id column (nullable)")
        conn.execute("ALTER TABLE users ADD COLUMN lawfirm_id INTEGER")


def _has_users_fk_set_null(conn: sqlite3.Connection) -> bool:
    try:
        cursor = conn.execute("PRAGMA foreign_key_list(users)")
        for fk in cursor.fetchall():
            # fk columns (per SQLite): (id, seq, table, from, to, on_update, on_delete, match)
            if fk[2] == "lawfirm" and fk[3] == "lawfirm_id" and fk[4] == "id":
                # on_delete in position 6
                return (fk[6] or "").upper() == "SET NULL"
    except Exception:
        return False
    return False


def _is_users_lawfirm_nullable(conn: sqlite3.Connection) -> bool:
    cursor = conn.execute("PRAGMA table_info(users)")
    for col in cursor.fetchall():
        # columns: (cid, name, type, notnull, dflt_value, pk)
        if col[1] == "lawfirm_id":
            return col[3] == 0  # 0 => nullable
    # If not present, treat as not required here
    return True


def _recreate_users_with_target_schema(db: SQLiteDB) -> None:
    """Recreate the users table to match the target schema in SQLiteDB.create_user_table.

    - lawfirm_id must be nullable
    - foreign key must include ON DELETE SET NULL
    """
    conn = db.connection
    logger.info("Recreating users table to align with target schema")

    # Backup
    conn.execute("CREATE TABLE users_backup AS SELECT * FROM users")
    conn.execute("DROP TABLE users")
    # Recreate using the canonical definition
    db.create_user_table()

    # Determine destination column list in canonical order
    dest_cols = [
        "id",
        "email",
        "username",
        "password_hash",
        "schema",
        "role",
        "must_change_password",
        "lawfirm_id",
        "created_at",
    ]

    # Build select list with only available columns from backup; missing ones become NULL/defaults
    cursor = conn.execute("PRAGMA table_info(users_backup)")
    backup_cols = [row[1] for row in cursor.fetchall()]

    select_parts = []
    for name in dest_cols:
        if name in backup_cols:
            select_parts.append(name)
        else:
            # Use NULL for missing optional columns; for NOT NULL with default, SQLite will apply default when omitted in INSERT ... SELECT only if column is omitted.
            # Here we explicitly select NULL and rely on defaults only for columns that allow it.
            if name == "role":
                select_parts.append("'user' AS role")
            elif name == "must_change_password":
                select_parts.append("1 AS must_change_password")
            else:
                select_parts.append("NULL AS " + name)

    insert_sql = (
        "INSERT INTO users (" + ", ".join(dest_cols) + ") "
        "SELECT " + ", ".join(select_parts) + " FROM users_backup"
    )
    conn.execute(insert_sql)

    # Index on lawfirm_id
    conn.execute("CREATE INDEX IF NOT EXISTS idx_users_lawfirm_id ON users(lawfirm_id)")

    # Cleanup
    conn.execute("DROP TABLE users_backup")


def _ensure_users_fk_and_nullable(db: SQLiteDB) -> None:
    conn = db.connection
    needs_fk_fix = not _has_users_fk_set_null(conn)
    needs_nullable_fix = not _is_users_lawfirm_nullable(conn)

    if needs_fk_fix or needs_nullable_fix:
        logger.info(
            f"Users table requires recreation (fk_fix={needs_fk_fix}, nullable_fix={needs_nullable_fix})"
        )
        _recreate_users_with_target_schema(db)
    else:
        logger.info("Users foreign key and nullability are already correct")


def _ensure_users_index(db: SQLiteDB) -> None:
    db.connection.execute("CREATE INDEX IF NOT EXISTS idx_users_lawfirm_id ON users(lawfirm_id)")


def _migrate_lawfirm_logo_to_logo_path(db: SQLiteDB) -> None:
    conn = db.connection
    # Ensure lawfirm table exists
    if not _table_exists(conn, "lawfirm"):
        logger.info("Creating lawfirm table (not found)")
        db.create_lawfirm_table()

    cursor = conn.execute("PRAGMA table_info(lawfirm)")
    columns = [row[1] for row in cursor.fetchall()]

    if "logo_path" not in columns:
        logger.info("Adding lawfirm.logo_path column")
        conn.execute("ALTER TABLE lawfirm ADD COLUMN logo_path TEXT")

    if "logo" in columns:
        logger.info("Copying lawfirm.logo -> lawfirm.logo_path and dropping legacy column")
        conn.execute("UPDATE lawfirm SET logo_path = COALESCE(logo_path, logo) WHERE logo IS NOT NULL")

        # Collect current data in the new column list (no legacy logo)
        cur = conn.execute(
            "SELECT id, name, logo_path, custom_rules, memories, pdf_design, schema, created_at, updated_at FROM lawfirm"
        )
        rows = cur.fetchall()

        # Recreate lawfirm table using canonical definition to remove legacy column
        conn.execute("DROP TABLE lawfirm")
        db.create_lawfirm_table()

        # Reinsert data
        for row in rows:
            conn.execute(
                """
                INSERT INTO lawfirm (id, name, logo_path, custom_rules, memories, pdf_design, schema, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                row,
            )


def migrate_all_sqlite() -> bool:
    db = SQLiteDB()
    try:
        db.connect()
        conn = db.connection
        conn.execute("PRAGMA foreign_keys = ON")

        _ensure_tables(db)

        # Users table: columns
        _ensure_users_basic_columns(db)

        # Users table: fk and nullability
        _ensure_users_fk_and_nullable(db)

        # Users table: index
        _ensure_users_index(db)

        # Lawfirm: logo -> logo_path
        _migrate_lawfirm_logo_to_logo_path(db)

        conn.commit()
        logger.info("All migrations completed successfully")
        return True
    except Exception as exc:
        logger.error(f"Migration failed: {exc}")
        try:
            db.connection.rollback()
        except Exception:
            pass
        return False
    finally:
        db.close()


if __name__ == "__main__":
    success = migrate_all_sqlite()
    sys.exit(0 if success else 1)


