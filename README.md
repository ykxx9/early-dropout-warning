# Early Dropout Warning

**Live demo:** https://early-dropout-warning.onrender.com

_Hosted on Render's free plan, so the first load can take about a minute._

A dashboard that helps a college notice students who are slipping: attendance, contest scores, catch-up credits and a dropout risk estimate.

## Demo login

| Role | Email | Password |
|---|---|---|
| Admin | `admin@edw.local` | `admin123` |

## Features

- Student dashboard with attendance, credits and risk
- Profile page with weekly contest score chart
- Attendance catch-up policy view
- List of students to contact
- Admin login with hashed password (no public sign-up)

## Built with

Python, Flask, Flask-SQLAlchemy, scikit-learn, Chart.js

## Run locally

```bash
git clone https://github.com/ykxx9/early-dropout-warning.git
cd early-dropout-warning
pip install -r requirements.txt
python run.py
```

Then open http://127.0.0.1:32000

## The model

Logistic Regression on attendance rate, average contest score and score trend.

**The training history is synthetic** (`make_data.py` generates it), so the numbers show that the pipeline works, not how well it would predict real dropouts.
On a held-out 25% of 600 made-up students: recall 91%, accuracy 75%, ROC AUC 0.88.

## Good to know

- All students are made up.
- The alerts page only drafts messages, no email is sent.
