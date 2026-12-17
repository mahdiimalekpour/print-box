import os
import shutil
import struct
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

REPO_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = REPO_ROOT / "src"
DEMO_DIR = REPO_ROOT / "demo"
RECORDINGS_DIR = DEMO_DIR / "recordings"
SAMPLE_PDF_PATH = DEMO_DIR / "sample_print_file.pdf"
RAW_WEBM_PATH = DEMO_DIR / "printbox_demo_raw.webm"
RAW_MP4_PATH = DEMO_DIR / "printbox_demo_raw.mp4"

BASE_URL = "http://127.0.0.1:5000"


def ensure_sample_pdf():
    """در صورت نبود فایل PDF نمونه، آن را به‌صورت خودکار می‌سازد."""
    if SAMPLE_PDF_PATH.exists() and SAMPLE_PDF_PATH.stat().st_size > 100:
        return
    from PIL import Image, ImageDraw

    img = Image.new("RGB", (1240, 1754), color=(255, 255, 255))
    draw = ImageDraw.Draw(img)
    draw.rectangle([(60, 60), (1180, 1694)], outline=(31, 77, 116), width=6)
    draw.rectangle([(60, 60), (1180, 220)], fill=(31, 77, 116))
    draw.text((120, 120), "PrintBox MVP - Sample Print Document (A4)", fill=(255, 255, 255))
    draw.text((120, 300), "Customer Demo Upload File - Ready for High-Quality Printing", fill=(30, 41, 59))
    for i in range(1, 12):
        y = 380 + i * 95
        draw.line([(120, y), (1120, y)], fill=(226, 232, 240), width=2)
        draw.text((120, y - 32), f"Section {i}: Sample technical print layout line for PrintBox demo.", fill=(71, 85, 105))
    img.save(str(SAMPLE_PDF_PATH), "PDF", resolution=150.0)


def wait_for_server(url: str, timeout: float = 25.0):
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=2) as resp:
                if resp.status < 500:
                    return
        except (urllib.error.URLError, TimeoutError, OSError):
            time.sleep(0.4)
    raise RuntimeError(f"Flask server at {url} did not become ready within {timeout}s.")


