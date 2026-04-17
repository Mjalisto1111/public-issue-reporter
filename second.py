import sqlite3
from datetime import datetime
import os
from functools import wraps
import secrets

try:
    from flask import Flask, request, redirect, url_for, g, render_template, session, flash, send_from_directory
    from werkzeug.security import generate_password_hash, check_password_hash
    from werkzeug.utils import secure_filename
except ModuleNotFoundError:
    import sys
    sys.exit("Missing dependency: Flask or Werkzeug not installed. Run: python -m pip install Flask")

BASE_DIR = os.path.dirname(__file__)
DATABASE = os.path.join(BASE_DIR, 'tickets.db')
UPLOAD_FOLDER = os.path.join(BASE_DIR, 'uploads')
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'pdf', 'txt', 'log', 'docx', 'xlsx'}

app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY') or secrets.token_hex(16)
app.config['DATABASE'] = DATABASE
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
app.config['SESSION_COOKIE_SECURE'] = os.getenv('SESSION_COOKIE_SECURE', 'False').lower() in ('true', '1', 'yes')

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)


def get_db():
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(app.config['DATABASE'])
        db.row_factory = sqlite3.Row
    return db


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


@app.teardown_appcontext
def close_connection(exception):
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()


def init_db():
    db = get_db()
    db.execute('''CREATE TABLE IF NOT EXISTS Users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE,
        password TEXT,
        role TEXT,
        is_approved INTEGER DEFAULT 0
    )''')
    db.execute('''CREATE TABLE IF NOT EXISTS Tickets (
        TicketID INTEGER PRIMARY KEY AUTOINCREMENT,
        StaffName TEXT,
        Department TEXT,
        City TEXT,
        Suburb TEXT,
        Latitude REAL,
        Longitude REAL,
        IssueType TEXT,
        IsAnonymous INTEGER DEFAULT 0,
        Issue TEXT,
        Urgency TEXT,
        AssignedTo TEXT,
        Status TEXT,
        DateSubmitted TEXT,
        DateResolved TEXT,
        FilePath TEXT
    )''')
    db.execute('''CREATE TABLE IF NOT EXISTS Comments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ticket_id INTEGER,
        author TEXT,
        comment TEXT,
        date TEXT,
        FOREIGN KEY (ticket_id) REFERENCES Tickets(TicketID)
    )''')

    existing_ticket_cols = [row['name'] for row in db.execute("PRAGMA table_info(Tickets)").fetchall()]
    if 'FilePath' not in existing_ticket_cols:
        db.execute('ALTER TABLE Tickets ADD COLUMN FilePath TEXT')
    if 'City' not in existing_ticket_cols:
        db.execute('ALTER TABLE Tickets ADD COLUMN City TEXT')
    if 'Suburb' not in existing_ticket_cols:
        db.execute('ALTER TABLE Tickets ADD COLUMN Suburb TEXT')
    if 'Latitude' not in existing_ticket_cols:
        db.execute('ALTER TABLE Tickets ADD COLUMN Latitude REAL')
    if 'Longitude' not in existing_ticket_cols:
        db.execute('ALTER TABLE Tickets ADD COLUMN Longitude REAL')
    if 'IssueType' not in existing_ticket_cols:
        db.execute('ALTER TABLE Tickets ADD COLUMN IssueType TEXT')
    if 'IsAnonymous' not in existing_ticket_cols:
        db.execute('ALTER TABLE Tickets ADD COLUMN IsAnonymous INTEGER DEFAULT 0')

    existing_comment_cols = [row['name'] for row in db.execute("PRAGMA table_info(Comments)").fetchall()]
    if 'date' not in existing_comment_cols:
        db.execute('ALTER TABLE Comments ADD COLUMN date TEXT')

    existing_user_cols = [row['name'] for row in db.execute("PRAGMA table_info(Users)").fetchall()]
    if 'is_approved' not in existing_user_cols:
        db.execute('ALTER TABLE Users ADD COLUMN is_approved INTEGER DEFAULT 0')
        db.execute("UPDATE Users SET is_approved = 1 WHERE role IN ('admin','technician')")
    else:
        db.execute("UPDATE Users SET is_approved = 1 WHERE username = 'admin'")

    # Insert default users if not exist
    cur = db.execute('SELECT COUNT(*) as cnt FROM Users')
    if cur.fetchone()['cnt'] == 0:
        db.execute('INSERT INTO Users (username, password, role, is_approved) VALUES (?, ?, ?, ?)',
                   ('admin', generate_password_hash('adminpass'), 'admin', 1))
        db.execute('INSERT INTO Users (username, password, role, is_approved) VALUES (?, ?, ?, ?)',
                   ('tech1', generate_password_hash('techpass'), 'technician', 1))
        db.execute('INSERT INTO Users (username, password, role, is_approved) VALUES (?, ?, ?, ?)',
                   ('user1', generate_password_hash('userpass'), 'user', 1))
        db.execute('INSERT INTO Users (username, password, role, is_approved) VALUES (?, ?, ?, ?)',
                   ('user2', generate_password_hash('userpass'), 'user', 1))
    db.commit()


