"""
Database migration for stories cleanup, global chat, posts, likes, and comments.
"""
from utils.db import get_db_connection

def run_migration():
    conn = get_db_connection()
    if conn is None:
        print("Failed to connect to database.")
        return

    cursor = conn.cursor()

    # 1. Fresh Stories cleanup
    print("Cleaning up Stories table...")
    cursor.execute("""
    IF OBJECT_ID('Stories', 'U') IS NOT NULL
    BEGIN
        DROP TABLE Stories;
    END
    
    CREATE TABLE Stories (
        id          INT IDENTITY(1,1) PRIMARY KEY,
        user_email  NVARCHAR(255) NOT NULL,
        user_name   NVARCHAR(255) NOT NULL,
        story_type  NVARCHAR(20)  NOT NULL,   -- 'image', 'video', 'note'
        content     NVARCHAR(MAX) NOT NULL,   -- URL for image/video; text for note
        note_bg     NVARCHAR(20)  NULL,       -- gradient key for note stories
        created_at  DATETIME DEFAULT GETDATE()
    );
    """)
    print("Stories table recreated fresh.")

    # 2. Recreate GlobalChat Table
    print("Creating GlobalChat table...")
    cursor.execute("""
    IF OBJECT_ID('GlobalChat', 'U') IS NOT NULL
    BEGIN
        DROP TABLE GlobalChat;
    END

    CREATE TABLE GlobalChat (
        id            INT IDENTITY(1,1) PRIMARY KEY,
        user_email    NVARCHAR(255) NOT NULL,
        user_name     NVARCHAR(255) NOT NULL,
        message       NVARCHAR(MAX) NOT NULL,
        reply_to_id   INT NULL,
        reply_to_name NVARCHAR(255) NULL,
        reply_to_msg  NVARCHAR(MAX) NULL,
        created_at    DATETIME DEFAULT GETDATE()
    );
    """)
    print("GlobalChat table created.")

    # 3. Recreate Posts Table
    print("Creating Posts table...")
    cursor.execute("""
    IF OBJECT_ID('PostComments', 'U') IS NOT NULL DROP TABLE PostComments;
    IF OBJECT_ID('PostLikes', 'U') IS NOT NULL DROP TABLE PostLikes;
    IF OBJECT_ID('Posts', 'U') IS NOT NULL DROP TABLE Posts;

    CREATE TABLE Posts (
        id          INT IDENTITY(1,1) PRIMARY KEY,
        user_email  NVARCHAR(255) NOT NULL,
        user_name   NVARCHAR(255) NOT NULL,
        content     NVARCHAR(MAX) NOT NULL,
        media_path  NVARCHAR(MAX) NULL,
        media_type  NVARCHAR(20) NULL,
        created_at  DATETIME DEFAULT GETDATE()
    );
    """)
    print("Posts table created.")

    # 4. Recreate PostLikes Table
    print("Creating PostLikes table...")
    cursor.execute("""
    CREATE TABLE PostLikes (
        id          INT IDENTITY(1,1) PRIMARY KEY,
        post_id     INT NOT NULL FOREIGN KEY REFERENCES Posts(id) ON DELETE CASCADE,
        user_email  NVARCHAR(255) NOT NULL,
        emoji       NVARCHAR(50) NOT NULL, -- e.g., '👍', '❤️', '🔥'
        created_at  DATETIME DEFAULT GETDATE()
    );
    """)
    print("PostLikes table created.")

    # 5. Recreate PostComments Table
    print("Creating PostComments table...")
    cursor.execute("""
    CREATE TABLE PostComments (
        id          INT IDENTITY(1,1) PRIMARY KEY,
        post_id     INT NOT NULL FOREIGN KEY REFERENCES Posts(id) ON DELETE CASCADE,
        user_email  NVARCHAR(255) NOT NULL,
        user_name   NVARCHAR(255) NOT NULL,
        content     NVARCHAR(MAX) NOT NULL,
        created_at  DATETIME DEFAULT GETDATE()
    );
    """)
    print("PostComments table created.")

    conn.commit()
    conn.close()
    print("Database Migration completed successfully.")

if __name__ == "__main__":
    run_migration()
