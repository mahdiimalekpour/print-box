import os

class Config:
    # یک کلید امنیتی برای سشن‌ها و فرم‌ها (بعداً در پروداکشن باید پیچیده‌تر بشه)
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'super-secret-printbox-key'
    
    # تنظیمات اتصال به دیتابیس PostgreSQL
    # فرمت: postgresql://username:password@localhost:5432/database_name
    # مقادیر username، password و printbox_db رو با تنظیمات سیستم خودت جایگزین کن
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or 'postgresql://postgres:12345678@localhost:5432/printbox_db'
    
    # غیرفعال کردن ترکینگ اضافه برای بهینه‌سازی سرعت
    SQLALCHEMY_TRACK_MODIFICATIONS = False