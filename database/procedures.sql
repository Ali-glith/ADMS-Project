-- (Stored Procedures for Polls Removed)

-- 2. TRIGGER for Auditing (Week 10)
-- Demonstrates AFTER triggers for data integrity and logging.
IF OBJECT_ID('trg_AuditMessageDeletion', 'TR') IS NOT NULL DROP TRIGGER trg_AuditMessageDeletion;
GO
CREATE TRIGGER trg_AuditMessageDeletion
ON Messages
AFTER DELETE
AS
BEGIN
    SET NOCOUNT ON;
    INSERT INTO AuditLogs (action_type, table_name, record_id, old_value)
    SELECT 'DELETE', 'Messages', id, content
    FROM deleted;
END;
GO

-- 3. WINDOW FUNCTIONS & CTE (Week 12, 13)
IF OBJECT_ID('vw_UserEngagementRanking', 'V') IS NOT NULL DROP VIEW vw_UserEngagementRanking;
GO
CREATE VIEW vw_UserEngagementRanking AS
WITH UserActivity AS (
    SELECT 
        u.username,
        (SELECT COUNT(*) FROM ReadReceipts rr WHERE rr.user_id = u.id) as read_count
    FROM Users u
)
SELECT 
    username,
    read_count,
    RANK() OVER (ORDER BY read_count DESC) as engagement_rank,
    ROW_NUMBER() OVER (ORDER BY username) as row_num
FROM UserActivity;
GO

-- 4. ZONE SAFETY OVERVIEW (Week 13: Advanced Views & CTEs)
IF OBJECT_ID('vw_ZoneSafetyOverview', 'V') IS NOT NULL DROP VIEW vw_ZoneSafetyOverview;
GO
CREATE VIEW vw_ZoneSafetyOverview AS
WITH LatestLocations AS (
    SELECT user_id, latitude, longitude,
           ROW_NUMBER() OVER (PARTITION BY user_id ORDER BY updated_at DESC) as rn
    FROM UserLocations
)
SELECT 
    z.zone_name,
    COUNT(ll.user_id) as users_in_zone,
    z.is_active
FROM GeofencingZones z
LEFT JOIN LatestLocations ll ON ll.rn = 1 
    -- Simplified distance check for demonstration (Week 13 logic)
    AND (ABS(ll.latitude - z.center_lat) < 0.01 AND ABS(ll.longitude - z.center_lng) < 0.01)
GROUP BY z.zone_name, z.is_active;
GO

-- 5. LOCATION TRACKING PROCEDURE (Week 7: Stored Procedures)
IF OBJECT_ID('sp_UpdateUserLocation', 'P') IS NOT NULL DROP PROCEDURE sp_UpdateUserLocation;
GO
CREATE PROCEDURE sp_UpdateUserLocation
    @UserEmail VARCHAR(100),
    @Lat FLOAT,
    @Lng FLOAT
AS
BEGIN
    SET NOCOUNT ON;
    DECLARE @UserID INT = (SELECT id FROM Users WHERE email = @UserEmail);
    
    IF @UserID IS NOT NULL
    BEGIN
        INSERT INTO UserLocations (user_id, latitude, longitude)
        VALUES (@UserID, @Lat, @Lng);
    END
END;
GO
