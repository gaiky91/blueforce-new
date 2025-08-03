from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
import sqlite3
from datetime import datetime
import hashlib
import os

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'your-secret-key-here')

# Database initialization
def init_db():
    try:
        # Ensure database directory exists
        os.makedirs(os.path.dirname('employee_management.db') if os.path.dirname('employee_management.db') else '.', exist_ok=True)
        
        conn = sqlite3.connect('employee_management.db')
        cursor = conn.cursor()
        
        # Users table for login
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Vendors table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS vendors (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT,
                phone TEXT,
                company TEXT,
                rating TEXT DEFAULT 'good',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Employees table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS employees (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                aadhar_number TEXT UNIQUE NOT NULL,
                name TEXT NOT NULL,
                email TEXT,
                phone TEXT,
                position TEXT,
                vendor_id INTEGER,
                rating TEXT DEFAULT 'good',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (vendor_id) REFERENCES vendors (id)
            )
        ''')
        
        # Work records table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS work_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                employee_id INTEGER,
                company TEXT,
                position TEXT,
                start_date DATE,
                end_date DATE,
                salary REAL,
                rating TEXT DEFAULT 'good',
                notes TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (employee_id) REFERENCES employees (id)
            )
        ''')
        
        # Insert default admin user
        cursor.execute("SELECT * FROM users WHERE username = 'admin'")
        if not cursor.fetchone():
            hashed_password = hashlib.sha256('admin123'.encode()).hexdigest()
            cursor.execute("INSERT INTO users (username, password) VALUES (?, ?)", 
                          ('admin', hashed_password))
        
        # Insert sample vendors
        cursor.execute("SELECT COUNT(*) FROM vendors")
        if cursor.fetchone()[0] == 0:
            sample_vendors = [
                ('TechCorp Solutions', 'contact@techcorp.com', '9876543210', 'TechCorp', 'good'),
                ('InnovatePlus', 'hr@innovateplus.com', '8765432109', 'InnovatePlus', 'average'),
                ('BuildRight Ltd', 'info@buildright.com', '7654321098', 'BuildRight', 'bad')
            ]
            cursor.executemany("INSERT INTO vendors (name, email, phone, company, rating) VALUES (?, ?, ?, ?, ?)", 
                              sample_vendors)
        
        conn.commit()
        conn.close()
        print("Database initialized successfully!")
        
    except Exception as e:
        print(f"Error initializing database: {e}")
        raise

def get_rating_color(rating):
    """Return color class based on rating"""
    rating_str = str(rating).lower() if rating else 'good'
    if rating_str == 'good':
        return 'success'
    elif rating_str == 'average':
        return 'warning'
    else:
        return 'danger'

def get_rating_display(rating):
    """Return properly formatted rating for display"""
    rating_str = str(rating).lower() if rating else 'good'
    return rating_str.upper()

def ensure_db_exists():
    """Ensure database and tables exist before any database operation"""
    if not os.path.exists('employee_management.db'):
        init_db()

# Initialize database when the module loads
with app.app_context():
    init_db()

@app.route('/')
def index():
    ensure_db_exists()
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    ensure_db_exists()
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        hashed_password = hashlib.sha256(password.encode()).hexdigest()
        
        conn = sqlite3.connect('employee_management.db')
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM users WHERE username = ? AND password = ?", 
                      (username, hashed_password))
        user = cursor.fetchone()
        conn.close()
        
        if user:
            session['user_id'] = user[0]
            session['username'] = username
            flash('Login successful!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid username or password!', 'danger')
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out!', 'info')
    return redirect(url_for('login'))

@app.route('/dashboard')
def dashboard():
    ensure_db_exists()
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    conn = sqlite3.connect('employee_management.db')
    cursor = conn.cursor()
    
    # Get counts for dashboard
    cursor.execute("SELECT COUNT(*) FROM employees")
    total_employees = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM vendors")
    total_vendors = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM work_records")
    total_records = cursor.fetchone()[0]
    
    conn.close()
    
    return render_template('dashboard.html', 
                         total_employees=total_employees,
                         total_vendors=total_vendors,
                         total_records=total_records)