with app.app_context():
    init_db()


def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function


def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user' not in session or session.get('role') != 'admin':
            flash('Access denied')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated_function


def technician_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user' not in session or session.get('role') not in ['admin', 'technician']:
            flash('Access denied')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated_function


def parse_coordinate(value):
    if value is None:
        return None
    value = value.strip()
    if not value:
        return None
    try:
        return float(value)
    except ValueError:
        return None


@app.route('/manage_users', methods=['GET', 'POST'])
@login_required
@admin_required
def manage_users():
    if request.method == 'POST':
        action = request.form.get('action')
        if action == 'add':
            username = request.form.get('username', '').strip()
            password = request.form.get('password', '')
            role = request.form.get('role')
            if not username or not password or role not in ['user', 'technician']:
                flash('Invalid data')
            else:
                db = get_db()
                cur = db.execute('SELECT * FROM Users WHERE username = ?', (username,))
                if cur.fetchone():
                    flash('Username already exists')
                else:
                    db.execute('INSERT INTO Users (username, password, role, is_approved) VALUES (?, ?, ?, ?)',
                               (username, generate_password_hash(password), role, 1))
                    db.commit()
                    flash(f'{role.capitalize()} {username} added successfully')
        elif action == 'approve':
            user_id = request.form.get('user_id')
            if user_id:
                db = get_db()
                cur = db.execute('SELECT * FROM Users WHERE id = ?', (user_id,))
                user = cur.fetchone()
                if user and user['is_approved'] == 0:
                    db.execute('UPDATE Users SET is_approved = 1 WHERE id = ?', (user_id,))
                    db.commit()
                    flash(f'User {user["username"]} approved successfully')
                else:
                    flash('User not found or already approved')
        elif action == 'delete':
            user_id = request.form.get('user_id')
            if user_id:
                db = get_db()
                cur = db.execute('SELECT * FROM Users WHERE id = ?', (user_id,))
                user = cur.fetchone()
                if user and user['username'] != 'admin':
                    db.execute('DELETE FROM Users WHERE id = ?', (user_id,))
                    db.commit()
                    flash(f'User {user["username"]} removed successfully')
                else:
                    flash('Cannot delete admin')
    db = get_db()
    cur = db.execute('SELECT id, username, role, is_approved FROM Users ORDER BY role, username')
    users = cur.fetchall()
    return render_template('manage_users.html', users=users)


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        confirm = request.form.get('confirm', '')
        if not username or not password or not confirm:
            flash('All registration fields are required')
        elif password != confirm:
            flash('Passwords do not match')
        elif len(password) < 6:
            flash('Password must be at least 6 characters')
        else:
            db = get_db()
            if db.execute('SELECT id FROM Users WHERE username = ?', (username,)).fetchone():
                flash('Username already exists')
            else:
                db.execute('INSERT INTO Users (username, password, role, is_approved) VALUES (?, ?, ?, ?)',
                           (username, generate_password_hash(password), 'user', 0))
                db.commit()
                flash('Registration successful. Account pending admin approval.')
                return redirect(url_for('login'))
    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        if not username or not password:
            flash('Username and password cannot be empty')
        else:
            db = get_db()
            cur = db.execute('SELECT * FROM Users WHERE username = ?', (username,))
            user = cur.fetchone()
            if user and check_password_hash(user['password'], password):
                if user['is_approved'] == 0:
                    flash('Account pending approval')
                    return redirect(url_for('login'))
                session['user'] = user['username']
                session['role'] = user['role']
                return redirect(url_for('dashboard'))
            flash('Invalid credentials')
    return render_template('login.html')


