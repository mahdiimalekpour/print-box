from datetime import datetime, timedelta

from flask import Blueprint, flash, redirect, render_template, request, url_for
from werkzeug.security import generate_password_hash

from app import db
from app.models import Admin, Order, Shop
from app.utils import normalize_slug, superadmin_required, to_english_digits, validate_slug

superadmin_bp = Blueprint("superadmin", __name__, url_prefix="/superadmin")


@superadmin_bp.route("/", methods=["GET"])
@superadmin_required
def dashboard():
    search = request.args.get("search", "").strip()
    query = Shop.query
    if search:
        query = query.filter(
            db.or_(
                Shop.name.ilike(f"%{search}%"),
                Shop.slug.ilike(f"%{search}%"),
                Shop.phone.ilike(f"%{search}%"),
            )
        )

    shops = query.order_by(Shop.id.desc()).all()

    all_shops = Shop.query.all()
    total_shops = len(all_shops)
    valid_shops = sum(1 for s in all_shops if s.is_subscription_valid())
    expired_or_blocked_shops = total_shops - valid_shops
    total_orders = Order.query.count()

    return render_template(
        "superadmin/dashboard.html",
        shops=shops,
        search=search,
        total_shops=total_shops,
        valid_shops=valid_shops,
        expired_or_blocked_shops=expired_or_blocked_shops,
        total_orders=total_orders,
    )


@superadmin_bp.route("/shops/create", methods=["POST"])
@superadmin_required
def create_shop():
    name = request.form.get("name", "").strip()
    slug = normalize_slug(request.form.get("slug", ""))
    phone = to_english_digits(request.form.get("phone", "")).strip()
    address = request.form.get("address", "").strip()
    subscription_status = request.form.get("subscription_status", "active").strip()
    subscription_days_raw = to_english_digits(request.form.get("subscription_days", "30")).strip()
    storage_limit_raw = to_english_digits(request.form.get("storage_limit_mb", "500")).strip()

    admin_full_name = request.form.get("admin_full_name", "").strip()
    admin_username = to_english_digits(request.form.get("admin_username", "")).strip().lower()
    admin_password = request.form.get("admin_password", "").strip()

    # ۱. بررسی فیلدهای اجباری
    if not all([name, slug, phone, address, admin_full_name, admin_username, admin_password]):
        flash("لطفاً تمام فیلدهای ستاره‌دار چاپخانه و مدیر آن را تکمیل کنید.", "danger")
        return redirect(url_for("superadmin.dashboard"))

    # ۲. اعتبارسنجی Slug و عدم تکرار آن
    slug_ok, slug_err = validate_slug(slug)
    if not slug_ok:
        flash(slug_err, "danger")
        return redirect(url_for("superadmin.dashboard"))

    if Shop.query.filter_by(slug=slug).first():
        flash(f"چاپخانه‌ای با آدرس اختصاصی «{slug}» قبلاً ثبت شده است.", "danger")
        return redirect(url_for("superadmin.dashboard"))

    # ۳. اعتبارسنجی اطلاعات ادمین چاپخانه
    if len(admin_username) < 3:
        flash("نام کاربری مدیر چاپخانه باید حداقل ۳ کاراکتر باشد.", "danger")
        return redirect(url_for("superadmin.dashboard"))

    if Admin.query.filter_by(username=admin_username).first():
        flash(f"نام کاربری «{admin_username}» قبلاً در سیستم ثبت شده است.", "danger")
        return redirect(url_for("superadmin.dashboard"))

    if len(admin_password) < 6:
        flash("رمز عبور مدیر چاپخانه باید حداقل ۶ کاراکتر باشد.", "danger")
        return redirect(url_for("superadmin.dashboard"))

    # ۴. اعتبارسنجی وضعیت، روزهای اشتراک و سقف فضا
    if subscription_status not in ("active", "trial", "expired"):
        subscription_status = "active"

    try:
        subscription_days = max(0, min(3650, int(subscription_days_raw or 30)))
    except ValueError:
        subscription_days = 30

    try:
        storage_limit_mb = max(50, min(100000, int(storage_limit_raw or 500)))
    except ValueError:
        storage_limit_mb = 500

    if subscription_status == "expired" or subscription_days == 0:
        expires_at = datetime.utcnow() - timedelta(minutes=1)
    else:
        expires_at = datetime.utcnow() + timedelta(days=subscription_days)

    try:
        new_shop = Shop(
            name=name,
            slug=slug,
            phone=phone,
            address=address,
            subscription_status=subscription_status,
            subscription_expires_at=expires_at,
            storage_limit_mb=storage_limit_mb,
            is_active=True,
        )
        db.session.add(new_shop)
        db.session.flush()

        new_admin = Admin(
            shop_id=new_shop.id,
            role="shop_admin",
            full_name=admin_full_name,
            username=admin_username,
            password_hash=generate_password_hash(admin_password),
        )
        db.session.add(new_admin)
        db.session.commit()

        flash(
            f"چاپخانه «{new_shop.name}» با آدرس /{new_shop.slug} و مدیر «{new_admin.username}» با موفقیت ایجاد شد.",
            "success",
        )
    except Exception:
        db.session.rollback()
        flash("خطایی هنگام ایجاد چاپخانه در پایگاه داده رخ داد.", "danger")

    return redirect(url_for("superadmin.dashboard"))


@superadmin_bp.route("/shops/<int:shop_id>/extend", methods=["POST"])
@superadmin_required
def extend_subscription(shop_id: int):
    shop = db.session.get(Shop, shop_id)
    if not shop:
        flash("چاپخانه مورد نظر یافت نشد.", "danger")
        return redirect(url_for("superadmin.dashboard"))

    period = request.form.get("period", "30d").strip()
    if period == "1y":
        days = 365
        period_label = "۱ سال (۳۶۵ روز)"
    else:
        days = 30
        period_label = "۳۰ روز"

    now = datetime.utcnow()
    base_time = (
        shop.subscription_expires_at
        if (shop.subscription_expires_at and shop.subscription_expires_at > now)
        else now
    )
    shop.subscription_expires_at = base_time + timedelta(days=days)
    if shop.subscription_status == "expired":
        shop.subscription_status = "active"

    db.session.commit()
    flash(f"اشتراک چاپخانه «{shop.name}» به مدت {period_label} تمدید شد.", "success")
    return redirect(url_for("superadmin.dashboard"))


@superadmin_bp.route("/shops/<int:shop_id>/toggle-active", methods=["POST"])
@superadmin_required
def toggle_shop_active(shop_id: int):
    shop = db.session.get(Shop, shop_id)
    if not shop:
        flash("چاپخانه مورد نظر یافت نشد.", "danger")
        return redirect(url_for("superadmin.dashboard"))

    shop.is_active = not shop.is_active
    db.session.commit()

    state_label = "فعال" if shop.is_active else "غیرفعال (مسدود)"
    flash(f"وضعیت چاپخانه «{shop.name}» به «{state_label}» تغییر یافت.", "success")
    return redirect(url_for("superadmin.dashboard"))
