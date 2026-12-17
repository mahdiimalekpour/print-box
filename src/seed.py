import os
from datetime import datetime, timedelta

from sqlalchemy import inspect, text
from werkzeug.security import generate_password_hash

from app import create_app, db
from app.models import Admin, Customer, Order, OrderFile, Shop
from app.utils import format_file_size

# یک فایل PDF مینیمال و معتبر برای سفارش‌های تستی (قابل باز کردن و دانلود تکی / ZIP)
SAMPLE_PDF_BYTES = (
    b"%PDF-1.4\n"
    b"1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n"
    b"2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj\n"
    b"3 0 obj<</Type/Page/MediaBox[0 0 595 842]/Parent 2 0 R/Resources<<>>>>endobj\n"
    b"xref\n0 4\n0000000000 65535 f \n0000000009 00000 n \n0000000052 00000 n \n0000000101 00000 n \n"
    b"trailer<</Size 4/Root 1 0 R>>\nstartxref\n178\n%%EOF\n"
)


def upgrade_existing_schema_if_needed():
    """ارتقای غیرمخرب جداول قدیمی فاز ۱ (در صورت وجود از قبل در PostgreSQL) بدون حذف داده‌ها."""
    inspector = inspect(db.engine)
    dialect = db.engine.dialect.name
    existing_tables = set(inspector.get_table_names())

    if "shop" in existing_tables:
        shop_cols = {c["name"] for c in inspector.get_columns("shop")}
        with db.engine.begin() as conn:
            if "slug" not in shop_cols:
                conn.execute(text("ALTER TABLE shop ADD COLUMN slug VARCHAR(80)"))
                conn.execute(
                    text("UPDATE shop SET slug = 'shop-' || id WHERE slug IS NULL")
                )
                if dialect == "postgresql":
                    conn.execute(
                        text("ALTER TABLE shop ALTER COLUMN slug SET NOT NULL")
                    )
                    conn.execute(
                        text(
                            "CREATE UNIQUE INDEX IF NOT EXISTS ix_shop_slug ON shop (slug)"
                        )
                    )
            if "subscription_status" not in shop_cols:
                conn.execute(
                    text(
                        "ALTER TABLE shop ADD COLUMN subscription_status VARCHAR(20) NOT NULL DEFAULT 'active'"
                    )
                )
            if "subscription_expires_at" not in shop_cols:
                conn.execute(
                    text("ALTER TABLE shop ADD COLUMN subscription_expires_at TIMESTAMP")
                )
                default_exp = datetime.utcnow() + timedelta(days=30)
                conn.execute(
                    text(
                        "UPDATE shop SET subscription_expires_at = :exp WHERE subscription_expires_at IS NULL"
                    ),
                    {"exp": default_exp},
                )
            if "storage_limit_mb" not in shop_cols:
                conn.execute(
                    text(
                        "ALTER TABLE shop ADD COLUMN storage_limit_mb INTEGER NOT NULL DEFAULT 500"
                    )
                )
            if "is_active" not in shop_cols:
                bool_default = "TRUE" if dialect == "postgresql" else "1"
                conn.execute(
                    text(
                        f"ALTER TABLE shop ADD COLUMN is_active BOOLEAN NOT NULL DEFAULT {bool_default}"
                    )
                )
            if "created_at" not in shop_cols:
                conn.execute(text("ALTER TABLE shop ADD COLUMN created_at TIMESTAMP"))
                conn.execute(
                    text(
                        "UPDATE shop SET created_at = :now WHERE created_at IS NULL"
                    ),
                    {"now": datetime.utcnow()},
                )

    if "admin" in existing_tables:
        admin_cols = {c["name"] for c in inspector.get_columns("admin")}
        with db.engine.begin() as conn:
            if "shop_id" not in admin_cols:
                conn.execute(
                    text("ALTER TABLE admin ADD COLUMN shop_id INTEGER REFERENCES shop(id)")
                )
            if "role" not in admin_cols:
                conn.execute(
                    text(
                        "ALTER TABLE admin ADD COLUMN role VARCHAR(20) NOT NULL DEFAULT 'shop_admin'"
                    )
                )

    if "customer" in existing_tables and dialect == "postgresql":
        uniques = inspector.get_unique_constraints("customer")
        has_composite = any(
            set(u.get("column_names", [])) == {"shop_id", "mobile_number"}
            for u in uniques
        )
        single_mobile_constraints = [
            u["name"]
            for u in uniques
            if u.get("column_names") == ["mobile_number"] and u.get("name")
        ]
        with db.engine.begin() as conn:
            for cname in single_mobile_constraints:
                conn.execute(
                    text(f'ALTER TABLE customer DROP CONSTRAINT IF EXISTS "{cname}"')
                )
            if not has_composite:
                conn.execute(
                    text(
                        "ALTER TABLE customer ADD CONSTRAINT uq_shop_customer_mobile UNIQUE (shop_id, mobile_number)"
                    )
                )

    if "order_file" in existing_tables:
        file_cols = {c["name"] for c in inspector.get_columns("order_file")}
        if "file_size_bytes" not in file_cols:
            with db.engine.begin() as conn:
                conn.execute(
                    text(
                        "ALTER TABLE order_file ADD COLUMN file_size_bytes BIGINT DEFAULT 0"
                    )
                )