@app.route('/logout')
@login_required
def logout():
    session.clear()
    return redirect(url_for('login'))


@app.route('/')
def index():
    db = get_db()
    cur = db.execute('''
        SELECT TicketID, City, Suburb, IssueType, Status, DateSubmitted
        FROM Tickets
        ORDER BY DateSubmitted DESC
        LIMIT 5
    ''')
    latest_issues = cur.fetchall()
    return render_template('home.html', latest_issues=latest_issues)


@app.route('/issues')
def dashboard():
    db = get_db()
    status_filter = request.args.get('status', '').strip()
    urgency_filter = request.args.get('urgency', '').strip()
    department_filter = request.args.get('department', '').strip()
    search = request.args.get('search', '').strip()
    page = request.args.get('page', 1, type=int)
    per_page = 10

    base_query = 'FROM Tickets WHERE 1=1'
    params = []

    if session.get('role') == 'user':
        base_query += ' AND StaffName = ?'
        params.append(session['user'])

    if status_filter:
        base_query += ' AND Status = ?'
        params.append(status_filter)
    if urgency_filter:
        base_query += ' AND Urgency = ?'
        params.append(urgency_filter)
    if department_filter:
        base_query += ' AND Department = ?'
        params.append(department_filter)
    if search:
        ticket_id = int(search) if search.isdigit() else -1
        base_query += ' AND (TicketID = ? OR Issue LIKE ?)'
        params.extend([ticket_id, f'%{search}%'])

    count_cur = db.execute('SELECT COUNT(*) as cnt ' + base_query, params)
    total = count_cur.fetchone()['cnt']
    total_pages = (total + per_page - 1) // per_page if total else 1
    page = max(1, min(page, total_pages))

    query = 'SELECT * ' + base_query + ' ORDER BY DateSubmitted DESC LIMIT ? OFFSET ?'
    params_with_paging = params + [per_page, (page - 1) * per_page]
    cur = db.execute(query, params_with_paging)
    tickets = cur.fetchall()
    return render_template('index.html', tickets=tickets, page=page, total_pages=total_pages, per_page=per_page)


