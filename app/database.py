import os
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash

db = SQLAlchemy()


class User(db.Model):
    __tablename__ = 'admins'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True, nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)


def create_demo_admin():
    if not User.query.filter_by(email='admin@edw.local').first():
        db.session.add(User(username='admin', email='admin@edw.local',
                            password=generate_password_hash(os.getenv('ADMIN_PASSWORD', 'admin123'))))
        db.session.commit()
