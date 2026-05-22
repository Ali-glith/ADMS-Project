import math
import json
import os
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from utils.db import get_db_connection
import time

active_users = {}

LOCKDOWN_FILE = os.path.join(os.path.dirname(__file__), 'lockdown.json')
def load_lockdown_state():
    if os.path.exists(LOCKDOWN_FILE):
        try:
            with open(LOCKDOWN_FILE, 'r') as f:
                return json.load(f).get('active', False)
        except Exception:
            pass
    return False

def save_lockdown_state(active):
    try:
        with open(LOCKDOWN_FILE, 'w') as f:
            json.dump({'active': active}, f)
    except Exception:
        pass

lockdown_active = load_lockdown_state()

def log_audit_db(cursor, action_type, table_name, record_id, description):
    try:
        cursor.execute("""
            INSERT INTO AuditLogs (action_type, table_name, record_id, old_value, action_date)
            VALUES (?, ?, ?, ?, GETDATE())
        """, (action_type, table_name, record_id, description))
    except Exception as e:
        print("Audit logging failed:", e)

app = Flask(__name__)
CORS(app)

FRONTEND_FOLDER = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'frontend'))
ZONES_FILE = os.path.join(os.path.dirname(__file__), 'zones.json')

# --- Geo-Fencing Math ---
def load_zones():
    if not os.path.exists(ZONES_FILE):
        return []
    try:
        with open(ZONES_FILE, 'r') as f:
            return json.load(f)
    except Exception:
        return []

def save_zones(zones):
    with open(ZONES_FILE, 'w') as f:
        json.dump(zones, f)

def haversine_distance(lat1, lon1, lat2, lon2):
    R = 6371000
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi, dlam = math.radians(lat2 - lat1), math.radians(lon2 - lon1)
    a = math.sin(dphi/2)**2 + math.cos(phi1)*math.cos(phi2)*math.sin(dlam/2)**2
    return R * (2 * math.atan2(math.sqrt(a), math.sqrt(1 - a)))

def is_point_in_polygon(lat, lng, polygon):
    x, y = lng, lat
    inside = False
    n = len(polygon)
    if n == 0: return False
    p1x, p1y = polygon[0]['lng'], polygon[0]['lat']
    for i in range(n + 1):
        p2x, p2y = polygon[i % n]['lng'], polygon[i % n]['lat']
        if y > min(p1y, p2y):
            if y <= max(p1y, p2y):
                if x <= max(p1x, p2x):
                    if p1y != p2y:
                        xints = (y - p1y) * (p2x - p1x) / (p2y - p1y) + p1x
                    if p1x == p2x or x <= xints:
                        inside = not inside
        p1x, p1y = p2x, p2y
    return inside

def is_in_active_zone(lat, lng):
    zones = load_zones()
    active_zones = [z for z in zones if z.get('active', True)]
    if not active_zones:
        return True # If no geofences exist, everywhere is allowed
    
    for z in active_zones:
        if z['type'] == 'circle':
            dist = haversine_distance(lat, lng, z['center']['lat'], z['center']['lng'])
            if dist <= z['radius']: return True
        elif z['type'] == 'polygon':
            if is_point_in_polygon(lat, lng, z['path']): return True
    return False

# --- Routes ---
@app.route('/')
def serve_index(): return send_from_directory(os.path.join(FRONTEND_FOLDER, 'pages'), 'landing-page.html')

@app.route('/pages/<path:filename>')
def serve_pages(filename): return send_from_directory(os.path.join(FRONTEND_FOLDER, 'pages'), filename)

@app.route('/assets/<path:filename>')
def serve_assets(filename): return send_from_directory(os.path.join(FRONTEND_FOLDER, 'assets'), filename)

# Zone APIs
@app.route('/api/zones', methods=['GET', 'POST'])
def handle_zones():
    zones = load_zones()
    if request.method == 'GET':
        return jsonify(zones), 200
    if request.method == 'POST':
        new_zone = request.json
        # Calculate robust max_id + 1 to avoid duplicate IDs on deletion
        max_id = 0
        for z in zones:
            try:
                max_id = max(max_id, int(z.get('id', 0)))
            except:
                pass
        new_zone['id'] = str(max_id + 1)
        new_zone['active'] = True
        zones.append(new_zone)
        save_zones(zones)
        return jsonify({"message": "Zone saved", "zone": new_zone}), 201

@app.route('/api/zones/<zone_id>/toggle', methods=['PATCH'])
def toggle_zone(zone_id):
    zones = load_zones()
    for z in zones:
        if str(z.get('id')) == str(zone_id):
            z['active'] = not z.get('active', True)
            save_zones(zones)
            return jsonify({"message": "Zone toggled", "active": z['active']}), 200
    return jsonify({"error": "Zone not found"}), 404

@app.route('/api/zones/<zone_id>', methods=['PUT', 'DELETE'])
def modify_zone(zone_id):
    zones = load_zones()
    if request.method == 'DELETE':
        zones = [z for z in zones if str(z.get('id')) != str(zone_id)]
        save_zones(zones)
        return jsonify({"message": "Zone deleted"}), 200
        
    if request.method == 'PUT':
        update_data = request.json
        for z in zones:
            if str(z.get('id')) == str(zone_id):
                if 'center' in update_data: z['center'] = update_data['center']
                if 'radius' in update_data: z['radius'] = update_data['radius']
                if 'path' in update_data: z['path'] = update_data['path']
                save_zones(zones)
                return jsonify({"message": "Zone updated", "zone": z}), 200
        return jsonify({"error": "Zone not found"}), 404

