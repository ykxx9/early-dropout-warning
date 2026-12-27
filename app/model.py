import csv
import os

from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, recall_score, roc_auc_score
from sklearn.model_selection import train_test_split

HISTORY_CSV = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'history.csv')


# Train on past students (synthetic data, see make_data.py)
def train_model():
    with open(HISTORY_CSV, newline='', encoding='utf-8') as f:
        rows = list(csv.DictReader(f))
    X = [[float(r['attendance_rate']), float(r['avg_score']), float(r['score_trend'])] for r in rows]
    y = [int(r['dropped_out']) for r in rows]

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.25, random_state=42, stratify=y)
    model = LogisticRegression(class_weight='balanced')
    model.fit(X_train, y_train)

    pred = model.predict(X_test)
    metrics = {
        'accuracy': accuracy_score(y_test, pred),
        'recall': recall_score(y_test, pred),
        'roc_auc': roc_auc_score(y_test, model.predict_proba(X_test)[:, 1]),
        'dropout_rate': sum(y) / len(y),
    }
    return model, metrics


MODEL, METRICS = train_model()
