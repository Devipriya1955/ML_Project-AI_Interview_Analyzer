"""
Database setup for Interview Performance Analyzer
Uses SQLite for user authentication and analysis history
"""

import sqlite3
import os
from datetime import datetime
import hashlib

class DatabaseManager:
    def __init__(self, db_path='interview_analyzer.db'):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """Initialize database with required tables"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Users table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                full_name TEXT,
                avatar_url TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_login TIMESTAMP
            )
        ''')
        
        # Analysis history table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS analysis_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                video_filename TEXT,
                video_info TEXT,
                face_analysis TEXT,
                speech_analysis TEXT,
                fusion_results TEXT,
                analysis_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                overall_score INTEGER,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        ''')
        
        # User settings table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS user_settings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER UNIQUE NOT NULL,
                theme TEXT DEFAULT 'dark',
                email_notifications BOOLEAN DEFAULT 1,
                auto_save BOOLEAN DEFAULT 1,
                privacy_mode BOOLEAN DEFAULT 0,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def hash_password(self, password):
        """Hash password using SHA-256"""
        return hashlib.sha256(password.encode()).hexdigest()
    
    def create_user(self, username, email, password, full_name=None):
        """Create a new user"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            password_hash = self.hash_password(password)
            cursor.execute('''
                INSERT INTO users (username, email, password_hash, full_name)
                VALUES (?, ?, ?, ?)
            ''', (username, email, password_hash, full_name))
            
            user_id = cursor.lastrowid
            
            # Create default settings
            cursor.execute('''
                INSERT INTO user_settings (user_id)
                VALUES (?)
            ''', (user_id,))
            
            conn.commit()
            return user_id
        except sqlite3.IntegrityError:
            conn.close()
            return None
        finally:
            conn.close()
    
    def authenticate_user(self, username, password):
        """Authenticate user with username/password"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        password_hash = self.hash_password(password)
        cursor.execute('''
            SELECT id, username, email, full_name, avatar_url FROM users
            WHERE username = ? AND password_hash = ?
        ''', (username, password_hash))
        
        result = cursor.fetchone()
        conn.close()
        
        if result:
            # Update last login
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute('''
                UPDATE users SET last_login = CURRENT_TIMESTAMP
                WHERE id = ?
            ''', (result[0],))
            conn.commit()
            conn.close()
            
            return {
                'id': result[0],
                'username': result[1],
                'email': result[2],
                'full_name': result[3],
                'avatar_url': result[4]
            }
        return None
    
    def save_analysis(self, user_id, video_filename, video_info, face_analysis, speech_analysis, fusion_results, overall_score):
        """Save analysis results to history"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        import json
        cursor.execute('''
            INSERT INTO analysis_history 
            (user_id, video_filename, video_info, face_analysis, speech_analysis, fusion_results, overall_score)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (user_id, video_filename, json.dumps(video_info), json.dumps(face_analysis), 
              json.dumps(speech_analysis), json.dumps(fusion_results), overall_score))
        
        analysis_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return analysis_id
    
    def get_user_history(self, user_id, limit=50):
        """Get user's analysis history"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT id, video_filename, analysis_date, overall_score
            FROM analysis_history
            WHERE user_id = ?
            ORDER BY analysis_date DESC
            LIMIT ?
        ''', (user_id, limit))
        
        results = cursor.fetchall()
        conn.close()
        
        return [{
            'id': row[0],
            'video_filename': row[1],
            'analysis_date': row[2],
            'overall_score': row[3]
        } for row in results]
    
    def get_analysis_details(self, analysis_id, user_id):
        """Get detailed analysis results"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT video_filename, video_info, face_analysis, speech_analysis, fusion_results, analysis_date
            FROM analysis_history
            WHERE id = ? AND user_id = ?
        ''', (analysis_id, user_id))
        
        result = cursor.fetchone()
        conn.close()
        
        if result:
            import json
            return {
                'video_filename': result[0],
                'video_info': json.loads(result[1]),
                'face_analysis': json.loads(result[2]),
                'speech_analysis': json.loads(result[3]),
                'fusion_results': json.loads(result[4]),
                'analysis_date': result[5]
            }
        return None
    
    def update_user_settings(self, user_id, settings):
        """Update user settings"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            UPDATE user_settings
            SET theme = ?, email_notifications = ?, auto_save = ?, privacy_mode = ?
            WHERE user_id = ?
        ''', (settings.get('theme', 'dark'), 
              settings.get('email_notifications', 1),
              settings.get('auto_save', 1),
              settings.get('privacy_mode', 0),
              user_id))
        
        conn.commit()
        conn.close()
    
    def get_user_settings(self, user_id):
        """Get user settings"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT theme, email_notifications, auto_save, privacy_mode
            FROM user_settings
            WHERE user_id = ?
        ''', (user_id,))
        
        result = cursor.fetchone()
        conn.close()
        
        if result:
            return {
                'theme': result[0],
                'email_notifications': bool(result[1]),
                'auto_save': bool(result[2]),
                'privacy_mode': bool(result[3])
            }
        return None

    def update_user_profile(self, user_id, full_name, email):
        """Update user profile info"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            UPDATE users
            SET full_name = ?, email = ?
            WHERE id = ?
        ''', (full_name, email, user_id))
        
        conn.commit()
        conn.close()
        return True

    def update_user_avatar(self, user_id, avatar_url):
        """Update user avatar URL"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            UPDATE users
            SET avatar_url = ?
            WHERE id = ?
        ''', (avatar_url, user_id))
        
        conn.commit()
        conn.close()
        return True

    def get_user_by_id(self, user_id):
        """Get user details by ID"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT id, username, email, full_name, avatar_url FROM users
            WHERE id = ?
        ''', (user_id,))
        
        result = cursor.fetchone()
        conn.close()
        
        if result:
            return {
                'id': result[0],
                'username': result[1],
                'email': result[2],
                'full_name': result[3],
                'avatar_url': result[4]
            }
        return None

# Global database instance
db = DatabaseManager()
