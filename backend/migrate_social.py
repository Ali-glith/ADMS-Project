"""
Database migration to add follows, social notifications, and rich media posts support.
"""
from utils.db import get_db_connection

def run_migration():
    conn = get_db_connection()
    if conn is None:
        print("Failed to connect to database.")
        return

    cursor = conn.cursor()

    # 1. Create Follows Table
    print("Creating Follows table...")
    cursor.execute("""
    IF OBJECT_ID('Follows', 'U') IS NOT NULL
    BEGIN
        PRINT 'Follows table already exists.'
    END
    ELSE
    BEGIN
        CREATE TABLE Follows (
            id             INT IDENTITY(1,1) PRIMARY KEY,
            follower_email NVARCHAR(255) NOT NULL,
            followed_email NVARCHAR(255) NOT NULL,
            created_at     DATETIME DEFAULT GETDATE(),
            CONSTRAINT UQ_Follows UNIQUE(follower_email, followed_email)
        );
        PRINT 'Follows table created successfully.'
    END
    """)
    conn.commit()

    # 2. Create Notifications Table
    print("Creating Notifications table...")
    cursor.execute("""
    IF OBJECT_ID('Notifications', 'U') IS NOT NULL
    BEGIN
        PRINT 'Notifications table already exists.'
    END
    ELSE
    BEGIN
        CREATE TABLE Notifications (
            id              INT IDENTITY(1,1) PRIMARY KEY,
            recipient_email NVARCHAR(255) NOT NULL,
            sender_name     NVARCHAR(255) NULL,
            sender_email    NVARCHAR(255) NULL,
            type            VARCHAR(50) NOT NULL, -- 'online', 'post', 'comment', 'like', 'follow'
            content         NVARCHAR(MAX) NOT NULL,
            is_read         BIT DEFAULT 0,
            created_at      DATETIME DEFAULT GETDATE()
        );
        PRINT 'Notifications table created successfully.'
    END
    """)
    conn.commit()

    # 3. Alter Posts Table to add media columns
    print("Checking and adding media columns to Posts table...")
    cursor.execute("""
    IF NOT EXISTS(SELECT * FROM sys.columns WHERE Name = N'media_path' AND Object_ID = Object_ID(N'Posts'))
    BEGIN
        ALTER TABLE Posts ADD media_path NVARCHAR(MAX) NULL;
        PRINT 'Added media_path column to Posts.'
    END
    ELSE
    BEGIN
        PRINT 'media_path column already exists in Posts.'
    END

    IF NOT EXISTS(SELECT * FROM sys.columns WHERE Name = N'media_type' AND Object_ID = Object_ID(N'Posts'))
    BEGIN
        ALTER TABLE Posts ADD media_type VARCHAR(20) NULL;
        PRINT 'Added media_type column to Posts.'
    END
    ELSE
    BEGIN
        PRINT 'media_type column already exists in Posts.'
    END
    """)
    conn.commit()

    conn.close()
    print("Database social migration completed successfully.")

if __name__ == "__main__":
    run_migration()