@app.route('/api/check_zone', methods=['POST'])
def check_zone():
    if lockdown_active:
        return jsonify({"error": "lockdown"}), 403
    data = request.json
    lat, lng = data.get('lat'), data.get('lng')
    user_id = data.get('user_id')

    if lat is None or lng is None: return jsonify({"error": "Location required"}), 400
    
    status = 'in_zone' if is_in_active_zone(lat, lng) else 'out_of_zone'
    
    if user_id:
        active_users[user_id] = {'lat': lat, 'lng': lng, 'last_seen': time.time(), 'status': status}

    if status == 'out_of_zone':
        return jsonify({"error": "out_of_zone"}), 403

    return jsonify({"message": "in_zone"}), 200

@app.route('/api/active_users', methods=['GET'])
def get_active_users():
    current_time = time.time()
    active_now = []
    keys_to_remove = []
    for uid, info in active_users.items():
        if current_time - info.get('last_seen', 0) > 60:
            keys_to_remove.append(uid)
        else:
            active_now.append({'id': uid, 'lat': info['lat'], 'lng': info['lng']})
            
    for k in keys_to_remove:
        del active_users[k]
        
    return jsonify(active_now), 200

# Auth APIs
@app.route('/api/register', methods=['POST'])
def register():
    if lockdown_active:
        return jsonify({"error": "The platform is under emergency lockdown. Registrations are suspended."}), 403
    data = request.json
    username, email, password = data.get('username'), data.get('email'), data.get('password')
    lat, lng = data.get('lat'), data.get('lng')

    if not username or not email or not password: return jsonify({"error": "All fields are required"}), 400
    
    if lat is None or lng is None: return jsonify({"error": "Location is required. Please allow location access."}), 400
    
    status = 'in_zone' if is_in_active_zone(lat, lng) else 'out_of_zone'
    active_users[email] = {'lat': lat, 'lng': lng, 'last_seen': time.time(), 'status': status}
    
    if status == 'out_of_zone': return jsonify({"error": "out_of_zone"}), 403

    conn = get_db_connection()
    if conn is None: return jsonify({"error": "Database connection failed"}), 500
    try:
        cursor = conn.cursor()
        cursor.execute("INSERT INTO Users (username, email, password_hash) VALUES (?, ?, ?)", (username, email, password))
        log_audit_db(cursor, 'register', 'Users', 0, f"{username} registered a new account.")
        conn.commit()
        return jsonify({"message": "Registration successful!", "user_id": email}), 201
    except Exception as e:
        return jsonify({"error": f"Registration failed: User might already exist."}), 400
    finally:
        conn.close()

@app.route('/api/login', methods=['POST'])
def login():
    data = request.json
    email, password = data.get('email'), data.get('password')
    lat, lng = data.get('lat'), data.get('lng')

    if not email or not password: return jsonify({"error": "All fields are required"}), 400

    # Admin bypasses zone checks completely
    if email == 'jd@mail.com' and password == 'QWERTY':
        return jsonify({"message": "Welcome back, Admin!", "role": "admin"}), 200

    if lockdown_active:
        return jsonify({"error": "The platform is under emergency lockdown. Logins are suspended."}), 403

    if lat is None or lng is None: return jsonify({"error": "Location is required. Please allow location access."}), 400
    
    status = 'in_zone' if is_in_active_zone(lat, lng) else 'out_of_zone'
    active_users[email] = {'lat': lat, 'lng': lng, 'last_seen': time.time(), 'status': status}
    
    if status == 'out_of_zone': return jsonify({"error": "out_of_zone"}), 403

    conn = get_db_connection()
    if conn is None: return jsonify({"error": "Database connection failed"}), 500
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT id, username FROM Users WHERE email = ? AND password_hash = ?", (email, password))
        user = cursor.fetchone()
        if user: 
            # Notify followers that this user is online
            cursor.execute("SELECT follower_email FROM Follows WHERE followed_email = ?", (email,))
            followers = [row[0] for row in cursor.fetchall()]
            for follower in followers:
                # 15 minutes cooldown for online notification to avoid spamming
                cursor.execute("""
                    SELECT 1 FROM Notifications 
                    WHERE recipient_email = ? AND sender_email = ? AND type = 'online' 
                    AND created_at >= DATEADD(MINUTE, -15, GETDATE())
                """, (follower, email))
                if not cursor.fetchone():
                    cursor.execute("""
                        INSERT INTO Notifications (recipient_email, sender_name, sender_email, type, content) 
                        VALUES (?, ?, ?, 'online', 'is online now!')
                    """, (follower, user[1], email))
            log_audit_db(cursor, 'login', 'Users', user[0], f"{user[1]} logged in.")
            conn.commit()
            return jsonify({"message": f"Welcome back, {user[1]}!", "role": "user", "user_id": email}), 200
        else: return jsonify({"error": "No user found with those credentials."}), 401
    except Exception as e:
        return jsonify({"error": "An error occurred during login"}), 500
    finally:
        conn.close()

