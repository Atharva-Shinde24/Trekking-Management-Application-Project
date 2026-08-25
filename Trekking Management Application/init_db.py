import sqlite3

conn = sqlite3.connect('database.db')
c = conn.cursor()

c.execute('''
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        role TEXT NOT NULL CHECK(role IN ('admin', 'staff', 'user')),
        is_approved BOOLEAN DEFAULT 0
    )
''')

c.execute('''
    CREATE TABLE IF NOT EXISTS treks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        location TEXT NOT NULL,
        difficulty TEXT NOT NULL CHECK(difficulty IN ('Easy', 'Moderate', 'Hard')),
        duration INTEGER NOT NULL,
        available_slots INTEGER NOT NULL,
        status TEXT NOT NULL CHECK(status IN ('Pending', 'Approved', 'Open', 'Closed', 'Completed')),
        start_date DATE,
        staff_id INTEGER,
        image_file TEXT DEFAULT 'default_trek.jpg', 
        FOREIGN KEY (staff_id) REFERENCES users(id)
    )
''')

c.execute('''
    CREATE TABLE IF NOT EXISTS bookings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        trek_id INTEGER NOT NULL,
        booking_date DATE NOT NULL,
        status TEXT NOT NULL CHECK(status IN ('Booked', 'Cancelled', 'Completed')),
        FOREIGN KEY (user_id) REFERENCES users(id),
        FOREIGN KEY (trek_id) REFERENCES treks(id)
    )
''')

conn.commit()
conn.close()
print("Database successfully built!")
