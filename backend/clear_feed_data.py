import sys
import os
sys.path.append(os.path.abspath(os.path.dirname(__file__)))
from utils.db import get_db_connection

def clear_data():
    conn = get_db_connection()
    if not conn:
        print("Failed to connect to LGU_Jodels database.")
        return
    cursor = conn.cursor()
    try:
        print("Clearing database student feed tables (Posts, PostLikes, PostComments)...")
        cursor.execute("DELETE FROM PostComments")
        cursor.execute("DELETE FROM PostLikes")
        cursor.execute("DELETE FROM Posts")
        conn.commit()
        print("Successfully cleared all posts, comments, and reactions from SSMS!")
    except Exception as e:
        print(f"Error during clearing: {e}")
    finally:
        conn.close()

if __name__ == '__main__':
    clear_data()
