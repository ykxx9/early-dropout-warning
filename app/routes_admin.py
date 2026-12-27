import os
from functools import wraps
from flask import Blueprint, render_template, request, redirect, url_for, flash, session, abort
from werkzeug.security import check_password_hash
from . import utils
from .database import User

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')


def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('admin.login'))
        return fn(*args, **kwargs)
    return wrapper


# Admin accounts are not open for self sign-up, the demo admin is created on first run
@admin_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')

        user = User.query.filter_by(email=email).first()

        if user and check_password_hash(user.password, password):
            session.clear()
            session['user_id'] = user.id
            session['username'] = user.username
            return redirect(url_for('admin.dashboard'))

        flash('Invalid email or password.', 'error')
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
    if student_id not in {s['student_id'] for s in utils.get_students_rows()}:
        abort(404)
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


@admin_bp.route('/policy')
@login_required
def policy_tab():
    return render_template('policy_tab.html', policies=utils.get_policies_map())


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
