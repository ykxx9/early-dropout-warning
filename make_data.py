"""Creates the sample data for this demo. All students and outcomes are made up.

    python make_data.py
"""
import csv
import math
import random

random.seed(42)


def clamp(value, low, high):
    return max(low, min(high, value))


# One made-up student: attendance and contest scores move together with a hidden "engagement"
def make_student():
    engagement = random.betavariate(4, 2)
    rate = clamp(random.gauss(0.35 + 0.6 * engagement, 0.09), 0.2, 1.0)
    drift = random.gauss(0, 5)
    base = 30 + 60 * engagement + random.gauss(0, 8)
    scores = [round(clamp(base + drift * week + random.gauss(0, 4), 0, 100)) for week in range(4)]
    return rate, scores


def features(rate, scores):
    return rate, sum(scores) / len(scores) / 100, (scores[-1] - scores[0]) / 100


def write_csv(path, header, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)


# Past students with a known outcome, used to train the model
history = []
for _ in range(600):
    rate, scores = make_student()
    r, avg, trend = features(rate, scores)
    z = -9 * (r - 0.65) - 5 * (avg - 0.55) - 4 * trend - 0.8
    dropped = int(random.random() < 1 / (1 + math.exp(-z)))
    history.append([round(r, 3), round(avg, 3), round(trend, 3), dropped])
write_csv("data/history.csv", ["attendance_rate", "avg_score", "score_trend", "dropped_out"], history)

# Current students shown on the dashboard
names = ["John Doe", "Jane Smith", "Peter Jones", "Asha Verma", "Ravi Kumar", "Meera Nair",
         "Arjun Singh", "Sara Khan", "Vikram Rao", "Neha Gupta", "Rohan Das", "Priya Iyer"]
students, attendance, contests = [], [], []
for sid, name in enumerate(names, start=1):
    rate, scores = make_student()
    students.append([sid, name, name.lower().replace(" ", ".") + "@example.com"])
    attendance.append([sid, round(rate * 120), 120])
    contests += [[sid, week, score] for week, score in enumerate(scores, start=1)]
write_csv("data/students.csv", ["student_id", "student_name", "email"], students)
write_csv("data/attendance.csv", ["student_id", "classes_attended", "total_classes"], attendance)
write_csv("data/contests.csv", ["student_id", "week", "score"], contests)
