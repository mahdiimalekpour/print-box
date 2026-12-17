import io
import os
import re
import shutil
import sys
import zipfile
from datetime import timedelta
from pathlib import Path

import pytest
from PIL import Image

# افزودن مسیر src/ به sys.path برای ایمپورت مستقیم پکیج app و seed
REPO_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from app import create_app, db  # noqa: E402
from app.models import Admin, Customer, Order, OrderFile, Shop, utc_now  # noqa: E402
from seed import SAMPLE_PDF_BYTES, seed_database  # noqa: E402


def extract_csrf_token(html: str) -> str:
    """استخراج توکن CSRF از فیلد مخفی فرم یا متاتگ HTML."""
    input_match = re.search(r'name="csrf_token"\s+value="([^"]+)"', html)
    if input_match:
        return input_match.group(1)
    meta_match = re.search(r'name="csrf-token"\s+content="([^"]+)"', html)
    assert meta_match is not None, "CSRF token was not found in rendered HTML."
    return meta_match.group(1)


@pytest.fixture()
def app_ctx():
    """ساخت اپلیکیشن تست با دیتابیس ایزوله SQLite in-memory و پاکسازی فایل‌های آپلود تستی."""
    app = create_app(
        {
            "TESTING": True,
            "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
            "WTF_CSRF_ENABLED": True,
            "SECRET_KEY": "pytest-printbox-secret-key",
        }
    )

    uploads_orders_dir = Path(app.root_path) / "static" / "uploads" / "orders"
    pre_existing_entries = (
        set(os.listdir(uploads_orders_dir)) if uploads_orders_dir.exists() else set()
    )

    seed_database(app)

    yield app

    # پاکسازی فقط پوشه‌ها/فایل‌های ایجادشده در حین اجرای تست
    if uploads_orders_dir.exists():
        for entry in os.listdir(uploads_orders_dir):
            if entry == ".gitkeep" or entry in pre_existing_entries:
                continue
            target = uploads_orders_dir / entry
            if target.is_dir():
                shutil.rmtree(target, ignore_errors=True)
            else:
                target.unlink(missing_ok=True)


@pytest.fixture()
def client(app_ctx):
    return app_ctx.test_client()


def login_via_form(client, username: str, password: str):
    login_page = client.get("/admin/login")
    assert login_page.status_code == 200
    csrf_tok = extract_csrf_token(login_page.get_data(as_text=True))
    return client.post(
        "/admin/login",
        data={"csrf_token": csrf_tok, "username": username, "password": password},
        follow_redirects=True,
    )


# ==============================================================================
# TC-01: ثبت سفارش موفق مشتری
# ==============================================================================
def test_tc01_successful_customer_order_submission(app_ctx, client):
    page_resp = client.get("/masal-print")
    assert page_resp.status_code == 200
    csrf_tok = extract_csrf_token(page_resp.get_data(as_text=True))

    resp = client.post(
        "/masal-print",
        data={
            "csrf_token": csrf_tok,
            "name": "سارا رضایی",
            "phone": "۰۹۱۲۷۶۵۴۳۲۱",
            "desc": "چاپ ۲ نسخه پشت و رو سیاه‌وسفید",
            "files[]": [
                (io.BytesIO(SAMPLE_PDF_BYTES), "chapter-1.pdf"),
                (io.BytesIO(b"\xff\xd8\xff\xe0JPEGDATA"), "cover-image.jpg"),
            ],
        },
        headers={"X-CSRFToken": csrf_tok, "X-Requested-With": "XMLHttpRequest"},
        content_type="multipart/form-data",
    )

    assert resp.status_code == 200
    payload = resp.get_json()
    assert payload["status"] == "success"
    tracking_code = payload["tracking_code"]
    assert len(tracking_code) == 8

    with app_ctx.app_context():
        shop = Shop.query.filter_by(slug="masal-print").first()
        customer = Customer.query.filter_by(
            shop_id=shop.id, mobile_number="09127654321"
        ).first()
        assert customer is not None
        assert customer.full_name == "سارا رضایی"

        order = Order.query.filter_by(tracking_code=tracking_code).first()
        assert order is not None
        assert order.shop_id == shop.id
        assert order.customer_id == customer.id
        assert order.status == "pending"
        assert len(order.files) == 2
        assert {f.file_name for f in order.files} == {"chapter-1.pdf", "cover-image.jpg"}
        for f in order.files:
            disk_path = Path(app_ctx.root_path) / "static" / f.file_path
            assert disk_path.is_file()


