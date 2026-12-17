# مستند فنی و معماری نرم‌افزار «پرینت‌باکس (PrintBox)» — نسخه MVP

**نام سامانه:** پرینت‌باکس (PrintBox) — پلتفرم ابری چندمستأجری (Multi-Tenant SaaS) مدیریت سفارش‌های چاپی  
**نسخه مستند:** ۱.۰ (فاز ۳ — مستندسازی فنی نسخه MVP)  
**معماری کلان:** وب‌اپلیکیشن ماژولار مبتنی بر Flask Blueprints، الگوی Application Factory و ایزوله‌سازی منطقی داده‌ها (Shared Database, Shared Schema Multi-Tenancy)

---

## ۱. معرفی فناوری‌ها و ابزارها (Technology Stack)

پشته فنی نسخه MVP پرینت‌باکس با هدف توسعه چابک، امنیت بالا، پایداری داده‌های رابطه‌ای و تجربه کاربری روان در موبایل و دسکتاپ انتخاب شده است:

| لایه | فناوری / کتابخانه | نسخه / مشخصه | دلیل انتخاب در معماری پرینت‌باکس |
| :--- | :--- | :--- | :--- |
| **زبان برنامه‌نویسی** | **Python** | `3.11+` | اکوسیستم غنی وب، خوانایی بالا، کتابخانه‌های استاندارد قدرتمند برای کار با فایل‌های فشرده (`zipfile`)، CSV و پردازش تصویر. |
| **فریم‌ورک بک‌اند** | **Flask** | `3.0.3` | سبک، انعطاف‌پذیر و دارای پشتیبانی بومی از الگوی **Application Factory** و **Blueprints** جهت جداسازی تمیز پنل سوپرادمین از هسته چاپخانه‌ها. |
| **پایگاه داده** | **PostgreSQL** | `14+` (`psycopg2-binary`) | پایگاه داده رابطه‌ای صنعتی با تضمین ACID، پشتیبانی دقیق از قیود یکتایی ترکیبی (`UniqueConstraint`) و کلیدهای خارجی در معماری Multi-Tenant. |
| **نگاشت شیء-رابطه‌ای (ORM)** | **Flask-SQLAlchemy** و **Flask-Migrate** | `3.1.1` / `4.0.7` | مدیریت شیءگرای مدل‌ها، جلوگیری از SQL Injection با کوئری‌های پارامتریک و مدیریت تغییرات اسکیمای دیتابیس. |
| **احراز هویت و نشست** | **Flask-Login** و **Werkzeug Security** | `0.6.3` | مدیریت امن سشن کاربران (`UserMixin`) و هش کردن غیرقابل‌بازگشت رمزهای عبور با الگوریتم‌های استاندارد `Werkzeug`. |
| **امنیت فرم‌ها و درخواست‌ها** | **Flask-WTF (`CSRFProtect`)** | `1.2.1` | محافظت سرتاسری تمامی فرم‌های HTML و درخواست‌های AJAX/Fetch در برابر حملات جعل درخواست میان‌سایتی (**CSRF**). |
| **تقویم بومی** | **jdatetime** | `>= 5.0.0` | تبدیل دقیق تاریخ و زمان میلادی به هجری شمسی در جداول، خروجی اکسل و محاسبه ریاضی بازه فروردین تا اسفند در نمودار عملکرد سالانه. |
| **تولید کد دوبعدی** | **qrcode[pil]** (`Pillow`) | `>= 7.4.2` | تولید پویا و در حافظه (`io.BytesIO`) تصویر PNG باکیفیت از **QR Code** اختصاصی هر چاپخانه با سطح تصحیح خطای بالا (`ERROR_CORRECT_H`). |
| **مدیریت پیکربندی** | **python-dotenv** | `1.0.1` | جداسازی اطلاعات حساس (`SECRET_KEY` و `DATABASE_URL`) از کد منبع و بارگذاری خودکار فایل `.env` مطابق اصول Twelve-Factor App. |
| **رابط کاربری مشتری** | **Tailwind CSS** + **Alpine.js** | CDN (`v3`) | طراحی موبایل‌محور (Mobile-First) و واکنش‌گرا برای صفحه‌ای که مشتری پس از اسکن QR Code روی گوشی باز می‌کند، بدون سربار فریم‌ورک‌های سنگین SPA. |
| **پنل‌های مدیریت و مصورسازی** | **Jinja2** + **CSS3 RTL** + **Chart.js** | فونت `Vazirmatn` | رندر سمت سرور سریع (SSR)، پشتیبانی از بروزرسانی جزئی جدول سفارش‌ها (AJAX Partials) و رسم نمودار خطی تعاملی عملکرد سالانه. |