@app.route('/submit', methods=['GET', 'POST'])
def submit():
    if request.method == 'POST':
        dept = request.form.get('department', '').strip() or 'Public'
        city = request.form.get('city', '').strip()
        suburb = request.form.get('suburb', '').strip()
        latitude = parse_coordinate(request.form.get('latitude', ''))
        longitude = parse_coordinate(request.form.get('longitude', ''))
        issue_type = request.form.get('issue_type', '').strip()
        reporter_name = request.form.get('reporter_name', '').strip()
        is_anonymous = 1 if request.form.get('anonymous') == 'on' else 0
        issue = request.form.get('issue', '').strip()
        urgency = request.form.get('urgency', 'Low')
        attachment = request.files.get('attachment')
        file_path = ''

        if not city or not suburb or not issue or not issue_type:
            flash('City, suburb, issue type, and issue description are required')
            return render_template('submit.html')

        if latitude is None or longitude is None:
            flash('Valid GPS coordinates (latitude and longitude) are required')
            return render_template('submit.html')

        if issue_type not in ['Power Outage', 'Cable Fault', 'Transformer Issue']:
            flash('Invalid issue type selected')
            return render_template('submit.html')

        if is_anonymous:
            staff = 'Anonymous'
        elif session.get('user'):
            staff = session['user']
        elif reporter_name:
            staff = reporter_name
        else:
            flash('Provide your name or choose anonymous reporting')
            return render_template('submit.html')

        if attachment and attachment.filename:
            if allowed_file(attachment.filename):
                filename = secure_filename(f"{int(datetime.utcnow().timestamp())}_{attachment.filename}")
                attachment.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
                file_path = filename
            else:
                flash('Invalid file type. Allowed types: png, jpg, jpeg, gif, pdf, txt, log, docx, xlsx')
                return render_template('submit.html')

        now = datetime.utcnow().isoformat()
        db = get_db()
        db.execute('''INSERT INTO Tickets
                  (StaffName, Department, City, Suburb, Latitude, Longitude, IssueType, IsAnonymous, Issue, Urgency, AssignedTo, Status, DateSubmitted, DateResolved, FilePath)
                  VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
               (staff, dept, city, suburb, latitude, longitude, issue_type, is_anonymous, issue, urgency, '', 'Open', now, None, file_path))

        similar_count_cur = db.execute('''
            SELECT COUNT(*) as cnt FROM Tickets
            WHERE lower(City) = lower(?)
              AND lower(Suburb) = lower(?)
              AND IssueType = ?
        ''', (city, suburb, issue_type))
        similar_count = similar_count_cur.fetchone()['cnt']

        location_count_cur = db.execute('''
            SELECT COUNT(*) as cnt FROM Tickets
            WHERE lower(City) = lower(?)
              AND lower(Suburb) = lower(?)
        ''', (city, suburb))
        location_count = location_count_cur.fetchone()['cnt']

        db.commit()
        flash(f'Issue submitted successfully. Similar issues in this area: {similar_count}. Total reports for {city}, {suburb}: {location_count}.')
        return redirect(url_for('report'))
    return render_template('submit.html')


@app.route('/ticket/<int:tid>', methods=['GET', 'POST'])
def ticket(tid):
    db = get_db()
    cur = db.execute('SELECT * FROM Tickets WHERE TicketID=?', (tid,))
    t = cur.fetchone()
    if t is None:
        return 'Ticket not found', 404
    if request.method == 'POST':
        if 'user' not in session:
            flash('Please login to update tickets or add comments')
            return redirect(url_for('login'))
        if 'update' in request.form:
            if session.get('role') not in ['admin', 'technician']:
                flash('Access denied')
                return redirect(url_for('ticket', tid=tid))
            assigned = request.form.get('assigned') or ''
            status = request.form.get('status') or 'Open'
            date_resolved = None
            if status == 'Resolved':
                date_resolved = datetime.utcnow().isoformat()
            db.execute('UPDATE Tickets SET AssignedTo=?, Status=?, DateResolved=? WHERE TicketID=?',
                       (assigned, status, date_resolved, tid))
            db.commit()
            flash('Ticket updated successfully')
            return redirect(url_for('ticket', tid=tid))
        elif 'comment' in request.form:
            comment_text = request.form.get('comment', '').strip()
            if not comment_text:
                flash('Comment cannot be empty')
            else:
                now = datetime.utcnow().isoformat()
                db.execute('INSERT INTO Comments (ticket_id, author, comment, date) VALUES (?, ?, ?, ?)',
                           (tid, session['user'], comment_text, now))
                db.commit()
                flash('Comment added')
                return redirect(url_for('ticket', tid=tid))

    cur = db.execute('SELECT * FROM Comments WHERE ticket_id=? ORDER BY date', (tid,))
    comments = cur.fetchall()
    return render_template('ticket.html', ticket=t, comments=comments)


@app.route('/delete/<int:tid>', methods=['POST'])
@login_required
@admin_required
def delete_ticket(tid):
    db = get_db()
    cur = db.execute('SELECT * FROM Tickets WHERE TicketID=?', (tid,))
    t = cur.fetchone()
    if t is None:
        flash('Ticket not found')
        return redirect(url_for('dashboard'))
    db.execute('DELETE FROM Tickets WHERE TicketID=?', (tid,))
    db.commit()
    flash('Ticket deleted successfully')
    return redirect(url_for('dashboard'))


@app.route('/uploads/<path:filename>')
@login_required
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)


@app.route('/report')
def report():
    db = get_db()
    cur = db.execute('SELECT COUNT(*) as cnt FROM Tickets')
    total = cur.fetchone()['cnt']
    cur = db.execute("SELECT Status, COUNT(*) as cnt FROM Tickets GROUP BY Status")
    by_status = {row['Status']: row['cnt'] for row in cur.fetchall()}
    cur = db.execute("SELECT Department, COUNT(*) as cnt FROM Tickets GROUP BY Department")
    by_department = {row['Department'] or 'Unassigned': row['cnt'] for row in cur.fetchall()}
    cur = db.execute("SELECT Urgency, COUNT(*) as cnt FROM Tickets GROUP BY Urgency")
    by_urgency = {row['Urgency']: row['cnt'] for row in cur.fetchall()}

    cur = db.execute('''
        SELECT
            TicketID,
            StaffName,
            City,
            Suburb,
            Latitude,
            Longitude,
            IssueType,
            Issue,
            Urgency,
            Status,
            DateSubmitted,
            IsAnonymous
        FROM Tickets
        WHERE Latitude IS NOT NULL AND Longitude IS NOT NULL
        ORDER BY DateSubmitted DESC
    ''')
    issue_rows = cur.fetchall()

    markers = []
    for row in issue_rows:
        markers.append({
            'ticket_id': row['TicketID'],
            'staff_name': row['StaffName'],
            'city': row['City'],
            'suburb': row['Suburb'],
            'latitude': row['Latitude'],
            'longitude': row['Longitude'],
            'issue_type': row['IssueType'],
            'issue': row['Issue'],
            'urgency': row['Urgency'],
            'status': row['Status'],
            'date_submitted': row['DateSubmitted'],
            'is_anonymous': row['IsAnonymous']
        })

    cur = db.execute('''
        SELECT City, Suburb, COUNT(*) as report_count
        FROM Tickets
        WHERE City IS NOT NULL AND City != '' AND Suburb IS NOT NULL AND Suburb != ''
        GROUP BY City, Suburb
        ORDER BY report_count DESC, City, Suburb
    ''')
    location_counts = cur.fetchall()

    cur = db.execute('''
        SELECT City, Suburb, IssueType, COUNT(*) as similar_count
        FROM Tickets
        WHERE City IS NOT NULL AND City != '' AND Suburb IS NOT NULL AND Suburb != ''
        GROUP BY City, Suburb, IssueType
        ORDER BY similar_count DESC, City, Suburb, IssueType
    ''')
    similar_issues = cur.fetchall()

    location_totals = {
        (row['City'], row['Suburb']): row['report_count']
        for row in location_counts
    }
    similar_totals = {
        (row['City'], row['Suburb'], row['IssueType']): row['similar_count']
        for row in similar_issues
    }

    for marker in markers:
        marker['location_report_count'] = location_totals.get((marker['city'], marker['suburb']), 0)
        marker['similar_issue_count'] = similar_totals.get((marker['city'], marker['suburb'], marker['issue_type']), 0)

    location_counts = [
        {'city': row['City'], 'suburb': row['Suburb'], 'report_count': row['report_count']}
        for row in location_counts
    ]

    similar_issues = [
        {
            'city': row['City'],
            'suburb': row['Suburb'],
            'issue_type': row['IssueType'],
            'similar_count': row['similar_count']
        }
        for row in similar_issues
    ]
    cur = db.execute('SELECT DateSubmitted, DateResolved FROM Tickets WHERE DateResolved IS NOT NULL')
    rows = cur.fetchall()
    avg_hours = None
    if rows:
        total_seconds = 0
        count = 0
        for r in rows:
            try:
                ds = datetime.fromisoformat(r['DateSubmitted'])
                dr = datetime.fromisoformat(r['DateResolved'])
                total_seconds += (dr - ds).total_seconds()
                count += 1
            except Exception:
                continue
        if count:
            avg_hours = (total_seconds / count) / 3600.0

    # Technician performance
    cur = db.execute('''
        SELECT AssignedTo, COUNT(*) as cnt, AVG((julianday(DateResolved) - julianday(DateSubmitted)) * 24) as avg_hours
        FROM Tickets
        WHERE DateResolved IS NOT NULL AND AssignedTo != ''
        GROUP BY AssignedTo
    ''')
    tech_performance = cur.fetchall()

    return render_template(
        'report.html',
        total=total,
        by_status=by_status,
        by_department=by_department,
        by_urgency=by_urgency,
        avg_hours=avg_hours,
        tech_performance=tech_performance,
        markers=markers,
        location_counts=location_counts,
        similar_issues=similar_issues
    )


if __name__ == '__main__':
    host = os.getenv('HOST', '0.0.0.0')
    port = int(os.getenv('PORT', 5000))
    debug_mode = os.getenv('FLASK_DEBUG', 'False').lower() in ('1', 'true', 'yes')
    app.run(host=host, port=port, debug=debug_mode)

# Windows
#.\venv\Scripts\activate
#pip install Flask

# macOS/Linux
# source venv/bin/activate
# pip install Flask
