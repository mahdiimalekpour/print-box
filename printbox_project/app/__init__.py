from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from config import Config

db = SQLAlchemy()
login_manager = LoginManager()

login_manager.login_view = "main.admin_login"
login_manager.login_message = "برای دسترسی به پنل مدیریت، ابتدا وارد شوید."
login_manager.login_message_category = "warning"


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    db.init_app(app)
    login_manager.init_app(app)

    with app.app_context():
        from app import models
        from app.routes import main

        app.register_blueprint(main)

    return app