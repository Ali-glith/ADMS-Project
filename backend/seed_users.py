import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from utils.db import get_db_connection

def seed():
    conn = get_db_connection()
    if not conn:
        print("Failed to connect to DB")
        return
    
    cursor = conn.cursor()
    
    users_to_add = [
        ('Admin', 'jd@mail.com', 'QWERTY'),
        ('Ahmad', 'user.1@gmail.com', 'USER.1'),
        ('Bilal', 'user.2@gmail.com', 'USER.2'),
        ('Tariq', 'user.3@gmail.com', 'USER.3'),
        ('Yousef', 'user.4@gmail.com', 'USER.4'),
        ('Hamza', 'user.5@gmail.com', 'USER.5'),
        ('Zayn', 'user.6@gmail.com', 'USER.6'),
        ('Ali', 'user.7@gmail.com', 'USER.7')
    ]
    
    for username, email, pw in users_to_add:
        try:
            # Check if exists
            cursor.execute("SELECT id FROM Users WHERE email = ?", (email,))
            row = cursor.fetchone()
            if row:
                cursor.execute("UPDATE Users SET username = ?, password_hash = ? WHERE email = ?", (username, pw, email))
                print(f"Updated user {email} in DB.")
            else:
                cursor.execute("INSERT INTO Users (username, email, password_hash) VALUES (?, ?, ?)", (username, email, pw))
                print(f"Successfully inserted {email} into DB.")
            conn.commit()
        except Exception as e:
            print(f"Error updating/inserting {email}: {e}")
            
    conn.close()

if __name__ == '__main__':
    seed()
