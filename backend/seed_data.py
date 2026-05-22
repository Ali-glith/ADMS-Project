import sys
import os
import random
from datetime import datetime, timedelta

# Append backend directory to use utils
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'backend')))
from utils.db import get_db_connection

def seed_database():
    conn = get_db_connection()
    if not conn:
        print("Database connection failed")
        return
    cursor = conn.cursor()

    # Clear previous posts, likes, comments, and global chat messages to start completely fresh
    print("Clearing old feed and chat data...")
    cursor.execute("DELETE FROM PostLikes")
    cursor.execute("DELETE FROM PostComments")
    cursor.execute("DELETE FROM Posts")
    cursor.execute("DELETE FROM GlobalChat")
    conn.commit()

    users = [
        {"name": "Admin", "email": "jd@mail.com"},
        {"name": "Ahmad", "email": "user.1@gmail.com"},
        {"name": "Bilal", "email": "user.2@gmail.com"},
        {"name": "Tariq", "email": "user.3@gmail.com"},
        {"name": "Yousef", "email": "user.4@gmail.com"},
        {"name": "Hamza", "email": "user.5@gmail.com"},
        {"name": "Zayn", "email": "user.6@gmail.com"},
        {"name": "Ali", "email": "user.7@gmail.com"}
    ]

    # 1. Generate 10 high-quality text posts for EACH user (80 posts total)
    post_templates = {
        "Admin": [
            "Welcome to LGU Jodels! Please make sure to keep your location services active while using the platform within the campus.",
            "LGU Announcement: The library will remain open until midnight during the mid-term examinations week.",
            "A friendly reminder: The campus cafeteria has introduced a new digital ordering portal to reduce queue times.",
            "Maintenance alert: The campus Wi-Fi network in Block C will undergo scheduled maintenance tonight at 11:00 PM.",
            "We have successfully updated the secure geofencing boundaries for the campus. Let us know if you experience any connection issues.",
            "Congratulations to our University robotics team for winning the national innovation award!",
            "Lost & Found: A set of car keys was found in the main hall. Please claim them at the student affairs office.",
            "Reminder to all students: The deadline for academic elective registration is next Friday.",
            "LGU Jodels platform is running smoothly. Enjoy the secure Globe Chat and Student Feed!",
            "Campus security notice: Please ensure your vehicles are parked in the designated zones to avoid penalties."
        ],
        "Ahmad": [
            "Tackling these calculus problems in the library. If anyone wants to join and study together, I'm on the second floor!",
            "Just grabbed a massive iced caramel macchiato from the local cafe. Decent fuel for a long day of lectures.",
            "Nothing beats the campus gardens in the early morning. Truly peaceful before the rush starts.",
            "Group project meetings always start with 30 minutes of deciding what we're going to order for lunch 😂",
            "Can't believe midterms are already next week. Time is flying by way too fast this semester.",
            "Shoutout to the library staff for always keeping the study rooms pristine. Appreciate your hard work!",
            "Anyone else experiencing slow internet speeds near the engineering labs today?",
            "Finally finished my lab report. 15 pages of absolute math! Ready to sleep for the next 12 hours.",
            "Looking for recommendations for a good economics elective. Any suggestions?",
            "Late night gym sessions are honestly the best stress-buster ever. Who's down for a workout tomorrow?"
        ],
        "Bilal": [
            "Stoked for the weekend! Anyone planning to attend the campus football tournament on Saturday?",
            "Just tried the new garlic parmesan wraps at the student hub. 10/10 would absolutely recommend!",
            "Who's down for some FIFA in the common room after the 2 PM computer science lecture?",
            "The weather today is perfect for an outdoor study session. Catch me near the lake!",
            "Trying to balance gym, lectures, and group assignments is a full-time job. We keep grinding!",
            "Has anyone seen my blue water bottle? I think I left it in the main hall auditorium.",
            "Can we all agree that 8 AM lectures on Monday should be outlawed by the university senate? 😴",
            "Perfect sunset view from the rooftop garden today. This campus is beautiful.",
            "Shoutout to Hamza for helping me debug my database queries yesterday. Lifesaver!",
            "Just registered for the marathon. Time to start training seriously. Let's go!"
        ],
        "Tariq": [
            "Writing nested SQL queries for my database assignment. Python and pyodbc are extremely clean to work with!",
            "Spending my afternoon learning React Native. Building mobile apps is incredibly satisfying.",
            "Just submitted my internship application for the software engineering role. Fingers crossed!",
            "Is anyone else attending the campus web development hackathon this weekend? Let's team up!",
            "LeetCode grind never stops. Just solved my 100th medium problem! Feeling accomplished.",
            "The computing building has the absolute best air conditioning on campus. No debate.",
            "Spent 3 hours debugging a missing semicolon in my code. Programmer life is beautiful but painful.",
            "Working on a side project: an automated student helper bot. Will share the details soon!",
            "Highly recommend learning Linux. It completely changes how you think about operating systems.",
            "Looking for a partner for the advanced algorithms project. Must love dynamic programming!"
        ],
        "Yousef": [
            "Captured some beautiful shots of the old clock tower during golden hour today. Photography is therapy.",
            "Just added some new indie tracks to my study playlist. Let me know if you want the link!",
            "The campus art gallery exhibit this week is outstanding. Some very talented students here.",
            "Spent the morning sketch-drawing the campus courtyard. The old architecture has so much character.",
            "Can anyone recommend a good place on campus to read a book in complete silence?",
            "Sometimes you just need to put your headphones on, walk around the track, and clear your mind.",
            "Who is attending the classical music concert at the main theater tomorrow night?",
            "Trying out oil painting for the first time. It is a lot harder than acrylics but super fun!",
            "Spent the afternoon volunteering at the animal shelter nearby. Best day of the week.",
            "Always be kind to the campus security guards. They do so much to keep us safe."
        ],
        "Hamza": [
            "Robotics lab is busy today! Calibrating the robotic arm for our senior design exhibition.",
            "Laying down some circuits and soldering components. Love the smell of fresh solder in the morning.",
            "Anyone down for a quick basketball match at the court near the dorms at 5 PM?",
            "Late night engineering studies powered by black coffee and low-fi beats. We will get this degree!",
            "Finding a parking spot near the science complex is honestly the hardest challenge on campus.",
            "Just finished assembling my first custom 3D printer. The print quality is surprisingly clean!",
            "Calculus III is a completely different beast. Need to spend my entire weekend reviewing notes.",
            "Who is attending the guest lecture on renewable energy systems tomorrow at 10 AM?",
            "Shoutout to Bilal for the awesome lunch recommendation. That wrap was brilliant!",
            "Designing a smart IoT controller for campus greenhouse automation. Engineering is awesome."
        ],
        "Zayn": [
            "Had a great debate session today on AI ethics and policy. Thanks to everyone who came out!",
            "Organizing a beach cleanup drive this Sunday. Message me if you want to volunteer and get hours!",
            "Student council meetings are open to everyone. Come voice your ideas this Wednesday at 4 PM.",
            "Excited to announce our campus debate club is hosting the regional championship next month!",
            "Spent my morning reading up on political philosophy. Highly recommend Machiavelli's works.",
            "A huge thanks to everyone who supported our textbook exchange drive. We helped over 100 students!",
            "If you have ideas for improving the campus green zones, let's talk and draft a proposal.",
            "Debate is not about winning, it is about understanding all sides of a complex issue.",
            "Preparing my speech for the student senate election next semester. Nervous but excited!",
            "Great turnout at the public speaking workshop today. You guys are awesome!"
        ],
        "Ali": [
            "Morning jog around the campus trail completed. 5 kilometers of pure energy!",
            "Match day today! Catch the campus football team live at the main stadium at 4:30 PM.",
            "Scored a beautiful goal in today's match! Huge thanks to everyone who came to support us ⚽",
            "Post-workout breakfast: pancakes, eggs, and freshly squeezed orange juice. Delicious!",
            "Who is down for a weekend hiking trip to the hills near the campus? Message me!",
            "The campus sports complex has upgraded its gym equipment. Absolutely top-tier gear now.",
            "Spent my evening watching sports highlights and analyzing tactical formations. Love this game.",
            "Looking for a tennis partner for Thursday afternoons. Intermediate level preferred!",
            "Never skip leg day. Your future self on the field will thank you!",
            "Great team win today. Proud of the boys for giving 100% effort until the final whistle."
        ]
    }

    print("Inserting 80 premium feed posts...")
    base_time = datetime.now()
    post_count = 0
    for user in users:
        templates = post_templates[user["name"]]
        for i, content in enumerate(templates):
            # Spread posts over the last 10 days
            created_at = base_time - timedelta(days=9-i, hours=random.randint(1, 23))
            cursor.execute("""
                INSERT INTO Posts (user_email, user_name, content, media_path, media_type, created_at)
                VALUES (?, ?, ?, NULL, 'text', ?)
            """, (user["email"], user["name"], content, created_at))
            post_count += 1
    conn.commit()
    print(f"Successfully inserted {post_count} posts!")

    # 2. Generate 20 realistic global chat messages with replies and mentions (from different users)
    chat_dialogue = [
        ("Ahmad", "user.1@gmail.com", "Hey everyone! Welcome to the Globe Chat. Hope you guys are having a great week!", None, None, None),
        ("Bilal", "user.2@gmail.com", "Yo @Ahmad! Yeah, it's going great. Just finished a massive wrap at the cafeteria.", None, None, None),
        ("Tariq", "user.3@gmail.com", " Cafeteria is busy today. By the way, is anyone working on the web dev assignment?", None, None, None),
        ("Hamza", "user.5@gmail.com", "@Tariq I am! Stuck on connecting pyodbc to the database. It is throwing a driver error.", None, None, None),
        ("Tariq", "user.3@gmail.com", "Make sure you have ODBC Driver 17 installed! Here is the connection string: DRIVER={ODBC Driver 17 for SQL Server}.", 4, "Hamza", "Stuck on connecting pyodbc to the database. It is throwing a driver error."),
        ("Hamza", "user.5@gmail.com", "Aha! I was using Driver 18. @Tariq you are an absolute genius, it worked perfectly!", 5, "Tariq", "Make sure you have ODBC Driver 17 installed!"),
        ("Yousef", "user.4@gmail.com", "Hey guys, did anyone take pictures of the sunset from the rooftop garden? The colors were surreal today.", None, None, None),
        ("Ali", "user.7@gmail.com", "@Yousef I didn't get sunset pictures, but I got some awesome action shots from the football stadium!", None, None, None),
        ("Zayn", "user.6@gmail.com", "Organizing a beach cleanup this Sunday at 9 AM. Anyone free to join? Voluntary hours will be provided!", None, None, None),
        ("Bilal", "user.2@gmail.com", "Sounds amazing @Zayn! I'm 100% in. Count me and @Ali in for the cleanup.", 9, "Zayn", "Organizing a beach cleanup this Sunday at 9 AM. Anyone free to join?"),
        ("Ali", "user.7@gmail.com", "Yes sir! Ready to clean up the beach. Let's make a difference.", 10, "Bilal", "Sounds amazing @Zayn! I'm 100% in. Count me and @Ali in for the cleanup."),
        ("Admin", "jd@mail.com", "Official Notice: Campus library opening hours have been extended to midnight for midterm preparation. Good luck study guys!", None, None, None),
        ("Ahmad", "user.1@gmail.com", "Huge thanks @Admin! The extra study hours are desperately needed for my calculus exam.", 12, "Admin", "Official Notice: Campus library opening hours have been extended to midnight for midterm preparation. Good luck study guys!"),
        ("Zayn", "user.6@gmail.com", "Speaking of midterms, does anyone have study guides for economics? @Ahmad maybe?", None, None, None),
        ("Ahmad", "user.1@gmail.com", "I have some great summary notes for microeconomics. Let me share them with you after class @Zayn!", 14, "Zayn", "Speaking of midterms, does anyone have study guides for economics? @Ahmad maybe?"),
        ("Yousef", "user.4@gmail.com", "Is the classical music concert at the main theater free for students? Anyone know?", None, None, None),
        ("Bilal", "user.2@gmail.com", "@Yousef Yes, it is completely free! Just bring your student ID card at the entrance.", 16, "Yousef", "Is the classical music concert at the main theater free for students? Anyone know?"),
        ("Yousef", "user.4@gmail.com", "Perfect! Thanks @Bilal. Definitely attending that.", 17, "Bilal", "Yes, it is completely free! Just bring your student ID card at the entrance."),
        ("Hamza", "user.5@gmail.com", "Robotics exhibition is starting tomorrow at the engineering complex. Come check out our new autonomous drones!", None, None, None),
        ("Tariq", "user.3@gmail.com", "@Hamza That sounds crazy cool. Can we fly them or is it exhibition only?", 19, "Hamza", "Robotics exhibition is starting tomorrow at the engineering complex. Come check out our new autonomous drones!")
    ]

    print("Inserting 20 realistic global chat messages...")
    inserted_ids = []
    for idx, msg in enumerate(chat_dialogue):
        # 1-indexed reply mapping for local SQL Server IDs
        reply_id = None
        if msg[3] is not None:
            # Map index-based reply to actual inserted ID
            reply_id = inserted_ids[msg[3] - 1]

        cursor.execute("""
            INSERT INTO GlobalChat (user_email, user_name, message, reply_to_id, reply_to_name, reply_to_msg, created_at)
            VALUES (?, ?, ?, ?, ?, ?, DATEADD(SECOND, ?, GETDATE()))
        """, (msg[1], msg[0], msg[2], reply_id, msg[4], msg[5], idx * 5))
        
        # Get the inserted identity ID
        cursor.execute("SELECT @@IDENTITY")
        new_id = int(cursor.fetchone()[0])
        inserted_ids.append(new_id)

    conn.commit()
    print("Successfully seeded 20 chat messages!")

    # 3. Create followers so that notification system is active!
    print("Seeding follows relationships...")
    cursor.execute("DELETE FROM Follows")
    # Make everyone follow Admin so they get post notifications
    for user in users:
        if user["email"] != "jd@mail.com":
            cursor.execute("INSERT INTO Follows (follower_email, followed_email) VALUES (?, 'jd@mail.com')", (user["email"],))
    # Make some users follow each other
    cursor.execute("INSERT INTO Follows (follower_email, followed_email) VALUES ('user.1@gmail.com', 'user.2@gmail.com')")
    cursor.execute("INSERT INTO Follows (follower_email, followed_email) VALUES ('user.2@gmail.com', 'user.1@gmail.com')")
    cursor.execute("INSERT INTO Follows (follower_email, followed_email) VALUES ('user.3@gmail.com', 'user.5@gmail.com')")
    cursor.execute("INSERT INTO Follows (follower_email, followed_email) VALUES ('user.5@gmail.com', 'user.3@gmail.com')")
    conn.commit()

    conn.close()
    print("Database seeding completed perfectly! SUCCESS")

if __name__ == "__main__":
    seed_database()