@app.route('/api/logout', methods=['POST'])
def logout_api():
    data = request.json
    email = data.get('email')
    username = data.get('username') or 'Student'
    if not email: return jsonify({"error": "Missing email"}), 400
    
    if email in active_users:
        del active_users[email]
        
    conn = get_db_connection()
    if conn:
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM Users WHERE email = ?", (email,))
            user_row = cursor.fetchone()
            user_id = user_row[0] if user_row else 0
            log_audit_db(cursor, 'logout', 'Users', user_id, f"{username} logged out.")
            conn.commit()
        except Exception:
            pass
        finally:
            conn.close()
            
    return jsonify({"message": "Logged out successfully"}), 200

# --- Admin Chat & Poll APIs ---
@app.route('/api/messages', methods=['GET', 'POST'])
def handle_messages():
    conn = get_db_connection()
    if not conn: return jsonify({"error": "DB failed"}), 500
    cursor = conn.cursor()

    if request.method == 'POST':
        data = request.json
        msg_type = data.get('type')
        content = data.get('content')
        options = data.get('options', [])

        if msg_type == 'poll':
            try:
                # Week 7: Stored Procedure execution
                options_str = "|".join(options)
                cursor.execute("EXEC sp_CreatePoll @Question=?, @Options=?", (content, options_str))
                conn.commit()
            except Exception as e:
                conn.close()
                return jsonify({"error": str(e)}), 400
        else:
            cursor.execute("INSERT INTO Messages (message_type, content) VALUES (?, ?)", (msg_type, content))
            conn.commit()

        conn.close()
        return jsonify({"message": "Broadcast sent"}), 201

    if request.method == 'GET':
        cursor.execute("""
            SELECT m.id, m.message_type, m.content, m.created_at,
            (SELECT COUNT(*) FROM ReadReceipts WHERE message_id = m.id) as read_count
            FROM Messages m ORDER BY m.created_at DESC
        """)
        msgs = []
        for row in cursor.fetchall():
            m = {"id": row[0], "type": row[1], "content": row[2], "created_at": str(row[3]), "read_count": row[4]}
            if row[1] == 'poll':
                cursor.execute("SELECT id, option_text FROM PollOptions WHERE message_id = ?", (row[0],))
                m['options'] = [{"id": r[0], "text": r[1]} for r in cursor.fetchall()]
                # Get vote counts
                for opt in m['options']:
                    cursor.execute("SELECT COUNT(*) FROM PollVotes WHERE option_id = ?", (opt['id'],))
                    opt['votes'] = cursor.fetchone()[0]
            msgs.append(m)
        conn.close()
        return jsonify(msgs), 200

@app.route('/api/messages/vote', methods=['POST'])
def vote_poll():
    data = request.json
    opt_id = data.get('option_id')
    user_email = data.get('user_id')
    
    conn = get_db_connection()
    if not conn: return jsonify({"error": "DB failed"}), 500
    cursor = conn.cursor()
    
    cursor.execute("SELECT id FROM Users WHERE email = ?", (user_email,))
    user = cursor.fetchone()
    if not user: 
        conn.close()
        return jsonify({"error": "User not found"}), 404
    
    try:
        # One vote per poll logic
        cursor.execute("""
            SELECT 1 FROM PollVotes pv 
            JOIN PollOptions po ON pv.option_id = po.id 
            WHERE po.message_id = (SELECT message_id FROM PollOptions WHERE id = ?) 
            AND pv.user_id = ?
        """, (opt_id, user[0]))
        
        if cursor.fetchone():
            conn.close()
            return jsonify({"error": "Already voted on this poll"}), 400

        cursor.execute("INSERT INTO PollVotes (option_id, user_id) VALUES (?, ?)", (opt_id, user[0]))
        conn.commit()
        return jsonify({"message": "Vote recorded"}), 201
    except Exception as e:
        return jsonify({"error": "Vote failed"}), 400
    finally:
        conn.close()

@app.route('/api/messages/read', methods=['POST'])
def mark_read():
    data = request.json
    msg_id = data.get('message_id')
    user_email = data.get('user_id')
    
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM Users WHERE email = ?", (user_email,))
    user = cursor.fetchone()
    if not user: return jsonify({"error": "User not found"}), 404
    
    try:
        cursor.execute("IF NOT EXISTS (SELECT 1 FROM ReadReceipts WHERE message_id = ? AND user_id = ?) INSERT INTO ReadReceipts (message_id, user_id) VALUES (?, ?)", (msg_id, user[0], msg_id, user[0]))
        conn.commit()
        return jsonify({"message": "Marked as read"}), 200
    finally:
        conn.close()

@app.route('/api/users/list')
def get_users():
    conn = get_db_connection()
    if not conn: return jsonify([]), 500
    cursor = conn.cursor()
    cursor.execute("SELECT username, email FROM Users WHERE email != 'jd@mail.com'")
    users = [{"name": row[0], "email": row[1]} for row in cursor.fetchall()]
    conn.close()
    return jsonify(users)

