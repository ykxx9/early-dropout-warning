import os
from flask import Flask, redirect, url_for
from .database import db, create_demo_admin


def create_app():
    app = Flask(__name__, template_folder='templates', static_folder='../static')
    app.config['SECRET_KEY'] = os.getenv('SECRET_KEY') or os.urandom(24)
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(os.path.dirname(app.root_path), 'users.db')
    app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
    db.init_app(app)

    from . import routes_admin
    app.register_blueprint(routes_admin.admin_bp)
    with app.app_context():
        db.create_all()
        create_demo_admin()

    @app.route('/')
    def index():
        return redirect(url_for('admin.login'))

    return app