# ==============================================================================
# TC-02: اعتبارسنجی ورودی‌ها و امنیت آپلود (موبایل، پسوند فایل و CSRF)
# ==============================================================================
def test_tc02_input_validation_and_upload_security(client):
    page_resp = client.get("/masal-print")
    csrf_tok = extract_csrf_token(page_resp.get_data(as_text=True))

    # ۱. ارسال درخواست بدون توکن CSRF باید توسط CSRFProtect با کد 400 رد شود
    no_csrf_resp = client.post(
        "/masal-print",
        data={
            "name": "کاربر بدون توکن",
            "phone": "09121112233",
            "files[]": (io.BytesIO(SAMPLE_PDF_BYTES), "doc.pdf"),
        },
        headers={"X-Requested-With": "XMLHttpRequest"},
        content_type="multipart/form-data",
    )
    assert no_csrf_resp.status_code == 400

    # ۲. شماره موبایل نامعتبر باید رد شود
    bad_phone_resp = client.post(
        "/masal-print",
        data={
            "csrf_token": csrf_tok,
            "name": "کاربر موبایل غلط",
            "phone": "02188776655",
            "files[]": (io.BytesIO(SAMPLE_PDF_BYTES), "doc.pdf"),
        },
        headers={"X-CSRFToken": csrf_tok, "X-Requested-With": "XMLHttpRequest"},
        content_type="multipart/form-data",
    )
    assert bad_phone_resp.status_code == 400
    assert "شماره موبایل معتبر نیست" in bad_phone_resp.get_json()["message"]

    # ۳. پسوندهای خطرناک و غیرمجاز (.exe و .php) باید رد شوند
    for bad_name in ("virus.exe", "shell.php"):
        bad_ext_resp = client.post(
            "/masal-print",
            data={
                "csrf_token": csrf_tok,
                "name": "کاربر فایل غیرمجاز",
                "phone": "09121112233",
                "files[]": (io.BytesIO(b"malicious-payload"), bad_name),
            },
            headers={"X-CSRFToken": csrf_tok, "X-Requested-With": "XMLHttpRequest"},
            content_type="multipart/form-data",
        )
        assert bad_ext_resp.status_code == 400
        assert "مجاز نیست" in bad_ext_resp.get_json()["message"]


# ==============================================================================
# TC-03: ایزوله‌سازی Multi-Tenant و قید ترکیبی شماره موبایل بین دو چاپخانه
# ==============================================================================
def test_tc03_multitenant_isolation_and_shared_mobile_constraint(app_ctx, client):
    shared_mobile = "09198887766"

    # ثبت سفارش با یک شماره موبایل واحد در هر دو چاپخانه masal-print و rasht-print
    for slug in ("masal-print", "rasht-print"):
        r_page = client.get(f"/{slug}")
        csrf_tok = extract_csrf_token(r_page.get_data(as_text=True))
        r_post = client.post(
            f"/{slug}",
            data={
                "csrf_token": csrf_tok,
                "name": f"مشتری مشترک ({slug})",
                "phone": shared_mobile,
                "files[]": (io.BytesIO(SAMPLE_PDF_BYTES), f"{slug}.pdf"),
            },
            headers={"X-CSRFToken": csrf_tok, "X-Requested-With": "XMLHttpRequest"},
            content_type="multipart/form-data",
        )
        assert r_post.status_code == 200

    with app_ctx.app_context():
        customers_with_mobile = Customer.query.filter_by(mobile_number=shared_mobile).all()
        assert len(customers_with_mobile) == 2

        rasht_shop = Shop.query.filter_by(slug="rasht-print").first()
        rasht_order = Order.query.filter_by(shop_id=rasht_shop.id).first()
        rasht_file = rasht_order.files[0]
        rasht_order_id = rasht_order.id
        rasht_file_id = rasht_file.id

    # ورود مدیر چاپخانه ماسال
    login_resp = login_via_form(client, "masal_admin", "123456")
    assert login_resp.status_code == 200
    assert "چاپخانه دیجیتال ماسال" in login_resp.get_data(as_text=True)

    # لیست سفارش‌های ماسال نباید شامل سفارش‌های رشت باشد
    orders_page = client.get("/admin/orders")
    orders_html = orders_page.get_data(as_text=True)
    assert "MSL10001" in orders_html
    assert "RSH20001" not in orders_html

    # تلاش مدیر ماسال برای دسترسی یا دانلود سفارش/فایل رشت باید 404 بدهد
    assert client.get(f"/admin/api/orders/{rasht_order_id}").status_code == 404
    assert client.get(f"/admin/files/{rasht_file_id}/download").status_code == 404
    assert client.get(f"/admin/orders/{rasht_order_id}/download-zip").status_code == 404

    orders_csrf = extract_csrf_token(orders_html)
    assert (
        client.post(
            f"/admin/api/orders/{rasht_order_id}/toggle-status",
            headers={"X-CSRFToken": orders_csrf},
        ).status_code
        == 404
    )

    # مدیر چاپخانه نباید به پنل سوپرادمین دسترسی داشته باشد (403)
    assert client.get("/superadmin/").status_code == 403


