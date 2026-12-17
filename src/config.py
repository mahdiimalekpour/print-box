import os
from dotenv import load_dotenv

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
REPO_ROOT = os.path.dirname(BASE_DIR)

# بارگذاری متغیرهای محیطی از src/.env یا ریشه مخزن
load_dotenv(os.path.join(BASE_DIR, ".env"))
load_dotenv(os.path.join(REPO_ROOT, ".env"))


class Config:
    # کلید امنیتی برای سشن‌ها و حفاظت CSRF
    SECRET_KEY = os.environ.get("SECRET_KEY") or "dev-printbox-secret-key-change-in-prod"

    # تنظیمات اتصال به دیتابیس PostgreSQL
    SQLALCHEMY_DATABASE_URI = (
        os.environ.get("DATABASE_URL")
        or "postgresql://postgres:12345678@localhost:5432/printbox_db"
    )

    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # حداکثر حجم مجاز برای هر درخواست آپلود (۵۰ مگابایت)
    MAX_UPLOAD_MB = int(os.environ.get("MAX_UPLOAD_MB", "50"))
    MAX_CONTENT_LENGTH = MAX_UPLOAD_MB * 1024 * 1024

    # پسوندهای مجاز برای فایل‌های سفارش مشتریان و لوگوی چاپخانه
    ALLOWED_ORDER_EXTENSIONS = {"pdf", "doc", "docx", "jpg", "jpeg", "png", "zip", "rar"}
    ALLOWED_LOGO_EXTENSIONS = {"png", "jpg", "jpeg"}