def _ensure_shop(
    name: str,
    slug: str,
    phone: str,
    address: str,
    primary_color: str,
    secondary_color: str,
    days_valid: int = 30,
) -> Shop:
    shop = Shop.query.filter_by(slug=slug).first()
    if not shop:
        shop = Shop(
            name=name,
            slug=slug,
            phone=phone,
            address=address,
            primary_color=primary_color,
            secondary_color=secondary_color,
            subscription_status="active",
            subscription_expires_at=datetime.utcnow() + timedelta(days=days_valid),
            storage_limit_mb=500,
            is_active=True,
        )
        db.session.add(shop)
        db.session.flush()
    return shop


def _ensure_admin(
    username: str,
    password: str,
    full_name: str,
    role: str,
    shop_id: int | None = None,
) -> Admin:
    admin = Admin.query.filter_by(username=username).first()
    if not admin:
        admin = Admin(
            username=username,
            password_hash=generate_password_hash(password),
            full_name=full_name,
            role=role,
            shop_id=shop_id,
        )
        db.session.add(admin)
        db.session.flush()
    else:
        admin.role = role
        admin.shop_id = shop_id
        admin.password_hash = generate_password_hash(password)
    return admin


def _ensure_customer(shop: Shop, full_name: str, mobile: str) -> Customer:
    customer = Customer.query.filter_by(shop_id=shop.id, mobile_number=mobile).first()
    if not customer:
        customer = Customer(
            shop_id=shop.id,
            full_name=full_name,
            mobile_number=mobile,
        )
        db.session.add(customer)
        db.session.flush()
    return customer


def _ensure_sample_order(
    app,
    shop: Shop,
    customer: Customer,
    tracking_code: str,
    description: str,
    status: str,
    filenames: list[str],
    days_ago: int = 0,
):
    existing = Order.query.filter_by(tracking_code=tracking_code).first()
    if existing:
        return existing

    order = Order(
        shop_id=shop.id,
        customer_id=customer.id,
        tracking_code=tracking_code,
        description=description,
        status=status,
        created_at=datetime.utcnow() - timedelta(days=days_ago),
    )
    db.session.add(order)
    db.session.flush()

    order_dir = os.path.join(
        app.root_path,
        "static",
        "uploads",
        "orders",
        str(shop.id),
        str(order.id),
    )
    os.makedirs(order_dir, exist_ok=True)

    for idx, orig_name in enumerate(filenames, start=1):
        disk_name = f"seed_{order.id}_{idx}.pdf"
        abs_path = os.path.join(order_dir, disk_name)
        with open(abs_path, "wb") as fp:
            fp.write(SAMPLE_PDF_BYTES)

        size_bytes = len(SAMPLE_PDF_BYTES)
        db.session.add(
            OrderFile(
                order_id=order.id,
                file_name=orig_name,
                file_path=f"uploads/orders/{shop.id}/{order.id}/{disk_name}",
                file_size=format_file_size(size_bytes),
                file_size_bytes=size_bytes,
            )
        )

    return order