@app.route('/add_employee', methods=['GET', 'POST'])
def add_employee():
    ensure_db_exists()
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    if request.method == 'POST':
        aadhar_number = request.form['aadhar_number']
        name = request.form['name']
        email = request.form['email']
        phone = request.form['phone']
        position = request.form['position']
        vendor_id = request.form['vendor_id'] if request.form['vendor_id'] else None
        rating = request.form['rating']
        
        conn = sqlite3.connect('employee_management.db')
        cursor = conn.cursor()
        
        # Check if employee already exists
        cursor.execute("SELECT * FROM employees WHERE aadhar_number = ?", (aadhar_number,))
        existing_employee = cursor.fetchone()
        
        if existing_employee:
            flash('Employee with this Aadhar number already exists!', 'danger')
        else:
            cursor.execute('''
                INSERT INTO employees (aadhar_number, name, email, phone, position, vendor_id, rating)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (aadhar_number, name, email, phone, position, vendor_id, rating))
            conn.commit()
            flash('Employee added successfully!', 'success')
        
        conn.close()
        return redirect(url_for('add_employee'))
    
    # Get vendors for dropdown
    conn = sqlite3.connect('employee_management.db')
    cursor = conn.cursor()
    cursor.execute("SELECT id, name FROM vendors ORDER BY name")
    vendors = cursor.fetchall()
    conn.close()
    
    return render_template('add_employee.html', vendors=vendors)

@app.route('/check_employee/<aadhar_number>')
def check_employee(aadhar_number):
    ensure_db_exists()
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    conn = sqlite3.connect('employee_management.db')
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT e.*, v.name as vendor_name
        FROM employees e
        LEFT JOIN vendors v ON e.vendor_id = v.id
        WHERE e.aadhar_number = ?
    ''', (aadhar_number,))
    employee = cursor.fetchone()
    
    if employee:
        cursor.execute('''
            SELECT * FROM work_records
            WHERE employee_id = ?
            ORDER BY start_date DESC
        ''', (employee[0],))
        work_records = cursor.fetchall()
        
        conn.close()
        return jsonify({
            'exists': True,
            'employee': {
                'id': employee[0],
                'name': employee[2],
                'email': employee[3],
                'phone': employee[4],
                'position': employee[5],
                'vendor_name': employee[7] if employee[7] else 'No vendor',
                'rating': employee[6],
                'created_at': employee[8]
            },
            'work_records': [
                {
                    'company': record[2],
                    'position': record[3],
                    'start_date': record[4],
                    'end_date': record[5],
                    'salary': record[6],
                    'rating': record[7],
                    'notes': record[8]
                }
                for record in work_records
            ]
        })
    else:
        conn.close()
        return jsonify({'exists': False})

@app.route('/view_employees')
def view_employees():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    conn = sqlite3.connect('employee_management.db')
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT e.*, v.name as vendor_name
        FROM employees e
        LEFT JOIN vendors v ON e.vendor_id = v.id
        ORDER BY e.created_at DESC
    ''')
    employees = cursor.fetchall()
    conn.close()
    
    return render_template('view_employees.html', employees=employees, get_rating_color=get_rating_color, get_rating_display=get_rating_display)

@app.route('/add_vendor', methods=['GET', 'POST'])
def add_vendor():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        phone = request.form['phone']
        company = request.form['company']
        rating = request.form['rating']
        
        conn = sqlite3.connect('employee_management.db')
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO vendors (name, email, phone, company, rating)
            VALUES (?, ?, ?, ?, ?)
        ''', (name, email, phone, company, rating))
        conn.commit()
        conn.close()
        
        flash('Vendor added successfully!', 'success')
        return redirect(url_for('add_vendor'))
    
    return render_template('add_vendor.html')

