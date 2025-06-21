from sqlite_db import SQLiteDB

def initialize_database():
    """Initialize the SQLite database and create required tables"""
    db = SQLiteDB()
    try:
        db.connect()
        db.create_tables()
        print("Chat history database initialized successfully")
    except Exception as e:
        print(f"Error initializing database: {str(e)}")
    finally:
        db.close()

if __name__ == "__main__":
    initialize_database()
