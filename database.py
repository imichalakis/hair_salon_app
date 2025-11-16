import sqlite3
import os
import shutil
import datetime

def get_connection():
    return sqlite3.connect("salon.db")

def create_table():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS customers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            seq INTEGER,
            full_name TEXT NOT NULL,
            phone TEXT,
            birthdate TEXT,
            last_visit TEXT,
            service TEXT
        )
    """)
    
    # Add missing columns if they don't exist (for existing databases)
    cursor.execute("PRAGMA table_info(customers)")
    columns = [column[1] for column in cursor.fetchall()]
    if 'service' not in columns:
        cursor.execute("ALTER TABLE customers ADD COLUMN service TEXT")
    if 'birthdate' not in columns:
        cursor.execute("ALTER TABLE customers ADD COLUMN birthdate TEXT")
    # Add seq column if missing and populate with sequential numbers based on id
    if 'seq' not in columns:
        cursor.execute("ALTER TABLE customers ADD COLUMN seq INTEGER")
        # populate seq from current ids (ordered by id ASC)
        cursor.execute("SELECT id FROM customers ORDER BY id ASC")
        rows = cursor.fetchall()
        for idx, row in enumerate(rows, start=1):
            cid = row[0]
            cursor.execute("UPDATE customers SET seq = ? WHERE id = ?", (idx, cid))
    
    conn.commit()
    conn.close()

def insert_customer(name, phone, date, service, birthdate=None):
    conn = get_connection()
    cursor = conn.cursor()
    # determine next seq value
    cursor.execute("SELECT MAX(seq) FROM customers")
    row = cursor.fetchone()
    next_seq = (row[0] or 0) + 1
    cursor.execute("""
        INSERT INTO customers (seq, full_name, phone, birthdate, last_visit, service)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (next_seq, name, phone, birthdate, date, service))
    conn.commit()
    conn.close()

def get_all_customers():
    """Get all customers from the database"""
    conn = get_connection()
    cursor = conn.cursor()
    # Select explicit columns including seq: id, seq, full_name, phone, birthdate, last_visit, service
    cursor.execute("SELECT id, seq, full_name, phone, birthdate, last_visit, service FROM customers ORDER BY id DESC")
    customers = cursor.fetchall()
    conn.close()
    return customers


def search_customers(query):
    """Search for customers by name or phone"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, seq, full_name, phone, birthdate, last_visit, service FROM customers
        WHERE full_name LIKE ? OR phone LIKE ?
        ORDER BY id DESC
    """, (f"%{query}%", f"%{query}%"))
    customers = cursor.fetchall()
    conn.close()
    return customers


def delete_customer(customer_id):
    """Delete a customer by ID"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM customers WHERE id = ?", (customer_id,))
    conn.commit()
    conn.close()
    # After deleting a single customer, resequence seq numbers so they remain contiguous
    try:
        resequence_seq_numbers()
    except Exception:
        # If resequence fails, don't raise here; deletion already occurred.
        pass


def update_customer(customer_id, full_name, phone, last_visit, service, birthdate=None):
    """Update a customer's data by ID"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE customers
        SET full_name = ?, phone = ?, birthdate = ?, last_visit = ?, service = ?
        WHERE id = ?
    """, (full_name, phone, birthdate, last_visit, service, customer_id))
    conn.commit()
    conn.close()


def clear_customers_and_reset_sequence():
    """
    Delete all rows from `customers` and reset the SQLite AUTOINCREMENT sequence
    so the next inserted row will start from id=1 again.

    This is a destructive operation. Call only after explicit user confirmation
    and/or backup.
    """
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM customers")
    # Reset AUTOINCREMENT counter for SQLite (sqlite_sequence table)
    try:
        cursor.execute("DELETE FROM sqlite_sequence WHERE name='customers'")
    except Exception:
        # Some SQLite deployments may not have sqlite_sequence; ignore errors
        pass
    conn.commit()
    conn.close()


def resequence_customer_ids(backup=True):
    """
    Rebuild the `customers` table so that IDs are renumbered sequentially
    starting from 1 in the current ordering (ordered by current id ASC).

    This is a destructive operation (it recreates the table). By default a
    backup of the database file is created before the operation.
    """
    db_path = "salon.db"
    if backup:
        try:
            ts = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
            backup_name = f"salon_backup_{ts}.db"
            shutil.copy(db_path, backup_name)
        except Exception:
            # If backup fails, continue but warn caller (we don't raise here)
            pass

    conn = get_connection()
    cursor = conn.cursor()

    # Create a new table and copy rows in order so new IDs start at 1
    cursor.execute("PRAGMA foreign_keys = OFF")
    cursor.execute("BEGIN TRANSACTION")
    try:
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS customers_new (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                phone TEXT,
                birthdate TEXT,
                last_visit TEXT,
                service TEXT
            )
        """)

        cursor.execute("SELECT full_name, phone, birthdate, last_visit, service FROM customers ORDER BY id ASC")
        rows = cursor.fetchall()

        if rows:
            cursor.executemany(
                "INSERT INTO customers_new (full_name, phone, birthdate, last_visit, service) VALUES (?, ?, ?, ?, ?)",
                rows
            )

        cursor.execute("DROP TABLE customers")
        cursor.execute("ALTER TABLE customers_new RENAME TO customers")

        # Clear sqlite_sequence for good measure
        try:
            cursor.execute("DELETE FROM sqlite_sequence WHERE name='customers'")
        except Exception:
            pass

        cursor.execute("COMMIT")
    except Exception:
        cursor.execute("ROLLBACK")
        conn.close()
        raise

    conn.close()


def resequence_seq_numbers(backup=True):
    """
    Recalculate the `seq` column so it contains contiguous integers starting at 1
    ordered by the immutable `id` (ascending). Creates a backup by default.
    """
    db_path = "salon.db"
    if backup:
        try:
            ts = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
            backup_name = f"salon_backup_seq_{ts}.db"
            shutil.copy(db_path, backup_name)
        except Exception:
            pass

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM customers ORDER BY id ASC")
    rows = cursor.fetchall()
    for idx, row in enumerate(rows, start=1):
        cid = row[0]
        cursor.execute("UPDATE customers SET seq = ? WHERE id = ?", (idx, cid))
    conn.commit()
    conn.close()
# Δημιουργεί τον πίνακα όταν γίνεται import
create_table()
