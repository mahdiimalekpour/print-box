import csv
import io
import os
import shutil
import uuid
import zipfile

from flask import (
    Blueprint,
    Response,
    abort,
    current_app,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    send_file,
    url_for,
)
from flask_login import current_user, login_required, login_user, logout_user
from werkzeug.security import check_password_hash

from app import db
from app.models import Admin, Customer, Order, OrderFile, Shop
from app.utils import (
    JALALI_MONTH_NAMES,
    allowed_file_extension,
    current_jalali_year,
    format_file_size,
    generate_qr_png_bytes,
    generate_unique_tracking_code,
    gregorian_to_jalali_month_index,
    is_valid_hex_color,
    jalali_year_gregorian_bounds,
    normalize_iran_mobile,
    shop_admin_required,
    to_english_digits,
    to_jalali,
)

main = Blueprint("main", __name__)


def _is_safe_next_url(target: str | None) -> bool:
    return bool(target and target.startswith("/") and not target.startswith("//"))


def _resolve_order_file_abs_path(relative_static_path: str) -> str:
    static_root = os.path.abspath(os.path.join(current_app.root_path, "static"))
    normalized_rel = relative_static_path.replace("\\", "/").lstrip("/")
    candidate = os.path.abspath(os.path.join(static_root, normalized_rel))
    if not candidate.startswith(static_root + os.sep):
        abort(403)
    return candidate


def _sanitize_csv_cell(val: str) -> str:
    text = str(val or "")
    if text and text[0] in ("=", "+", "-", "@"):
        return "'" + text
    return text


# ==========================================
# صفحه اصلی پلتفرم (Landing) و صفحه اختصاصی چاپخانه (/<shop_slug>)
# ==========================================

@main.route("/", methods=["GET"])
def landing():
    shops = Shop.query.order_by(Shop.id.asc()).all()
    return render_template("landing.html", shops=shops)