def stop_process_tree(proc: subprocess.Popen):
    if proc is None or proc.poll() is not None:
        return
    if os.name == "nt":
        subprocess.run(
            ["taskkill", "/F", "/T", "/PID", str(proc.pid)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    else:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()


def smooth_scroll(page, target_y: int, steps: int = 24, delay_sec: float = 0.035):
    start_y = page.evaluate("window.scrollY")
    delta = target_y - start_y
    for i in range(1, steps + 1):
        y = int(start_y + delta * (i / steps))
        page.evaluate(f"window.scrollTo(0, {y})")
        time.sleep(delay_sec)


def pause(seconds: float):
    time.sleep(seconds)


def safe_wait_load(page, load_timeout_ms: int = 8000):
    page.wait_for_load_state("domcontentloaded")
    try:
        page.wait_for_load_state("load", timeout=load_timeout_ms)
    except Exception:
        pass
    try:
        page.evaluate("() => document.fonts ? document.fonts.ready : Promise.resolve()")
    except Exception:
        pass


def safe_goto(page, url: str, load_timeout_ms: int = 8000):
    page.goto(url, wait_until="domcontentloaded", timeout=20000)
    safe_wait_load(page, load_timeout_ms=load_timeout_ms)


def read_webm_duration_seconds(path: Path) -> float | None:
    """استخراج مدت زمان ویدیوی WebM از متادیتای باینری EBML (Segment Info -> Duration)."""
    try:
        data = path.read_bytes()
        # TimecodeScale ID = 0x2AD7B1 (پیش‌فرض 1,000,000 ns = 1 ms)
        timecode_scale = 1_000_000
        tc_idx = data.find(b"\x2a\xd7\xb1")
        if tc_idx != -1 and tc_idx + 4 < len(data):
            size_byte = data[tc_idx + 3]
            length = size_byte & 0x7F
            if 1 <= length <= 8 and tc_idx + 4 + length <= len(data):
                timecode_scale = int.from_bytes(data[tc_idx + 4 : tc_idx + 4 + length], "big")

        # Duration ID = 0x4489
        dur_idx = data.find(b"\x44\x89")
        if dur_idx == -1 or dur_idx + 3 >= len(data):
            return None
        size_byte = data[dur_idx + 2]
        if size_byte == 0x84 and dur_idx + 7 <= len(data):
            dur_val = struct.unpack(">f", data[dur_idx + 3 : dur_idx + 7])[0]
        elif size_byte == 0x88 and dur_idx + 11 <= len(data):
            dur_val = struct.unpack(">d", data[dur_idx + 3 : dur_idx + 11])[0]
        else:
            return None

        return round((dur_val * timecode_scale) / 1_000_000_000.0, 2)
    except Exception:
        return None


def main():
    ensure_sample_pdf()
    RECORDINGS_DIR.mkdir(parents=True, exist_ok=True)

    # پاکسازی فایل‌های ضبط موقت قبلی در demo/recordings
    for old_f in RECORDINGS_DIR.glob("*.webm"):
        old_f.unlink(missing_ok=True)

    print("1) Preparing database with seed.py...")
    subprocess.run([sys.executable, "seed.py"], cwd=str(SRC_DIR), check=True)

    print("2) Starting Flask server (src/run.py) on http://127.0.0.1:5000...")
    server_proc = subprocess.Popen(
        [sys.executable, "run.py"],
        cwd=str(SRC_DIR),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    recorded_video_path: Path | None = None
    start_ts = time.time()

    try:
        wait_for_server(BASE_URL, timeout=25.0)
        print("3) Server is ready! Launching Playwright Chromium (1920x1080)...")

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(
                viewport={"width": 1920, "height": 1080},
                record_video_dir=str(RECORDINGS_DIR),
                record_video_size={"width": 1920, "height": 1080},
                locale="fa-IR",
                timezone_id="Asia/Tehran",
                accept_downloads=True,
            )
            page = context.new_page()
            page.set_default_timeout(20000)
            video_handle = page.video

            # ==========================================================
            # بخش ۱: صفحه معرفی (Landing)
            # ==========================================================
            print("   -> Scene 1: Landing page...")
            safe_goto(page, f"{BASE_URL}/")
            pause(3.0)
            smooth_scroll(page, 620)
            pause(2.5)

            # ==========================================================
            # بخش ۲: ثبت سفارش توسط مشتری در /masal-print
            # ==========================================================
            print("   -> Scene 2: Customer upload flow (/masal-print)...")
            page.locator('a[href="/masal-print"]').first.click()
            safe_wait_load(page)
            pause(2.5)

            # انتخاب فایل نمونه PDF
            page.locator('input[type="file"]').set_input_files(str(SAMPLE_PDF_PATH))
            pause(1.5)

            # پر کردن مشخصات مشتری با تایپ انسانی
            name_input = page.locator('input[x-model="formData.name"]')
            name_input.click()
            name_input.press_sequentially("سارا محمدی", delay=70)
            pause(0.5)

            phone_input = page.locator('input[x-model="formData.phone"]')
            phone_input.click()
            phone_input.press_sequentially("09112223344", delay=70)
            pause(0.5)

            desc_input = page.locator('textarea[x-model="formData.desc"]')
            desc_input.click()
            desc_input.press_sequentially("پرینت رنگی، ۲ نسخه، پشت و رو", delay=65)
            pause(1.0)

            smooth_scroll(page, 380)
            pause(0.8)

            # ارسال سفارش و نمایش کد رهگیری
            page.locator('button:has-text("تایید و ارسال سفارش")').click()
            page.locator('h2:has-text("سفارش شما ثبت شد!")').wait_for(state="visible", timeout=15000)
            pause(3.5)

            page.locator('button:has-text("کپی کد")').click()
            pause(1.2)

            # ==========================================================
            # بخش ۳: پنل مدیریت چاپخانه (masal_admin)
            # ==========================================================
            print("   -> Scene 3: Shop Admin panel (/admin)...")
            safe_goto(page, f"{BASE_URL}/admin/login")
            pause(1.5)

            page.locator('input[name="username"]').click()
            page.locator('input[name="username"]').press_sequentially("masal_admin", delay=70)
            page.locator('input[name="password"]').click()
            page.locator('input[name="password"]').press_sequentially("123456", delay=70)
            pause(0.8)
            page.locator('button[type="submit"]').click()
            page.wait_for_url("**/admin/dashboard", timeout=15000)
            safe_wait_load(page)
            pause(3.5)

            smooth_scroll(page, 480)
            pause(2.5)
            smooth_scroll(page, 0)
            pause(0.8)

            # صفحه سفارشات: مشاهده جزئیات، دانلود فایل و تغییر وضعیت
            page.locator('a[href="/admin/orders"]').first.click()
            safe_wait_load(page)
            pause(2.5)

            page.locator("tbody tr:first-child button.action-btn").click()
            page.locator("#orderModal.show").wait_for(state="visible", timeout=10000)
            page.locator("#modal-files-list .download-btn").first.wait_for(state="visible", timeout=10000)
            pause(3.0)

            with page.expect_download():
                page.locator("#modal-files-list .download-btn").first.click()
            pause(1.5)

            page.locator("#orderModal .modal-close").click()
            pause(1.0)

            page.locator("tbody tr:first-child button.status-badge").click()
            safe_wait_load(page)
            pause(2.8)

            # صفحه کاربران: جستجو و خروجی اکسل
            page.locator('a[href="/admin/users"]').first.click()
            safe_wait_load(page)
            pause(2.0)

            search_box = page.locator('input[name="search"]')
            search_box.click()
            search_box.press_sequentially("سارا", delay=70)
            pause(0.6)
            page.locator("button.btn-search").click()
            safe_wait_load(page)
            pause(2.5)

            with page.expect_download():
                page.locator("a.btn-export").click()
            pause(2.0)

            # صفحه تنظیمات: QR Code و شخصی‌سازی ظاهر
            page.locator('a[href="/admin/settings"]').first.click()
            safe_wait_load(page)
            pause(3.0)

            smooth_scroll(page, 540)
            pause(3.0)
            smooth_scroll(page, 0)
            pause(1.0)

            # خروج از پنل چاپخانه
            page.locator("button.logout-btn").click()
            page.wait_for_url("**/admin/login**", timeout=15000)
            safe_wait_load(page)
            pause(1.5)

            # ==========================================================
            # بخش ۴: پنل سوپرادمین و مدل اشتراکی SaaS
            # ==========================================================
            print("   -> Scene 4: Superadmin panel & SaaS subscription control...")
            page.locator('input[name="username"]').click()
            page.locator('input[name="username"]').press_sequentially("superadmin", delay=70)
            page.locator('input[name="password"]').click()
            page.locator('input[name="password"]').press_sequentially("admin123", delay=70)
            pause(0.8)
            page.locator('button[type="submit"]').click()
            page.wait_for_url("**/superadmin/", timeout=15000)
            safe_wait_load(page)
            pause(3.5)

            # تمدید اشتراک (+۳۰ روز) برای ردیف اول
            page.locator("tbody tr:first-child button.btn-ext-30").click()
            safe_wait_load(page)
            pause(2.5)

            # غیرفعال کردن موقت چاپخانه rasht-print
            rasht_row = page.locator('tbody tr:has(a[href="/rasht-print"])')
            if rasht_row.locator("button.btn-unblock").count() > 0:
                rasht_row.locator("button.btn-unblock").click()
                safe_wait_load(page)
                pause(1.0)
                rasht_row = page.locator('tbody tr:has(a[href="/rasht-print"])')

            rasht_row.locator("button.btn-block").click()
            safe_wait_load(page)
            pause(2.5)

            # نمایش صفحه «سرویس این چاپخانه موقتاً غیرفعال است»
            safe_goto(page, f"{BASE_URL}/rasht-print")
            pause(3.5)

            # بازگشت به پنل سوپرادمین و فعال‌سازی مجدد rasht-print
            safe_goto(page, f"{BASE_URL}/superadmin/")
            pause(1.5)
            rasht_row_restore = page.locator('tbody tr:has(a[href="/rasht-print"])')
            rasht_row_restore.locator("button.btn-unblock").click()
            safe_wait_load(page)
            pause(2.5)

            # بستن کانتکست برای نهایی‌سازی و ذخیره کامل ویدیو
            recorded_video_path = Path(video_handle.path())
            context.close()
            browser.close()

    finally:
        print("4) Stopping Flask server...")
        stop_process_tree(server_proc)

    elapsed_sec = round(time.time() - start_ts, 2)

    if recorded_video_path and recorded_video_path.exists():
        if RAW_WEBM_PATH.exists():
            RAW_WEBM_PATH.unlink()
        shutil.move(str(recorded_video_path), str(RAW_WEBM_PATH))
        webm_duration = read_webm_duration_seconds(RAW_WEBM_PATH) or elapsed_sec
        size_mb = round(RAW_WEBM_PATH.stat().st_size / (1024 * 1024), 2)
        print(f"✅ Raw demo video saved: {RAW_WEBM_PATH} ({size_mb} MB, duration: ~{webm_duration}s)")

        ffmpeg_bin = shutil.which("ffmpeg")
        if ffmpeg_bin:
            print("5) Converting WebM to MP4 via ffmpeg...")
            subprocess.run(
                [
                    ffmpeg_bin,
                    "-y",
                    "-i",
                    str(RAW_WEBM_PATH),
                    "-c:v",
                    "libx264",
                    "-pix_fmt",
                    "yuv420p",
                    "-movflags",
                    "+faststart",
                    str(RAW_MP4_PATH),
                ],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            mp4_mb = round(RAW_MP4_PATH.stat().st_size / (1024 * 1024), 2)
            print(f"✅ MP4 demo video saved: {RAW_MP4_PATH} ({mp4_mb} MB)")
        else:
            print("ℹ️ ffmpeg was not found on PATH; kept WebM output at demo/printbox_demo_raw.webm")
    else:
        raise RuntimeError("Video recording file was not produced!")


if __name__ == "__main__":
    main()