def seed_database(app=None):
    app = app or create_app()
    with app.app_context():
        db.create_all()
        upgrade_existing_schema_if_needed()

        # ۱. ساخت حساب سوپرادمین
        _ensure_admin(
            username="superadmin",
            password="admin123",
            full_name="مدیر کل پرینت‌باکس",
            role="superadmin",
            shop_id=None,
        )

        # ۲. ساخت چاپخانه نمونه اول: چاپخانه دیجیتال ماسال
        masal_shop = _ensure_shop(
            name="چاپخانه دیجیتال ماسال",
            slug="masal-print",
            phone="01343661122",
            address="گیلان، ماسال، میدان شهدا، جنب پاساژ مرکزی",
            primary_color="#ff6b00",
            secondary_color="#1f4d74",
            days_valid=45,
        )
        _ensure_admin(
            username="masal_admin",
            password="123456",
            full_name="مهدی ملک‌پور (مدیر ماسال)",
            role="shop_admin",
            shop_id=masal_shop.id,
        )

        # ۳. ساخت چاپخانه نمونه دوم: مجتمع چاپ و کپی رشت
        rasht_shop = _ensure_shop(
            name="مجتمع چاپ و کپی رشت",
            slug="rasht-print",
            phone="01333224455",
            address="گیلان، رشت، خیابان منظریه، روبه‌روی دانشکده فنی",
            primary_color="#2563eb",
            secondary_color="#0f172a",
            days_valid=60,
        )
        _ensure_admin(
            username="rasht_admin",
            password="123456",
            full_name="سارا محمدی (مدیر رشت)",
            role="shop_admin",
            shop_id=rasht_shop.id,
        )

        # ۴. مشتریان و سفارش‌های تستی (شامل یک شماره موبایل مشترک بین هر دو چاپخانه)
        shared_mobile = "09111234567"

        c_masal_1 = _ensure_customer(masal_shop, "رضا حسینی", shared_mobile)
        c_masal_2 = _ensure_customer(masal_shop, "مینا نادری", "09123456789")

        c_rasht_1 = _ensure_customer(rasht_shop, "رضا حسینی", shared_mobile)
        c_rasht_2 = _ensure_customer(rasht_shop, "امیر کاظمی", "09351112233")

        _ensure_sample_order(
            app,
            shop=masal_shop,
            customer=c_masal_1,
            tracking_code="MSL10001",
            description="۲ سری جزوه ریاضی مهندسی، پشت و رو، سیاه‌وسفید، سیمی شود.",
            status="pending",
            filenames=["jozveh-riazi-1.pdf", "tamrin-fasl-2.pdf"],
            days_ago=0,
        )
        _ensure_sample_order(
            app,
            shop=masal_shop,
            customer=c_masal_2,
            tracking_code="MSL10002",
            description="چاپ رنگی A4 روی کاغذ گلاسه ۱۳۵ گرم — ۱ نسخه.",
            status="printed",
            filenames=["poster-conference.pdf"],
            days_ago=3,
        )

        _ensure_sample_order(
            app,
            shop=rasht_shop,
            customer=c_rasht_1,
            tracking_code="RSH20001",
            description="پرینت پایان‌نامه یک‌رو سیاه‌وسفید، بدون صحافی.",
            status="pending",
            filenames=["thesis-final-draft.pdf", "abstract-fa.pdf"],
            days_ago=1,
        )
        _ensure_sample_order(
            app,
            shop=rasht_shop,
            customer=c_rasht_2,
            tracking_code="RSH20002",
            description="۳ نسخه فرم قرارداد در سایز A4.",
            status="printed",
            filenames=["contract-template.pdf"],
            days_ago=5,
        )

        db.session.commit()

        print("=" * 62)
        print("✅ پایگاه داده پرینت‌باکس (Multi-Tenant MVP) با موفقیت آماده شد!")
        print("=" * 62)
        print("🔑 پنل سوپرادمین (/superadmin):")
        print("   نام کاربری: superadmin  |  رمز عبور: admin123")
        print("-" * 62)
        print("🏪 چاپخانه ۱: چاپخانه دیجیتال ماسال (/masal-print)")
        print("   مدیر پنل (/admin): masal_admin  |  رمز عبور: 123456")
        print("-" * 62)
        print("🏪 چاپخانه ۲: مجتمع چاپ و کپی رشت (/rasht-print)")
        print("   مدیر پنل (/admin): rasht_admin  |  رمز عبور: 123456")
        print("=" * 62)


if __name__ == "__main__":
    seed_database()