@main.route("/<string:shop_slug>", methods=["GET", "POST"])
def shop_upload(shop_slug: str):
    shop = Shop.query.filter_by(slug=shop_slug.strip().lower()).first_or_404()

    if not shop.is_subscription_valid():
        if request.method == "POST":
            return (
                jsonify(
                    {
                        "status": "error",
                        "message": "سرویس این چاپخانه موقتاً غیرفعال است.",
                    }
                ),
                403,
            )
        return render_template("shop_inactive.html", shop=shop), 403

    if request.method == "POST":
        name = (request.form.get("name") or "").strip()
        raw_phone = (request.form.get("phone") or "").strip()
        desc = (request.form.get("desc") or "").strip()
        raw_files = request.files.getlist("files[]")
        uploaded_files = [f for f in raw_files if f and f.filename and f.filename.strip()]

        if not name or len(name) > 100:
            return (
                jsonify(
                    {
                        "status": "error",
                        "message": "لطفاً نام و نام‌خانوادگی معتبر (حداکثر ۱۰۰ کاراکتر) وارد کنید.",
                    }
                ),
                400,
            )

        normalized_phone = normalize_iran_mobile(raw_phone)
        if not normalized_phone:
            return (
                jsonify(
                    {
                        "status": "error",
                        "message": "شماره موبایل معتبر نیست. لطفاً شماره را با فرمت ۱۱ رقمی 09xxxxxxxxx وارد کنید.",
                    }
                ),
                400,
            )

        if not uploaded_files:
            return (
                jsonify(
                    {
                        "status": "error",
                        "message": "لطفاً حداقل یک فایل برای چاپ انتخاب کنید.",
                    }
                ),
                400,
            )

        allowed_exts = current_app.config["ALLOWED_ORDER_EXTENSIONS"]
        for file in uploaded_files:
            if not allowed_file_extension(file.filename, allowed_exts):
                allowed_list = ", ".join(sorted(ext.upper() for ext in allowed_exts))
                return (
                    jsonify(
                        {
                            "status": "error",
                            "message": f"فرمت فایل «{file.filename}» مجاز نیست. فرمت‌های مجاز: {allowed_list}",
                        }
                    ),
                    400,
                )

        upload_folder = None
        try:
            # ۱. بررسی مشتری در محدوده همین چاپخانه (Multi-Tenant Customer Scope)
            customer = Customer.query.filter_by(
                shop_id=shop.id,
                mobile_number=normalized_phone,
            ).first()
            if not customer:
                customer = Customer(
                    shop_id=shop.id,
                    full_name=name,
                    mobile_number=normalized_phone,
                )
                db.session.add(customer)
                db.session.flush()
            else:
                customer.full_name = name

            # ۲. ساخت رکورد سفارش جدید با کد پیگیری یکتا
            tracking_code = generate_unique_tracking_code(8)
            order = Order(
                shop_id=shop.id,
                customer_id=customer.id,
                tracking_code=tracking_code,
                description=desc,
                status="pending",
            )
            db.session.add(order)
            db.session.flush()

            # ۳. ذخیره‌سازی امن فایل‌ها و بررسی سقف حجم مجاز چاپخانه
            upload_folder = os.path.join(
                current_app.root_path,
                "static",
                "uploads",
                "orders",
                str(shop.id),
                str(order.id),
            )
            os.makedirs(upload_folder, exist_ok=True)

            max_upload_bytes = current_app.config["MAX_CONTENT_LENGTH"]
            shop_limit_bytes = (shop.storage_limit_mb or 500) * 1024 * 1024
            existing_shop_bytes = shop.used_storage_bytes()
            batch_bytes = 0

            for file in uploaded_files:
                original_name = os.path.basename(file.filename.strip())
                ext = original_name.rsplit(".", 1)[1].lower().strip()
                unique_filename = f"{uuid.uuid4().hex}.{ext}"
                file_abs_path = os.path.join(upload_folder, unique_filename)

                file.save(file_abs_path)
                size_bytes = os.path.getsize(file_abs_path)
                batch_bytes += size_bytes

                if size_bytes == 0:
                    db.session.rollback()
                    shutil.rmtree(upload_folder, ignore_errors=True)
                    return (
                        jsonify(
                            {
                                "status": "error",
                                "message": f"فایل «{original_name}» خالی (۰ بایت) است.",
                            }
                        ),
                        400,
                    )

                if batch_bytes > max_upload_bytes:
                    db.session.rollback()
                    shutil.rmtree(upload_folder, ignore_errors=True)
                    max_mb = current_app.config.get("MAX_UPLOAD_MB", 50)
                    return (
                        jsonify(
                            {
                                "status": "error",
                                "message": f"مجموع حجم فایل‌های ارسالی بیش از سقف مجاز ({max_mb} مگابایت) است.",
                            }
                        ),
                        413,
                    )

                if existing_shop_bytes + batch_bytes > shop_limit_bytes:
                    db.session.rollback()
                    shutil.rmtree(upload_folder, ignore_errors=True)
                    return (
                        jsonify(
                            {
                                "status": "error",
                                "message": "ظرفیت فضای ذخیره‌سازی این چاپخانه تکمیل شده است. لطفاً به مدیر چاپخانه اطلاع دهید.",
                            }
                        ),
                        400,
                    )

                order_file = OrderFile(
                    order_id=order.id,
                    file_name=original_name,
                    file_path=f"uploads/orders/{shop.id}/{order.id}/{unique_filename}",
                    file_size=format_file_size(size_bytes),
                    file_size_bytes=size_bytes,
                )
                db.session.add(order_file)

            db.session.commit()
            return jsonify({"status": "success", "tracking_code": tracking_code})

        except Exception:
            db.session.rollback()
            if upload_folder and os.path.isdir(upload_folder):
                shutil.rmtree(upload_folder, ignore_errors=True)
            return (
                jsonify(
                    {
                        "status": "error",
                        "message": "خطایی در ثبت سفارش رخ داد. لطفاً دوباره تلاش کنید.",
                    }
                ),
                500,
            )

    return render_template("index.html", shop=shop)


# ==========================================
# ورود و خروج پنل مدیریت (مشترک ادمین چاپخانه و سوپرادمین)
# ==========================================

@main.route("/admin")
def admin_index():
    if current_user.is_authenticated and current_user.role == "superadmin":
        return redirect(url_for("superadmin.dashboard"))
    return redirect(url_for("main.admin_dashboard"))


@main.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if current_user.is_authenticated:
        if current_user.role == "superadmin":
            return redirect(url_for("superadmin.dashboard"))
        return redirect(url_for("main.admin_dashboard"))

    if request.method == "POST":
        username = to_english_digits(request.form.get("username", "")).strip().lower()
        password = request.form.get("password", "").strip()

        admin = Admin.query.filter(db.func.lower(Admin.username) == username).first()

        if admin and check_password_hash(admin.password_hash, password):
            login_user(admin)
            next_page = request.args.get("next")

            if admin.role == "superadmin":
                if _is_safe_next_url(next_page) and next_page.startswith("/superadmin"):
                    return redirect(next_page)
                return redirect(url_for("superadmin.dashboard"))

            if _is_safe_next_url(next_page) and not next_page.startswith("/superadmin"):
                return redirect(next_page)
            return redirect(url_for("main.admin_dashboard"))

        flash("نام کاربری یا رمز عبور اشتباه است.", "danger")

    return render_template("admin/login.html")


