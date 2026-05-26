import sqlite3

def migrate():
    try:
        conn = sqlite3.connect('interview_analyzer.db')
        cursor = conn.cursor()
        
        # Check if avatar_url exists
        cursor.execute("PRAGMA table_info(users)")
        columns = [column[1] for column in cursor.fetchall()]
        
        if 'avatar_url' not in columns:
            print("Adding avatar_url column to users table...")
            cursor.execute("ALTER TABLE users ADD COLUMN avatar_url TEXT")
            conn.commit()
            print("Successfully added avatar_url column.")
        else:
            print("avatar_url column already exists.")
            
        conn.close()
    except Exception as e:
        print(f"Migration error: {e}")

if __name__ == "__main__":
    migrate()
