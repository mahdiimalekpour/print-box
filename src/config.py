import os
from dotenv import load_dotenv

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
REPO_ROOT = os.path.dirname(BASE_DIR)

# بارگذاری متغیرهای محیطی از src/.env یا ریشه مخزن
load_dotenv(os.path.join(BASE_DIR, ".env"))
load_dotenv(os.path.join(REPO_ROOT, ".env"))


def _normalize_database_url(raw_url: str) -> str:
    if raw_url.startswith("postgres://"):
        return raw_url.replace("postgres://", "postgresql://", 1)
    return raw_url


class Config:
    # کلید امنیتی برای سشن‌ها و حفاظت CSRF
    SECRET_KEY = os.environ.get("SECRET_KEY") or "dev-printbox-secret-key-change-in-prod"

    # تنظیمات اتصال به دیتابیس (پشتیبانی از postgres:// در سرویس‌های ابری)
    SQLALCHEMY_DATABASE_URI = _normalize_database_url(
        os.environ.get("DATABASE_URL")
        or "postgresql://postgres:12345678@localhost:5432/printbox_db"
    )

    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}

    # حداکثر حجم مجاز برای هر درخواست آپلود (۵۰ مگابایت)
    MAX_UPLOAD_MB = int(os.environ.get("MAX_UPLOAD_MB", "50"))
    MAX_CONTENT_LENGTH = MAX_UPLOAD_MB * 1024 * 1024

    # پسوندهای مجاز برای فایل‌های سفارش مشتریان و لوگوی چاپخانه
    ALLOWED_ORDER_EXTENSIONS = {"pdf", "doc", "docx", "jpg", "jpeg", "png", "zip", "rar"}
    ALLOWED_LOGO_EXTENSIONS = {"png", "jpg", "jpeg"}

    # تزریق خودکار داده‌های دمو در دیتابیس خالی هنگام اجرای اولیه روی سرویس ابری
    AUTO_SEED = os.environ.get("AUTO_SEED", "false").lower() in ("1", "true", "yes")
