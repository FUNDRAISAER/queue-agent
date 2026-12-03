import sqlite3

DB_FILE = "queue.db"

def init_db():
    conn = sqlite3.connect(DB_FILE)
    conn.execute(
        """CREATE TABLE IF NOT EXISTS queue_entries(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            age INTEGER NOT NULL,
            complaint TEXT NOT NULL,
            severity TEXT NOT NULL,
            contact TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'waiting',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )"""
    )
    conn.commit()
    conn.close()


def create_queue_entry(name, age, complaint, severity, contact) -> str:
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.execute(
        "INSERT INTO queue_entries (name, age, complaint, severity, contact) "
        "VALUES (?, ?, ?, ?, ?)",
        (name, age, complaint, severity, contact)
    )
    conn.commit()
    new_id = cursor.lastrowid
    conn.close()
    return f"Q-{new_id:04d}"  # Return the queue number in the format Q-0001, Q-0002, etc.

def get_queue_length() -> int:
    conn = sqlite3.connect(DB_FILE)
    row = conn.execute(
        "SELECT COUNT(*) FROM queue_entries WHERE status = 'waiting'"
    ).fetchone()
    conn.close()
    return row[0]

def lookup_queue_entry(queue_id: str):
    try:
        number = int(queue_id.replace("Q-", ""))
    except ValueError:
        return None  # Invalid queue ID format
    conn = sqlite3.connect(DB_FILE)
    row = conn.execute(
         "SELECT id, name, age, complaint, severity, contact, status "
        "FROM queue_entries WHERE id = ?",
        (number,),
    ).fetchone()
    conn.close()
    if row is None:
        return None
    keys = ["id", "name", "age", "complaint", "severity", "contact", "status"]
    return dict(zip(keys, row))


if __name__ == "__main__":
    init_db()
    print("Waiting before:", get_queue_length())
    qid = create_queue_entry("Test Patient", 30, "headache", "low", "0800000000")
    print("Created:", qid)
    print("Waiting after:", get_queue_length())
    print("Lookup:", lookup_queue_entry(qid))
    print("Bad lookup:", lookup_queue_entry("hello"))
