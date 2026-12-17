from app import create_app, db
from app.models import Admin
from werkzeug.security import generate_password_hash

# روشن کردن کانتکست اپلیکیشن برای دسترسی به دیتابیس
app = create_app()

with app.app_context():
    # بررسی می‌کنیم که آیا ادمینی با این نام کاربری از قبل وجود دارد یا نه
    existing_admin = Admin.query.filter_by(username='mahdi').first()
    
    if existing_admin:
        print("ادمین 'mahdi' از قبل در دیتابیس وجود دارد!")
    else:
        # رمز عبور رو اینجا رمزنگاری (هش) می‌کنیم
        hashed_password = generate_password_hash('123456')
        
        # ساخت ادمین جدید برای چاپخانه آوین
        new_admin = Admin(
            full_name='مهدی', 
            username='mahdi',
            password_hash=hashed_password
        )
        
        # اضافه کردن به دیتابیس و ذخیره نهایی
        db.session.add(new_admin)
        db.session.commit()
        
        print("اکانت ادمین با موفقیت ساخته شد! 😎")
        print("نام کاربری: mahdi")
        print("رمز عبور: 123456")