# ==============================================================================
# TC-04: مدیریت اشتراک و پنل سوپرادمین
# ==============================================================================
def test_tc04_superadmin_and_subscription_lifecycle(app_ctx, client):
    sa_dash = login_via_form(client, "superadmin", "admin123")
    assert sa_dash.status_code == 200
    sa_html = sa_dash.get_data(as_text=True)
    assert "مدیریت چاپخانه‌ها و اشتراک‌ها" in sa_html
    csrf_tok = extract_csrf_token(sa_html)

    # ۱. ساخت چاپخانه جدید به همراه ادمین آن توسط سوپرادمین
    create_resp = client.post(
        "/superadmin/shops/create",
        data={
            "csrf_token": csrf_tok,
            "name": "چاپخانه دیجیتال لاهیجان",
            "slug": "lahijan-print",
            "phone": "01342223344",
            "address": "گیلان، لاهیجان، خیابان شهدا",
            "subscription_status": "active",
            "subscription_days": "30",
            "storage_limit_mb": "500",
            "admin_full_name": "علی رضایی",
            "admin_username": "lahijan_admin",
            "admin_password": "secret123",
        },
        follow_redirects=True,
    )
    assert create_resp.status_code == 200
    assert "lahijan-print" in create_resp.get_data(as_text=True)
    assert client.get("/lahijan-print").status_code == 200

    with app_ctx.app_context():
        shop = Shop.query.filter_by(slug="lahijan-print").first()
        assert shop is not None
        assert Admin.query.filter_by(username="lahijan_admin", shop_id=shop.id).first() is not None
        shop_id = shop.id

    # ۲. غیرفعال‌سازی دستی چاپخانه توسط سوپرادمین
    csrf_tok = extract_csrf_token(create_resp.get_data(as_text=True))
    toggle_resp = client.post(
        f"/superadmin/shops/{shop_id}/toggle-active",
        data={"csrf_token": csrf_tok},
        follow_redirects=True,
    )
    assert toggle_resp.status_code == 200

    inactive_page = client.get("/lahijan-print")
    assert inactive_page.status_code == 403
    assert "سرویس این چاپخانه موقتاً غیرفعال است" in inactive_page.get_data(as_text=True)

    # ۳. فعال‌سازی مجدد ولی با تاریخ اشتراک منقضی‌شده -> همچنان غیرفعال است تا زمان تمدید
    csrf_tok = extract_csrf_token(toggle_resp.get_data(as_text=True))
    client.post(
        f"/superadmin/shops/{shop_id}/toggle-active",
        data={"csrf_token": csrf_tok},
        follow_redirects=True,
    )
    with app_ctx.app_context():
        shop = db.session.get(Shop, shop_id)
        shop.subscription_expires_at = utc_now() - timedelta(days=2)
        db.session.commit()

    expired_page = client.get("/lahijan-print")
    assert expired_page.status_code == 403
    assert "سرویس این چاپخانه موقتاً غیرفعال است" in expired_page.get_data(as_text=True)

    # ۴. تمدید ۳۰ روزه اشتراک -> صفحه مشتری مجدداً فعال می‌شود
    csrf_tok = extract_csrf_token(client.get("/superadmin/").get_data(as_text=True))
    client.post(
        f"/superadmin/shops/{shop_id}/extend",
        data={"csrf_token": csrf_tok, "period": "30d"},
        follow_redirects=True,
    )
    assert client.get("/lahijan-print").status_code == 200


