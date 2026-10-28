import os
import random
import string
import uuid
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, current_app
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.security import check_password_hash
from werkzeug.utils import secure_filename
from datetime import datetime
from sqlalchemy import extract
from app import db
from app.models import Shop, Customer, Order, OrderFile, Admin

main = Blueprint("main", __name__)

# فرمت‌های مجاز برای عکس لوگو
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# ==========================================
# بخش مشتریان (عمومی)
# ==========================================

@main.route("/", methods=["GET", "POST"])
def index():
    # دریافت اطلاعات چاپخانه برای نمایش هدر و رنگ‌ها در گوشی مشتری
    shop = Shop.query.first()
    
    if not shop:
        shop = Shop(name="آوین", phone="ثبت نشده", address="ثبت نشده")
        db.session.add(shop)
        db.session.commit()

    if request.method == "POST":
        name = request.form.get("name")
        phone = request.form.get("phone")
        desc = request.form.get("desc")
        uploaded_files = request.files.getlist("files[]")

        # بررسی اینکه فیلدهای ضروری خالی نباشند
        if not name or not phone or not uploaded_files:
            return jsonify({"status": "error", "message": "لطفا نام، شماره تماس و حداقل یک فایل را وارد کنید."})

        try:
            # ۱. بررسی مشتری (اگر با این شماره قبلا ثبت نام کرده، پیداش میکنیم، وگرنه جدید میسازیم)
            customer = Customer.query.filter_by(mobile_number=phone).first()
            if not customer:
                customer = Customer(shop_id=shop.id, full_name=name, mobile_number=phone)
                db.session.add(customer)
                db.session.flush() # دریافت آی‌دی مشتری قبل از کامیت نهایی
            else:
                # در صورتی که مشتری نام خود را تغییر داده بود آپدیت میکنیم
                customer.full_name = name

            # ۲. ساخت سفارش جدید
            # تولید یک کد پیگیری یکتا (۸ حرفی شامل اعداد و حروف)
            tracking_code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))
            
            order = Order(
                shop_id=shop.id,
                customer_id=customer.id,
                tracking_code=tracking_code,
                description=desc,
                status="pending"
            )
            db.session.add(order)
            db.session.flush() # دریافت آی‌دی سفارش

            # ۳. ذخیره سازی فایل‌ها
            # یک پوشه مجزا برای فایل‌های هر سفارش می‌سازیم
            upload_folder = os.path.join(current_app.root_path, 'static', 'uploads', 'orders', str(order.id))
            os.makedirs(upload_folder, exist_ok=True)

            for file in uploaded_files:
                if file and file.filename:
                    # ایجاد یک نام یونیک برای جلوگیری از تداخل و مشکل با کاراکترهای فارسی در سرور
                    ext = os.path.splitext(file.filename)[1]
                    unique_filename = f"{uuid.uuid4().hex}{ext}"
                    file_path = os.path.join(upload_folder, unique_filename)
                    
                    # ذخیره فایل در پوشه ساخته شده
                    file.save(file_path)
                    
                    # محاسبه حجم فایل به صورت هوشمند (مگابایت یا کیلوبایت)
                    size_bytes = os.path.getsize(file_path)
                    size_mb = size_bytes / (1024 * 1024)
                    size_str = f"{size_mb:.2f} MB" if size_mb >= 1 else f"{(size_bytes / 1024):.0f} KB"

                    # ثبت مشخصات فایل در دیتابیس
                    order_file = OrderFile(
                        order_id=order.id,
                        file_name=file.filename, # حفظ نام اصلی برای نمایش به ادمین
                        file_path=f"uploads/orders/{order.id}/{unique_filename}",
                        file_size=size_str
                    )
                    db.session.add(order_file)

            # ۴. کامیت نهایی در دیتابیس
            db.session.commit()
            
            return jsonify({
                "status": "success", 
                "tracking_code": tracking_code
            })
            
        except Exception as e:
            db.session.rollback() # لغو تغییرات در صورت بروز خطا
            return jsonify({"status": "error", "message": "خطایی در سیستم رخ داد، لطفا مجددا تلاش کنید."})

    # فایل قالب صفحه مشتری
    return render_template("index.html", shop=shop)


# ==========================================
# بخش مدیریت (ادمین)
# ==========================================

@main.route("/admin")
def admin_index():
    return redirect(url_for("main.admin_dashboard"))

