import os

from flask import Flask, abort, flash, jsonify, redirect, render_template, request, url_for
from flask_login import LoginManager, current_user
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy
from flask_wtf.csrf import CSRFError, CSRFProtect
from werkzeug.exceptions import RequestEntityTooLarge
from werkzeug.middleware.proxy_fix import ProxyFix

from config import Config

db = SQLAlchemy()
login_manager = LoginManager()
csrf = CSRFProtect()
migrate = Migrate()

login_manager.login_view = "main.admin_login"
login_manager.login_message = "برای دسترسی به پنل مدیریت، ابتدا وارد شوید."
login_manager.login_message_category = "warning"


def _is_json_or_ajax_request() -> bool:
    if "/api/" in request.path:
        return True
    if request.headers.get("X-Requested-With") == "XMLHttpRequest":
        return True
    if request.headers.get("X-CSRFToken") and request.method == "POST":
        return True
    return (
        request.accept_mimetypes["application/json"]
        > request.accept_mimetypes["text/html"]
    )


def create_app(config_overrides: dict | None = None):
    app = Flask(__name__)
    app.config.from_object(Config)
    if config_overrides:
        app.config.update(config_overrides)

    # پشتیبانی صحیح از HTTPS و دامنه‌های پروکسی‌شده (Render, Railway, Liara, Nginx)
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1)

    # خروجی خوانا برای رشته‌های فارسی در JSON و فیلتر tojson
    app.json.ensure_ascii = False

    # اطمینان از وجود پوشه‌های ذخیره فایل آپلود
    os.makedirs(os.path.join(app.root_path, "static", "uploads", "orders"), exist_ok=True)

    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)
    migrate.init_app(app, db)

    from app.utils import to_jalali

    app.jinja_env.filters["to_jalali"] = to_jalali

    @app.context_processor
    def inject_tenant_context():
        current_shop = None
        if current_user.is_authenticated and getattr(current_user, "shop_id", None):
            current_shop = current_user.shop
        return {"current_shop": current_shop}

    @app.before_request
    def protect_direct_order_uploads():
        # جلوگیری از دسترسی مستقیم و بدون احراز هویت به فایل‌های سفارش در static/uploads/orders/
        if request.path.startswith("/static/uploads/orders/"):
            abort(403)

    @app.errorhandler(RequestEntityTooLarge)
    def handle_file_too_large(_err):
        max_mb = app.config.get("MAX_UPLOAD_MB", 50)
        msg = f"حجم فایل‌های ارسالی بیش از حد مجاز ({max_mb} مگابایت) است."
        if _is_json_or_ajax_request():
            return jsonify({"status": "error", "message": msg}), 413
        flash(msg, "danger")
        return redirect(request.referrer or url_for("main.landing"))

    @app.errorhandler(CSRFError)
    def handle_csrf_error(_err):
        msg = "توکن امنیتی فرم نامعتبر یا منقضی شده است. لطفاً صفحه را رفرش کرده و دوباره تلاش کنید."
        if _is_json_or_ajax_request():
            return jsonify({"status": "error", "message": msg}), 400
        flash(msg, "danger")
        return redirect(request.referrer or url_for("main.landing"))

    @app.errorhandler(403)
    def handle_forbidden(_err):
        if _is_json_or_ajax_request():
            return jsonify({"status": "error", "message": "شما مجوز دسترسی به این بخش را ندارید."}), 403
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def handle_not_found(_err):
        if _is_json_or_ajax_request():
            return jsonify({"status": "error", "message": "مورد درخواستی یافت نشد."}), 404
        return render_template("errors/404.html"), 404

    with app.app_context():
        from app import models  # noqa: F401
        from app.routes import main
        from app.superadmin import superadmin_bp

        app.register_blueprint(main)
        app.register_blueprint(superadmin_bp)

        # مقداردهی اولیه خودکار دیتابیس دمو در محیط ابری (فقط اگر دیتابیس خالی باشد)
        if app.config.get("AUTO_SEED") and not app.config.get("TESTING"):
            from sqlalchemy.exc import IntegrityError

            db.create_all()
            try:
                if models.Admin.query.count() == 0:
                    from seed import seed_database

                    seed_database(app)
            except IntegrityError:
                db.session.rollback()

    return app
