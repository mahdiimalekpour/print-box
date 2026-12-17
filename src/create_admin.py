from werkzeug.security import generate_password_hash
from app import create_app, db
from app.models import Admin

app = create_app()

with app.app_context():
    existing_admin = Admin.query.filter_by(username="superadmin").first()

    if existing_admin:
        print("حساب سوپرادمین 'superadmin' از قبل در دیتابیس وجود دارد.")
    else:
        new_admin = Admin(
            full_name="مدیر کل پرینت‌باکس",
            username="superadmin",
            password_hash=generate_password_hash("admin123"),
            role="superadmin",
            shop_id=None,
        )
        db.session.add(new_admin)
        db.session.commit()
        print("اکانت سوپرادمین با موفقیت ساخته شد! (superadmin / admin123)")