---

## ۲. معرفی بخش‌های اصلی سیستم و وظیفه هر بخش

ساختار کدهای اجرایی در پوشه `src/` به چهار لایه و ماژول اصلی تقسیم شده است:

### ۲.۱. هسته پیکربندی و کارخانه اپلیکیشن (`src/config.py` و `src/app/__init__.py`)
- **`config.py`:** بارگذاری متغیرهای محیطی از `.env`، تنظیم رشته اتصال PostgreSQL، کلید امضای سشن، سقف حجم آپلود (`MAX_CONTENT_LENGTH = 50MB`) و لیست سفید پسوندهای مجاز سفارش (`pdf, doc, docx, jpg, jpeg, png, zip, rar`) و لوگو (`png, jpg, jpeg`).
- **`app/__init__.py` (`create_app`):** مقداردهی اولیه افزونه‌ها (`db`, `login_manager`, `csrf`, `migrate`)، ثبت فیلتر سراسری Jinja به نام `to_jalali`، تزریق چاپخانه جاری (`current_shop`) به قالب‌ها از طریق `context_processor`، مسدودسازی دسترسی مستقیم به فایل‌های آپلودی مشتریان در هوک `before_request` و مدیریت یکپارچه خطاهای `403`، `404`، `413` و `CSRFError` (با پاسخ JSON برای درخواست‌های AJAX و صفحه HTML فارسی برای مرورگر).

### ۲.۲. لایه عمومی و مشتریان چاپخانه‌ها (`src/app/routes.py` — مسیرهای `/` و `/<shop_slug>`)
- **صفحه معرفی پلتفرم (`GET /` — `templates/landing.html`):** معرفی سرویس SaaS پرینت‌باکس، نمایش فهرست چاپخانه‌های ثبت‌شده برای دسترسی سریع در محیط دمو و لینک ورود به پنل مدیریت.
- **درگاه اختصاصی هر چاپخانه (`GET, POST /<shop_slug>` — `templates/index.html`):**
  - واکشی چاپخانه بر اساس `slug` یکتا (در صورت عدم وجود، بازگشت خطای `404`).
  - بررسی اعتبار اشتراک با متد `shop.is_subscription_valid()`؛ در صورت انقضای اشتراک یا مسدود بودن چاپخانه، نمایش صفحه `shop_inactive.html` با پیام «سرویس این چاپخانه موقتاً غیرفعال است» و جلوگیری از ثبت سفارش.
  - دریافت چندگانه فایل‌ها، مشخصات تماس و توضیحات چاپ، اعتبارسنجی سمت کلاینت و سرور، ذخیره امن فایل‌ها، ثبت سفارش در دیتابیس و نمایش **کد رهگیری ۸ کاراکتری** با قابلیت کپی به مشتری.

