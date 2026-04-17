# Helpdesk Ticket System

A comprehensive Flask-based helpdesk ticket management system with role-based authentication, file uploads, comments, and reporting capabilities.

## 🚀 Features

### User Management
- **Role-based Access Control**: Admin, Technician, and User roles
- **Self-Registration**: Users can register and await admin approval
- **Admin Approval System**: Admins can approve/reject user registrations
- **Secure Authentication**: Password hashing with Werkzeug

### Ticket Management
- **CRUD Operations**: Create, read, update, delete tickets
- **Status Tracking**: Open, In Progress, Resolved statuses
- **Priority Levels**: Low, Medium, High urgency
- **Department Organization**: Tickets organized by departments
- **File Attachments**: Upload files with tickets (PNG, JPG, JPEG, GIF, PDF, TXT, LOG, DOCX, XLSX)

### Advanced Features
- **Comments System**: Add comments to tickets
- **Search & Filtering**: Search by ticket ID/issue, filter by status, urgency, department
- **Pagination**: 10 tickets per page for better performance
- **Real-time Reporting**: Charts for status, department, and urgency distribution
- **Technician Performance**: Track resolution times and ticket counts

### Security
- **Session Security**: HTTPOnly, SameSite cookies
- **Environment Variables**: Configurable SECRET_KEY and deployment settings
- **Input Validation**: Comprehensive form validation
- **SQL Injection Protection**: Parameterized queries

## 📋 Requirements

- Python 3.8+
- Flask 2.0+
- SQLite3 (built-in with Python)
- Werkzeug (for security)
- Chart.js (for reports)

## 🛠️ Installation

1. **Clone or download the project**
   ```bash
   cd your-project-directory
   ```

2. **Create virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # Linux/Mac
   # or
   venv\Scripts\activate     # Windows
   ```

3. **Install dependencies**
   ```bash
   pip install Flask Werkzeug
   ```

4. **Run the application**
   ```bash
   python second.py
   ```

5. **Access the application**
   - Open browser to `http://127.0.0.1:5000/`
   - Default admin credentials: `admin` / `adminpass`

## 📖 Usage Guide

### For Users
1. **Register**: Click "Sign up here" on login page
2. **Wait for Approval**: Admin must approve your account
3. **Login**: Use approved credentials
4. **Submit Tickets**: Fill out the submission form with department, issue, urgency, and optional file
5. **View Tickets**: See your submitted tickets and their status
6. **Add Comments**: Comment on tickets for additional information

### For Technicians
1. **Login**: Use technician credentials
2. **View All Tickets**: Access tickets from all users
3. **Update Status**: Change ticket status and assignment
4. **Add Comments**: Provide updates and solutions
5. **Resolve Tickets**: Mark tickets as resolved with timestamps

### For Admins
1. **Full Access**: All technician permissions plus:
2. **User Management**: Approve/reject registrations, add/remove users
3. **Reports**: View comprehensive analytics and charts
4. **Delete Tickets**: Remove tickets permanently

## 🗄️ Database Schema

### Users Table
```sql
CREATE TABLE Users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE,
    password TEXT,
    role TEXT,  -- 'admin', 'technician', 'user'
    is_approved INTEGER DEFAULT 0
);
```

### Tickets Table
```sql
CREATE TABLE Tickets (
    TicketID INTEGER PRIMARY KEY AUTOINCREMENT,
    StaffName TEXT,
    Department TEXT,
    Issue TEXT,
    Urgency TEXT,  -- 'Low', 'Medium', 'High'
    AssignedTo TEXT,
    Status TEXT,   -- 'Open', 'In Progress', 'Resolved'
    DateSubmitted TEXT,
    DateResolved TEXT,
    FilePath TEXT
);
```

### Comments Table
```sql
CREATE TABLE Comments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ticket_id INTEGER,
    author TEXT,
    comment TEXT,
    date TEXT,
    FOREIGN KEY (ticket_id) REFERENCES Tickets(TicketID)
);
```

## 🌐 API Endpoints

### Authentication
- `GET/POST /login` - User login
- `GET/POST /register` - User registration
- `GET /logout` - User logout

### Tickets
- `GET /` - List tickets (with search/filter/pagination)
- `GET/POST /submit` - Submit new ticket
- `GET/POST /ticket/<id>` - View/update specific ticket
- `POST /delete/<id>` - Delete ticket (admin only)

### Administration
- `GET/POST /manage_users` - User management (admin only)
- `GET /report` - Analytics and reports (admin/technician)

### Files
- `GET /uploads/<filename>` - Download attached files

## 🔧 Configuration

### Environment Variables
```bash
export SECRET_KEY="your-secret-key-here"
export HOST="0.0.0.0"
export PORT="5000"
export FLASK_DEBUG="False"
export SESSION_COOKIE_SECURE="True"  # For HTTPS
```

### File Upload Settings
- **Allowed Extensions**: PNG, JPG, JPEG, GIF, PDF, TXT, LOG, DOCX, XLSX
- **Upload Folder**: `./uploads/` (auto-created)
- **Max File Size**: Limited by Flask defaults (can be configured)

## 🚀 Deployment

### Production Setup
1. **Set environment variables** for security
2. **Use a production WSGI server** (Gunicorn, uWSGI)
3. **Configure reverse proxy** (Nginx/Apache)
4. **Enable HTTPS** for secure sessions
5. **Set up database backups**

### Docker Example
```dockerfile
FROM python:3.9-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
EXPOSE 5000
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "second:app"]
```

## 📊 Reporting Features

### Available Charts
- **Status Distribution**: Pie chart of ticket statuses
- **Department Breakdown**: Bar chart of tickets by department
- **Urgency Analysis**: Doughnut chart of urgency levels

### Metrics
- Total tickets count
- Average resolution time
- Technician performance (tickets resolved, avg time)
- Department-wise ticket distribution

## 🔒 Security Considerations

### Implemented Security
- Password hashing with PBKDF2
- Session protection with secure cookies
- CSRF protection via Flask-WTF (if extended)
- SQL injection prevention
- File upload validation

### Recommendations
- Use HTTPS in production
- Implement rate limiting
- Add password complexity requirements
- Regular security audits
- Database encryption for sensitive data

## 🐛 Troubleshooting

### Common Issues
1. **Login fails**: Check if account is approved by admin
2. **File upload errors**: Verify file type and size
3. **Database errors**: Ensure write permissions on tickets.db
4. **Import errors**: Install required packages

### Debug Mode
Set `FLASK_DEBUG=True` for detailed error messages during development.

## 📝 Development

### Project Structure
```
├── second.py              # Main Flask application
├── tickets.db            # SQLite database
├── uploads/              # File attachments
├── templates/            # Jinja2 templates
│   ├── base.html
│   ├── login.html
│   ├── register.html
│   ├── index.html
│   ├── submit.html
│   ├── ticket.html
│   ├── report.html
│   └── manage_users.html
└── static/               # CSS, JS, images
    ├── style.css
    └── script.js
```

### Extending the Application
- Add email notifications for ticket updates
- Implement real-time updates with WebSockets
- Add audit logging for security
- Create REST API endpoints
- Add user profile management

## 📄 License

This project is open source. Feel free to modify and distribute according to your needs.

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

---

**Built with Flask, SQLite, Bootstrap, and Chart.js**</content>
<parameter name="filePath">c:\Users\MTC-ADM\OneDrive - Gijima School of Digital\Documents\DOSD Work project\SecondWepApp\README.md