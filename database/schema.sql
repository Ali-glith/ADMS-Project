CREATE TABLE Users (
    id INT IDENTITY(1,1) PRIMARY KEY,
    username VARCHAR(50) NOT NULL UNIQUE,
    email VARCHAR(100) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    created_at DATETIME DEFAULT GETDATE()
);

-- Admin Messages (Text, Voice, Image, Video)
CREATE TABLE Messages (
    id INT IDENTITY(1,1) PRIMARY KEY,
    message_type VARCHAR(20) NOT NULL, -- 'text', 'voice', 'image', 'video'
    content NVARCHAR(MAX),             -- Text or file path
    sender_id INT NULL,                -- NULL for Admin
    created_at DATETIME DEFAULT GETDATE()
);

-- Media Metadata (Week 4: Specialized Data Handling)
CREATE TABLE MediaMetadata (
    id INT IDENTITY(1,1) PRIMARY KEY,
    message_id INT FOREIGN KEY REFERENCES Messages(id) ON DELETE CASCADE,
    file_size_kb INT,
    file_extension VARCHAR(10),
    upload_status VARCHAR(20) DEFAULT 'success'
);

-- Geofencing Zones (Week 4: Spatial/Area Data)
CREATE TABLE GeofencingZones (
    id INT IDENTITY(1,1) PRIMARY KEY,
    zone_name NVARCHAR(100),
    center_lat FLOAT,
    center_lng FLOAT,
    radius_meters FLOAT,
    is_active BIT DEFAULT 1
);

-- Message Read Receipts

-- Message Read Receipts
CREATE TABLE ReadReceipts (
    message_id INT FOREIGN KEY REFERENCES Messages(id) ON DELETE CASCADE,
    user_id INT FOREIGN KEY REFERENCES Users(id) ON DELETE CASCADE,
    read_at DATETIME DEFAULT GETDATE(),
    PRIMARY KEY (message_id, user_id)
);

-- Audit Logs for Triggers (Week 10)
CREATE TABLE AuditLogs (
    id INT IDENTITY(1,1) PRIMARY KEY,
    action_type NVARCHAR(50),
    table_name NVARCHAR(50),
    record_id INT,
    old_value NVARCHAR(MAX),
    action_date DATETIME DEFAULT GETDATE()
);

-- Performance Indexes (Week 11)
CREATE INDEX IX_Messages_CreatedAt ON Messages(created_at);
CREATE INDEX IX_ReadReceipts_MessageId ON ReadReceipts(message_id);

-- User Locations (Week 4: Tracking Data)
CREATE TABLE UserLocations (
    id INT IDENTITY(1,1) PRIMARY KEY,
    user_id INT FOREIGN KEY REFERENCES Users(id) ON DELETE CASCADE,
    latitude FLOAT,
    longitude FLOAT,
    updated_at DATETIME DEFAULT GETDATE()
);