import sqlite3
import json

def check_db():
    try:
        conn = sqlite3.connect('interview_analyzer.db')
        cursor = conn.cursor()
        cursor.execute("SELECT id, username, email, full_name FROM users")
        users = cursor.fetchall()
        print(json.dumps(users, indent=2))
        conn.close()
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    check_db()