@app.route('/api/messages/upload', methods=['POST'])
def upload_media():
    if 'file' not in request.files: return jsonify({"error": "No file"}), 400
    file = request.files['file']
    ext = file.filename.split('.')[-1].lower()
    filename = f"media_{int(time.time())}.{ext}"
    save_path = os.path.join(FRONTEND_FOLDER, 'assets', 'media', filename)
    os.makedirs(os.path.dirname(save_path), exist_ok=True)
    file.save(save_path)
    return jsonify({"path": f"/assets/media/{filename}"}), 201

@app.route('/api/messages/<int:msg_id>', methods=['DELETE'])
def delete_message(msg_id):
    conn = get_db_connection()
    if not conn: return jsonify({"error": "DB failed"}), 500
    cursor = conn.cursor()
    try:
        # Cascade delete is handled by Foreign Keys in schema
        cursor.execute("DELETE FROM Messages WHERE id = ?", (msg_id,))
        conn.commit()
        return jsonify({"message": "Message deleted"}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 400
    finally:
        conn.close()

last_alert_time = 0.0

@app.route('/api/trigger_alert', methods=['POST'])
def trigger_alert():
    global last_alert_time
    last_alert_time = time.time()
    return jsonify({"message": "Alert triggered"}), 200

@app.route('/api/check_alert', methods=['GET'])
def check_alert():
    return jsonify({"last_alert_time": last_alert_time}), 200

@app.route('/api/reach_stats')
def reach_stats():
    conn = get_db_connection()
    if not conn: return jsonify({"unique_readers": 0, "total_users": 0}), 500
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(DISTINCT user_id) FROM ReadReceipts")
    unique_readers = cursor.fetchone()[0] or 0
    cursor.execute("SELECT COUNT(*) FROM Users WHERE email != 'jd@mail.com'")
    total_users = cursor.fetchone()[0] or 0
    conn.close()
    return jsonify({"unique_readers": unique_readers, "total_users": total_users}), 200

# --- Stories APIs ---
@app.route('/api/stories', methods=['GET'])
def get_stories():
    conn = get_db_connection()
    if not conn: return jsonify([]), 500
    cursor = conn.cursor()
    # Only return stories from the last 24 hours
    cursor.execute("""
        SELECT s.id, s.user_email, s.user_name, s.story_type, s.content, s.note_bg, s.created_at
        FROM Stories s
        WHERE s.created_at >= DATEADD(HOUR, -24, GETDATE())
        ORDER BY s.created_at DESC
    """)
    stories = []
    for row in cursor.fetchall():
        stories.append({
            "id": row[0],
            "user_email": row[1],
            "user_name": row[2],
            "story_type": row[3],
            "content": row[4],
            "note_bg": row[5],
            "created_at": str(row[6])
        })
    conn.close()
    return jsonify(stories), 200

@app.route('/api/stories', methods=['POST'])
def post_story():
    data = request.json
    user_email = data.get('user_email')
    user_name  = data.get('user_name')
    story_type = data.get('story_type')   # 'image', 'video', 'note'
    content    = data.get('content')
    note_bg    = data.get('note_bg', None)

    if not all([user_email, user_name, story_type, content]):
        return jsonify({"error": "Missing fields"}), 400

    conn = get_db_connection()
    if not conn: return jsonify({"error": "DB failed"}), 500
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO Stories (user_email, user_name, story_type, content, note_bg) VALUES (?, ?, ?, ?, ?)",
        (user_email, user_name, story_type, content, note_bg)
    )
    cursor.execute("SELECT @@IDENTITY")
    new_story_id = int(cursor.fetchone()[0])
    log_audit_db(cursor, 'create_story', 'Stories', new_story_id, f"{user_name} posted a new {story_type} story.")
    conn.commit()
    conn.close()
    return jsonify({"message": "Story posted"}), 201

@app.route('/api/stories/upload', methods=['POST'])
def upload_story_media():
    if 'file' not in request.files: return jsonify({"error": "No file"}), 400
    file = request.files['file']
    ext = file.filename.rsplit('.', 1)[-1].lower()
    filename = f"story_{int(time.time())}.{ext}"
    save_path = os.path.join(FRONTEND_FOLDER, 'assets', 'stories', filename)
    os.makedirs(os.path.dirname(save_path), exist_ok=True)
    file.save(save_path)
    return jsonify({"path": f"/assets/stories/{filename}"}), 201

@app.route('/api/stories/<int:story_id>', methods=['DELETE'])
def delete_story(story_id):
    conn = get_db_connection()
    if not conn: return jsonify({"error": "DB failed"}), 500
    cursor = conn.cursor()
    cursor.execute("SELECT user_name, story_type FROM Stories WHERE id = ?", (story_id,))
    row = cursor.fetchone()
    if row:
        log_audit_db(cursor, 'delete_story', 'Stories', story_id, f"{row[0]} deleted their {row[1]} story.")
    cursor.execute("DELETE FROM Stories WHERE id = ?", (story_id,))
    conn.commit()
    conn.close()
    return jsonify({"message": "Story deleted"}), 200

