"""
Run this once to create the Stories table in LGU_Jodels database.
"""
from utils.db import get_db_connection

conn = get_db_connection()
cursor = conn.cursor()

cursor.execute("""
IF NOT EXISTS (
    SELECT * FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_NAME = 'Stories'
)
BEGIN
    CREATE TABLE Stories (
        id          INT IDENTITY(1,1) PRIMARY KEY,
        user_email  NVARCHAR(255) NOT NULL,
        user_name   NVARCHAR(255) NOT NULL,
        story_type  NVARCHAR(20)  NOT NULL,   -- 'image', 'video', 'note'
        content     NVARCHAR(MAX) NOT NULL,   -- URL for image/video; text for note
        note_bg     NVARCHAR(20)  NULL,       -- gradient key for note stories
        created_at  DATETIME DEFAULT GETDATE()
    )
    PRINT 'Stories table created.'
END
ELSE
    PRINT 'Stories table already exists.'
""")

conn.commit()
conn.close()
print("Migration complete.")