@main.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if current_user.is_authenticated:
        return redirect(url_for("main.admin_dashboard"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()

        admin = Admin.query.filter_by(username=username).first()

        if admin and check_password_hash(admin.password_hash, password):
            login_user(admin)
            next_page = request.args.get("next")
            return redirect(next_page or url_for("main.admin_dashboard"))

        flash("نام کاربری یا رمز عبور اشتباه است.", "danger")

    return render_template("admin/login.html")

@main.route("/admin/logout")
@login_required
def admin_logout():
    logout_user()
    return redirect(url_for("main.admin_login"))

@main.route("/admin/dashboard")
@login_required
def admin_dashboard():
    # ۱. آمارهای کلی بالای داشبورد
    total_orders = Order.query.count()
    printed_orders = Order.query.filter_by(status="printed").count()
    pending_orders = Order.query.filter_by(status="pending").count()
    total_customers = Customer.query.count()

    recent_orders = (
        Order.query
        .order_by(Order.created_at.desc())
        .limit(5)
        .all()
    )

    # ۲. پردازش داده‌های واقعی برای نمودار Chart.js
    current_year = datetime.now().year
    
    prints_data = [0] * 12
    customers_data = [0] * 12
    
    printed_this_year = Order.query.filter(
        Order.status == "printed",
        extract('year', Order.created_at) == current_year
    ).all()
    
    for order in printed_this_year:
        month_index = order.created_at.month - 1  
        prints_data[month_index] += 1
        
    customers_this_year = Customer.query.filter(
        extract('year', Customer.created_at) == current_year
    ).all()
    
    for customer in customers_this_year:
        month_index = customer.created_at.month - 1
        customers_data[month_index] += 1

    chart_labels = [
        "فروردین", "اردیبهشت", "خرداد", "تیر", "مرداد", "شهریور", 
        "مهر", "آبان", "آذر", "دی", "بهمن", "اسفند"
    ]

    return render_template(
        "admin/dashboard.html",
        total_orders=total_orders,
        printed_orders=printed_orders,
        pending_orders=pending_orders,
        total_customers=total_customers,
        recent_orders=recent_orders,
        chart_labels=chart_labels,
        prints_data=prints_data,
        customers_data=customers_data,
    )

@main.route("/admin/orders")
@login_required
def admin_orders():
    search = request.args.get("search", "").strip()
    status = request.args.get("status", "all")
    page = request.args.get("page", 1, type=int)

    query = Order.query.join(Customer)

    if search:
        query = query.filter(
            db.or_(
                Order.tracking_code.ilike(f"%{search}%"),
                Customer.full_name.ilike(f"%{search}%"),
                Customer.mobile_number.ilike(f"%{search}%"),
            )
        )

    if status != "all":
        query = query.filter(Order.status == status)

    orders = (
        query
        .order_by(Order.created_at.desc())
        .paginate(page=page, per_page=10, error_out=False)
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
@login_required
def admin_order_detail(order_id):
    return redirect(url_for("main.admin_orders"))

@main.route("/admin/orders/<int:order_id>/toggle-status", methods=["POST"])
@login_required
def toggle_order_status(order_id):
    order = Order.query.get_or_404(order_id)
    order.status = "pending" if order.status == "printed" else "printed"
    db.session.commit()
    return redirect(request.referrer or url_for("main.admin_orders"))

@main.route("/admin/api/orders/<int:order_id>/toggle-status", methods=["POST"])
@login_required
def api_toggle_order_status(order_id):
    order = Order.query.get_or_404(order_id)
    order.status = "pending" if order.status == "printed" else "printed"
    db.session.commit()
    return jsonify({
        "success": True,
        "order_id": order.id,
        "status": order.status,
    })

@main.route("/admin/users")
@login_required
def admin_users():
    search = request.args.get("search", "").strip()
    page = request.args.get("page", 1, type=int)

    query = Customer.query

    if search:
        query = query.filter(
            db.or_(
                Customer.full_name.ilike(f"%{search}%"),
                Customer.mobile_number.ilike(f"%{search}%"),
            )
        )

    users = (
        query
        .order_by(Customer.created_at.desc())
        .paginate(page=page, per_page=10, error_out=False)
    )

    return render_template(
        "admin/users.html",
        users=users,
        search=search,
    )

@main.route("/admin/settings", methods=["GET", "POST"])
@login_required
def admin_settings():
    shop = Shop.query.first()

    if request.method == "POST":
        if shop is None:
            shop = Shop(name="آوین", phone="", address="")
            db.session.add(shop)

        # آپدیت فیلدهای متنی و رنگ‌ها
        shop.name = request.form.get("name", "").strip()
        shop.phone = request.form.get("phone", "").strip()
        shop.address = request.form.get("address", "").strip()
        shop.primary_color = request.form.get("primary_color", shop.primary_color).strip()
        shop.secondary_color = request.form.get("secondary_color", shop.secondary_color).strip()

        # بررسی و ذخیره فایل لوگو
        if 'logo' in request.files:
            logo_file = request.files['logo']
            if logo_file and logo_file.filename != '' and allowed_file(logo_file.filename):
                filename = secure_filename(logo_file.filename)
                upload_folder = os.path.join(current_app.root_path, 'static', 'uploads')
                os.makedirs(upload_folder, exist_ok=True)
                file_path = os.path.join(upload_folder, filename)
                logo_file.save(file_path)
                shop.logo_path = f'uploads/{filename}'

        db.session.commit()
        flash("تنظیمات با موفقیت ذخیره شد.", "success")
        return redirect(url_for("main.admin_settings"))

    return render_template("admin/settings.html", shop=shop)