@app.route('/view_vendors')
def view_vendors():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    conn = sqlite3.connect('employee_management.db')
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM vendors ORDER BY created_at DESC")
    vendors = cursor.fetchall()
    conn.close()
    
    return render_template('view_vendors.html', vendors=vendors, get_rating_color=get_rating_color, get_rating_display=get_rating_display)

@app.route('/vendor_employees/<int:vendor_id>')
def vendor_employees(vendor_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    conn = sqlite3.connect('employee_management.db')
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM vendors WHERE id = ?", (vendor_id,))
    vendor = cursor.fetchone()
    
    cursor.execute('''
        SELECT * FROM employees
        WHERE vendor_id = ?
        ORDER BY created_at DESC
    ''', (vendor_id,))
    employees = cursor.fetchall()
    
    conn.close()
    
    return render_template('vendor_employees.html', vendor=vendor, employees=employees, get_rating_color=get_rating_color, get_rating_display=get_rating_display)

@app.route('/add_work_record/<int:employee_id>', methods=['GET', 'POST'])
def add_work_record(employee_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    if request.method == 'POST':
        company = request.form['company']
        position = request.form['position']
        start_date = request.form['start_date']
        end_date = request.form['end_date']
        salary = request.form['salary']
        rating = request.form['rating']
        notes = request.form['notes']
        
        conn = sqlite3.connect('employee_management.db')
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO work_records (employee_id, company, position, start_date, end_date, salary, rating, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (employee_id, company, position, start_date, end_date, salary, rating, notes))
        conn.commit()
        conn.close()
        
        flash('Work record added successfully!', 'success')
        return redirect(url_for('view_employees'))
    
    conn = sqlite3.connect('employee_management.db')
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM employees WHERE id = ?", (employee_id,))
    employee = cursor.fetchone()
    conn.close()
    
    return render_template('add_work_record.html', employee=employee)

# Template creation
templates = {
    'base.html': '''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Employee Management System</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/js/bootstrap.bundle.min.js"></script>
    <script src="https://code.jquery.com/jquery-3.6.0.min.js"></script>
    <style>
        .rating-good { color: green; font-weight: bold; }
        .rating-average { color: orange; font-weight: bold; }
        .rating-bad { color: red; font-weight: bold; }
    </style>
</head>
<body>
    <nav class="navbar navbar-expand-lg navbar-dark bg-dark">
        <div class="container">
            <a class="navbar-brand" href="{{ url_for('dashboard') }}">Employee Management</a>
            {% if session.user_id %}
            <div class="navbar-nav ms-auto">
                <span class="navbar-text me-3">Welcome, {{ session.username }}</span>
                <a class="nav-link" href="{{ url_for('logout') }}">Logout</a>
            </div>
            {% endif %}
        </div>
    </nav>

    <div class="container mt-4">
        {% with messages = get_flashed_messages(with_categories=true) %}
            {% if messages %}
                {% for category, message in messages %}
                    <div class="alert alert-{{ 'danger' if category == 'error' else category }} alert-dismissible fade show">
                        {{ message }}
                        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
                    </div>
                {% endfor %}
            {% endif %}
        {% endwith %}

        {% block content %}{% endblock %}
    </div>
</body>
</html>
    ''',
    
    'login.html': '''
{% extends "base.html" %}

{% block content %}
<div class="row justify-content-center">
    <div class="col-md-6">
        <div class="card">
            <div class="card-header">
                <h3>Login</h3>
            </div>
            <div class="card-body">
                <form method="POST">
                    <div class="mb-3">
                        <label for="username" class="form-label">Username</label>
                        <input type="text" class="form-control" id="username" name="username" required>
                    </div>
                    <div class="mb-3">
                        <label for="password" class="form-label">Password</label>
                        <input type="password" class="form-control" id="password" name="password" required>
                    </div>
                    <button type="submit" class="btn btn-primary">Login</button>
                </form>
                <div class="mt-3">
                    <small class="text-muted">Default credentials: admin / admin123</small>
                </div>
            </div>
        </div>
    </div>
</div>
{% endblock %}
    ''',
    
    'dashboard.html': '''
{% extends "base.html" %}

{% block content %}
<div class="row">
    <div class="col-md-12">
        <h1>Dashboard</h1>
        <div class="row mt-4">
            <div class="col-md-4">
                <div class="card bg-primary text-white">
                    <div class="card-body">
                        <h5>Total Employees</h5>
                        <h2>{{ total_employees }}</h2>
                    </div>
                </div>
            </div>
            <div class="col-md-4">
                <div class="card bg-success text-white">
                    <div class="card-body">
                        <h5>Total Vendors</h5>
                        <h2>{{ total_vendors }}</h2>
                    </div>
                </div>
            </div>
            <div class="col-md-4">
                <div class="card bg-info text-white">
                    <div class="card-body">
                        <h5>Work Records</h5>
                        <h2>{{ total_records }}</h2>
                    </div>
                </div>
            </div>
        </div>
        
        <div class="row mt-4">
            <div class="col-md-6">
                <div class="card">
                    <div class="card-header">
                        <h5>Employee Management</h5>
                    </div>
                    <div class="card-body">
                        <a href="{{ url_for('add_employee') }}" class="btn btn-primary mb-2">Add Employee</a>
                        <a href="{{ url_for('view_employees') }}" class="btn btn-info">View Employees</a>
                    </div>
                </div>
            </div>
            <div class="col-md-6">
                <div class="card">
                    <div class="card-header">
                        <h5>Vendor Management</h5>
                    </div>
                    <div class="card-body">
                        <a href="{{ url_for('add_vendor') }}" class="btn btn-success mb-2">Add Vendor</a>
                        <a href="{{ url_for('view_vendors') }}" class="btn btn-warning">View Vendors</a>
                    </div>
                </div>
            </div>
        </div>
    </div>
</div>
{% endblock %}
    ''',
    
    'add_employee.html': '''
{% extends "base.html" %}

{% block content %}
<div class="row">
    <div class="col-md-8">
        <div class="card">
            <div class="card-header">
                <h3>Add Employee</h3>
            </div>
            <div class="card-body">
                <form method="POST">
                    <div class="mb-3">
                        <label for="aadhar_number" class="form-label">Aadhar Number</label>
                        <input type="text" class="form-control" id="aadhar_number" name="aadhar_number" required>
                        <button type="button" class="btn btn-sm btn-outline-primary mt-2" id="checkEmployee">Check Employee</button>
                    </div>
                    <div class="mb-3">
                        <label for="name" class="form-label">Name</label>
                        <input type="text" class="form-control" id="name" name="name" required>
                    </div>
                    <div class="mb-3">
                        <label for="email" class="form-label">Email</label>
                        <input type="email" class="form-control" id="email" name="email">
                    </div>
                    <div class="mb-3">
                        <label for="phone" class="form-label">Phone</label>
                        <input type="text" class="form-control" id="phone" name="phone">
                    </div>
                    <div class="mb-3">
                        <label for="position" class="form-label">Position</label>
                        <input type="text" class="form-control" id="position" name="position">
                    </div>
                    <div class="mb-3">
                        <label for="vendor_id" class="form-label">Vendor</label>
                        <select class="form-control" id="vendor_id" name="vendor_id">
                            <option value="">Select Vendor (Optional)</option>
                            {% for vendor in vendors %}
                                <option value="{{ vendor[0] }}">{{ vendor[1] }}</option>
                            {% endfor %}
                        </select>
                    </div>
                    <div class="mb-3">
                        <label for="rating" class="form-label">Rating</label>
                        <select class="form-control" id="rating" name="rating" required>
                            <option value="good">Good (Green)</option>
                            <option value="average">Average (Orange)</option>
                            <option value="bad">Bad (Red)</option>
                        </select>
                    </div>
                    <button type="submit" class="btn btn-primary">Add Employee</button>
                    <a href="{{ url_for('dashboard') }}" class="btn btn-secondary">Back to Dashboard</a>
                </form>
            </div>
        </div>
    </div>
    <div class="col-md-4">
        <div id="employeeInfo" class="card" style="display: none;">
            <div class="card-header">
                <h5>Employee Information</h5>
            </div>
            <div class="card-body" id="employeeDetails">
            </div>
        </div>
    </div>
</div>

<script>
$('#checkEmployee').click(function() {
    var aadharNumber = $('#aadhar_number').val();
    if (aadharNumber) {
        $.get('/check_employee/' + aadharNumber, function(data) {
            if (data.exists) {
                var html = '<h6>Employee Found!</h6>';
                html += '<p><strong>Name:</strong> ' + data.employee.name + '</p>';
                html += '<p><strong>Email:</strong> ' + data.employee.email + '</p>';
                html += '<p><strong>Phone:</strong> ' + data.employee.phone + '</p>';
                html += '<p><strong>Position:</strong> ' + data.employee.position + '</p>';
                html += '<p><strong>Vendor:</strong> ' + data.employee.vendor_name + '</p>';
                html += '<p><strong>Rating:</strong> <span class="rating-' + data.employee.rating + '">' + data.employee.rating.toUpperCase() + '</span></p>';
                
                if (data.work_records.length > 0) {
                    html += '<h6>Previous Work Records:</h6>';
                    data.work_records.forEach(function(record) {
                        html += '<div class="border p-2 mb-2">';
                        html += '<p><strong>Company:</strong> ' + record.company + '</p>';
                        html += '<p><strong>Position:</strong> ' + record.position + '</p>';
                        html += '<p><strong>Duration:</strong> ' + record.start_date + ' to ' + (record.end_date || 'Present') + '</p>';
                        html += '<p><strong>Salary:</strong> Rs.' + record.salary + '</p>';
                        html += '<p><strong>Rating:</strong> <span class="rating-' + record.rating + '">' + record.rating.toUpperCase() + '</span></p>';
                        if (record.notes) {
                            html += '<p><strong>Notes:</strong> ' + record.notes + '</p>';
                        }
                        html += '</div>';
                    });
                }
                
                $('#employeeDetails').html(html);
                $('#employeeInfo').show();
            } else {
                $('#employeeDetails').html('<p class="text-muted">Employee not found in database.</p>');
                $('#employeeInfo').show();
            }
        });
    }
});
</script>
{% endblock %}
    ''',
    
    'view_employees.html': '''
{% extends "base.html" %}

{% block content %}
<div class="row">
    <div class="col-md-12">
        <div class="card">
            <div class="card-header">
                <h3>View Employees</h3>
            </div>
            <div class="card-body">
                <div class="table-responsive">
                    <table class="table table-striped">
                        <thead>
                            <tr>
                                <th>Aadhar Number</th>
                                <th>Name</th>
                                <th>Email</th>
                                <th>Phone</th>
                                <th>Position</th>
                                <th>Vendor</th>
                                <th>Rating</th>
                                <th>Actions</th>
                            </tr>
                        </thead>
                        <tbody>
                            {% for employee in employees %}
                            <tr>
                                <td>{{ employee[1] }}</td>
                                <td>{{ employee[2] }}</td>
                                <td>{{ employee[3] }}</td>
                                <td>{{ employee[4] }}</td>
                                <td>{{ employee[5] }}</td>
                                <td>{{ employee[8] or 'No vendor' }}</td>
                                <td>
                                    <span class="badge bg-{{ get_rating_color(employee[6]) }}">
                                        {{ get_rating_display(employee[6]) }}
                                    </span>
                                </td>
                                <td>
                                    <a href="{{ url_for('add_work_record', employee_id=employee[0]) }}" class="btn btn-sm btn-primary">Add Work Record</a>
                                </td>
                            </tr>
                            {% endfor %}
                        </tbody>
                    </table>
                </div>
                <a href="{{ url_for('dashboard') }}" class="btn btn-secondary">Back to Dashboard</a>
            </div>
        </div>
    </div>
</div>
{% endblock %}
    ''',
    
    'add_vendor.html': '''
{% extends "base.html" %}

{% block content %}
<div class="row justify-content-center">
    <div class="col-md-6">
        <div class="card">
            <div class="card-header">
                <h3>Add Vendor</h3>
            </div>
            <div class="card-body">
                <form method="POST">
                    <div class="mb-3">
                        <label for="name" class="form-label">Name</label>
                        <input type="text" class="form-control" id="name" name="name" required>
                    </div>
                    <div class="mb-3">
                        <label for="email" class="form-label">Email</label>
                        <input type="email" class="form-control" id="email" name="email">
                    </div>
                    <div class="mb-3">
                        <label for="phone" class="form-label">Phone</label>
                        <input type="text" class="form-control" id="phone" name="phone">
                    </div>
                    <div class="mb-3">
                        <label for="company" class="form-label">Company</label>
                        <input type="text" class="form-control" id="company" name="company">
                    </div>
                    <div class="mb-3">
                        <label for="rating" class="form-label">Rating</label>
                        <select class="form-control" id="rating" name="rating" required>
                            <option value="good">Good (Green)</option>
                            <option value="average">Average (Orange)</option>
                            <option value="bad">Bad (Red)</option>
                        </select>
                    </div>
                    <button type="submit" class="btn btn-primary">Add Vendor</button>
                    <a href="{{ url_for('dashboard') }}" class="btn btn-secondary">Back to Dashboard</a>
                </form>
            </div>
        </div>
    </div>
</div>
{% endblock %}
    ''',
    
    'view_vendors.html': '''
{% extends "base.html" %}

{% block content %}
<div class="row">
    <div class="col-md-12">
        <div class="card">
            <div class="card-header">
                <h3>View Vendors</h3>
            </div>
            <div class="card-body">
                <div class="table-responsive">
                    <table class="table table-striped">
                        <thead>
                            <tr>
                                <th>Name</th>
                                <th>Email</th>
                                <th>Phone</th>
                                <th>Company</th>
                                <th>Rating</th>
                                <th>Actions</th>
                            </tr>
                        </thead>
                        <tbody>
                            {% for vendor in vendors %}
                            <tr>
                                <td>{{ vendor[1] }}</td>
                                <td>{{ vendor[2] }}</td>
                                <td>{{ vendor[3] }}</td>
                                <td>{{ vendor[4] }}</td>
                                <td>
                                    <span class="badge bg-{{ get_rating_color(vendor[5]) }}">
                                        {{ get_rating_display(vendor[5]) }}
                                    </span>
                                </td>
                                <td>
                                    <a href="{{ url_for('vendor_employees', vendor_id=vendor[0]) }}" class="btn btn-sm btn-info">View Employees</a>
                                </td>
                            </tr>
                            {% endfor %}
                        </tbody>
                    </table>
                </div>
                <a href="{{ url_for('dashboard') }}" class="btn btn-secondary">Back to Dashboard</a>
            </div>
        </div>
    </div>
</div>
{% endblock %}
    ''',
    
    'vendor_employees.html': '''
{% extends "base.html" %}

{% block content %}
<div class="row">
    <div class="col-md-12">
        <div class="card">
            <div class="card-header">
                <h3>Employees from {{ vendor[1] }}</h3>
                <p class="mb-0">Rating: <span class="badge bg-{{ get_rating_color(vendor[5]) }}">{{ get_rating_display(vendor[5]) }}</span></p>
            </div>
            <div class="card-body">
                {% if employees %}
                <div class="table-responsive">
                    <table class="table table-striped">
                        <thead>
                            <tr>
                                <th>Aadhar Number</th>
                                <th>Name</th>
                                <th>Email</th>
                                <th>Phone</th>
                                <th>Position</th>
                                <th>Rating</th>
                                <th>Actions</th>
                            </tr>
                        </thead>
                        <tbody>
                            {% for employee in employees %}
                            <tr>
                                <td>{{ employee[1] }}</td>
                                <td>{{ employee[2] }}</td>
                                <td>{{ employee[3] }}</td>
                                <td>{{ employee[4] }}</td>
                                <td>{{ employee[5] }}</td>
                                <td>
                                    <span class="badge bg-{{ get_rating_color(employee[6]) }}">
                                        {{ get_rating_display(employee[6]) }}
                                    </span>
                                </td>
                                <td>
                                    <a href="{{ url_for('add_work_record', employee_id=employee[0]) }}" class="btn btn-sm btn-primary">Add Work Record</a>
                                </td>
                            </tr>
                            {% endfor %}
                        </tbody>
                    </table>
                </div>
                {% else %}
                <p class="text-muted">No employees found for this vendor.</p>
                {% endif %}
                <a href="{{ url_for('view_vendors') }}" class="btn btn-secondary">Back to Vendors</a>
            </div>
        </div>
    </div>
</div>
{% endblock %}
    ''',
    
    'add_work_record.html': '''
{% extends "base.html" %}

{% block content %}
<div class="row justify-content-center">
    <div class="col-md-6">
        <div class="card">
            <div class="card-header">
                <h3>Add Work Record for {{ employee[2] }}</h3>
            </div>
            <div class="card-body">
                <form method="POST">
                    <div class="mb-3">
                        <label for="company" class="form-label">Company</label>
                        <input type="text" class="form-control" id="company" name="company" required>
                    </div>
                    <div class="mb-3">
                        <label for="position" class="form-label">Position</label>
                        <input type="text" class="form-control" id="position" name="position" required>
                    </div>
                    <div class="mb-3">
                        <label for="start_date" class="form-label">Start Date</label>
                        <input type="date" class="form-control" id="start_date" name="start_date" required>
                    </div>
                    <div class="mb-3">
                        <label for="end_date" class="form-label">End Date</label>
                        <input type="date" class="form-control" id="end_date" name="end_date">
                        <small class="form-text text-muted">Leave empty if currently working</small>
                    </div>
                    <div class="mb-3">
                        <label for="salary" class="form-label">Salary</label>
                        <input type="number" step="0.01" class="form-control" id="salary" name="salary">
                    </div>
                    <div class="mb-3">
                        <label for="rating" class="form-label">Performance Rating</label>
                        <select class="form-control" id="rating" name="rating" required>
                            <option value="good">Good (Green)</option>
                            <option value="average">Average (Orange)</option>
                            <option value="bad">Bad (Red)</option>
                        </select>
                    </div>
                    <div class="mb-3">
                        <label for="notes" class="form-label">Notes</label>
                        <textarea class="form-control" id="notes" name="notes" rows="3"></textarea>
                    </div>
                    <button type="submit" class="btn btn-primary">Add Work Record</button>
                    <a href="{{ url_for('view_employees') }}" class="btn btn-secondary">Back to Employees</a>
                </form>
            </div>
        </div>
    </div>
</div>
{% endblock %}
    '''
}

# Create templates directory and files
import os
os.makedirs('templates', exist_ok=True)

for filename, content in templates.items():
    with open(f'templates/{filename}', 'w', encoding='utf-8') as f:
        f.write(content)

if __name__ == '__main__':
    init_db()
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)
else:
    # When running under WSGI (like Gunicorn on Render)
    init_db()
