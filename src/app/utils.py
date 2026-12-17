import io
import random
import re
import string
from datetime import date, datetime
from functools import wraps

import jdatetime
import qrcode
from flask import abort, flash, jsonify, redirect, request, url_for
from flask_login import current_user

JALALI_MONTH_NAMES = [
    "فروردین",
    "اردیبهشت",
    "خرداد",
    "تیر",
    "مرداد",
    "شهریور",
    "مهر",
    "آبان",
    "آذر",
    "دی",
    "بهمن",
    "اسفند",
]

RESERVED_SLUGS = {
    "admin",
    "superadmin",
    "static",
    "api",
    "login",
    "logout",
    "register",
    "settings",
    "dashboard",
    "favicon.ico",
    "robots.txt",
    "health",
}

_PERSIAN_DIGITS_MAP = str.maketrans(
    "۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩",
    "01234567890123456789",
)

_IRAN_MOBILE_REGEX = re.compile(r"^09\d{9}$")
_SLUG_REGEX = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
_HEX_COLOR_REGEX = re.compile(r"^#[0-9a-fA-F]{6}$")


# ==========================================
# تاریخ شمسی (Jalali Helpers)
# ==========================================

def to_jalali(value, fmt: str = "%Y/%m/%d") -> str:
    """تبدیل شیء datetime یا date میلادی به رشته تاریخ شمسی."""
    if not value:
        return "-"
    if isinstance(value, datetime):
        j_dt = jdatetime.datetime.fromgregorian(datetime=value)
        return j_dt.strftime(fmt)
    if isinstance(value, date):
        j_d = jdatetime.date.fromgregorian(date=value)
        return j_d.strftime(fmt)
    return str(value)


def current_jalali_year() -> int:
    return jdatetime.datetime.now().year


def jalali_year_gregorian_bounds(j_year: int) -> tuple[datetime, datetime]:
    """برگرداندن بازه زمانی میلادی (شروع فروردین تا شروع فروردین سال بعد) برای یک سال شمسی."""
    start_j = jdatetime.datetime(j_year, 1, 1, 0, 0, 0)
    end_j = jdatetime.datetime(j_year + 1, 1, 1, 0, 0, 0)
    return start_j.togregorian(), end_j.togregorian()


def gregorian_to_jalali_month_index(dt: datetime) -> int:
    """تبدیل تاریخ میلادی به ایندکس ماه شمسی (۰ برای فروردین تا ۱۱ برای اسفند)."""
    return jdatetime.datetime.fromgregorian(datetime=dt).month - 1


# ==========================================
# اعتبارسنجی ورودی‌ها (Validators)
# ==========================================

def to_english_digits(text: str) -> str:
    if not text:
        return ""
    return text.translate(_PERSIAN_DIGITS_MAP)


def normalize_iran_mobile(raw_phone: str) -> str | None:
    """اعتبارسنجی و نرمال‌سازی شماره موبایل ایران با فرمت دقیق 09xxxxxxxxx."""
    if not raw_phone:
        return None
    cleaned = to_english_digits(raw_phone).strip()
    cleaned = re.sub(r"[\s\-()]+", "", cleaned)
    if _IRAN_MOBILE_REGEX.match(cleaned):
        return cleaned
    return None


def normalize_slug(raw_slug: str) -> str:
    if not raw_slug:
        return ""
    cleaned = to_english_digits(raw_slug).strip().lower()
    cleaned = re.sub(r"[\s_]+", "-", cleaned)
    return cleaned


def validate_slug(slug: str) -> tuple[bool, str]:
    """بررسی معتبر بودن و رزرو نبودن slug چاپخانه."""
    if not slug or len(slug) < 3 or len(slug) > 80:
        return False, "آدرس اختصاصی (Slug) باید بین ۳ تا ۸۰ کاراکتر باشد."
    if slug in RESERVED_SLUGS:
        return False, f"نامک «{slug}» جزو مسیرهای رزروشده سیستم است و قابل انتخاب نیست."
    if not _SLUG_REGEX.match(slug):
        return (
            False,
            "آدرس اختصاصی فقط می‌تواند شامل حروف کوچک انگلیسی، اعداد و خط تیره (-) باشد (مثلاً masal-print).",
        )
    return True, ""


def is_valid_hex_color(value: str) -> bool:
    return bool(value and _HEX_COLOR_REGEX.match(value.strip()))


def allowed_file_extension(filename: str, allowed_extensions: set[str]) -> bool:
    if not filename or "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[1].lower().strip()
    return ext in allowed_extensions


def format_file_size(size_bytes: int) -> str:
    if size_bytes < 1024:
        return f"{size_bytes} B"
    size_kb = size_bytes / 1024
    if size_kb < 1024:
        return f"{size_kb:.0f} KB"
    size_mb = size_kb / 1024
    return f"{size_mb:.2f} MB"


def generate_unique_tracking_code(length: int = 8) -> str:
    """تولید کد پیگیری یکتا بدون برخورد در جدول سفارش‌ها."""
    from app.models import Order

    alphabet = string.ascii_uppercase + string.digits
    for _ in range(25):
        code = "".join(random.choices(alphabet, k=length))
        if not Order.query.filter_by(tracking_code=code).first():
            return code
    return "".join(random.choices(alphabet, k=length + 2))


# ==========================================
# تولید QR Code
# ==========================================

def generate_qr_png_bytes(target_url: str) -> io.BytesIO:
    """تولید تصویر PNG از QR Code لینک اختصاصی چاپخانه در حافظه."""
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=10,
        border=3,
    )
    qr.add_data(target_url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#111827", back_color="#ffffff")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return buf


# ==========================================
# دکوراتورهای کنترل دسترسی (RBAC Decorators)
# ==========================================

def _wants_json_response() -> bool:
    return (
        "/api/" in request.path
        or request.headers.get("X-Requested-With") == "XMLHttpRequest"
        or (
            request.accept_mimetypes["application/json"]
            > request.accept_mimetypes["text/html"]
        )
    )


def shop_admin_required(f):
    """محدودسازی دسترسی به مدیران چاپخانه (ایزوله‌شده روی shop_id خودشان)."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            if _wants_json_response():
                return (
                    jsonify({"status": "error", "message": "برای دسترسی ابتدا وارد پنل شوید."}),
                    401,
                )
            flash("برای دسترسی به پنل مدیریت، ابتدا وارد شوید.", "warning")
            return redirect(url_for("main.admin_login", next=request.path))

        if current_user.role == "superadmin":
            if _wants_json_response():
                return (
                    jsonify({"status": "error", "message": "این مسیر مخصوص مدیر چاپخانه است."}),
                    403,
                )
            flash("شما با حساب سوپرادمین وارد شده‌اید و به پنل سوپرادمین هدایت شدید.", "warning")
            return redirect(url_for("superadmin.dashboard"))

        if current_user.role != "shop_admin" or not current_user.shop_id or current_user.shop is None:
            abort(403)

        return f(*args, **kwargs)

    return decorated_function


def superadmin_required(f):
    """محدودسازی دسترسی فقط به نقش سوپرادمین."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            if _wants_json_response():
                return (
                    jsonify({"status": "error", "message": "برای دسترسی به پنل سوپرادمین وارد شوید."}),
                    401,
                )
            flash("برای دسترسی به پنل سوپرادمین، ابتدا وارد شوید.", "warning")
            return redirect(url_for("main.admin_login", next=request.path))

        if current_user.role != "superadmin":
            abort(403)

        return f(*args, **kwargs)

    return decorated_function
