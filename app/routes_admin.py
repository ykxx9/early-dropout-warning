import os
import sqlite3
from functools import wraps
from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from werkzeug.security import generate_password_hash, check_password_hash
from . import utils

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')

AUTH_DB = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'users.db')


def get_auth_db():
    conn = sqlite3.connect(AUTH_DB)
    conn.row_factory = sqlite3.Row
    return conn


def init_auth_db():
    conn = get_auth_db()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    """)
    if conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
        conn.execute(
            "INSERT INTO users(username, email, password) VALUES(?, ?, ?)",
            ("admin", "admin@edw.local", generate_password_hash(os.getenv("ADMIN_PASSWORD", "admin"))),
        )
    conn.commit()
    conn.close()


def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('admin.login'))
        return fn(*args, **kwargs)
    return wrapper


@admin_bp.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        if not username or not email or not password:
            flash('All fields are required.', 'error')
            return redirect(url_for('admin.register'))
        conn = get_auth_db()
        existing = conn.execute(
            "SELECT id FROM users WHERE username = ? OR email = ?", (username, email)
        ).fetchone()
        if existing:
            conn.close()
            flash('Username or email already exists.', 'error')
            return redirect(url_for('admin.register'))
        conn.execute(
            "INSERT INTO users(username, email, password) VALUES(?, ?, ?)",
            (username, email, generate_password_hash(password)),
        )
        conn.commit()
        conn.close()
        flash('Registration successful. Please log in.', 'success')
        return redirect(url_for('admin.login'))
    return render_template('admin_register.html')


@admin_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        identifier = (request.form.get('username') or 'admin').strip()
        password = request.form.get('password', '')
        conn = get_auth_db()
        user = conn.execute(
            "SELECT * FROM users WHERE username = ? OR email = ?", (identifier, identifier)
        ).fetchone()
        conn.close()
        if user and check_password_hash(user['password'], password):
            session['user_id'] = user['id']
            session['username'] = user['username']
            return redirect(url_for('admin.dashboard'))
        flash('Invalid username or password', 'error')
    return render_template('admin_login.html')


@admin_bp.route('/logout')
def logout():
    session.clear()
    flash('Logged out.', 'info')
    return redirect(url_for('admin.login'))


@admin_bp.route('/dashboard')
@login_required
def dashboard():
    students = utils.get_students_rows()
    attendance_map = {r['student_id']: r for r in utils.get_attendance_rows()}
    policies = utils.get_policies_map()

    A_req = int(policies['A_req'])
    D_threshold = int(policies['D_threshold'])

    summary_data = []
    for student in students:
        sid = student['student_id']
        att = attendance_map[sid]
        total_classes = int(att['total_classes'])
        classes_attended = int(att['classes_attended'])

        is_eligible = utils.is_eligible_for_catchup(classes_attended, total_classes, A_req, D_threshold)
        credits = utils.get_total_credits(sid, policies)
        effective_attendance = classes_attended + credits
        pred = utils.predict_dropout_risk(sid, classes_attended, total_classes, A_req)

        summary_data.append({
            'id': sid,
            'name': student['student_name'],
            'attendance': f"{classes_attended}/{total_classes}",
            'eligibility': 'Eligible' if is_eligible else 'Not Eligible',
            'effective_attendance': effective_attendance,
            'risk_probability': f"{pred['risk_probability'] * 100:.1f}%",
            'risk_status': pred['status'],
        })
    return render_template('admin_dashboard.html', students=summary_data)


@admin_bp.route('/student/<int:student_id>')
@login_required
def student_profile(student_id):
    student_info = utils.get_student_details(student_id)
    policies = utils.get_policies_map()
    attendance_map = {r['student_id']: r for r in utils.get_attendance_rows()}

    a_req = int(policies['A_req'])
    att = attendance_map[student_id]

    prediction = utils.predict_dropout_risk(
        student_id, int(att['classes_attended']), int(att['total_classes']), a_req
    )
    student_info['prediction'] = prediction

    weekly_scores = student_info.get('weekly_scores', [])
    chart_labels = [f"Week {score['week']}" for score in weekly_scores]
    chart_data = [score['score'] for score in weekly_scores]

    return render_template(
        'student_profile.html',
        student=student_info,
        chart_labels=chart_labels,
        chart_data=chart_data,
    )


@admin_bp.route('/policy', methods=['GET', 'POST'])
@login_required
def policy_tab():
    if request.method == 'POST':
        updated = {}
        for key, val in request.form.items():
            updated[key] = val
        utils.save_policies(updated)
        flash('Policies updated successfully!', 'success')
        return redirect(url_for('admin.policy_tab'))
    policies_list = utils.get_policies_rows()
    return render_template('policy_tab.html', policies=policies_list)


@admin_bp.route('/emails')
@login_required
def emails_sent():
    students = utils.get_students_rows()
    attendance_map = {r['student_id']: r for r in utils.get_attendance_rows()}
    policies = utils.get_policies_map()
    a_req = int(policies['A_req'])
    at_risk_emails = []
    for s in students:
        att = attendance_map[s['student_id']]
        pred = utils.predict_dropout_risk(
            s['student_id'], int(att['classes_attended']), int(att['total_classes']), a_req
        )
        if pred['status'] in ('risk', 'warning'):
            at_risk_emails.append({
                'student_name': s['student_name'],
                'email': s['email'],
                'status': pred['status'],
                'message': pred['message'],
            })
    return render_template('emails_sent.html', emails=at_risk_emails)