### ۲.۳. لایه مدیریت اختصاصی چاپخانه (`src/app/routes.py` — مسیرهای `/admin/*`)
تمامی مسیرهای این بخش با دکوراتور `@shop_admin_required` محافظت شده و داده‌ها صرفاً به `current_user.shop_id` محدود هستند:
- **احراز هویت (`/admin/login`, `/admin/logout`):** ورود یکپارچه با هدایت هوشمند بر اساس نقش کاربر (`superadmin` به `/superadmin` و `shop_admin` به `/admin/dashboard`) همراه با بررسی امن پارامتر `next` برای جلوگیری از Open Redirect.
- **داشبورد آماری (`/admin/dashboard`):** نمایش شاخص‌های کلیدی (کل سفارشات، چاپ‌شده، در انتظار چاپ، کل مشتریان)، جدول ۵ سفارش آخر و نمودار سالانه **Chart.js** بر اساس سال و ماه‌های واقعی هجری شمسی.
- **مدیریت سفارش‌ها و دانلود امن (`/admin/orders` و مسیرهای API/دانلود):** جستجو، فیلتر وضعیت (`all`, `pending`, `printed`)، صفحه‌بندی، تغییر وضعیت سفارش، دریافت جزئیات سفارش به‌صورت JSON (`/admin/api/orders/<id>`)، دانلود امن تکی فایل (`/admin/files/<id>/download`) و دانلود یکجای کل فایل‌های یک سفارش در قالب آرشیو فشرده **ZIP** (`/admin/orders/<id>/download-zip`).
- **مدیریت مشتریان و خروجی اکسل (`/admin/users`, `/admin/users/export`):** فهرست مشتریان همان چاپخانه با آمار سفارشات و خروجی فایل CSV با انکودینگ `utf-8-sig` (سازگار با زبان فارسی در Microsoft Excel) و ایمن‌سازی سلول‌ها در برابر CSV Injection.
- **تنظیمات برندینگ و QR Code (`/admin/settings`, `/admin/settings/qr.png`):** سفارشی‌سازی نام، تلفن، آدرس، لوگو و رنگ‌های اصلی/ثانویه چاپخانه همراه با پیش‌نمایش زنده موبایل، کپی لینک اختصاصی، دانلود تصویر **QR Code** و چاپ کارت رومیزی پیشخوان. همچنین در صورت انقضای اشتراک، بنر هشدار سراسری در بالای پنل ادمین نمایش داده می‌شود.

### ۲.۴. لایه مدیریت کل پلتفرم — سوپرادمین (`src/app/superadmin.py` — مسیرهای `/superadmin/*`)
این بخش به عنوان یک Blueprint مستقل (`superadmin_bp`) با دکوراتور `@superadmin_required` پیاده‌سازی شده است:
- **داشبورد نظارتی (`GET /superadmin/`):** مشاهده آمار کل چاپخانه‌های پلتفرم، اشتراک‌های فعال/منقضی، کل سفارش‌ها، فضای مصرفی هر چاپخانه و جستجو در لیست مستأجران (Tenants).
- **تعریف چاپخانه و مدیر جدید (`POST /superadmin/shops/create`):** ایجاد اتمیک (Atomic Transaction) رکورد `Shop` و حساب کاربری `Admin` مربوطه با اعتبارسنجی یکتایی `slug` و `username`.
- **مدیریت چرخه حیات اشتراک (`extend`, `toggle-active`):** تمدید آنی اشتراک به میزان **+۳۰ روز** یا **+۱ سال** (با حفظ روزهای باقیمانده فعلی در صورت معتبر بودن اشتراک) و مسدودسازی یا فعال‌سازی دستی چاپخانه (`is_active`).

### ۲.۵. لایه ابزارها، امنیت و اعتبارسنجی (`src/app/utils.py`)
- **دکوراتورهای کنترل دسترسی مبتنی بر نقش (RBAC):** `shop_admin_required` و `superadmin_required` با تشخیص هوشمند درخواست‌های HTML از AJAX/JSON.
- **اعتبارسنجی و نرمال‌سازی داده‌ها:** تبدیل خودکار ارقام فارسی/عربی به انگلیسی (`to_english_digits`)، اعتبارسنجی شماره موبایل ایران با الگوی دقیق `^09\d{9}$`، اعتبارسنجی `slug` و جلوگیری از رزرو مسیرهای سیستمی (`RESERVED_SLUGS` مانند `admin`, `superadmin`, `static`, `api`).
- **توابع تاریخ شمسی و تولید کد یکتا:** فیلتر `to_jalali`، محاسبه مرزهای میلادی سال شمسی (`jalali_year_gregorian_bounds`) و تولید کد رهگیری یکتای بدون برخورد (`generate_unique_tracking_code`).

---

## ۳. نحوه ارتباط اجزای نرم‌افزار (Request/Response Flow)

در ادامه، جریان کامل یک سفارش از لحظه اسکن QR Code توسط مشتری تا دانلود فایل‌ها توسط اپراتور چاپخانه تشریح شده است:

1. **بارگذاری فرم چاپخانه (`GET /<shop_slug>`):**
   - مشتری QR Code روی پیشخوان چاپخانه را اسکن می‌کند.
   - `routes.shop_upload` چاپخانه را با `slug` می‌یابد و `shop.is_subscription_valid()` را بررسی می‌کند.
   - در صورت معتبر بودن اشتراک، قالب `index.html` با رنگ‌ها، لوگو و توکن `CSRF` رندر می‌شود.
2. **ارسال سفارش توسط مشتری (`POST /<shop_slug>`):**
   - کامپوننت Alpine.js پس از بررسی اولیه در مرورگر، فایل‌ها و فرم را در قالب `FormData` به همراه هدر `X-CSRFToken` ارسال می‌کند.
   - افزونه `CSRFProtect` اعتبار توکن و سقف حجم کل درخواست (`MAX_CONTENT_LENGTH <= 50MB`) را پیش از ورود به تابع کنترل می‌کند.
   - سرور نام، فرمت شماره موبایل (`09xxxxxxxxx`) و پسوند تک‌تک فایل‌ها را اعتبارسنجی می‌کند.
   - مشتری در محدوده همان چاپخانه (`shop_id` + `mobile_number`) جستجو یا ایجاد می‌شود و رکورد `Order` با `tracking_code` یکتا ثبت می‌گردد (`db.session.flush()`).
   - فایل‌ها با نام تصادفی `UUID` در مسیر ایزوله `static/uploads/orders/<shop_id>/<order_id>/` ذخیره شده، سقف فضای مجاز چاپخانه (`storage_limit_mb`) بررسی می‌شود و متادیتای هر فایل در `OrderFile` ثبت می‌گردد. در صورت بروز هرگونه خطا، تراکنش دیتابیس `rollback` شده و پوشه فایل‌های ناقص پاکسازی می‌شود.
   - پاسخ JSON حاوی `{"status": "success", "tracking_code": "..."}` به مرورگر مشتری بازگردانده و کد پیگیری نمایش داده می‌شود.
3. **مشاهده و دانلود امن توسط مدیر چاپخانه (`/admin/orders`):**
   - مدیر چاپخانه وارد پنل `/admin` می‌شود؛ دکوراتور `shop_admin_required` هویت و نقش او را تأیید می‌کند.
   - هنگام کلیک روی «مشاهده و دانلود»، درخواست AJAX به `GET /admin/api/orders/<order_id>` ارسال می‌شود. بک‌اند ابتدا شرط `Order.shop_id == current_user.shop_id` را بررسی می‌کند (در صورت عدم تطابق، `404` برمی‌گرداند) و جزئیات سفارش و لینک‌های دانلود امن را در قالب JSON برمی‌گرداند.
   - اپراتور می‌تواند هر فایل را به‌صورت تکی (`/admin/files/<file_id>/download`) با نام اصلی مشتری یا کل فایل‌های سفارش را به‌صورت یک فایل فشرده در حافظه (`/admin/orders/<order_id>/download-zip`) دریافت کرده و پس از چاپ، وضعیت سفارش را به `printed` تغییر دهد.

---

## ۴. روش ذخیره‌سازی و مدیریت داده‌ها (Database & File Storage)

### ۴.۱. معماری چندمستأجری پایگاه داده (Shared Schema Multi-Tenancy)
پرینت‌باکس از الگوی **پایگاه داده مشترک و اسکیمای مشترک با ستون تفکیک‌کننده `shop_id`** در PostgreSQL استفاده می‌کند. تمام جداول عملیاتی به جدول مادر `shop` متصل هستند:

| جدول (`__tablename__`) | کلید اصلی | کلیدهای خارجی و قیود مهم | شرح فیلدها و نقش جدول |
| :--- | :--- | :--- | :--- |
| **`shop`** | `id` | `UNIQUE(slug)` | اطلاعات هویتی و ظاهری چاپخانه (`name`, `slug`, `phone`, `address`, `logo_path`, `primary_color`, `secondary_color`) + وضعیت اشتراک (`subscription_status`, `subscription_expires_at`, `storage_limit_mb`, `is_active`). |
| **`admin`** | `id` | `shop_id -> shop.id` (`NULL` برای سوپرادمین)، `UNIQUE(username)` | مدیران سامانه شامل نقش `superadmin` (مدیریت کل پلتفرم) و `shop_admin` (مدیر یک چاپخانه مشخص) با ذخیره هش رمز عبور در `password_hash`. |
| **`customer`** | `id` | `shop_id -> shop.id`، `UNIQUE(shop_id, mobile_number)` | مشتریان هر چاپخانه. به لطف قید ترکیبی `uq_shop_customer_mobile`، یک شماره موبایل واحد می‌تواند در چند چاپخانه مختلف به عنوان مشتری مستقل ثبت شود بدون آنکه داده‌های چاپخانه‌ها با هم تداخل پیدا کند. |
| **`order`** | `id` | `shop_id -> shop.id`، `customer_id -> customer.id`، `UNIQUE(tracking_code)` | سفارش‌های ثبت‌شده شامل کد پیگیری ۸ کاراکتری، توضیحات چاپ، وضعیت (`pending` یا `printed`) و زمان ثبت (`created_at`). |
| **`order_file`** | `id` | `order_id -> order.id` (`cascade="all, delete-orphan"`) | فایل‌های پیوست هر سفارش شامل نام اصلی فایل مشتری (`file_name`)، مسیر فیزیکی امن (`file_path`)، حجم نمایشی (`file_size`) و حجم دقیق به بایت (`file_size_bytes`) برای محاسبه سهمیه فضا. |

### ۴.۲. معماری ذخیره‌سازی امن فایل‌ها در سیستم‌فایل
1. **تفکیک فیزیکی پوشه‌ها بر اساس مستأجر و سفارش:** فایل‌های هر سفارش در مسیر سلسله‌مراتبی `src/app/static/uploads/orders/<shop_id>/<order_id>/<uuid4>.<ext>` ذخیره می‌شوند. جایگزینی نام فایل روی دیسک با `UUID` تصادفی، خطرات مربوط به Path Traversal، تداخل نام فایل‌ها و مشکلات کاراکترهای غیرلاتین در سیستم‌عامل را به طور کامل حذف می‌کند، در حالی که نام اصلی فایل در ستون `file_name` دیتابیس حفظ می‌شود.
2. **مسدودسازی دسترسی مستقیم عمومی (Zero Direct Static Exposure):** در `app/__init__.py`، یک هوک `@app.before_request` تمامی درخواست‌های HTTP مستقیم به مسیر `/static/uploads/orders/*` را با کد `403 Forbidden` مسدود می‌کند. بنابراین حتی در صورت حدس زدن مسیر فایل، هیچ کاربری بدون لاگین و بدون داشتن مالکیت همان چاپخانه (`Order.shop_id == current_user.shop_id`) قادر به دانلود فایل نیست.
3. **کنترل سهمیه فضا (Quota Enforcement):** مجموع `file_size_bytes` تمامی سفارش‌های هر چاپخانه از طریق متد `shop.used_storage_bytes()` محاسبه و پیش از نهایی‌سازی هر آپلود جدید، با سقف `shop.storage_limit_mb` (پیش‌فرض ۵۰۰ مگابایت) مقایسه می‌گردد.

---

## ۵. نمودارهای معماری و پایگاه داده

### ۵.۱. نمودار معماری کلان نرم‌افزار (System Architecture Diagram)

