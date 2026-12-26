import csv
import math
import os

DATA_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data')


def _read_csv_rows(filename):
    path = os.path.join(DATA_PATH, filename)
    with open(path, 'r', newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def get_students_rows():
    rows = _read_csv_rows('students.csv')
    for r in rows:
        r['student_id'] = int(r['student_id'])
    return rows


def get_attendance_rows():
    rows = _read_csv_rows('attendance.csv')
    for r in rows:
        r['student_id'] = int(r['student_id'])
        r['classes_attended'] = int(r['classes_attended'])
        r['total_classes'] = int(r['total_classes'])
    return rows


def get_contests_rows():
    rows = _read_csv_rows('contests.csv')
    for r in rows:
        r['student_id'] = int(r['student_id'])
        r['score'] = float(r['score'])
    return rows


def get_policies_rows():
    return _read_csv_rows('policies.csv')


def get_policies_map():
    return {r['policy_name']: r['value'] for r in get_policies_rows()}


def save_policies(updated_map):
    rows = get_policies_rows()
    for r in rows:
        if r['policy_name'] in updated_map:
            r['value'] = updated_map[r['policy_name']]
    path = os.path.join(DATA_PATH, 'policies.csv')
    with open(path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=['policy_name', 'value'])
        writer.writeheader()
        writer.writerows(rows)


def is_eligible_for_catchup(classes_attended, total_classes, a_req, d_threshold):
    if total_classes == 0:
        return False
    remaining_classes = max(0, total_classes - (classes_attended + (total_classes - d_threshold)))
    projected_attendance = ((classes_attended + remaining_classes) / total_classes) * 100
    return projected_attendance < a_req


def get_total_credits(student_id, policies_map):
    contests = [c for c in get_contests_rows() if c['student_id'] == student_id]
    total_credits = 0
    c_max = int(policies_map['C_max'])
    for row in contests:
        score = row['score']
        if score >= 90:
            total_credits += int(policies_map['score_90'])
        elif score >= 80:
            total_credits += int(policies_map['score_80'])
        elif score >= 70:
            total_credits += int(policies_map['score_70'])
        elif score >= 60:
            total_credits += int(policies_map['score_60'])
    return min(total_credits, c_max)


def _train_dropout_logistic_model(a_req):
    """Train a lightweight logistic regression model on attendance + contest scores."""
    attendance_rows = get_attendance_rows()
    contests_rows = get_contests_rows()
    scores_by_student = {}
    for c in contests_rows:
        scores_by_student.setdefault(c['student_id'], []).append(c['score'])

    X, y = [], []
    for att in attendance_rows:
        tot = max(1, att['total_classes'])
        rate = att['classes_attended'] / tot
        scores = scores_by_student.get(att['student_id'], [])
        avg_score = (sum(scores) / len(scores)) / 100.0 if scores else 0.5
        trend = ((scores[-1] - scores[0]) / 100.0) if len(scores) >= 2 else 0.0
        X.append([1.0, rate, avg_score, trend])
        y.append(1.0 if (rate * 100.0) < a_req else 0.0)

    weights = [0.0, -4.0, -1.5, -0.5]
    lr = 0.2
    for _ in range(250):
        grad = [0.0] * 4
        for xi, yi in zip(X, y):
            z = sum(w * x for w, x in zip(weights, xi))
            z = max(-20.0, min(20.0, z))
            p = 1.0 / (1.0 + math.exp(-z))
            err = p - yi
            for j in range(4):
                grad[j] += err * xi[j]
        n = max(1, len(X))
        for j in range(4):
            weights[j] -= lr * (grad[j] / n)
    return weights, scores_by_student


def predict_dropout_risk(student_id, classes_attended, total_classes, a_req):
    """Predict dropout/attendance shortfall probability using trained logistic regression."""
    if total_classes == 0:
        return {"status": "info", "risk_probability": 0.0, "message": "No classes scheduled yet."}

    weights, scores_by_student = _train_dropout_logistic_model(a_req)
    rate = classes_attended / total_classes
    scores = scores_by_student.get(student_id, [])
    avg_score = (sum(scores) / len(scores)) / 100.0 if scores else 0.5
    trend = ((scores[-1] - scores[0]) / 100.0) if len(scores) >= 2 else 0.0

    z = sum(w * x for w, x in zip(weights, [1.0, rate, avg_score, trend]))
    z = max(-20.0, min(20.0, z))
    prob = 1.0 / (1.0 + math.exp(-z))
    rate_pct = rate * 100.0

    if prob >= 0.65 or rate_pct < a_req:
        return {
            "status": "risk",
            "risk_probability": round(prob, 4),
            "message": f"High risk ({prob * 100:.1f}% probability). Attendance is {rate_pct:.1f}% vs {a_req}% required.",
        }
    if prob >= 0.35 or rate_pct < a_req + 5:
        return {
            "status": "warning",
            "risk_probability": round(prob, 4),
            "message": f"On watch ({prob * 100:.1f}% risk probability). Attendance is {rate_pct:.1f}%.",
        }
    return {
        "status": "on_track",
        "risk_probability": round(prob, 4),
        "message": f"On track ({prob * 100:.1f}% risk probability). Attendance is {rate_pct:.1f}%.",
    }


def get_student_details(student_id):
    students = {r['student_id']: r for r in get_students_rows()}
    attendance_map = {r['student_id']: r for r in get_attendance_rows()}
    contests = [r for r in get_contests_rows() if r['student_id'] == student_id]
    policies = get_policies_map()

    student = students[student_id]
    att = attendance_map[student_id]
    a_req = int(policies['A_req'])
    d_threshold = int(policies['D_threshold'])

    eligibility = is_eligible_for_catchup(att['classes_attended'], att['total_classes'], a_req, d_threshold)
    credits = get_total_credits(student_id, policies)
    avg_perf = round(sum(c['score'] for c in contests) / len(contests), 2) if contests else 'N/A'

    return {
        'id': student['student_id'],
        'name': student['student_name'],
        'email': student['email'],
        'attendance_summary': f"{att['classes_attended']} / {att['total_classes']}",
        'catch_up_eligibility': 'Eligible' if eligibility else 'Not Eligible',
        'weekly_scores': contests,
        'awarded_credits': credits,
        'effective_attendance': att['classes_attended'] + credits,
        'performance_score': avg_perf,
    }
