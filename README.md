<div align="center">

# 🖨️📦 پرینت‌باکس (PrintBox)
### پلتفرم ابری چندمستأجری (Multi-Tenant SaaS) مدیریت هوشمند دریافت فایل و سفارش‌های چاپخانه

<p>
  <img src="https://img.shields.io/badge/Python-3.11%2B-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python" />
  <img src="https://img.shields.io/badge/Flask-3.0.3-000000?style=for-the-badge&logo=flask&logoColor=white" alt="Flask" />
  <img src="https://img.shields.io/badge/PostgreSQL-14%2B-4169E1?style=for-the-badge&logo=postgresql&logoColor=white" alt="PostgreSQL" />
  <img src="https://img.shields.io/badge/Architecture-Multi--Tenant%20SaaS-ff6b00?style=for-the-badge" alt="Multi-Tenant SaaS" />
  <img src="https://img.shields.io/badge/Tests-7%2F7%20Passed%20(pytest)-16a34a?style=for-the-badge" alt="Tests Passed" />
</p>

<p>
  <strong>خداحافظی با فلش‌مموری‌های ویروسی و گم‌شدن فایل‌ها در تلگرام و واتساپ!</strong><br />
  با پرینت‌باکس، هر چاپخانه در کمتر از چند دقیقه یک <strong>درگاه اختصاصی</strong> و <strong>QR Code رومیزی</strong> دریافت می‌کند تا مشتریان بدون نصب هیچ برنامه‌ای فایل‌های خود را ارسال کنند و اپراتور چاپخانه تمام سفارش‌ها را یکجا، مرتب و ایمن دانلود و چاپ نماید.
</p>

<p>
  <a href="https://mahdiimalekpour.github.io/print-box/demo/">🌐 دموی آنلاین (GitHub Pages)</a> •
  <a href="#-مسئله-چیست-و-پرینتباکس-چه-میکند">معرفی و مسئله</a> •
  <a href="#-پیش‌نمایش-تصویری-دمو-نسخه-mvp">گالری دمو</a> •
  <a href="#-قابلیت‌های-نسخه-mvp">قابلیت‌ها</a> •
  <a href="#-مستندات-کامل-پروژه">مستندات فنی و PDF</a> •
  <a href="#-راهنمای-نصب-و-اجرای-سریع">راه‌اندازی سریع</a> •
  <a href="#-اکانت‌ها-و-مسیرهای-آماده-تست">اکانت‌های تست</a>
</p>

</div>

---

## 🌐 لینک Demo آنلاین

- **مشاهده نسخه آنلاین (GitHub Pages):** https://mahdiimalekpour.github.io/print-box/demo/
  > *(دموی تعاملی تحت وب شامل صفحه معرفی، درگاه مشتری `/<shop_slug>` با صدور کد رهگیری، پنل مدیریت چاپخانه با نمودار شمسی، دانلود تکی/ZIP، خروجی اکسل، تولید QR Code و پنل سوپرادمین SaaS)*

---

## 🎯 مسئله چیست و پرینت‌باکس چه می‌کند؟

در اغلب چاپخانه‌ها، دفاتر فنی و کافی‌نت‌ها، دریافت فایل از مشتریان همچنان از طریق **فلش‌مموری (USB)** یا **پیام‌رسان‌هایی مثل تلگرام، واتساپ و ایتا** انجام می‌شود. این روش سنتی باعث انتقال مکرر ویروس و باج‌افزار به سیستم‌های چاپخانه، شلوغی صف مشتریان، گم‌شدن فایل‌ها میان ده‌ها چت روزمره و جداافتادن توضیحات چاپ از فایل اصلی می‌شود.

**پرینت‌باکس (PrintBox)** این فرآیند را به یک جریان دیجیتال **ساختاریافته، امن و اشتراکی (SaaS)** تبدیل می‌کند:

