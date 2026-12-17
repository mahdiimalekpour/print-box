from app import create_app, db

app = create_app()

with app.app_context():
    # این دستور تمام جداول بالا را در دیتابیس پستگرس می‌سازد
    db.create_all()
    print("جداول دیتابیس پرینت‌باکس با موفقیت ساخته شدند! 😎")