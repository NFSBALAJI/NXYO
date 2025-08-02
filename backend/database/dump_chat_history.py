from sqlite_db import SQLiteDB

if __name__ == "__main__":
    db = SQLiteDB()
    db.connect()
    rows = db.get_all_chat_history()
    for row in rows:
        print(row)
    db.close()