| چالش در چاپخانه سنتی ❌ | راهکار در پرینت‌باکس ✅ |
| :--- | :--- |
| اتصال فلش‌مموری مشتری و آلودگی سیستم به ویروس | آپلود تحت وب بدون نیاز به فلش + بررسی پسوند و سقف حجم فایل (50MB) |
| ارسال پراکنده فایل در تلگرام/واتساپ و گم‌شدن سفارش | ثبت سفارش با نام، موبایل معتبر و توضیحات + **کد رهگیری ۸ کاراکتری یکتا** |
| دانلود تک‌تک فایل‌ها با نام‌های نامرتب | دانلود امن تکی با نام اصلی یا دانلود یکجای کل سفارش در قالب **فایل ZIP** |
| نیاز به طراحی سایت اختصاصی و پرهزینه برای هر مغازه | معماری **Multi-Tenant** با آدرس اختصاصی `/<slug>`، رنگ‌بندی و لوگوی هر چاپخانه |
| نبود گزارش دقیق و تاریخ شمسی | داشبورد آماری با **تقویم و نمودار شمسی واقعی** + خروجی **اکسل مشتریان (`utf-8-sig`)** |

---

## 🔄 جریان کار سامانه در ۳ گام ساده

1. **اسکن QR Code توسط مشتری:** مشتری کد QR نصب‌شده روی پیشخوان چاپخانه را با دوربین گوشی اسکن کرده و وارد صفحه اختصاصی همان چاپخانه (`/<shop_slug>`) می‌شود.
2. **ارسال فایل و دریافت کد رهگیری:** فایل‌ها (PDF, Word, عکس, ZIP/RAR)، نام، شماره موبایل و توضیحات چاپ (تعداد، رنگی/سیاه‌وسفید، دورو و...) را وارد کرده و بلافاصله **کد رهگیری یکتا** دریافت می‌کند.
3. **مدیریت و چاپ در پنل چاپخانه:** سفارش در پنل ایزوله‌شده مدیر چاپخانه (`/admin`) نمایش داده می‌شود؛ اپراتور فایل‌ها را به‌صورت تکی یا **ZIP** دانلود کرده و پس از چاپ، وضعیت را به «چاپ شده» تغییر می‌دهد.

---

## 📸 پیش‌نمایش تصویری دمو (نسخه MVP)

> تمامی تصاویر زیر مستقیماً از اجرای زنده اپلیکیشن در پوشه `src/` ثبت شده‌اند.

### ۱. صفحه معرفی پلتفرم و درگاه موبایلی مشتری (`/<shop_slug>`)

| صفحه اصلی معرفی پرینت‌باکس (`/`) | فرم آپلود فایل مشتری (`/masal-print`) | تایید ثبت سفارش و صدور کد رهگیری |
| :---: | :---: | :---: |
| <img src="docs/screenshots/01-landing.png" alt="صفحه معرفی پرینت‌باکس" width="420" /> | <img src="docs/screenshots/02-customer-upload.png" alt="صفحه آپلود مشتری" width="210" /> | <img src="docs/screenshots/03-customer-success-tracking.png" alt="صفحه کد رهگیری مشتری" width="210" /> |

### ۲. پنل مدیریت ایزوله‌شده چاپخانه (`/admin`)

| داشبورد آماری با تقویم و نمودار شمسی | مودال جزئیات سفارش و دانلود تکی / ZIP |
| :---: | :---: |
| <img src="docs/screenshots/04-admin-dashboard.png" alt="داشبورد شمسی چاپخانه" width="440" /> | <img src="docs/screenshots/05-admin-orders-modal.png" alt="جزئیات سفارش و دانلود ZIP" width="440" /> |

### ۳. تنظیمات QR Code اختصاصی و پنل سوپرادمین SaaS (`/superadmin`)

| لینک اختصاصی، QR Code رومیزی و پیش‌نمایش زنده موبایل | پنل سوپرادمین برای ساخت چاپخانه و مدیریت اشتراک‌ها |
| :---: | :---: |
| <img src="docs/screenshots/06-admin-settings-qr.png" alt="تنظیمات و QR Code چاپخانه" width="440" /> | <img src="docs/screenshots/07-superadmin-saas.png" alt="پنل سوپرادمین SaaS" width="440" /> |

### 🎬 ویدیوی دمو و اسکریپت ضبط خودکار (Playwright)

- **نسخه اجرایی آنلاین (GitHub Pages):** https://mahdiimalekpour.github.io/print-box/demo/
- **ویدیوی معرفی پروژه:** `[لینک ویدیوی نهایی پس از انتشار قرار می‌گیرد]`