@main.route("/admin/logout", methods=["GET", "POST"])
@login_required
def admin_logout():
    logout_user()
    flash("با موفقیت از حساب کاربری خارج شدید.", "success")
    return redirect(url_for("main.admin_login"))


# ==========================================
# بخش مدیریت چاپخانه (ایزوله‌شده روی current_user.shop_id)
# ==========================================

@main.route("/admin/dashboard")
@shop_admin_required
def admin_dashboard():
    shop_id = current_user.shop_id

    total_orders = Order.query.filter_by(shop_id=shop_id).count()
    printed_orders = Order.query.filter_by(shop_id=shop_id, status="printed").count()
    pending_orders = Order.query.filter_by(shop_id=shop_id, status="pending").count()
    total_customers = Customer.query.filter_by(shop_id=shop_id).count()

    recent_orders = (
        Order.query.filter_by(shop_id=shop_id)
        .order_by(Order.created_at.desc())
        .limit(5)
        .all()
    )

    # محاسبه نمودار سالانه بر اساس سال و ماه شمسی واقعی (فروردین تا اسفند)
    jalali_year = current_jalali_year()
    start_dt, end_dt = jalali_year_gregorian_bounds(jalali_year)

    prints_data = [0] * 12
    customers_data = [0] * 12

    printed_this_year = Order.query.filter(
        Order.shop_id == shop_id,
        Order.status == "printed",
        Order.created_at >= start_dt,
        Order.created_at < end_dt,
    ).all()

    for order in printed_this_year:
        if order.created_at:
            month_idx = gregorian_to_jalali_month_index(order.created_at)
            prints_data[month_idx] += 1

    customers_this_year = Customer.query.filter(
        Customer.shop_id == shop_id,
        Customer.created_at >= start_dt,
        Customer.created_at < end_dt,
    ).all()

    for customer in customers_this_year:
        if customer.created_at:
            month_idx = gregorian_to_jalali_month_index(customer.created_at)
            customers_data[month_idx] += 1

    return render_template(
        "admin/dashboard.html",
        total_orders=total_orders,
        printed_orders=printed_orders,
        pending_orders=pending_orders,
        total_customers=total_customers,
        recent_orders=recent_orders,
        chart_labels=JALALI_MONTH_NAMES,
        prints_data=prints_data,
        customers_data=customers_data,
        jalali_year=jalali_year,
    )


@main.route("/admin/orders")
@shop_admin_required
def admin_orders():
    shop_id = current_user.shop_id
    search = request.args.get("search", "").strip()
    status = request.args.get("status", "all").strip()
    page = request.args.get("page", 1, type=int)

    query = Order.query.join(Customer).filter(Order.shop_id == shop_id)

    if search:
        search_digits = to_english_digits(search)
        query = query.filter(
            db.or_(
                Order.tracking_code.ilike(f"%{search_digits}%"),
                Customer.full_name.ilike(f"%{search}%"),
                Customer.mobile_number.ilike(f"%{search_digits}%"),
            )
        )

    if status in ("pending", "printed"):
        query = query.filter(Order.status == status)
    else:
        status = "all"

    orders = query.order_by(Order.created_at.desc()).paginate(
        page=page,
        per_page=10,
        error_out=False,
    )

    if request.headers.get("X-Requested-With") == "XMLHttpRequest":
        return render_template(
            "admin/partials/orders_table.html",
            orders=orders,
            search=search,
            status=status,
        )

    return render_template(
        "admin/orders.html",
        orders=orders,
        search=search,
        status=status,
    )


@main.route("/admin/orders/<int:order_id>")
@shop_admin_required
def admin_order_detail(order_id: int):
    Order.query.filter_by(id=order_id, shop_id=current_user.shop_id).first_or_404()
    return redirect(url_for("main.admin_orders"))


