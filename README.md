# Early Dropout Warning — Attendance Catch-Up Web App

A Flask web application for monitoring student attendance, predicting dropout/shortfall risk, and managing attendance catch-up credits.

## Features
- Password-hashed user registration, login, and session-protected admin routes (`/admin/register`, `/admin/login`, `/admin/logout`) backed by SQLite (`users.db`)
- Logistic regression dropout-risk predictive model trained on student attendance and weekly contest score trends
- Student dashboard, per-student profile with Chart.js score history, configurable attendance policies, and at-risk alert list

## Tech Stack
- Python
- Flask & Werkzeug Security
- SQLite (auth) + CSV (`data/`)
- HTML / CSS / Chart.js

## How to Run
```bash
pip install -r requirements.txt
python run.py
```

Open `http://127.0.0.1:32000` in your browser (redirects to `/admin/login`). Register a new account at `/admin/register` or sign in with the seeded default `admin` account (`ADMIN_PASSWORD` env var, defaults to `admin`).