# ==============================================================================
# TC-05: دانلود امن فایل تکی و یکجا (ZIP) و مسدود بودن دسترسی مستقیم استاتیک
# ==============================================================================
def test_tc05_secure_single_and_zip_downloads(app_ctx, client):
    with app_ctx.app_context():
        masal = Shop.query.filter_by(slug="masal-print").first()
        order = Order.query.filter_by(shop_id=masal.id, tracking_code="MSL10001").first()
        assert order is not None and len(order.files) >= 2
        order_id = order.id
        first_file_id = order.files[0].id
        first_file_static_path = order.files[0].file_path

    # ۱. دسترسی مستقیم از مسیر /static/uploads/orders/... باید همیشه 403 بدهد
    assert client.get(f"/static/{first_file_static_path}").status_code == 403

    # ۲. دانلود امن توسط مدیر همان چاپخانه
    login_via_form(client, "masal_admin", "123456")
    assert client.get(f"/static/{first_file_static_path}").status_code == 403

    single_resp = client.get(f"/admin/files/{first_file_id}/download")
    assert single_resp.status_code == 200
    assert single_resp.data == SAMPLE_PDF_BYTES
    assert "attachment" in single_resp.headers.get("Content-Disposition", "").lower()

    zip_resp = client.get(f"/admin/orders/{order_id}/download-zip")
    assert zip_resp.status_code == 200
    assert "application/zip" in zip_resp.content_type
    with zipfile.ZipFile(io.BytesIO(zip_resp.data), "r") as zf:
        names = zf.namelist()
        assert "jozveh-riazi-1.pdf" in names
        assert "tamrin-fasl-2.pdf" in names
        assert zf.read("jozveh-riazi-1.pdf") == SAMPLE_PDF_BYTES


# ==============================================================================
# TC-06: خروجی اکسل مشتریان (utf-8-sig) و تولید QR Code اختصاصی
# ==============================================================================
def test_tc06_excel_csv_export_and_qr_code_png(client):
    login_via_form(client, "masal_admin", "123456")

    # ۱. بررسی خروجی CSV سازگار با اکسل
    csv_resp = client.get("/admin/users/export")
    assert csv_resp.status_code == 200
    assert csv_resp.data.startswith(b"\xef\xbb\xbf")  # UTF-8-SIG BOM
    csv_text = csv_resp.data.decode("utf-8-sig")
    assert "نام مشتری" in csv_text
    assert "رضا حسینی" in csv_text
    assert "مینا نادری" in csv_text
    assert "امیر کاظمی" not in csv_text  # متعلق به چاپخانه رشت است

    # ۲. بررسی تولید تصویر PNG معتبر برای QR Code چاپخانه
    qr_resp = client.get("/admin/settings/qr.png?download=1")
    assert qr_resp.status_code == 200
    assert qr_resp.content_type == "image/png"
    assert qr_resp.data.startswith(b"\x89PNG")
    img = Image.open(io.BytesIO(qr_resp.data))
    assert img.format == "PNG"
    assert img.width >= 200 and img.height >= 200


# ==============================================================================
# TC-07: تغییر وضعیت سفارش از طریق API و به‌روزرسانی آمار داشبورد شمسی
# ==============================================================================
def test_tc07_toggle_order_status_api_and_jalali_dashboard_stats(app_ctx, client):
    with app_ctx.app_context():
        masal = Shop.query.filter_by(slug="masal-print").first()
        pending_order = Order.query.filter_by(shop_id=masal.id, status="pending").first()
        assert pending_order is not None
        pending_order_id = pending_order.id

    dash_before = login_via_form(client, "masal_admin", "123456")
    html_before = dash_before.get_data(as_text=True)
    assert "فروردین" in html_before and "اسفند" in html_before

    csrf_tok = extract_csrf_token(html_before)

    # فراخوانی API تغییر وضعیت از pending به printed
    api_resp = client.post(
        f"/admin/api/orders/{pending_order_id}/toggle-status",
        headers={"X-CSRFToken": csrf_tok, "X-Requested-With": "XMLHttpRequest"},
    )
    assert api_resp.status_code == 200
    api_json = api_resp.get_json()
    assert api_json["success"] is True
    assert api_json["order_status"] == "printed"

    # بررسی دیتابیس و رندر داشبورد پس از تغییر وضعیت
    with app_ctx.app_context():
        updated_order = db.session.get(Order, pending_order_id)
        assert updated_order.status == "printed"

    dash_after = client.get("/admin/dashboard")
    assert dash_after.status_code == 200
    html_after = dash_after.get_data(as_text=True)
    # در داده‌های اولیه masal-print، پس از چاپ شدن این سفارش: کل=2، چاپ‌شده=2، در انتظار=0
    card_values = re.findall(r'<div class="card-value">(\d+)</div>', html_after)
    assert card_values == ["2", "2", "0", "2"]

    # بررسی داده‌های نمودار شمسی
    prints_match = re.search(r"const printsData = (\[[^\]]+\]);", html_after)
    assert prints_match is not None
    import json

    prints_series = json.loads(prints_match.group(1))
    assert len(prints_series) == 12
    assert sum(prints_series) == 2