```mermaid
flowchart TD
    subgraph Clients["لایه کاربران (Clients)"]
        Cust["مشتری چاپخانه (موبایل / اسکن QR)"]
        SAdmin["مدیر چاپخانه (مرورگر دسکتاپ)"]
        SupAdmin["سوپرادمین پلتفرم"]
    end

    subgraph Security["لایه امنیت و میان‌افزار Flask"]
        CSRF["محافظت CSRF (Flask-WTF)"]
        Guard["هوک before_request (مسدودساز دسترسی مستقیم به فایل‌ها)"]
        RBAC["کنترل دسترسی نقش‌محور (shop_admin_required / superadmin_required)"]
    end

    subgraph AppCore["هسته اپلیکیشن پرینت‌باکس (Flask App Factory)"]
        PublicBP["بخش عمومی مشتری (GET, POST /shop_slug و لندینگ /)"]
        AdminBP["پنل ایزوله چاپخانه (/admin/dashboard, orders, users, settings)"]
        SuperBP["پنل سوپرادمین (/superadmin - مدیریت چاپخانه‌ها و اشتراک‌ها)"]
        Utils["سرویس‌های کمکی (utils.py: تقویم شمسی jdatetime، تولید QR، اعتبارسنجی)"]
    end

    subgraph Storage["لایه داده و ذخیره‌سازی"]
        PG[("پایگاه داده PostgreSQL (جداول ایزوله‌شده با shop_id)")]
        FS[("فایل‌سیستم امن سرور (uploads/orders/shop_id/order_id/)")]
    end

    Cust -->|"ارسال فرم و فایل (Fetch + CSRF)"| CSRF
    SAdmin -->|"مدیریت سفارش، دانلود ZIP و اکسل"| CSRF
    SupAdmin -->|"تعریف چاپخانه و تمدید اشتراک"| CSRF

    CSRF --> Guard --> RBAC
    RBAC --> PublicBP
    RBAC --> AdminBP
    RBAC --> SuperBP

    PublicBP --> Utils
    AdminBP --> Utils
    SuperBP --> Utils

    PublicBP -->|"ثبت مشتری و سفارش"| PG
    PublicBP -->|"ذخیره فایل با نام UUID"| FS

    AdminBP -->|"کوئری فیلترشده با shop_id"| PG
    AdminBP -->|"خواندن امن فایل و ساخت ZIP در حافظه"| FS

    SuperBP -->|"مدیریت Shop، Admin و اشتراک"| PG
```

### ۵.۲. نمودار توالی جریان ثبت و دانلود سفارش (Request/Response Sequence)

```mermaid
sequenceDiagram
    actor C as مشتری
    participant B as مرورگر (Alpine.js)
    participant F as سرور Flask (routes.py)
    participant DB as دیتابیس PostgreSQL
    participant FS as فضای ذخیره فایل
    actor A as مدیر چاپخانه

    C->>B: اسکن QR Code و باز کردن /masal-print
    B->>F: GET /masal-print
    F->>DB: بررسی وجود چاپخانه و is_subscription_valid()
    DB-->>F: اشتراک معتبر است
    F-->>B: رندر صفحه آپلود + توکن CSRF
    C->>B: انتخاب فایل‌ها + نام و موبایل (09xxxxxxxxx)
    B->>F: POST /masal-print (FormData + X-CSRFToken)
    F->>F: اعتبارسنجی CSRF، موبایل، پسوند و حجم فایل‌ها
    F->>DB: ثبت/بروزرسانی Customer و ایجاد Order با tracking_code
    F->>FS: ذخیره فایل‌ها با نام UUID در پوشه چاپخانه/سفارش
    F->>DB: ثبت رکوردهای OrderFile و Commit تراکنش
    F-->>B: JSON (status: success, tracking_code)
    B-->>C: نمایش کد رهگیری ۸ رقمی

    A->>F: GET /admin/orders/<id>/download-zip
    F->>DB: بررسی تعلق سفارش به current_user.shop_id
    F->>FS: خواندن فایل‌های سفارش و فشرده‌سازی ZIP در حافظه
    F-->>A: ارسال فایل PrintBox-TRACKING.zip
```

### ۵.۳. نمودار موجودیت-رابطه پایگاه داده (Database ERD)

```mermaid
erDiagram
    SHOP ||--o{ ADMIN : "دارای مدیر چاپخانه"
    SHOP ||--o{ CUSTOMER : "دارای مشتریان مجزا"
    SHOP ||--o{ ORDER : "دریافت‌کننده سفارش‌ها"
    CUSTOMER ||--o{ ORDER : "ثبت‌کننده سفارش"
    ORDER ||--|{ ORDER_FILE : "شامل فایل‌های پیوست"

    SHOP {
        int id PK
        string name
        string slug UK
        string phone
        text address
        string logo_path
        string primary_color
        string secondary_color
        string subscription_status
        datetime subscription_expires_at
        int storage_limit_mb
        boolean is_active
        datetime created_at
    }

    ADMIN {
        int id PK
        int shop_id FK
        string role
        string full_name
        string username UK
        string password_hash
        datetime created_at
    }

    CUSTOMER {
        int id PK
        int shop_id FK
        string full_name
        string mobile_number
        datetime created_at
    }

    ORDER {
        int id PK
        int shop_id FK
        int customer_id FK
        string tracking_code UK
        text description
        string status
        datetime created_at
    }

    ORDER_FILE {
        int id PK
        int order_id FK
        string file_name
        string file_path
        string file_size
        bigint file_size_bytes
        datetime uploaded_at
    }
```

