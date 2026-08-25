from flask import Flask, render_template, request, url_for, redirect, session
import sqlite3
from datetime import date

app=Flask(__name__)
app.secret_key='secretkey'

def get_db_connection():
    conn=sqlite3.connect('database.db')
    conn.row_factory=sqlite3.Row
    return conn

@app.route('/', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        user_email = request.form['email']
        user_password = request.form['password']
        
        conn = get_db_connection()
        user = conn.execute('SELECT * FROM users WHERE email = ? and password = ?',(user_email,user_password)).fetchone()
        conn.close()

        if user:
            if user['role'] == 'staff' and user['is_approved'] == 0:
                return render_template('login.html', error_msg="Your staff account is pending Admin approval.")
            
            session['user_id'] = user['id']
            session['role'] = user['role']
            session['name'] = user['name']

            if user['role'] == 'admin':
                return redirect(url_for('admin_dashboard'))
            elif user['role'] == 'staff':
                return redirect(url_for('staff_dashboard'))
            elif user['role'] == 'user':
                return redirect(url_for('user_dashboard'))
        else:
            return render_template('login.html', error_msg="Invalid email or password.")
            
    return render_template('login.html')

@app.route('/registration' , methods=['GET','POST'])
def registration():
    if request.method == 'POST':
        user_name = request.form['username']
        user_email = request.form['email']
        user_password = request.form['password']
        user_role = request.form['role']
        
        conn = get_db_connection()
        try:
            conn.execute('INSERT INTO users(name,email,password,role) VALUES(?,?,?,?)',
                         (user_name, user_email, user_password, user_role))
            conn.commit()
            return render_template('login.html', success_msg="Registration successful! Please log in.")
            
        except sqlite3.IntegrityError:
            return render_template('registration.html', error_msg="An account with that email already exists.")
        finally:
            conn.close()
    return render_template('registration.html')

@app.route('/admin')
def admin_dashboard():
    if 'role' not in session or session['role'] != 'admin':
        return "ACCESS DENIED."

    conn = get_db_connection()
    total_treks = conn.execute("SELECT COUNT(*) FROM treks").fetchone()[0]
    total_users = conn.execute("SELECT COUNT(*) FROM users WHERE role = 'user'").fetchone()[0]
    total_staff = conn.execute("SELECT COUNT(*) FROM users WHERE role = 'staff'").fetchone()[0]
    total_bookings = conn.execute("SELECT COUNT(*) FROM bookings").fetchone()[0]
    
    recent_bookings = conn.execute('''
        SELECT bookings.id, users.name as user_name, treks.name as trek_name, bookings.status
        FROM bookings
        JOIN users ON bookings.user_id = users.id
        JOIN treks ON bookings.trek_id = treks.id
        ORDER BY bookings.id DESC LIMIT 5
    ''').fetchall()
    
    conn.close()
    return render_template('admin_dashboard.html', 
                           treks=total_treks, 
                           users=total_users, 
                           staff_count=total_staff, 
                           bookings=total_bookings,
                           recent_bookings=recent_bookings)

@app.route('/admin_bookings')
def admin_bookings():
    if 'role' not in session or session['role'] != 'admin':
        return "ACCESS DENIED."
    conn = get_db_connection()
    all_bookings = conn.execute('''
        SELECT bookings.id, users.name as user_name, treks.name as trek_name, bookings.booking_date, bookings.status
        FROM bookings
        JOIN users ON bookings.user_id = users.id
        JOIN treks ON bookings.trek_id = treks.id
        ORDER BY bookings.id DESC
    ''').fetchall()
    conn.close()
    return render_template('admin_bookings.html', all_bookings=all_bookings)

@app.route('/admin_users')
def admin_users():
    if 'role' not in session or session['role'] != 'admin':
        return "ACCESS DENIED."
    conn = get_db_connection()
    all_users = conn.execute("SELECT * FROM users ORDER BY id DESC").fetchall()
    conn.close()
    return render_template('admin_users.html', all_users=all_users)

@app.route('/manage_staff')
def manage_staff():
    if 'role' not in session or session['role'] != 'admin':
        return "ACCESS DENIED."
    current_tab = request.args.get('tab', 'pending')
    conn = get_db_connection()
    if current_tab == 'approved':
        staff = conn.execute("SELECT * FROM users WHERE role = 'staff' AND is_approved = 1").fetchall()
    elif current_tab == 'blacklisted':
        staff = conn.execute("SELECT * FROM users WHERE role = 'staff' AND is_approved = -1").fetchall()
    else:
        staff = conn.execute("SELECT * FROM users WHERE role = 'staff' AND is_approved = 0").fetchall()    
    conn.close()
    return render_template('admin_manage_staff.html', staff=staff, current_tab=current_tab)

@app.route('/approve/<int:user_id>', methods=['POST'])
def approve_staff(user_id):
    if 'role' not in session or session['role'] != 'admin':
        return "ACCESS DENIED."

    conn = get_db_connection()
    conn.execute('UPDATE users SET is_approved = 1 WHERE id = ?', (user_id,))
    conn.commit()
    conn.close()

    print(f"SUCCESS: Approved staff member ID {user_id}")
    return redirect(url_for('manage_staff'))

@app.route('/reject/<int:user_id>', methods=['POST'])
def reject_staff(user_id):
    if 'role' not in session or session['role'] != 'admin':
        return "ACCESS DENIED."
    conn = get_db_connection()
    conn.execute('UPDATE users SET is_approved = -1 WHERE id = ?', (user_id,))
    conn.commit()
    conn.close()
    return redirect(url_for('manage_staff', tab='pending'))

@app.route('/manage_treks')
def manage_treks():
    if 'role' not in session or session['role'] != 'admin':
        return "ACCESS DENIED."

    conn = get_db_connection()
    all_treks = conn.execute("SELECT * FROM treks").fetchall()
    conn.close()

    return render_template('admin_manage_treks.html', treks=all_treks)

@app.route('/add_trek', methods=['GET', 'POST'])
def add_trek():
    if 'role' not in session or session['role'] != 'admin':
        return "ACCESS DENIED."

    conn = get_db_connection()

    if request.method == 'POST':
        name = request.form['name']
        location = request.form['location']
        difficulty = request.form['difficulty']
        duration = request.form['duration']
        slots = request.form['slots']
        start_date = request.form['start_date']
        staff_id = request.form['staff_id']
        status = request.form['status']

        conn.execute('''
            INSERT INTO treks (name, location, difficulty, duration, available_slots, status, start_date, staff_id)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (name, location, difficulty, duration, slots, status, start_date, staff_id))
        conn.commit()
        conn.close()
        
        return redirect(url_for('manage_treks'))

    approved_staff = conn.execute("SELECT * FROM users WHERE role = 'staff' AND is_approved = 1").fetchall()
    conn.close()
    
    return render_template('admin_add_edit.html', staff=approved_staff)

@app.route('/edit_trek/<int:trek_id>', methods=['GET', 'POST'])
def edit_trek(trek_id):
    if 'role' not in session or session['role'] != 'admin':
        return "ACCESS DENIED."

    conn = get_db_connection()

    if request.method == 'POST':

        name = request.form['name']
        location = request.form['location']
        difficulty = request.form['difficulty']
        duration = request.form['duration']
        slots = request.form['slots']
        start_date = request.form['start_date']
        staff_id = request.form['staff_id']
        status = request.form['status']
        conn.execute('''
            UPDATE treks 
            SET name=?, location=?, difficulty=?, duration=?, available_slots=?, status=?, start_date=?, staff_id=?
            WHERE id=?
        ''', (name, location, difficulty, duration, slots, status, start_date, staff_id, trek_id))
        conn.commit()
        conn.close()
        return redirect(url_for('manage_treks'))

    trek = conn.execute("SELECT * FROM treks WHERE id = ?", (trek_id,)).fetchone()
    approved_staff = conn.execute("SELECT * FROM users WHERE role = 'staff' AND is_approved = 1").fetchall()
    conn.close()

    return render_template('admin_add_edit.html', trek=trek, staff=approved_staff)

@app.route('/delete_trek/<int:trek_id>', methods=['POST'])
def delete_trek(trek_id):
    if 'role' not in session or session['role'] != 'admin':
        return "ACCESS DENIED."

    conn = get_db_connection()
    conn.execute('DELETE FROM treks WHERE id = ?', (trek_id,))
    conn.commit()
    conn.close()

    print(f"SUCCESS: Deleted trek ID {trek_id}")
    return redirect(url_for('manage_treks'))

@app.route('/user_dashboard')
def user_dashboard():

    if 'role' not in session or session['role'] != 'user':
        return "ACCESS DENIED."

    conn = get_db_connection()
    user_id = session['user_id']
    
    available_treks = conn.execute("SELECT * FROM treks WHERE status = 'Open' AND available_slots > 0").fetchall()
    

    my_bookings = conn.execute('''
        SELECT b.id, t.name as trek_name, b.booking_date, b.status 
        FROM bookings b 
        JOIN treks t ON b.trek_id = t.id 
        WHERE b.user_id = ?
        ORDER BY b.id DESC
    ''', (user_id,)).fetchall()
    
    conn.close()
    return render_template('user_dashboard.html', name=session['name'], treks=available_treks, bookings=my_bookings)

@app.route('/book/<int:trek_id>', methods=['POST'])
def book_trek(trek_id):
    if 'role' not in session or session['role'] != 'user':
        return "ACCESS DENIED."

    conn = get_db_connection()
    user_id = session['user_id']
    today = date.today().strftime("%Y-%m-%d") 
    trek = conn.execute("SELECT * FROM treks WHERE id = ? AND available_slots > 0", (trek_id,)).fetchone()
    
    if trek:
        conn.execute('INSERT INTO bookings (user_id, trek_id, booking_date, status) VALUES (?, ?, ?, ?)',
                     (user_id, trek_id, today, 'Booked'))
        new_slots = trek['available_slots'] - 1
        new_status = 'Closed' if new_slots == 0 else trek['status']
        
        conn.execute("UPDATE treks SET available_slots = ?, status = ? WHERE id = ?", 
                     (new_slots, new_status, trek_id))
        conn.commit()
    conn.close()
    return redirect(url_for('user_dashboard'))

@app.route('/my_bookings')
def my_bookings():
    if 'role' not in session or session['role'] != 'user':
        return "ACCESS DENIED."

    conn = get_db_connection()
    user_id = session['user_id']
    
    bookings = conn.execute('''
        SELECT b.id, t.name as trek_name, b.booking_date, b.status, b.trek_id
        FROM bookings b 
        JOIN treks t ON b.trek_id = t.id 
        WHERE b.user_id = ?
        ORDER BY b.id DESC
    ''', (user_id,)).fetchall()
    
    conn.close()
    return render_template('user_bookings.html', bookings=bookings)

@app.route('/trek_details/<int:trek_id>')
def trek_details(trek_id):
    if 'role' not in session or session['role'] != 'user':
        return "ACCESS DENIED."

    conn = get_db_connection()
    trek = conn.execute("SELECT * FROM treks WHERE id = ?", (trek_id,)).fetchone()
    conn.close()

    if not trek:
        return "Trek not found."

    return render_template('user_trek_details_booking.html', trek=trek)

@app.route('/user_history')
def user_history():
    if 'role' not in session or session['role'] != 'user':
        return "ACCESS DENIED."

    conn = get_db_connection()
    user_id = session['user_id']

    history = conn.execute('''
        SELECT b.id, t.name as trek_name, t.start_date, b.status 
        FROM bookings b 
        JOIN treks t ON b.trek_id = t.id 
        WHERE b.user_id = ? AND b.status IN ('Completed', 'Cancelled')
        ORDER BY b.id DESC
    ''', (user_id,)).fetchall()
    
    conn.close()
    return render_template('user_history.html', history=history)

@app.route('/staff_dashboard')
def staff_dashboard():
    if 'role' not in session or session['role'] != 'staff':
        return "ACCESS DENIED."

    conn = get_db_connection()
    staff_id = session['user_id']
    assigned_treks = conn.execute("SELECT * FROM treks WHERE staff_id = ?", (staff_id,)).fetchall()

    total_assigned = len(assigned_treks)
    open_treks = sum(1 for trek in assigned_treks if trek['status'] == 'Open')

    total_participants = conn.execute('''
        SELECT COUNT(*) FROM bookings b
        JOIN treks t ON b.trek_id = t.id
        WHERE t.staff_id = ? AND b.status = 'Booked'
    ''', (staff_id,)).fetchone()[0]
    
    conn.close()
    return render_template('staff_dashboard.html', 
                           treks=assigned_treks, 
                           total_assigned=total_assigned, 
                           total_participants=total_participants,
                           open_treks=open_treks)

@app.route('/manage_my_trek/<int:trek_id>')
def manage_my_trek(trek_id):
    if 'role' not in session or session['role'] != 'staff':
        return "ACCESS DENIED."

    conn = get_db_connection()
    staff_id = session['user_id']

    trek = conn.execute("SELECT * FROM treks WHERE id = ? AND staff_id = ?", (trek_id, staff_id)).fetchone()

    if not trek:
        conn.close()
        return "Trek not found or you do not have permission to view it."

    participants = conn.execute('''
        SELECT u.id, u.name, u.email, b.booking_date
        FROM bookings b
        JOIN users u ON b.user_id = u.id
        WHERE b.trek_id = ? AND b.status = 'Booked'
    ''', (trek_id,)).fetchall()

    conn.close()
    
    return render_template('staff_manage_trek.html', trek=trek, participants=participants)

@app.route('/update_trek_status/<int:trek_id>/<status>', methods=['POST'])
def update_trek_status(trek_id, status):
    if 'role' not in session or session['role'] != 'staff':
        return "ACCESS DENIED."

    conn = get_db_connection()
    trek = conn.execute("SELECT * FROM treks WHERE id = ? AND staff_id = ?", (trek_id, session['user_id'])).fetchone()
    
    if trek:
        conn.execute("UPDATE treks SET status = ? WHERE id = ?", (status, trek_id))

        if status == 'Completed':
            conn.execute("UPDATE bookings SET status = 'Completed' WHERE trek_id = ? AND status = 'Booked'", (trek_id,))
            
        conn.commit()  
    conn.close()
    return redirect(url_for('manage_my_trek', trek_id=trek_id))

@app.route('/staff_participants')
def staff_participants():
    if 'role' not in session or session['role'] != 'staff':
        return "ACCESS DENIED."
    
    staff_id = session['user_id']
    conn = get_db_connection()
    
    participants = conn.execute('''
        SELECT users.name, users.email, treks.name as trek_name
        FROM bookings
        JOIN users ON bookings.user_id = users.id
        JOIN treks ON bookings.trek_id = treks.id
        WHERE treks.staff_id = ? AND bookings.status = 'Booked'
    ''', (staff_id,)).fetchall()
    
    conn.close()
    return render_template('staff_participants.html', participants=participants)

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/cancel_booking/<int:booking_id>', methods=['POST'])
def cancel_booking(booking_id):
    if 'role' not in session or session['role'] != 'user':
        return "ACCESS DENIED."

    conn = get_db_connection()
    booking = conn.execute("SELECT * FROM bookings WHERE id = ? AND user_id = ?", (booking_id, session['user_id'])).fetchone()
    
    if booking:
        trek_id = booking['trek_id']
        conn.execute("UPDATE bookings SET status = 'Cancelled' WHERE id = ?", (booking_id,))
        trek = conn.execute("SELECT available_slots FROM treks WHERE id = ?", (trek_id,)).fetchone()
        new_slots = trek['available_slots'] + 1 
        conn.execute("UPDATE treks SET available_slots = ?, status = 'Open' WHERE id = ?", (new_slots, trek_id))
        conn.commit()

    conn.close()
    return redirect(url_for('my_bookings'))

if __name__ == '__main__':
    app.run(debug=True)