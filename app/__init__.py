import os
from flask import Flask, redirect, url_for


def create_app():
    app = Flask(__name__, template_folder='templates', static_folder='../static')
    app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'edw-dev-secret-key')

    with app.app_context():
        from . import routes_admin
        routes_admin.init_auth_db()
        app.register_blueprint(routes_admin.admin_bp)

    @app.route('/')
    def index():
        return redirect(url_for('admin.login'))

    return app