---

## ۶. راهنمای کامل نصب، پیکربندی و اجرا

### ۶.۱. پیش‌نیازها
- **Python** نسخه `3.11` یا بالاتر
- سرویس پایگاه داده **PostgreSQL** فعال و ایجاد یک دیتابیس خالی (مثلاً با نام `printbox_db` و انکودینگ `UTF8`)

### ۶.۲. مراحل نصب و راه‌اندازی محلی (Windows PowerShell / Linux / macOS)

۱. **ورود به ریشه مخزن و ایجاد محیط مجازی:**
```powershell
cd print-box
python -m venv venv

# فعال‌سازی در ویندوز (PowerShell):
.\venv\Scripts\Activate.ps1

# فعال‌سازی در لینوکس / مک:
# source venv/bin/activate
```

۲. **نصب وابستگی‌های پروژه:**
```powershell
python -m pip install -r src/requirements.txt
```

۳. **تنظیم متغیرهای محیطی (`.env`):**
یک کپی از فایل نمونه `.env.example` در مسیر `src/.env` (یا ریشه پروژه) ایجاد کرده و مشخصات اتصال PostgreSQL خود را در آن وارد کنید:
```powershell
Copy-Item .env.example src/.env
```
نمونه محتوای `.env`:
```ini
SECRET_KEY=replace-with-a-strong-random-secret-key
DATABASE_URL=postgresql://postgres:your_db_password_here@localhost:5432/printbox_db
MAX_UPLOAD_MB=50
```

۴. **آماده‌سازی جداول و تزریق داده‌های نمونه Multi-Tenant (`seed.py`):**
اسکریپت `seed.py` به صورت خودکار جداول را ساخته (و در صورت وجود جداول قدیمی فاز ۱، آن‌ها را بدون حذف داده ارتقا می‌دهد) و حساب سوپرادمین به همراه دو چاپخانه نمونه و سفارش‌های تستی ایجاد می‌کند:
```powershell
cd src
python seed.py
```

۵. **اجرای سرور برنامه:**
```powershell
python run.py
```
اکنون سامانه روی آدرس `http://127.0.0.1:5000` در حال اجراست.

### ۶.۳. حساب‌های کاربری و مسیرهای آماده تست (ایجادشده توسط `seed.py`)

| نقش / بخش | مسیر دسترسی | نام کاربری | رمز عبور | توضیح کاربری |
| :--- | :--- | :--- | :--- | :--- |
| **صفحه لندینگ سامانه** | `http://127.0.0.1:5000/` | — | — | معرفی پرینت‌باکس و فهرست چاپخانه‌های دمو |
| **درگاه مشتری چاپخانه ۱** | `http://127.0.0.1:5000/masal-print` | — | — | فرم اختصاصی آپلود فایل چاپخانه دیجیتال ماسال |
| **درگاه مشتری چاپخانه ۲** | `http://127.0.0.1:5000/rasht-print` | — | — | فرم اختصاصی آپلود فایل مجتمع چاپ و کپی رشت |
| **سوپرادمین پلتفرم** | `http://127.0.0.1:5000/admin/login` (هدایت به `/superadmin`) | `superadmin` | `admin123` | ساخت چاپخانه جدید، تمدید اشتراک (+۳۰ روز / +۱ سال) و مسدودسازی |
| **مدیر چاپخانه ماسال** | `http://127.0.0.1:5000/admin/login` (هدایت به `/admin/dashboard`) | `masal_admin` | `123456` | مشاهده سفارشات ایزوله ماسال، دانلود تکی/ZIP، QR Code و اکسل |
| **مدیر چاپخانه رشت** | `http://127.0.0.1:5000/admin/login` (هدایت به `/admin/dashboard`) | `rasht_admin` | `123456` | مشاهده سفارشات ایزوله رشت، دانلود تکی/ZIP، QR Code و اکسل |