#### ☁️ استقرار نسخه کامل Backend (Flask + PostgreSQL) با یک کلیک
نسخه کامل سرور پایتون و دیتابیس واقعی در پوشه `src/` نیز با `wsgi.py`، `gunicorn`، `ProxyFix` و `AUTO_SEED=true` برای استقرار روی هاست‌های ابری آماده است:

- **استقرار رایگان روی Render (شامل دیتابیس PostgreSQL و سرور وب):**
  
  [![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/mahdiimalekpour/print-box)
  
  *(فایل [`render.yaml`](render.yaml) به‌طور خودکار سرویس وب و دیتابیس رایگان PostgreSQL را می‌سازد و داده‌های دمو را مقداردهی اولیه می‌کند.)*
- **استقرار روی Railway / Liara / Heroku:** فایل [`Procfile`](Procfile) در ریشه مخزن آماده است؛ کافیست متغیرهای `DATABASE_URL` و `AUTO_SEED=true` را تنظیم کنید.
- **اجرا با Docker (مناسب برای Hugging Face Spaces، Fly.io و سرور شخصی):**
  ```powershell
  docker build -t printbox-mvp .
  docker run -p 7860:7860 -e DATABASE_URL="sqlite:///demo.db" -e AUTO_SEED=true printbox-mvp
  ```

- برای ضبط خودکار ویدیوی دموی Full HD (`1920x1080`) از سناریوی کامل پروژه روی سیستم خودتان، اسکریپت [`demo/record_demo.py`](demo/record_demo.py) آماده است:
  ```powershell
  python demo/record_demo.py
  ```

---

## ✨ قابلیت‌های نسخه MVP

### 🔹 درگاه عمومی و مشتری (`/` و `/<shop_slug>`)
- اختصاص URL یکتا و برندسازی‌شده برای هر چاپخانه (لوگو، نام، آدرس و رنگ‌های `--primary` و `--secondary`).
- بررسی خودکار وضعیت اشتراک؛ در صورت انقضا یا مسدودسازی توسط سوپرادمین، نمایش صفحه اختصاصی **«سرویس این چاپخانه موقتاً غیرفعال است»**.
- اعتبارسنجی شماره موبایل ایران (`09xxxxxxxxx` با تبدیل خودکار ارقام فارسی)، پسوندهای مجاز فایل و سقف حجم ۵۰ مگابایت همراه با صدور **کد رهگیری ۸ کاراکتری**.

### 🔹 پنل مدیریت چاپخانه (`/admin/*`)
- **ایزوله‌سازی کامل Multi-Tenant:** تمام کوئری‌های داشبورد، سفارش‌ها، مشتریان، دانلودها و تنظیمات با دکوراتور `@shop_admin_required` روی `shop_id` همان مدیر محدود می‌شوند.
- **سفارش‌ها و دانلود امن:** جستجو بر اساس کد رهگیری/نام/موبایل، فیلتر وضعیت (`همه`، `در انتظار چاپ`، `چاپ شده`)، API جزئیات سفارش، دانلود تکی با نام اصلی فایل و **دانلود یکجا به‌صورت ZIP** (همراه با مسدودسازی دسترسی مستقیم عمومی به مسیر `/static/uploads/orders/`).
- **مشتریان و خروجی اکسل:** ثبت مشتری با قید یکتایی ترکیبی `(shop_id, mobile_number)` جهت امکان سفارش یک شماره در چاپخانه‌های متعدد و دانلود فایل CSV سازگار با فارسی اکسل (`utf-8-sig`).
- **QR Code و تقویم شمسی:** تولید و دانلود تصویر PNG کد QR لینک اختصاصی و قابلیت چاپ کارت رومیزی، به همراه نمایش تمامی تاریخ‌ها و نمودار سالانه بر اساس **سال و ماه هجری شمسی واقعی (`jdatetime`)**.

### 🔹 پنل سوپرادمین کل سامانه (`/superadmin/*`)
- ساخت همزمان رکورد چاپخانه (`Shop`) و حساب مدیر آن (`Admin`) با بررسی یکتایی `slug` و `username`.
- تمدید اشتراک با یک کلیک (**+۳۰ روز** / **+۱ سال**)، پایش فضای ذخیره‌سازی مصرفی و فعال/غیرفعال‌سازی دستی هر چاپخانه.

---

## 📚 مستندات کامل پروژه

تمامی مستندات تحلیل، معماری، آزمون و طرح توجیهی در پوشه `docs/` در دسترس هستند:

| عنوان مستند | فایل‌های قابل مشاهده | محتوا |
| :--- | :--- | :--- |
| **نیازمندی‌ها و تحلیل مسئله (فاز ۱)** | [`docs/requirements.md`](docs/requirements.md) | بیان مسئله، بررسی نسخه اولیه، نواقص و نقشه راه MVP |
| **مستند فنی و معماری نرم‌افزار (فاز ۳)** | [`docs/architecture.md`](docs/architecture.md) • [`architecture.html`](docs/architecture.html) • [`architecture.pdf`](docs/architecture.pdf) | پشته فناوری، لایه‌های سیستم، جریان داده، نمودار معماری و ERD دیتابیس |
| **گزارش آزمایش و ارزیابی (فاز ۴)** | [`docs/test-report.md`](docs/test-report.md) • [`test-report.pdf`](docs/test-report.pdf) | شرح ۷ Test Case خودکار (`pytest 7/7 PASS`)، اصلاحات و نتایج UAT |
| **پرونده معرفی طرح و طرح توجیهی** | [`docs/business-proposal.pdf`](docs/business-proposal.pdf) | مدل کسب‌وکار B2B SaaS، تحلیل رقبا و چشم‌انداز تجاری‌سازی |

---

## 📁 ساختار پوشه‌های مخزن

```text
print-box/
├── src/                            # کدهای اجرایی اپلیکیشن (نسخه Multi-Tenant MVP)
│   ├── app/
│   │   ├── __init__.py             # Application Factory، حفاظت CSRF و مسدودسازی دسترسی مستقیم فایل‌ها
│   │   ├── models.py               # مدل‌های دیتابیس (Shop, Admin, Customer, Order, OrderFile)
│   │   ├── routes.py               # مسیرهای عمومی (/, /<slug>) و پنل ایزوله چاپخانه (/admin/*)
│   │   ├── superadmin.py           # Blueprint پنل سوپرادمین (/superadmin/*)
│   │   ├── utils.py                # دکوراتورهای RBAC، تقویم شمسی، اعتبارسنجی و تولید QR Code
│   │   ├── static/                 # فایل‌های استاتیک و مخزن امن فایل‌های آپلودی
│   │   └── templates/              # قالب‌های Jinja2 (لندینگ، مشتری، ادمین، سوپرادمین و خطاها)
│   ├── config.py                   # تنظیمات برنامه، اتصال دیتابیس و محدودیت‌های آپلود
│   ├── seed.py                     # اسکریپت آماده‌سازی جداول و ساخت داده‌های نمونه Multi-Tenant
│   ├── requirements.txt            # وابستگی‌های پایتون (Flask, SQLAlchemy, WTF, jdatetime, qrcode, pytest)
│   └── run.py                      # نقطه ورود اجرای سرور توسعه
├── tests/
│   └── test_mvp.py                 # ۷ سناریوی تست خودکار یکپارچگی (pytest)
├── demo/
│   ├── index.html                  # دموی آنلاین تعاملی قابل میزبانی روی GitHub Pages (/demo/)
│   ├── record_demo.py              # اسکریپت ضبط خودکار ویدیوی دموی Full HD با Playwright
│   └── sample_print_file.pdf       # فایل نمونه PDF برای آپلود در دمو
├── docs/
│   ├── screenshots/                # تصاویر رندرشده از صفحات زنده پروژه
│   ├── requirements.md             # مستند نیازمندی‌های فاز ۱
│   ├── architecture.{md,html,pdf}  # مستند معماری و نمودارهای سیستم و ERD
│   ├── test-report.{md,pdf}        # گزارش آزمایش خودکار و ارزیابی کاربری
│   └── business-proposal.pdf       # طرح توجیهی پروژه
├── designs/ui-designs/             # فایل‌های طراحی اولیه رابط کاربری (Figma)
├── render.yaml                     # تنظیمات استقرار خودکار با یک کلیک روی Render (Web + PostgreSQL)
├── Procfile                        # دستور اجرای سرور عملیاتی Gunicorn برای Railway / Liara / Heroku
├── Dockerfile                      # تصویر آماده کانتینری برای Docker / Hugging Face / سرور شخصی
├── .env.example                    # الگوی متغیرهای محیطی بدون اطلاعات حساس
├── .gitignore                      # نادیده‌گرفتن .env، محیط مجازی، فایل‌های آپلودی و ویدیوهای حجیم
└── README.md                       # مستند اصلی مخزن
```

---

## 🛠️ پشته فناوری (Technology Stack)

| لایه | فناوری‌ها | کاربرد در پرینت‌باکس |
| :--- | :--- | :--- |
| **بک‌اند** | Python 3.11+, Flask 3.0.3 | معماری ماژولار مبتنی بر Application Factory و Blueprints |
| **پایگاه داده و ORM** | PostgreSQL, Flask-SQLAlchemy, Flask-Migrate | ذخیره‌سازی رابطه‌ای Multi-Tenant و قید ترکیبی `(shop_id, mobile_number)` |
| **امنیت و احراز هویت** | Flask-Login, Flask-WTF (`CSRFProtect`), Werkzeug | مدیریت نشست، کنترل دسترسی نقش‌محور (RBAC)، هش رمز عبور و حفاظت CSRF |
| **ابزارهای بومی و فایل** | `jdatetime`, `qrcode[pil]`, `zipfile`, `csv` | تقویم شمسی واقعی، تولید QR Code، فشرده‌سازی ZIP در حافظه و خروجی اکسل `utf-8-sig` |
| **فرانت‌اند** | Jinja2, Tailwind CSS, Alpine.js, Chart.js, Vazirmatn | رابط موبایل‌محور مشتری، پیش‌نمایش زنده و نمودار عملکرد سالانه |
| **تست و دمو** | `pytest`, `playwright` | تست‌های یکپارچگی ایزوله (`SQLite in-memory`) و ضبط خودکار دمو |

---

## 🚀 راهنمای نصب و اجرای سریع

> **پیش‌نیاز:** نصب بودن **Python 3.11+** و فعال بودن سرویس **PostgreSQL** (یک دیتابیس خالی مثلاً با نام `printbox_db` ایجاد کنید).

```powershell
# ۱. کلون مخزن و ورود به پوشه پروژه
git clone https://github.com/mahdiimalekpour/print-box.git
cd print-box

# ۲. ساخت و فعال‌سازی محیط مجازی پایتون
python -m venv venv
.\venv\Scripts\Activate.ps1
# (در لینوکس/مک: source venv/bin/activate)

# ۳. نصب وابستگی‌ها
python -m pip install -r src/requirements.txt

# ۴. ایجاد فایل متغیرهای محیطی و تنظیم DATABASE_URL و SECRET_KEY
Copy-Item .env.example src/.env

# ۵. ساخت جداول دیتابیس و درج داده‌های نمونه Multi-Tenant (سوپرادمین + ۲ چاپخانه نمونه)
cd src
python seed.py

# ۶. اجرای سرور توسعه روی پورت 5000
python run.py
```

پس از اجرا، سامانه روی آدرس `http://127.0.0.1:5000` در دسترس است.

### 🧪 اجرای تست‌های خودکار (`pytest`)
برای بررسی صحت تمام سناریوها (نیازی به دیتابیس PostgreSQL ندارد و از دیتابیس ایزوله `SQLite in-memory` استفاده می‌کند):
```powershell
cd ..
pytest -v
```

---

## 🔑 اکانت‌ها و مسیرهای آماده تست (پس از اجرای `seed.py`)

| نقش / بخش | آدرس در مرورگر | نام کاربری | رمز عبور |
| :--- | :--- | :---: | :---: |
| **صفحه معرفی پلتفرم (Landing)** | `http://127.0.0.1:5000/` | — | — |
| **درگاه مشتری چاپخانه ماسال** | `http://127.0.0.1:5000/masal-print` | — | — |
| **درگاه مشتری چاپخانه رشت** | `http://127.0.0.1:5000/rasht-print` | — | — |
| **ورود سوپرادمین (`/superadmin`)** | `http://127.0.0.1:5000/admin/login` | `superadmin` | `admin123` |
| **ورود مدیر چاپخانه ماسال (`/admin`)** | `http://127.0.0.1:5000/admin/login` | `masal_admin` | `123456` |
| **ورود مدیر چاپخانه رشت (`/admin`)** | `http://127.0.0.1:5000/admin/login` | `rasht_admin` | `123456` |
