import sqlite3
import os

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(SCRIPT_DIR, 'stock_exchange.db')
SCHEMA_PATH = os.path.join(SCRIPT_DIR, 'schema.sql')

def create_database():
    if not os.path.exists(SCHEMA_PATH):
        return False

    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()

        with open(SCHEMA_PATH, 'r') as f:
            schema_sql = f.read() 

        cursor.executescript(schema_sql)
        conn.commit()

        print(f"Database created at: {DB_PATH}")

        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = cursor.fetchall() 

        print(f"Created {len(tables)} tables: {', '.join([t[0] for t in tables])}")

        conn.close()
        return True
    except sqlite3.Error as e:
        print(f"Database error: {e}")
        return False
    except Exception as e:
        print(f"Error: {e}")
        return False

if __name__ == "__main__":
    print("Creating stock exchange database.")
    create_database()
