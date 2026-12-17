from datetime import datetime, timedelta, timezone
from flask_login import UserMixin
from sqlalchemy import func
from app import db, login_manager


def utc_now() -> datetime:
    """زمان فعلی UTC بدون tzinfo جهت سازگاری یکسان با ستون‌های TIMESTAMP دیتابیس."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _default_subscription_expiry():
    return utc_now() + timedelta(days=30)


class Shop(db.Model):
    __tablename__ = "shop"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    slug = db.Column(db.String(80), unique=True, nullable=False, index=True)
    phone = db.Column(db.String(20), nullable=False)
    address = db.Column(db.Text, nullable=False)
    logo_path = db.Column(db.String(255), nullable=True)
    primary_color = db.Column(db.String(10), default="#ff6b00")
    secondary_color = db.Column(db.String(10), default="#1f4d74")

    # فیلدهای مدیریت اشتراک SaaS
    subscription_status = db.Column(db.String(20), nullable=False, default="active")  # trial, active, expired
    subscription_expires_at = db.Column(db.DateTime, nullable=True, default=_default_subscription_expiry)
    storage_limit_mb = db.Column(db.Integer, nullable=False, default=500)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, default=utc_now)

    def is_subscription_valid(self) -> bool:
        """بررسی فعال بودن چاپخانه و معتبر بودن تاریخ اشتراک آن."""
        if not self.is_active:
            return False
        if self.subscription_status == "expired":
            return False
        if self.subscription_status not in ("active", "trial"):
            return False
        if self.subscription_expires_at is None:
            return False
        return self.subscription_expires_at >= utc_now()

    @property
    def days_remaining(self) -> int:
        if not self.subscription_expires_at:
            return 0
        delta = self.subscription_expires_at - utc_now()
        return max(0, delta.days)

    def used_storage_bytes(self) -> int:
        total = (
            db.session.query(func.coalesce(func.sum(OrderFile.file_size_bytes), 0))
            .join(Order, OrderFile.order_id == Order.id)
            .filter(Order.shop_id == self.id)
            .scalar()
        )
        return int(total or 0)

    def used_storage_mb(self) -> float:
        return round(self.used_storage_bytes() / (1024 * 1024), 2)


class Admin(db.Model, UserMixin):
    __tablename__ = "admin"

    id = db.Column(db.Integer, primary_key=True)
    shop_id = db.Column(db.Integer, db.ForeignKey("shop.id"), nullable=True, index=True)
    role = db.Column(db.String(20), nullable=False, default="shop_admin")  # superadmin | shop_admin
    full_name = db.Column(db.String(100), nullable=False)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=utc_now)

    shop = db.relationship("Shop", backref=db.backref("admins", lazy=True))

    @property
    def is_superadmin(self) -> bool:
        return self.role == "superadmin"

    @property
    def is_shop_admin(self) -> bool:
        return self.role == "shop_admin" and self.shop_id is not None


class Customer(db.Model):
    __tablename__ = "customer"
    __table_args__ = (
        db.UniqueConstraint("shop_id", "mobile_number", name="uq_shop_customer_mobile"),
    )

    id = db.Column(db.Integer, primary_key=True)
    shop_id = db.Column(db.Integer, db.ForeignKey("shop.id"), nullable=False, index=True)
    full_name = db.Column(db.String(100), nullable=False)
    mobile_number = db.Column(db.String(15), nullable=False)
    created_at = db.Column(db.DateTime, default=utc_now)

    shop = db.relationship("Shop", backref=db.backref("customers", lazy=True))


class Order(db.Model):
    __tablename__ = "order"

    id = db.Column(db.Integer, primary_key=True)
    shop_id = db.Column(db.Integer, db.ForeignKey("shop.id"), nullable=False, index=True)
    customer_id = db.Column(db.Integer, db.ForeignKey("customer.id"), nullable=False, index=True)

    tracking_code = db.Column(db.String(20), unique=True, nullable=False, index=True)
    description = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(20), default="pending")
    created_at = db.Column(db.DateTime, default=utc_now)

    shop = db.relationship("Shop", backref=db.backref("orders", lazy=True))
    customer = db.relationship("Customer", backref=db.backref("orders", lazy=True))


class OrderFile(db.Model):
    __tablename__ = "order_file"

    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey("order.id"), nullable=False, index=True)

    file_name = db.Column(db.String(255), nullable=False)
    file_path = db.Column(db.String(255), nullable=False)
    file_size = db.Column(db.String(20), nullable=True)
    file_size_bytes = db.Column(db.BigInteger, nullable=True, default=0)
    uploaded_at = db.Column(db.DateTime, default=utc_now)

    order = db.relationship(
        "Order",
        backref=db.backref("files", lazy=True, cascade="all, delete-orphan"),
    )


@login_manager.user_loader
def load_user(admin_id):
    try:
        return db.session.get(Admin, int(admin_id))
    except (TypeError, ValueError):
        return None