@main.route("/admin/api/orders/<int:order_id>", methods=["GET"])
@shop_admin_required
def api_order_detail(order_id: int):
    order = Order.query.filter_by(
        id=order_id,
        shop_id=current_user.shop_id,
    ).first_or_404()

    files_payload = [
        {
            "id": f.id,
            "name": f.file_name,
            "size": f.file_size or "",
            "download_url": url_for("main.download_order_file", file_id=f.id),
        }
        for f in order.files
    ]

    return jsonify(
        {
            "status": "success",
            "order": {
                "id": order.id,
                "tracking_code": order.tracking_code,
                "order_status": order.status,
                "customer_name": order.customer.full_name if order.customer else "-",
                "customer_phone": order.customer.mobile_number if order.customer else "-",
                "created_at_jalali": to_jalali(order.created_at, "%Y/%m/%d - %H:%M"),
                "description": order.description
                if (order.description and order.description.strip())
                else "مشتری توضیحی وارد نکرده است.",
                "files_count": len(files_payload),
                "download_zip_url": url_for("main.download_order_zip", order_id=order.id),
                "files": files_payload,
            },
        }
    )


@main.route("/admin/orders/<int:order_id>/toggle-status", methods=["POST"])
@shop_admin_required
def toggle_order_status(order_id: int):
    order = Order.query.filter_by(
        id=order_id,
        shop_id=current_user.shop_id,
    ).first_or_404()
    order.status = "pending" if order.status == "printed" else "printed"
    db.session.commit()
    return redirect(request.referrer or url_for("main.admin_orders"))


@main.route("/admin/api/orders/<int:order_id>/toggle-status", methods=["POST"])
@shop_admin_required
def api_toggle_order_status(order_id: int):
    order = Order.query.filter_by(
        id=order_id,
        shop_id=current_user.shop_id,
    ).first_or_404()
    order.status = "pending" if order.status == "printed" else "printed"
    db.session.commit()
    return jsonify(
        {
            "status": "success",
            "success": True,
            "order_id": order.id,
            "order_status": order.status,
        }
    )


@main.route("/admin/files/<int:file_id>/download", methods=["GET"])
@shop_admin_required
def download_order_file(file_id: int):
    order_file = (
        OrderFile.query.join(Order, OrderFile.order_id == Order.id)
        .filter(
            OrderFile.id == file_id,
            Order.shop_id == current_user.shop_id,
        )
        .first_or_404()
    )

    abs_path = _resolve_order_file_abs_path(order_file.file_path)
    if not os.path.isfile(abs_path):
        flash("فایل مورد نظر روی سرور یافت نشد.", "danger")
        return redirect(url_for("main.admin_orders"))

    return send_file(
        abs_path,
        as_attachment=True,
        download_name=order_file.file_name,
    )


@main.route("/admin/orders/<int:order_id>/download-zip", methods=["GET"])
@shop_admin_required
def download_order_zip(order_id: int):
    order = Order.query.filter_by(
        id=order_id,
        shop_id=current_user.shop_id,
    ).first_or_404()

    if not order.files:
        flash("هیچ فایلی برای این سفارش ثبت نشده است.", "warning")
        return redirect(url_for("main.admin_orders"))

    zip_buffer = io.BytesIO()
    used_names: dict[str, int] = {}
    added_count = 0

    with zipfile.ZipFile(zip_buffer, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        for f in order.files:
            abs_path = _resolve_order_file_abs_path(f.file_path)
            if not os.path.isfile(abs_path):
                continue

            arc_name = os.path.basename(f.file_name) or f"file_{f.id}"
            if arc_name in used_names:
                used_names[arc_name] += 1
                stem, dot, ext = arc_name.rpartition(".")
                if dot:
                    arc_name = f"{stem}_{used_names[arc_name]}.{ext}"
                else:
                    arc_name = f"{arc_name}_{used_names[arc_name]}"
            else:
                used_names[arc_name] = 1

            zf.write(abs_path, arcname=arc_name)
            added_count += 1

    if added_count == 0:
        flash("فایل‌های فیزیکی این سفارش روی سرور یافت نشدند.", "danger")
        return redirect(url_for("main.admin_orders"))

    zip_buffer.seek(0)
    return send_file(
        zip_buffer,
        mimetype="application/zip",
        as_attachment=True,
        download_name=f"PrintBox-{order.tracking_code}.zip",
    )


@main.route("/admin/users", methods=["GET"])
@shop_admin_required
def admin_users():
    shop_id = current_user.shop_id
    search = request.args.get("search", "").strip()
    page = request.args.get("page", 1, type=int)

    query = Customer.query.filter_by(shop_id=shop_id)

    if search:
        search_digits = to_english_digits(search)
        query = query.filter(
            db.or_(
                Customer.full_name.ilike(f"%{search}%"),
                Customer.mobile_number.ilike(f"%{search_digits}%"),
            )
        )

    users = query.order_by(Customer.created_at.desc()).paginate(
        page=page,
        per_page=10,
        error_out=False,
    )

    return render_template(
        "admin/users.html",
        users=users,
        search=search,
    )


@main.route("/admin/users/export", methods=["GET"])
@shop_admin_required
def export_admin_users():
    shop = current_user.shop
    customers = (
        Customer.query.filter_by(shop_id=shop.id)
        .order_by(Customer.created_at.desc())
        .all()
    )

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "نام مشتری",
            "شماره موبایل",
            "تاریخ عضویت (شمسی)",
            "تعداد سفارشات",
            "تاریخ آخرین سفارش (شمسی)",
        ]
    )

    for customer in customers:
        sorted_orders = sorted(
            customer.orders,
            key=lambda o: o.created_at or customer.created_at,
        )
        orders_count = len(sorted_orders)
        last_order_dt = sorted_orders[-1].created_at if orders_count > 0 else None

        writer.writerow(
            [
                _sanitize_csv_cell(customer.full_name),
                _sanitize_csv_cell(customer.mobile_number),
                to_jalali(customer.created_at, "%Y/%m/%d"),
                orders_count,
                to_jalali(last_order_dt, "%Y/%m/%d") if last_order_dt else "-",
            ]
        )

    csv_bytes = output.getvalue().encode("utf-8-sig")
    filename = f"customers-{shop.slug}.csv"

    return Response(
        csv_bytes,
        mimetype="text/csv; charset=utf-8-sig",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
        },
    )


