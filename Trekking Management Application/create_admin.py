import sqlite3

conn = sqlite3.connect('database.db')

conn.execute('''
    INSERT OR IGNORE INTO users (name, email, password, role, is_approved) 
    VALUES ('Chief Admin', 'admin@trek.com', 'admin123', 'admin', 1)
''')

conn.commit()
conn.close()

print("Admin account created successfully!")
print("Email: admin@trek.com | Password: admin123")