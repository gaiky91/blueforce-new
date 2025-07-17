from flask import Flask, render_template_string, request, redirect, url_for, flash, session
import sqlite3
import hashlib
from datetime import datetime
import os

app = Flask(__name__)
app.secret_key = 'your-secret-key-change-this'

# Database setup
def init_db():
    conn = sqlite3.connect('employees.db')
    cursor = conn.cursor()
    
    # Users table for login
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    ''')
    
    # Employees table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS employees (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            aadhar TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            email TEXT,
            phone TEXT,
            department TEXT,
            position TEXT,
            hire_date TEXT,
            salary REAL,
            status TEXT DEFAULT 'Active'
        )
    ''')
    
    # Work records table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS work_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            employee_id INTEGER,
            company_name TEXT,
            job_title TEXT,
            start_date TEXT,
            end_date TEXT,
            salary REAL,
            description TEXT,
            performance_rating INTEGER,
            remarks TEXT,
            created_at TEXT,
            FOREIGN KEY (employee_id) REFERENCES employees (id)
        )
    ''')
    
    # Create default admin user
    cursor.execute("SELECT * FROM users WHERE username = 'admin'")
    if not cursor.fetchone():
        password_hash = hashlib.sha256('admin123'.encode()).hexdigest()
        cursor.execute("INSERT INTO users (username, password) VALUES (?, ?)", ('admin', password_hash))
    
    conn.commit()
    conn.close()

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

# HTML Templates
LOGIN_TEMPLATE = '''
<!DOCTYPE html>
<html>
<head>
    <title>Employee Management System - Login</title>
    <style>
        body { font-family: Arial, sans-serif; background-color: #f4f4f4; margin: 0; padding: 40px; }
        .container { max-width: 400px; margin: 0 auto; background: white; padding: 30px; border-radius: 10px; box-shadow: 0 0 10px rgba(0,0,0,0.1); }
        h2 { text-align: center; color: #333; margin-bottom: 30px; }
        .form-group { margin-bottom: 20px; }
        label { display: block; margin-bottom: 5px; font-weight: bold; color: #555; }
        input[type="text"], input[type="password"] { width: 100%; padding: 10px; border: 1px solid #ddd; border-radius: 5px; font-size: 16px; }
        button { width: 100%; padding: 12px; background-color: #007bff; color: white; border: none; border-radius: 5px; font-size: 16px; cursor: pointer; }
        button:hover { background-color: #0056b3; }
        .flash-message { padding: 10px; margin-bottom: 20px; border-radius: 5px; }
        .flash-error { background-color: #f8d7da; color: #721c24; border: 1px solid #f5c6cb; }
        .info { margin-top: 20px; padding: 15px; background-color: #d1ecf1; border-radius: 5px; font-size: 14px; }
    </style>
</head>
<body>
    <div class="container">
        <h2>Employee Management System</h2>
        {% with messages = get_flashed_messages() %}
            {% if messages %}
                {% for message in messages %}
                    <div class="flash-message flash-error">{{ message }}</div>
                {% endfor %}
            {% endif %}
        {% endwith %}
        
        <form method="POST">
            <div class="form-group">
                <label for="username">Username:</label>
                <input type="text" id="username" name="username" required>
            </div>
            
            <div class="form-group">
                <label for="password">Password:</label>
                <input type="password" id="password" name="password" required>
            </div>
            
            <button type="submit">Login</button>
        </form>
        
        <div class="info">
            <strong>Demo Login:</strong><br>
            Username: admin<br>
            Password: admin123
        </div>
    </div>
</body>
</html>
'''

DASHBOARD_TEMPLATE = '''
<!DOCTYPE html>
<html>
<head>
    <title>Employee Management Dashboard</title>
    <style>
        body { font-family: Arial, sans-serif; background-color: #f4f4f4; margin: 0; padding: 20px; }
        .header { background: white; padding: 20px; border-radius: 10px; box-shadow: 0 0 10px rgba(0,0,0,0.1); margin-bottom: 20px; display: flex; justify-content: space-between; align-items: center; }
        .container { max-width: 1200px; margin: 0 auto; }
        .card { background: white; padding: 30px; border-radius: 10px; box-shadow: 0 0 10px rgba(0,0,0,0.1); margin-bottom: 20px; }
        .options { display: grid; grid-template-columns: 1fr 1fr; gap: 20px; margin-top: 20px; }
        .option-card { background: #007bff; color: white; padding: 40px; border-radius: 10px; text-align: center; text-decoration: none; transition: background-color 0.3s; }
        .option-card:hover { background: #0056b3; text-decoration: none; color: white; }
        .option-card h3 { margin: 0 0 10px 0; }
        .option-card p { margin: 0; opacity: 0.9; }
        .logout-btn { background-color: #dc3545; color: white; padding: 10px 20px; border: none; border-radius: 5px; cursor: pointer; text-decoration: none; }
        .logout-btn:hover { background-color: #c82333; }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>Employee Management Dashboard</h1>
            <a href="{{ url_for('logout') }}" class="logout-btn">Logout</a>
        </div>
        
        <div class="card">
            <h2>Welcome to the Employee Management System</h2>
            <p>Choose an option below to manage your employees:</p>
            
            <div class="options">
                <a href="{{ url_for('add_employee') }}" class="option-card">
                    <h3>Add Employee</h3>
                    <p>Register a new employee or update existing records</p>
                </a>
                
                <a href="{{ url_for('view_employees') }}" class="option-card">
                    <h3>View Employees</h3>
                    <p>Browse all registered employees and their details</p>
                </a>
            </div>
        </div>
    </div>
</body>
</html>
'''

ADD_EMPLOYEE_TEMPLATE = '''
<!DOCTYPE html>
<html>
<head>
    <title>Add Employee</title>
    <style>
        body { font-family: Arial, sans-serif; background-color: #f4f4f4; margin: 0; padding: 20px; }
        .container { max-width: 800px; margin: 0 auto; }
        .header { background: white; padding: 20px; border-radius: 10px; box-shadow: 0 0 10px rgba(0,0,0,0.1); margin-bottom: 20px; display: flex; justify-content: space-between; align-items: center; }
        .card { background: white; padding: 30px; border-radius: 10px; box-shadow: 0 0 10px rgba(0,0,0,0.1); margin-bottom: 20px; }
        .form-group { margin-bottom: 20px; }
        label { display: block; margin-bottom: 5px; font-weight: bold; color: #555; }
        input[type="text"], input[type="email"], input[type="number"], input[type="date"], select, textarea { width: 100%; padding: 10px; border: 1px solid #ddd; border-radius: 5px; font-size: 16px; box-sizing: border-box; }
        textarea { height: 100px; resize: vertical; }
        .form-row { display: grid; grid-template-columns: 1fr 1fr; gap: 20px; }
        button { padding: 12px 30px; background-color: #007bff; color: white; border: none; border-radius: 5px; font-size: 16px; cursor: pointer; margin-right: 10px; }
        button:hover { background-color: #0056b3; }
        .btn-secondary { background-color: #6c757d; }
        .btn-secondary:hover { background-color: #5a6268; }
        .flash-message { padding: 10px; margin-bottom: 20px; border-radius: 5px; }
        .flash-error { background-color: #f8d7da; color: #721c24; border: 1px solid #f5c6cb; }
        .flash-success { background-color: #d4edda; color: #155724; border: 1px solid #c3e6cb; }
        .flash-info { background-color: #d1ecf1; color: #0c5460; border: 1px solid #bee5eb; }
        .employee-info { background-color: #f8f9fa; padding: 20px; border-radius: 5px; margin-bottom: 20px; }
        .work-records { margin-top: 20px; }
        .work-record { background-color: #f8f9fa; padding: 15px; border-radius: 5px; margin-bottom: 10px; border-left: 4px solid #007bff; }
        .back-btn { background-color: #6c757d; color: white; padding: 10px 20px; border: none; border-radius: 5px; cursor: pointer; text-decoration: none; }
        .back-btn:hover { background-color: #5a6268; text-decoration: none; color: white; }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>Add Employee</h1>
            <a href="{{ url_for('dashboard') }}" class="back-btn">Back to Dashboard</a>
        </div>
        
        {% with messages = get_flashed_messages(with_categories=true) %}
            {% if messages %}
                {% for category, message in messages %}
                    <div class="flash-message flash-{{ category }}">{{ message }}</div>
                {% endfor %}
            {% endif %}
        {% endwith %}
        
        <div class="card">
            <h2>Employee Registration</h2>
            <form method="POST">
                <div class="form-group">
                    <label for="aadhar">Aadhar Number:</label>
                    <input type="text" id="aadhar" name="aadhar" required pattern="[0-9]{12}" title="Please enter a valid 12-digit Aadhar number">
                    <small>Enter 12-digit Aadhar number to check existing records</small>
                </div>
                
                <button type="submit" name="action" value="check">Check Employee</button>
            </form>
        </div>
        
        {% if employee %}
        <div class="card">
            <h2>Existing Employee Found</h2>
            <div class="employee-info">
                <h3>{{ employee.name }}</h3>
                <p><strong>Aadhar:</strong> {{ employee.aadhar }}</p>
                <p><strong>Email:</strong> {{ employee.email }}</p>
                <p><strong>Phone:</strong> {{ employee.phone }}</p>
                <p><strong>Department:</strong> {{ employee.department }}</p>
                <p><strong>Position:</strong> {{ employee.position }}</p>
                <p><strong>Hire Date:</strong> {{ employee.hire_date }}</p>
                <p><strong>Salary:</strong> ₹{{ employee.salary }}</p>
                <p><strong>Status:</strong> {{ employee.status }}</p>
            </div>
            
            {% if work_records %}
            <div class="work-records">
                <h3>Previous Work Records</h3>
                {% for record in work_records %}
                <div class="work-record">
                    <h4>{{ record.job_title }} at {{ record.company_name }}</h4>
                    <p><strong>Duration:</strong> {{ record.start_date }} to {{ record.end_date or 'Present' }}</p>
                    <p><strong>Salary:</strong> ₹{{ record.salary }}</p>
                    <p><strong>Job Description:</strong> {{ record.description }}</p>
                    <p><strong>Performance Rating:</strong> {{ record.performance_rating }}/5</p>
                    <p><strong>Remarks:</strong> {{ record.remarks }}</p>
                    <p><strong>Record Created:</strong> {{ record.created_at }}</p>
                </div>
                {% endfor %}
            </div>
            {% else %}
            <p>No work records found for this employee.</p>
            {% endif %}
        </div>
        {% endif %}
        
        {% if show_form %}
        <div class="card">
            <h2>{{ 'Update Employee' if employee else 'New Employee Registration' }}</h2>
            <form method="POST">
                <input type="hidden" name="aadhar" value="{{ request.form.aadhar }}">
                
                <div class="form-row">
                    <div class="form-group">
                        <label for="name">Full Name:</label>
                        <input type="text" id="name" name="name" value="{{ employee.name if employee else '' }}" required>
                    </div>
                    
                    <div class="form-group">
                        <label for="email">Email:</label>
                        <input type="email" id="email" name="email" value="{{ employee.email if employee else '' }}">
                    </div>
                </div>
                
                <div class="form-row">
                    <div class="form-group">
                        <label for="phone">Phone:</label>
                        <input type="text" id="phone" name="phone" value="{{ employee.phone if employee else '' }}">
                    </div>
                    
                    <div class="form-group">
                        <label for="department">Department:</label>
                        <select id="department" name="department">
                            <option value="">Select Department</option>
                            <option value="IT" {{ 'selected' if employee and employee.department == 'IT' else '' }}>IT</option>
                            <option value="HR" {{ 'selected' if employee and employee.department == 'HR' else '' }}>HR</option>
                            <option value="Finance" {{ 'selected' if employee and employee.department == 'Finance' else '' }}>Finance</option>
                            <option value="Marketing" {{ 'selected' if employee and employee.department == 'Marketing' else '' }}>Marketing</option>
                            <option value="Operations" {{ 'selected' if employee and employee.department == 'Operations' else '' }}>Operations</option>
                        </select>
                    </div>
                </div>
                
                <div class="form-row">
                    <div class="form-group">
                        <label for="position">Position:</label>
                        <input type="text" id="position" name="position" value="{{ employee.position if employee else '' }}">
                    </div>
                    
                    <div class="form-group">
                        <label for="hire_date">Hire Date:</label>
                        <input type="date" id="hire_date" name="hire_date" value="{{ employee.hire_date if employee else '' }}">
                    </div>
                </div>
                
                <div class="form-row">
                    <div class="form-group">
                        <label for="salary">Salary:</label>
                        <input type="number" id="salary" name="salary" value="{{ employee.salary if employee else '' }}" step="0.01">
                    </div>
                    
                    <div class="form-group">
                        <label for="status">Status:</label>
                        <select id="status" name="status">
                            <option value="Active" {{ 'selected' if employee and employee.status == 'Active' else '' }}>Active</option>
                            <option value="Inactive" {{ 'selected' if employee and employee.status == 'Inactive' else '' }}>Inactive</option>
                            <option value="On Leave" {{ 'selected' if employee and employee.status == 'On Leave' else '' }}>On Leave</option>
                        </select>
                    </div>
                </div>
                
                <h3>Add Previous Work Record</h3>
                <div class="form-row">
                    <div class="form-group">
                        <label for="company_name">Company Name:</label>
                        <input type="text" id="company_name" name="company_name">
                    </div>
                    
                    <div class="form-group">
                        <label for="job_title">Job Title:</label>
                        <input type="text" id="job_title" name="job_title">
                    </div>
                </div>
                
                <div class="form-row">
                    <div class="form-group">
                        <label for="start_date">Start Date:</label>
                        <input type="date" id="start_date" name="start_date">
                    </div>
                    
                    <div class="form-group">
                        <label for="end_date">End Date:</label>
                        <input type="date" id="end_date" name="end_date">
                        <small>Leave blank if current job</small>
                    </div>
                </div>
                
                <div class="form-row">
                    <div class="form-group">
                        <label for="work_salary">Salary in Previous Job:</label>
                        <input type="number" id="work_salary" name="work_salary" step="0.01">
                    </div>
                    
                    <div class="form-group">
                        <label for="performance_rating">Performance Rating (1-5):</label>
                        <input type="number" id="performance_rating" name="performance_rating" min="1" max="5">
                    </div>
                </div>
                
                <div class="form-group">
                    <label for="description">Job Description:</label>
                    <textarea id="description" name="description" placeholder="Describe the role, responsibilities, and achievements..."></textarea>
                </div>
                
                <div class="form-group">
                    <label for="remarks">Remarks:</label>
                    <textarea id="remarks" name="remarks" placeholder="Any additional remarks about performance, reason for leaving, etc..."></textarea>
                </div>
                
                <button type="submit" name="action" value="save">{{ 'Update Employee' if employee else 'Save Employee' }}</button>
                <button type="button" class="btn-secondary" onclick="window.location.href='{{ url_for('dashboard') }}'">Cancel</button>
            </form>
        </div>
        {% endif %}
    </div>
</body>
</html>
'''

VIEW_EMPLOYEES_TEMPLATE = '''
<!DOCTYPE html>
<html>
<head>
    <title>View Employees</title>
    <style>
        body { font-family: Arial, sans-serif; background-color: #f4f4f4; margin: 0; padding: 20px; }
        .container { max-width: 1200px; margin: 0 auto; }
        .header { background: white; padding: 20px; border-radius: 10px; box-shadow: 0 0 10px rgba(0,0,0,0.1); margin-bottom: 20px; display: flex; justify-content: space-between; align-items: center; }
        .card { background: white; padding: 30px; border-radius: 10px; box-shadow: 0 0 10px rgba(0,0,0,0.1); margin-bottom: 20px; }
        .back-btn { background-color: #6c757d; color: white; padding: 10px 20px; border: none; border-radius: 5px; cursor: pointer; text-decoration: none; }
        .back-btn:hover { background-color: #5a6268; text-decoration: none; color: white; }
        .search-bar { margin-bottom: 20px; }
        .search-bar input { width: 100%; padding: 10px; border: 1px solid #ddd; border-radius: 5px; font-size: 16px; box-sizing: border-box; }
        .employee-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 20px; }
        .employee-card { background: #f8f9fa; padding: 20px; border-radius: 8px; border-left: 4px solid #007bff; }
        .employee-card h3 { margin: 0 0 10px 0; color: #333; }
        .employee-card p { margin: 5px 0; color: #666; }
        .status-active { color: #28a745; font-weight: bold; }
        .status-inactive { color: #dc3545; font-weight: bold; }
        .status-on-leave { color: #ffc107; font-weight: bold; }
        .no-employees { text-align: center; color: #666; padding: 40px; }
        .stats { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 20px; margin-bottom: 20px; }
        .stat-card { background: #007bff; color: white; padding: 20px; border-radius: 8px; text-align: center; }
        .stat-card h3 { margin: 0 0 10px 0; font-size: 2em; }
        .stat-card p { margin: 0; }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>Employee Directory</h1>
            <a href="{{ url_for('dashboard') }}" class="back-btn">Back to Dashboard</a>
        </div>
        
        <div class="card">
            <div class="stats">
                <div class="stat-card">
                    <h3>{{ employees|length }}</h3>
                    <p>Total Employees</p>
                </div>
                <div class="stat-card">
                    <h3>{{ employees|selectattr('status', 'equalto', 'Active')|list|length }}</h3>
                    <p>Active Employees</p>
                </div>
                <div class="stat-card">
                    <h3>{{ departments|length }}</h3>
                    <p>Departments</p>
                </div>
            </div>
            
            <div class="search-bar">
                <input type="text" id="searchInput" placeholder="Search employees by name, department, or Aadhar..." onkeyup="searchEmployees()">
            </div>
            
            {% if employees %}
            <div class="employee-grid" id="employeeGrid">
                {% for employee in employees %}
                <div class="employee-card" data-search="{{ (employee.name + ' ' + employee.department + ' ' + employee.aadhar + ' ' + employee.position)|lower }}">
                    <h3>{{ employee.name }}</h3>
                    <p><strong>Aadhar:</strong> {{ employee.aadhar }}</p>
                    <p><strong>Department:</strong> {{ employee.department }}</p>
                    <p><strong>Position:</strong> {{ employee.position }}</p>
                    <p><strong>Email:</strong> {{ employee.email }}</p>
                    <p><strong>Phone:</strong> {{ employee.phone }}</p>
                    <p><strong>Hire Date:</strong> {{ employee.hire_date }}</p>
                    <p><strong>Salary:</strong> ₹{{ employee.salary }}</p>
                    <p><strong>Status:</strong> 
                        <span class="status-{{ employee.status|lower|replace(' ', '-') }}">{{ employee.status }}</span>
                    </p>
                </div>
                {% endfor %}
            </div>
            {% else %}
            <div class="no-employees">
                <h3>No employees found</h3>
                <p>Start by adding your first employee!</p>
            </div>
            {% endif %}
        </div>
    </div>
    
    <script>
        function searchEmployees() {
            const searchInput = document.getElementById('searchInput');
            const filter = searchInput.value.toLowerCase();
            const employeeCards = document.querySelectorAll('.employee-card');
            
            employeeCards.forEach(card => {
                const searchText = card.getAttribute('data-search');
                if (searchText.includes(filter)) {
                    card.style.display = 'block';
                } else {
                    card.style.display = 'none';
                }
            });
        }
    </script>
</body>
</html>
'''

@app.route('/')
def login():
    return render_template_string(LOGIN_TEMPLATE)

@app.route('/', methods=['POST'])
def login_post():
    username = request.form['username']
    password = request.form['password']
    
    conn = sqlite3.connect('employees.db')
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE username = ? AND password = ?", 
                   (username, hash_password(password)))
    user = cursor.fetchone()
    conn.close()
    
    if user:
        session['user_id'] = user[0]
        session['username'] = user[1]
        return redirect(url_for('dashboard'))
    else:
        flash('Invalid username or password')
        return render_template_string(LOGIN_TEMPLATE)

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    return render_template_string(DASHBOARD_TEMPLATE)

@app.route('/add_employee', methods=['GET', 'POST'])
def add_employee():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    employee = None
    work_records = []
    show_form = False
    
    if request.method == 'POST':
        action = request.form.get('action')
        aadhar = request.form.get('aadhar')
        
        if action == 'check':
            # Check if employee exists
            conn = sqlite3.connect('employees.db')
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            cursor.execute("SELECT * FROM employees WHERE aadhar = ?", (aadhar,))
            employee = cursor.fetchone()
            
            if employee:
                # Fetch work records
                cursor.execute("SELECT * FROM work_records WHERE employee_id = ? ORDER BY created_at DESC", (employee['id'],))
                work_records = cursor.fetchall()
                flash('Employee found in database!', 'info')
            else:
                flash('Employee not found. You can register them below.', 'info')
            
            show_form = True
            conn.close()
            
        elif action == 'save':
            # Save employee data
            conn = sqlite3.connect('employees.db')
            cursor = conn.cursor()
            
            try:
                # Check if employee exists
                cursor.execute("SELECT id FROM employees WHERE aadhar = ?", (aadhar,))
                existing_employee = cursor.fetchone()
                
                if existing_employee:
                    # Update existing employee
                    cursor.execute("""
                        UPDATE employees SET name = ?, email = ?, phone = ?, department = ?, 
                        position = ?, hire_date = ?, salary = ?, status = ?
                        WHERE aadhar = ?
                    """, (
                        request.form['name'], request.form['email'], request.form['phone'],
                        request.form['department'], request.form['position'], request.form['hire_date'],
                        request.form['salary'], request.form['status'], aadhar
                    ))
                    employee_id = existing_employee[0]
                    flash('Employee updated successfully!', 'success')
                else:
                    # Insert new employee
                    cursor.execute("""
                        INSERT INTO employees (aadhar, name, email, phone, department, position, hire_date, salary, status)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        aadhar, request.form['name'], request.form['email'], request.form['phone'],
                        request.form['department'], request.form['position'], request.form['hire_date'],
                        request.form['salary'], request.form['status']
                    ))
                    employee_id = cursor.lastrowid
                    flash('Employee added successfully!', 'success')
                
                # Add work record if provided
                if request.form.get('company_name'):
                    cursor.execute("""
                        INSERT INTO work_records (employee_id, company_name, job_title, start_date, end_date, 
                        salary, description, performance_rating, remarks, created_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        employee_id, request.form['company_name'], request.form['job_title'],
                        request.form['start_date'], request.form['end_date'], request.form['work_salary'],
                        request.form['description'], request.form['performance_rating'], 
                        request.form['remarks'], datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                    ))
                
                conn.commit()
                
            except Exception as e:
                flash(f'Error: {str(e)}', 'error')
            
            conn.close()
    
    return render_template_string(ADD_EMPLOYEE_TEMPLATE, 
                                employee=employee, 
                                work_records=work_records, 
                                show_form=show_form)

@app.route('/view_employees')
def view_employees():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    conn = sqlite3.connect('employees.db')
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM employees ORDER BY name")
    employees = cursor.fetchall()
    
    cursor.execute("SELECT DISTINCT department FROM employees WHERE department IS NOT NULL AND department != ''")
    departments = cursor.fetchall()
    
    conn.close()
    
    return render_template_string(VIEW_EMPLOYEES_TEMPLATE, 
                                employees=employees, 
                                departments=departments)

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

if __name__ == '__main__':
    init_db()
    app.run(debug=True)
else:
    # For production deployment
    init_db()