@main.route("/admin/settings", methods=["GET", "POST"])
@shop_admin_required
def admin_settings():
    shop = current_user.shop

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        phone = to_english_digits(request.form.get("phone", "")).strip()
        address = request.form.get("address", "").strip()
        primary_color = request.form.get("primary_color", shop.primary_color).strip()
        secondary_color = request.form.get("secondary_color", shop.secondary_color).strip()

        if not name or not phone or not address:
            flash("نام، شماره تماس و آدرس چاپخانه نمی‌توانند خالی باشند.", "danger")
            return redirect(url_for("main.admin_settings"))

        if is_valid_hex_color(primary_color):
            shop.primary_color = primary_color
        if is_valid_hex_color(secondary_color):
            shop.secondary_color = secondary_color

        shop.name = name
        shop.phone = phone
        shop.address = address

        if "logo" in request.files:
            logo_file = request.files["logo"]
            if logo_file and logo_file.filename and logo_file.filename.strip():
                allowed_logos = current_app.config["ALLOWED_LOGO_EXTENSIONS"]
                if not allowed_file_extension(logo_file.filename, allowed_logos):
                    flash("فرمت لوگو فقط می‌تواند PNG یا JPG باشد.", "danger")
                    return redirect(url_for("main.admin_settings"))

                ext = logo_file.filename.rsplit(".", 1)[1].lower().strip()
                filename = f"logo_shop_{shop.id}_{uuid.uuid4().hex[:8]}.{ext}"
                upload_folder = os.path.join(current_app.root_path, "static", "uploads")
                os.makedirs(upload_folder, exist_ok=True)
                file_path = os.path.join(upload_folder, filename)
                logo_file.save(file_path)
                shop.logo_path = f"uploads/{filename}"

        db.session.commit()
        flash("تنظیمات چاپخانه با موفقیت ذخیره شد.", "success")
        return redirect(url_for("main.admin_settings"))

    shop_public_url = url_for("main.shop_upload", shop_slug=shop.slug, _external=True)
    return render_template(
        "admin/settings.html",
        shop=shop,
        shop_public_url=shop_public_url,
    )


@main.route("/admin/settings/qr.png", methods=["GET"])
@shop_admin_required
def shop_qr_code():
    shop = current_user.shop
    shop_public_url = url_for("main.shop_upload", shop_slug=shop.slug, _external=True)
    qr_buf = generate_qr_png_bytes(shop_public_url)

    as_download = request.args.get("download") == "1"
    return send_file(
        qr_buf,
        mimetype="image/png",
        as_attachment=as_download,
        download_name=f"printbox-{shop.slug}-qr.png",
    )