@app.route('/assets/stories/<path:filename>')
def serve_story_media(filename):
    return send_from_directory(os.path.join(FRONTEND_FOLDER, 'assets', 'stories'), filename)

# --- Global Chat APIs ---
@app.route('/api/chat', methods=['GET', 'POST'])
def handle_global_chat():
    conn = get_db_connection()
    if not conn: return jsonify({"error": "DB failed"}), 500
    cursor = conn.cursor()

    if request.method == 'POST':
        data = request.json
        user_email = data.get('user_email')
        user_name = data.get('user_name')
        message = data.get('message')
        reply_to_id = data.get('reply_to_id')
        reply_to_name = data.get('reply_to_name')
        reply_to_msg = data.get('reply_to_msg')

        if not all([user_email, user_name, message]):
            conn.close()
            return jsonify({"error": "Missing fields"}), 400

        cursor.execute("""
            INSERT INTO GlobalChat (user_email, user_name, message, reply_to_id, reply_to_name, reply_to_msg)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (user_email, user_name, message, reply_to_id, reply_to_name, reply_to_msg))
        cursor.execute("SELECT @@IDENTITY")
        new_msg_id = int(cursor.fetchone()[0])
        log_audit_db(cursor, 'chat_message', 'GlobalChat', new_msg_id, f"{user_name} sent a message in Globe Chat.")
        conn.commit()

        # Parse mentions to send real-time notification alerts
        import re
        mentions = list(set(re.findall(r'@(\w+)', message)))
        for recipient_name in mentions:
            cursor.execute("SELECT email FROM Users WHERE LOWER(username) = LOWER(?)", (recipient_name,))
            row = cursor.fetchone()
            if row:
                recipient_email = row[0]
                # Avoid notifying oneself
                if recipient_email != user_email:
                    cursor.execute("""
                        INSERT INTO Notifications (recipient_email, sender_name, sender_email, type, content) 
                        VALUES (?, ?, ?, 'mention', 'mentioned you in Globe Chat!')
                    """, (recipient_email, user_name, user_email))
        conn.commit()

        conn.close()
        return jsonify({"message": "Message sent"}), 201

    if request.method == 'GET':
        cursor.execute("""
            SELECT id, user_email, user_name, message, reply_to_id, reply_to_name, reply_to_msg, created_at
            FROM GlobalChat ORDER BY created_at ASC
        """)
        msgs = []
        for row in cursor.fetchall():
            msgs.append({
                "id": row[0],
                "user_email": row[1],
                "user_name": row[2],
                "message": row[3],
                "reply_to_id": row[4],
                "reply_to_name": row[5],
                "reply_to_msg": row[6],
                "created_at": str(row[7])
            })
        conn.close()
        return jsonify(msgs), 200

# --- Posts & Social APIs ---
@app.route('/api/posts', methods=['GET', 'POST'])
def handle_posts():
    conn = get_db_connection()
    if not conn: return jsonify({"error": "DB failed"}), 500
    cursor = conn.cursor()

    if request.method == 'POST':
        data = request.json
        user_email = data.get('user_email')
        user_name = data.get('user_name')
        content = data.get('content')
        media_path = data.get('media_path', None)
        media_type = data.get('media_type', 'text') # 'text', 'image', 'video'

        if not user_email or not content:
            conn.close()
            return jsonify({"error": "Missing user_email or content"}), 400

        # Auto-resolve user name if missing
        if not user_name:
            cursor.execute("SELECT username FROM Users WHERE email = ?", (user_email,))
            row = cursor.fetchone()
            user_name = row[0] if row else "Student"

        cursor.execute("""
            INSERT INTO Posts (user_email, user_name, content, media_path, media_type) 
            VALUES (?, ?, ?, ?, ?)
        """, (user_email, user_name, content, media_path, media_type))
        cursor.execute("SELECT @@IDENTITY")
        new_post_id = int(cursor.fetchone()[0])
        log_audit_db(cursor, 'create_post', 'Posts', new_post_id, f"{user_name} shared a new post.")
        conn.commit()

        # Send notification to followers that the user shared a post
        cursor.execute("SELECT follower_email FROM Follows WHERE followed_email = ?", (user_email,))
        followers = [row[0] for row in cursor.fetchall()]
        for follower in followers:
            cursor.execute("""
                INSERT INTO Notifications (recipient_email, sender_name, sender_email, type, content) 
                VALUES (?, ?, ?, 'post', 'shared a new post!')
            """, (follower, user_name, user_email))
        conn.commit()

        conn.close()
        return jsonify({"message": "Post created"}), 201

    if request.method == 'GET':
        cursor.execute("SELECT id, user_email, user_name, content, created_at, media_path, media_type FROM Posts ORDER BY created_at DESC")
        posts = []
        rows = cursor.fetchall()
        for row in rows:
            post_id = row[0]
            # Get likes count and users who liked
            cursor.execute("SELECT user_email, emoji FROM PostLikes WHERE post_id = ?", (post_id,))
            likes = [{"user_email": r[0], "emoji": r[1]} for r in cursor.fetchall()]

            # Get comments
            cursor.execute("SELECT user_name, user_email, content, created_at FROM PostComments WHERE post_id = ? ORDER BY created_at ASC", (post_id,))
            comments = [{"user_name": r[0], "user_email": r[1], "content": r[2], "created_at": str(r[3])} for r in cursor.fetchall()]

            posts.append({
                "id": post_id,
                "user_email": row[1],
                "user_name": row[2],
                "content": row[3],
                "created_at": str(row[4]),
                "media_path": row[5],
                "media_type": row[6],
                "likes": likes,
                "comments": comments
            })
        conn.close()
        return jsonify(posts), 200

@app.route('/api/posts/upload', methods=['POST'])
def upload_post_media():
    if 'file' not in request.files: return jsonify({"error": "No file"}), 400
    file = request.files['file']
    ext = file.filename.rsplit('.', 1)[-1].lower()
    filename = f"post_{int(time.time())}.{ext}"
    save_path = os.path.join(FRONTEND_FOLDER, 'assets', 'posts', filename)
    os.makedirs(os.path.dirname(save_path), exist_ok=True)
    file.save(save_path)
    return jsonify({"path": f"/assets/posts/{filename}"}), 201

@app.route('/api/follow', methods=['POST'])
def follow_user():
    data = request.json
    follower_email = data.get('follower_email')
    followed_email = data.get('followed_email')
    if not follower_email or not followed_email:
        return jsonify({"error": "Missing emails"}), 400

    conn = get_db_connection()
    if not conn: return jsonify({"error": "DB failed"}), 500
    cursor = conn.cursor()
    try:
        # Get usernames for logs
        cursor.execute("SELECT username FROM Users WHERE email = ?", (follower_email,))
        follower_row = cursor.fetchone()
        follower_name = follower_row[0] if follower_row else 'Student'

        cursor.execute("SELECT username FROM Users WHERE email = ?", (followed_email,))
        followed_row = cursor.fetchone()
        followed_name = followed_row[0] if followed_row else 'Student'

        # Check if already following
        cursor.execute("SELECT id FROM Follows WHERE follower_email = ? AND followed_email = ?", (follower_email, followed_email))
        existing = cursor.fetchone()
        if existing:
            # Unfollow
            cursor.execute("DELETE FROM Follows WHERE follower_email = ? AND followed_email = ?", (follower_email, followed_email))
            log_audit_db(cursor, 'unfollow', 'Follows', 0, f"{follower_name} unfollowed {followed_name}.")
            message = "Unfollowed"
            is_following = False
        else:
            # Follow
            cursor.execute("INSERT INTO Follows (follower_email, followed_email) VALUES (?, ?)", (follower_email, followed_email))
            log_audit_db(cursor, 'follow', 'Follows', 0, f"{follower_name} started following {followed_name}.")
            # Insert follow notification
            cursor.execute("""
                INSERT INTO Notifications (recipient_email, sender_name, sender_email, type, content) 
                VALUES (?, ?, ?, 'follow', 'started following you!')
            """, (followed_email, follower_name, follower_email))
            message = "Followed"
            is_following = True
        conn.commit()
        return jsonify({"message": message, "is_following": is_following}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 400
    finally:
        conn.close()

@app.route('/api/following', methods=['GET'])
def get_following():
    follower_email = request.args.get('follower_email')
    if not follower_email: return jsonify([]), 400
    conn = get_db_connection()
    if not conn: return jsonify([]), 500
    cursor = conn.cursor()
    cursor.execute("SELECT followed_email FROM Follows WHERE follower_email = ?", (follower_email,))
    followed = [row[0] for row in cursor.fetchall()]
    conn.close()
    return jsonify(followed), 200

@app.route('/api/notifications', methods=['GET'])
def get_user_notifications():
    user_email = request.args.get('user_email')
    if not user_email: return jsonify([]), 400
    conn = get_db_connection()
    if not conn: return jsonify([]), 500
    cursor = conn.cursor()

    # Get user ID
    cursor.execute("SELECT id FROM Users WHERE email = ?", (user_email,))
    user_row = cursor.fetchone()
    user_id = user_row[0] if user_row else None

    # 1. Fetch user specific social notifications
    cursor.execute("""
        SELECT id, sender_name, sender_email, type, content, is_read, created_at 
        FROM Notifications WHERE recipient_email = ? 
        ORDER BY created_at DESC
    """, (user_email,))
    social_notifs = []
    for row in cursor.fetchall():
        social_notifs.append({
            "id": f"social_{row[0]}",
            "sender_name": row[1],
            "sender_email": row[2],
            "type": row[3],
            "content": row[4],
            "is_read": bool(row[5]),
            "created_at": str(row[6]),
            "is_broadcast": False
        })

    # 2. Fetch admin broadcasts
    broadcasts = []
    if user_id:
        cursor.execute("""
            SELECT m.id, m.message_type, m.content, m.created_at,
            (SELECT COUNT(*) FROM ReadReceipts WHERE message_id = m.id AND user_id = ?) as is_read
            FROM Messages m ORDER BY m.created_at DESC
        """, (user_id,))
        for row in cursor.fetchall():
            m = {
                "id": f"broadcast_{row[0]}",
                "db_id": row[0],
                "type": row[1], # 'text', 'image', 'video', 'voice', 'poll'
                "content": row[2],
                "created_at": str(row[3]),
                "is_read": bool(row[4]),
                "is_broadcast": True
            }
            # Populate poll options if message_type == 'poll'
            if row[1] == 'poll':
                cursor.execute("SELECT id, option_text FROM PollOptions WHERE message_id = ?", (row[0],))
                m['options'] = [{"id": r[0], "text": r[1]} for r in cursor.fetchall()]
                for opt in m['options']:
                    cursor.execute("SELECT COUNT(*) FROM PollVotes WHERE option_id = ?", (opt['id'],))
                    opt['votes'] = cursor.fetchone()[0]
            broadcasts.append(m)

    # Combine and sort by date descending
    all_notifs = social_notifs + broadcasts
    all_notifs.sort(key=lambda x: x['created_at'], reverse=True)

    conn.close()
    return jsonify(all_notifs), 200

@app.route('/api/notifications/read', methods=['POST'])
def mark_notification_read():
    data = request.json
    notif_id = data.get('notif_id') # e.g. "social_12" or "broadcast_5"
    user_email = data.get('user_email')
    if not notif_id or not user_email: return jsonify({"error": "Missing fields"}), 400

    conn = get_db_connection()
    if not conn: return jsonify({"error": "DB failed"}), 500
    cursor = conn.cursor()

    try:
        if notif_id.startswith('social_'):
            db_id = int(notif_id.split('_')[1])
            cursor.execute("UPDATE Notifications SET is_read = 1 WHERE id = ?", (db_id,))
            conn.commit()
        elif notif_id.startswith('broadcast_'):
            db_id = int(notif_id.split('_')[1])
            cursor.execute("SELECT id FROM Users WHERE email = ?", (user_email,))
            user = cursor.fetchone()
            if user:
                cursor.execute("""
                    IF NOT EXISTS (SELECT 1 FROM ReadReceipts WHERE message_id = ? AND user_id = ?) 
                    INSERT INTO ReadReceipts (message_id, user_id) VALUES (?, ?)
                """, (db_id, user[0], db_id, user[0]))
                conn.commit()
        return jsonify({"message": "Marked read"}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 400
    finally:
        conn.close()

@app.route('/api/posts/<int:post_id>/like', methods=['POST'])
def like_post(post_id):
    data = request.json
    user_email = data.get('user_email')
    emoji = data.get('emoji', '👍')

    if not user_email: return jsonify({"error": "Missing user email"}), 400

    conn = get_db_connection()
    if not conn: return jsonify({"error": "DB failed"}), 500
    cursor = conn.cursor()

    # Resolve username for audit log
    cursor.execute("SELECT username FROM Users WHERE email = ?", (user_email,))
    row = cursor.fetchone()
    username = row[0] if row else 'Student'

    # Toggle/update like: if already liked with same emoji, delete it. If different emoji, update it. If not liked, insert.
    cursor.execute("SELECT emoji FROM PostLikes WHERE post_id = ? AND user_email = ?", (post_id, user_email))
    existing = cursor.fetchone()
    if existing:
        if existing[0] == emoji:
            # Delete like (toggle off)
            cursor.execute("DELETE FROM PostLikes WHERE post_id = ? AND user_email = ?", (post_id, user_email))
            log_audit_db(cursor, 'reaction', 'PostLikes', 0, f"{username} removed reaction from post {post_id}.")
            message = "Like removed"
        else:
            # Update like emoji
            cursor.execute("UPDATE PostLikes SET emoji = ? WHERE post_id = ? AND user_email = ?", (emoji, post_id, user_email))
            log_audit_db(cursor, 'reaction', 'PostLikes', 0, f"{username} updated reaction on post {post_id} to {emoji}.")
            message = "Like updated"
    else:
        cursor.execute("INSERT INTO PostLikes (post_id, user_email, emoji) VALUES (?, ?, ?)", (post_id, user_email, emoji))
        log_audit_db(cursor, 'reaction', 'PostLikes', 0, f"{username} reacted on post {post_id} with {emoji}.")
        message = "Like added"

    conn.commit()
    conn.close()
    return jsonify({"message": message}), 200

@app.route('/api/posts/<int:post_id>/comment', methods=['POST'])
def comment_post(post_id):
    data = request.json
    user_email = data.get('user_email')
    user_name = data.get('user_name')
    content = data.get('content')

    if not user_email or not content:
        return jsonify({"error": "Missing user_email or content"}), 400

    conn = get_db_connection()
    if not conn: return jsonify({"error": "DB failed"}), 500
    cursor = conn.cursor()

    # Robustly resolve user_name if missing
    if not user_name:
        cursor.execute("SELECT username FROM Users WHERE email = ?", (user_email,))
        row = cursor.fetchone()
        user_name = row[0] if row else "Student"

    cursor.execute("INSERT INTO PostComments (post_id, user_email, user_name, content) VALUES (?, ?, ?, ?)", (post_id, user_email, user_name, content))
    cursor.execute("SELECT @@IDENTITY")
    new_comment_id = int(cursor.fetchone()[0])
    log_audit_db(cursor, 'comment', 'PostComments', new_comment_id, f"{user_name} commented on post {post_id}.")
    conn.commit()
    conn.close()
    return jsonify({"message": "Comment added"}), 201

@app.route('/api/posts/<int:post_id>', methods=['DELETE'])
def delete_post(post_id):
    conn = get_db_connection()
    if not conn: return jsonify({"error": "DB failed"}), 500
    cursor = conn.cursor()
    cursor.execute("SELECT user_name FROM Posts WHERE id = ?", (post_id,))
    row = cursor.fetchone()
    username = row[0] if row else "Student"
    log_audit_db(cursor, 'delete_post', 'Posts', post_id, f"{username} deleted a post.")
    cursor.execute("DELETE FROM Posts WHERE id = ?", (post_id,))
    conn.commit()
    conn.close()
    return jsonify({"message": "Post deleted"}), 200

@app.route('/api/admin/stats', methods=['GET'])
def get_admin_stats():
    conn = get_db_connection()
    if not conn: return jsonify({}), 500
    cursor = conn.cursor()
    
    # 1. Total registered users
    cursor.execute("SELECT COUNT(*) FROM Users")
    total_users = cursor.fetchone()[0]
    
    # 2. Total posts
    cursor.execute("SELECT COUNT(*) FROM Posts")
    total_posts = cursor.fetchone()[0]
    
    # 3. Logged in users (from active_users, filtering out stale)
    current_time = time.time()
    stale_keys = []
    for uid, info in active_users.items():
        if current_time - info.get('last_seen', 0) > 60:
            stale_keys.append(uid)
    for k in stale_keys:
        if k in active_users:
            del active_users[k]
    logged_in_users = len(active_users)
    
    conn.close()
    
    # percentages for progress bars
    logged_in_pct = int((logged_in_users / total_users * 100)) if total_users > 0 else 0
    logged_in_pct = max(logged_in_pct, 10) # min 10% for bar beauty
    
    # active users percent
    active_pct = int((logged_in_users / 10 * 100)) if logged_in_users < 10 else 100
    active_pct = max(active_pct, 15) # min 15%
    
    # post volume percent compared to a target of say 50 posts
    post_volume_pct = int((total_posts / 50 * 100)) if total_posts < 50 else 100
    post_volume_pct = max(post_volume_pct, 20) # min 20%
    
    return jsonify({
        "logged_in_users": logged_in_users,
        "total_users": total_users,
        "total_posts": total_posts,
        "logged_in_pct": min(logged_in_pct, 100),
        "active_pct": min(active_pct, 100),
        "post_volume_pct": min(post_volume_pct, 100)
    }), 200

@app.route('/api/audit_logs', methods=['GET'])
def get_audit_logs():
    conn = get_db_connection()
    if not conn: return jsonify([]), 500
    cursor = conn.cursor()
    # Fetch logs from the last 10 minutes, sorted by newest first
    cursor.execute("""
        SELECT action_type, old_value, action_date
        FROM AuditLogs
        WHERE action_date >= DATEADD(MINUTE, -10, GETDATE())
        ORDER BY action_date DESC
    """)
    logs = []
    for row in cursor.fetchall():
        logs.append({
            "action_type": row[0],
            "description": row[1],
            "created_at": str(row[2])
        })
    conn.close()
    return jsonify(logs), 200

@app.route('/api/admin/top_contributors', methods=['GET'])
def get_top_contributors():
    conn = get_db_connection()
    if not conn: return jsonify([]), 500
    cursor = conn.cursor()
    cursor.execute("""
        SELECT TOP 5
            U.username,
            U.email,
            (SELECT COUNT(*) FROM Posts P WHERE P.user_email = U.email) as post_count,
            (SELECT COUNT(*) FROM Follows F WHERE F.followed_email = U.email) as follower_count
        FROM Users U
        WHERE U.email != 'jd@mail.com'
        ORDER BY post_count DESC, follower_count DESC
    """)
    contributors = []
    for rank, row in enumerate(cursor.fetchall(), 1):
        contributors.append({
            "rank": rank,
            "username": row[0],
            "email": row[1],
            "posts": row[2],
            "followers": row[3]
        })
    conn.close()
    return jsonify(contributors), 200

@app.route('/api/lockdown', methods=['GET', 'POST'])
def handle_lockdown():
    global lockdown_active
    if request.method == 'POST':
        data = request.json or {}
        lockdown_active = data.get('active', not lockdown_active)
        save_lockdown_state(lockdown_active)
        if lockdown_active:
            active_users.clear()
            conn = get_db_connection()
            if conn:
                try:
                    cursor = conn.cursor()
                    log_audit_db(cursor, 'lockdown', 'System', 0, "Emergency Platform Lockdown activated by Admin.")
                    conn.commit()
                except Exception as ex:
                    print("Audit lockdown fail:", ex)
                finally:
                    conn.close()
        else:
            conn = get_db_connection()
            if conn:
                try:
                    cursor = conn.cursor()
                    log_audit_db(cursor, 'lockdown', 'System', 0, "Emergency Platform Lockdown deactivated by Admin.")
                    conn.commit()
                except Exception as ex:
                    print("Audit unlock fail:", ex)
                finally:
                    conn.close()
    return jsonify({"active": lockdown_active}), 200

if __name__ == '__main__':
    app.run(debug=True, port=5000)