"""Build the standalone Persian handover from checked-in, redacted test evidence."""

from collections import Counter
from datetime import datetime
from html import escape
import json
import os
from pathlib import Path
import xml.etree.ElementTree as ET
from zoneinfo import ZoneInfo


ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "backend/docs/evidence"
OUTPUT = ROOT / "docs/reservation-completion.html"
CODE_ID = 0


def code(value):
    global CODE_ID
    CODE_ID += 1
    return (f'<div class="codewrap"><button class="copy" data-copy="code-{CODE_ID}">کپی</button>'
            f'<pre id="code-{CODE_ID}" dir="ltr">{escape(value.strip())}</pre></div>')


def table(headers, rows):
    return '<div class="table-scroll"><table><thead><tr>' + ''.join(
        f'<th>{escape(str(item))}</th>' for item in headers
    ) + '</tr></thead><tbody>' + ''.join(
        '<tr>' + ''.join(f'<td>{escape(str(item))}</td>' for item in row) + '</tr>'
        for row in rows
    ) + '</tbody></table></div>'


def section(identifier, title, body):
    return f'<section id="{identifier}"><h2>{title}</h2>{body}</section>'


def suite(name):
    path = EVIDENCE / name
    root = ET.parse(path).getroot()
    tests = list(root.iter("testcase"))
    failed = sum(test.find("failure") is not None or test.find("error") is not None for test in tests)
    skipped = sum(test.find("skipped") is not None for test in tests)
    if failed:
        raise RuntimeError(f"Refusing a completion report with failed tests in {name}")
    return {"total": len(tests), "passed": len(tests) - skipped,
            "skipped": skipped, "cases": tests,
            "timestamp": next(root.iter("testsuite")).get("timestamp", "")}


def erd():
    nodes = [
        (30, 50, 240, 110, 'user_account', ['PK id', 'role / is_active'], '#fb7185', 'rgba(136,19,55,.4)'),
        (380, 50, 240, 110, 'vehicle', ['PK id / FK owner_id', 'UNIQUE (id, owner_id)', 'deleted_at'], '#a78bfa', 'rgba(76,29,149,.4)'),
        (730, 50, 240, 110, 'workshop', ['PK id / FK manager_id', 'change_deadline_hours'], '#a78bfa', 'rgba(76,29,149,.4)'),
        (730, 250, 240, 110, 'workshop_slot_template', ['FK shop_id / weekday', 'start_time / end_time', 'capacity'], '#a78bfa', 'rgba(76,29,149,.4)'),
        (730, 450, 240, 110, 'time_slot', ['PK id / FK shop_id', 'slot_date / start_time', 'capacity / status'], '#a78bfa', 'rgba(76,29,149,.4)'),
        (380, 320, 260, 170, 'appointment', ['PK id', 'customer_id / vehicle_id', 'shop_id / slot_id', 'status / cancelled_at', 'cancelled_by / notes'], '#34d399', 'rgba(6,78,59,.4)'),
        (30, 500, 240, 110, 'audit_log', ['entity_id / action', 'old_data / new_data', 'actor_user_id (optional)'], '#a78bfa', 'rgba(76,29,149,.4)'),
        (380, 630, 260, 90, 'v_slot_availability', ['capacity / booked_count', 'remaining_capacity'], '#38bdf8', 'rgba(8,51,68,.4)'),
    ]
    arrows = [
        'M270 100 H380', 'M150 50 V20 H850 V50',
        'M150 160 V245 H340 V360 H380',
        'M500 160 V320', 'M850 160 V250', 'M850 360 V450',
        'M730 115 H680 V365 H640', 'M730 505 H680 V455 H640',
        'M970 120 H990 V470 H970',
        'M380 430 H305 V550 H270', 'M510 490 V630',
    ]
    svg = '''<svg viewBox="0 0 1000 800" role="img" aria-label="ERD رزرو؛ روابط کاربر، خودرو، تعمیرگاه، بازه و نوبت" xmlns="http://www.w3.org/2000/svg" dir="ltr">
    <defs><pattern id="grid" width="40" height="40" patternUnits="userSpaceOnUse"><path d="M40 0 L0 0 0 40" fill="none" stroke="#1e293b" stroke-width=".5"/></pattern>
    <marker id="arrow" markerWidth="10" markerHeight="7" refX="9" refY="3.5" orient="auto"><polygon points="0 0,10 3.5,0 7" fill="#64748b"/></marker></defs>
    <rect width="1000" height="800" fill="#020617"/><rect width="1000" height="800" fill="url(#grid)"/>'''
    for index, path in enumerate(arrows):
        svg += f'<path d="{path}" fill="none" stroke="#64748b" stroke-width="1.7" marker-end="url(#arrow)"' + (' stroke-dasharray="6 4"' if index >= len(arrows) - 2 else '') + '/>'
    for x, y, width, height, title, lines, stroke, fill in nodes:
        svg += (f'<rect x="{x}" y="{y}" width="{width}" height="{height}" rx="6" fill="#0f172a"/>'
                f'<rect x="{x}" y="{y}" width="{width}" height="{height}" rx="6" fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>'
                f'<text x="{x + width / 2}" y="{y + 24}" text-anchor="middle" fill="white" font-size="14" font-weight="600">{title}</text>')
        for index, line in enumerate(lines):
            svg += f'<text x="{x + 16}" y="{y + 49 + index * 21}" fill="#cbd5e1" font-size="12">{escape(line)}</text>'
    svg += '<text x="30" y="760" fill="#94a3b8" font-size="12">Solid: parent → child FK | Dashed: audit / derived data</text></svg>'
    return '<div class="diagram-container">' + svg + '</div>'


def build():
    sqlite = suite("backend-sqlite.xml")
    postgres = suite("bookings-postgres.xml")
    categories = Counter(test.get("classname", "").split(".")[-1] for test in postgres["cases"])
    lifecycle = json.loads((EVIDENCE / "test_postgres_http_booking_lifecycle.json").read_text())
    runtime_path = EVIDENCE / "runtime.json"
    runtime = json.loads(runtime_path.read_text()) if runtime_path.exists() else {}
    date = os.getenv("REPORT_DATE", datetime.now(ZoneInfo("Asia/Tehran")).date().isoformat())
    blocks = []
    completed = [
        ('۱', 'ساختار جدول نوبت', '۱۷ ستون، کلیدهای اصلی و اطلاعات لغو؛ ساختار موجود بررسی شد.'),
        ('۲', 'روابط و حذف', 'مالکیت خودرو، تطابق تعمیرگاه/بازه و جلوگیری از حذف فیزیکی داده مرجع تست شد.'),
        ('۳', 'بازه زمانی و ظرفیت', 'بازه چهار ساعته، ظرفیت مثبت و محدودیت هم‌پوشانی موجود بررسی شد.'),
        ('۴', 'محدودیت‌های دیتابیس', 'FK، CHECK، نوبت فعال تکراری و کاهش ظرفیت زیر تعداد رزرو کنترل شد.'),
        ('۵', 'ایندکس‌ها', 'ایندکس‌های مشتری، خودرو، تعمیرگاه/بازه، رزرو فعال و یادآور مستند شدند.'),
        ('۶', 'Query ظرفیت', 'نمای ظرفیت و تبدیل OPEN/FULL با داده واقعی و HTTP بررسی شد.'),
        ('۷', 'رزرو اتمیک', 'دو اتصال و دو درخواست HTTP هم‌زمان؛ آخرین ظرفیت فقط یک برنده دارد.'),
        ('۸', 'نوبت فعال تکراری', 'unique جزئی و رقابت یک خودرو در دو بازه آزمایش شد.'),
        ('۹', 'تغییر زمان', 'قفل خود نوبت، خواندن وضعیت تازه، کنترل مقصد و rollback تکمیل شد.'),
        ('۱۰', 'لغو و آزادسازی', 'لغو دوباره، رقابت با تغییر زمان و حفظ دلیل/زمان لغو اول بررسی شد.'),
        ('۱۱', 'یکپارچگی', 'روابط، وضعیت لغو، حذف نرم، تاریخچه و ظرفیت پس از عملیات بررسی شد.'),
        ('۱۲', 'تست دیتابیس/تراکنش', 'SQL واقعی، تریگر، رقابت، rollback، migration و HTTP واقعی پوشش داده شد.'),
        ('۱۳', 'مستندات و تحویل', 'ERD، قرارداد خطا، راه‌اندازی، شواهد و دستور تکرار تست در همین تحویل است.'),
    ]
    blocks.append(section('scope', '۱. چه چیزی تحویل شد؟', f'''
    <p>این گزارش سهم <strong>شایان سلامتی در لایه دیتابیس و تراکنش نوبت‌دهی</strong> را جمع‌بندی می‌کند. API پایه رزرو را مریم خسروی در commit <bdi>969295c</bdi> نوشته بود؛ جدول‌ها و بخشی از SQL نیز از قبل وجود داشتند. کار این مرحله، اثبات صحت آن‌ها، رفع رقابت‌ها و تکمیل تحویل بود.</p>
    <div class="status">۷ مرحله از ۷ مرحله برنامه سهم شایان و ۱۳ مورد چک‌لیست دیتابیس پوشش داده شده است.</div>
    {table(['ردیف', 'وظیفه', 'خروجی'], completed)}
    <p class="note">این وضعیت برای سهم دیتابیس است. API مدیریت وضعیت مدیر تعمیرگاه، اتصال صفحات فرانت‌اند و ادغام نهایی تیم هنوز تحویل این بخش محسوب نمی‌شوند.</p>'''))
    blocks.append(section('changes', '۲. ایرادهایی که واقعاً پیدا و رفع شدند', table(
        ['قبل', 'اصلاح', 'شاهد'], [
            ('فایل SQL به علت علامت % اجرا نمی‌شد.', 'اجرای بدون mapping پارامتر در fixture PostgreSQL.', 'ساخت دیتابیس موقت با تریگر واقعی پاس شد.'),
            ('تست‌ها جدول ORM می‌ساختند و تریگرهای SQL را نداشتند.', 'بارگذاری 01-schema.sql در دیتابیس جدا.', 'test_postgres_schema'),
            ('تغییر زمان می‌توانست پس از لغو هم‌زمان موفق اعلام شود.', 'FOR UPDATE و populate_existing روی نوبت.', 'چهار سناریوی وضعیت تازه قبل از اصلاح fail و بعد pass شدند.'),
            ('لغو دوم اطلاعات لغو اول را بازنویسی می‌کرد.', 'لغو نیز از قفل رکورد نوبت استفاده می‌کند.', 'رقابت لغو و حفظ زمان/دلیل اول.'),
            ('مهلت عملیات از بازه قدیمی خوانده می‌شد.', 'پس از انتظار برای قفل، داده ORM تازه می‌شود.', 'تغییر به بازه نزدیک و لغو/تغییر دوباره رد می‌شود.'),
            ('SQL تا پایان بازه رزرو می‌پذیرفت؛ API تا شروع.', 'کنترل start_time با clock_timestamp.', 'ثبت و جابه‌جایی SQL به بازه شروع‌شده رد می‌شوند.'),
            ('ظرفیت می‌توانست زیر تعداد نوبت‌های موجود بیاید.', 'تریگر کاهش ظرفیت با SQLSTATE CR004.', 'کاهش ظرفیت و رزرو هم‌زمان، در دو ترتیب و rollback.'),
            ('تست پوشه‌های رزرو و خودرو نام فایل تکراری داشت.', 'import-mode=importlib در pytest.ini.', 'اجرای استاندارد کل بک‌اند بدون خطای collection.'),
            ('pytest پس از ساخت مجدد کانتینر نصب نبود.', 'INSTALL_DEV در Dockerfile و Compose محلی.', 'ایمیج توسعه دوباره ساخته شد.'),
            ('نصب تازه می‌توانست هنگام migration ظرفیت با تابع تکراری متوقف شود.', 'CREATE OR REPLACE برای تابع و trigger در migration 0006.', 'init واقعی + کل زنجیره migration در تست HTTP.'),
        ])))
    blocks.append(section('run', '۳. از کجا و با چه دستورهایی شروع کنم؟', '''
    <p>ترمینال را در ریشه مخزن باز کن. فایل <bdi>.env</bdi> همان تنظیمات محلی پروژه را نگه می‌دارد؛ رمزها را در گزارش یا گیت ننویس.</p>''' + code('''cd /home/shayan/wd/Term7/sw-p/workshop-management-system
docker compose up --build -d
docker compose ps
docker compose exec backend alembic current''') + '''
    <p>نسخه فعلی مورد انتظار دیتابیس <bdi>0006_guard_capacity_reduction</bdi> است. Compose هنگام راه‌اندازی بک‌اند، <bdi>alembic upgrade head</bdi> را اجرا می‌کند. اگر بک‌اند از قبل روشن است و migration تازه گرفته‌ای:</p>''' + code('docker compose exec backend alembic upgrade head') + '''
    <ul><li><a href="http://localhost:5173" target="_blank" rel="noopener">برنامه — localhost:5173</a></li><li><a href="http://localhost:8000/docs" target="_blank" rel="noopener">Swagger — localhost:8000/docs</a></li><li><a href="http://localhost:8000/health/db" target="_blank" rel="noopener">وضعیت اتصال دیتابیس</a></li></ul>''' + code('''curl -fsS http://localhost:8000/health
curl -fsS http://localhost:8000/health/db
docker compose logs --tail=80 backend''') + '''
    <p>فایل init فقط هنگام ساخته‌شدن دیتابیس تازه توسط PostgreSQL اجرا می‌شود؛ تغییر نصب موجود با migration انجام شده و نیاز به حذف دیتابیس نیست.</p>'''))
    blocks.append(section('tests', '۴. یک دستور برای بررسی همه چیز', '''
    <p>این فرمان داده اصلی برنامه را تغییر نمی‌دهد. ابتدا کل تست‌های بک‌اند را با SQLite اجرا می‌کند، سپس دیتابیس‌های موقت مستقل را برای PostgreSQL و HTTP می‌سازد و حذف می‌کند.</p>''' + code('docker compose exec backend bash scripts/check_bookings.sh') + f'''
    {table(['مرحله', 'پاس‌شده', 'ردشده/خطا', 'توضیح'], [
        ('کل بک‌اند با SQLite', sqlite['passed'], '۰', f"{sqlite['skipped']} تستِ نیازمند دیتابیس تنظیم‌نشده عمداً skip شده‌اند."),
        ('رزرو با PostgreSQL واقعی', postgres['passed'], '۰', 'تمام موارد انتخاب‌شده اجرا شدند؛ شامل TCP HTTP و migration.'),
    ])}
    <p>تست‌های PostgreSQL که در اجرای SQLite skip می‌شوند در مرحله دوم اجرا می‌شوند. تست‌های migration عمومی بدون متغیر اختصاصی اجرا نمی‌شوند؛ migrationهای جدید این بخش و نصب تازه در مرحله PostgreSQL بررسی شده‌اند. مجموع تست‌های پاس‌شده این دو اجرا: <bdi>{sqlite['passed'] + postgres['passed']}</bdi>.</p>
    <p>فرمان جداگانه تست PostgreSQL:</p>''' + code('''docker compose exec backend sh -c 'POSTGRES_TEST_SERVER_URL="$DATABASE_URL" python -m pytest tests/bookings -k postgres -q' ''') + '''
    <p>شواهد در <bdi>backend/docs/evidence/</bdi> هستند: لاگ متن، JUnit XML و پاسخ‌های HTTP بدون توکن و رمز. زمان اجرای کامل در این محیط حدود دو تا سه دقیقه بود. فرمان تا پایان تست‌ها صبر می‌کند.</p>'''))
    blocks.append(section('explain', '۵. رزرو واقعاً چطور کار می‌کند؟', '''
    <ol class="steps"><li><strong>درخواست و ورود:</strong> مشتری vehicle_id و slot_id را می‌فرستد؛ customer_id از توکن معتبر گرفته می‌شود.</li>
    <li><strong>بررسی مجوز:</strong> خودرو باید متعلق به همان مشتری و حذف‌نشده باشد؛ تعمیرگاه فعال و بازه باز و هنوز شروع‌نشده باشد.</li>
    <li><strong>قفل بازه:</strong> PostgreSQL رکورد time_slot را با FOR UPDATE قفل می‌کند؛ درخواست رقیب روی همان بازه منتظر می‌ماند.</li>
    <li><strong>کنترل نهایی:</strong> تعداد نوبت‌های BOOKED و ایندکس یک نوبت فعال برای هر خودرو بررسی می‌شوند؛ تریگر SQL پشتوانه نهایی است.</li>
    <li><strong>ثبت یا برگشت:</strong> commit رزرو را قطعی می‌کند. در شکست، rollback مانع داده و گزارش تغییرات نصفه می‌شود.</li></ol>
    <p>در تغییر زمان، ابتدا خود نوبت قفل و دوباره خوانده می‌شود و بعد مقصد بررسی می‌شود؛ شناسه نوبت ثابت می‌ماند. لغو نیز همان قفل نوبت را می‌گیرد. بنابراین درخواست دوم وضعیت کهنه را مبنای تصمیم قرار نمی‌دهد.</p>
    <div class="callout"><strong>ظرفیت یک شمارنده جداگانه نیست.</strong> ظرفیت مصرف‌شده برابر تعداد نوبت‌های BOOKED است. وقتی نوبت لغو یا جابه‌جا می‌شود، شمارش از روی داده اصلی عوض می‌شود؛ لغو دوباره نمی‌تواند ظرفیت را دوبار زیاد کند.</div>
    <p>کاهش ظرفیت هم زیر قفل همان بازه انجام می‌شود. اگر دو نوبت فعال وجود دارد، ظرفیت یک پذیرفته نمی‌شود. تست رقابت واقعاً با دو اتصال و بررسی pg_blocking_pids منتظر قفل شده است.</p>'''))
    blocks.append(section('erd', '۶. نمودار روابط و تضمین مالکیت', erd() + '''
    <div class="cards"><div class="card"><h3>خودرو و مشتری</h3><p>کلید خارجی مرکب (vehicle_id, customer_id) باید به (id, owner_id) خودرو اشاره کند؛ SQL مستقیم هم نمی‌تواند نوبت را به مالک دیگری نسبت دهد.</p></div>
    <div class="card"><h3>بازه و تعمیرگاه</h3><p>زوج (slot_id, shop_id) باید به بازه همان تعمیرگاه وصل باشد. تغییر زمان بین دو تعمیرگاه رد می‌شود.</p></div>
    <div class="card"><h3>حذف و تاریخچه</h3><p>حذف فیزیکی مرجع دارای نوبت توسط FK رد می‌شود. حذف نرم خودرو، نوبت موجود را نگه می‌دارد؛ رزرو جدید آن در سرویس رد می‌شود.</p></div></div>'''))
    fields = [
        ('id', 'شناسه ثابت نوبت'), ('customer_id / vehicle_id', 'مشتری و خودروی همان مشتری'),
        ('shop_id / slot_id', 'تعمیرگاه و بازه همان تعمیرگاه'), ('status', 'BOOKED / ATTENDED / CANCELLED / NO_SHOW'),
        ('customer_note / shop_note', 'یادداشت مشتری و تعمیرگاه'), ('cancelled_at / cancelled_by / cancel_reason', 'زمان، عامل و دلیل لغو'),
        ('created_at / updated_at / status_changed_at', 'زمان‌های TIMESTAMPTZ'), ('reminder_sent_at', 'زمان ثبت ارسال یادآور؛ فرستادن یادآور جزو این تسک نیست'),
    ]
    blocks.append(section('schema', '۷. جدول‌ها، ایندکس‌ها و قوانین زمانی', table(['ستون‌های appointment', 'معنی'], fields) + '''
    <p>ایندکس‌های مهم: uq_appt_one_active_per_vehicle، idx_appt_slot_booked، idx_appt_shop_slot، idx_appt_customer، idx_appt_vehicle و idx_appt_reminder_due. نمای v_slot_availability ظرفیت کل، تعداد رزرو و ظرفیت باقی‌مانده را می‌دهد؛ API عمومی فقط OPEN/FULL را نشان می‌دهد.</p>''' + table(['قانون', 'رفتار'], [
        ('نوبت فعال', 'فقط BOOKED؛ هر خودرو در کل سیستم حداکثر یک نوبت فعال دارد.'),
        ('شروع بازه', 'ثبت و جابه‌جایی باید قبل از شروع باشد؛ در لحظه شروع هم رد می‌شود.'),
        ('منطقه زمانی', 'تاریخ/ساعت بازه محلی Asia/Tehran؛ timestampهای عمومی با timezone ذخیره می‌شوند.'),
        ('مهلت تغییر/لغو', 'در سرویس و بر اساس change_deadline_hours تعمیرگاه و شروع بازه فعلی؛ خود مرز مجاز است.'),
        ('بازه زمانی', 'چهار ساعت، ظرفیت مثبت، بدون هم‌پوشانی برای یک تعمیرگاه.'),
        ('وضعیت‌های غیرفعال', 'ATTENDED، CANCELLED و NO_SHOW ظرفیت فعال مصرف نمی‌کنند.'),
    ]) + '''<p class="note">clock_timestamp پس از قفل، زمان واقعی را می‌سنجد؛ now در PostgreSQL زمان ابتدای تراکنش است. مبنای تست‌ها PostgreSQL 16 و READ COMMITTED بوده است.</p>'''))
    endpoints = [
        ('POST /auth/login', 'شماره و رمز واقعی خودت', 'توکن access'),
        ('GET /vehicles', 'توکن مشتری', 'شناسه خودروهای خودت'),
        ('GET /workshops/{id}/availability', 'from_date و to_date؛ حداکثر ۳۱ روز', 'slot_id و OPEN/FULL'),
        ('POST /appointments', 'vehicle_id، slot_id و customer_note اختیاری', '201 و نوبت BOOKED'),
        ('GET /appointments', 'توکن مشتری', 'فقط نوبت‌های همان مشتری'),
        ('GET /appointments/{id}', 'شناسه نوبت خودت', 'جزئیات یا 404'),
        ('POST /appointments/{id}/reschedule', 'new_slot_id', '200 و همان نوبت با بازه جدید'),
        ('POST /appointments/{id}/cancel', 'cancel_reason اختیاری؛ {} هم مجاز است', '200 و CANCELLED؛ تکرار لغو 409'),
        ('GET /vehicles/{id}/appointment-history', 'خودروی مجاز خودت', 'تاریخچه نوبت آن خودرو'),
    ]
    blocks.append(section('manual', '۸. خودم چطور از API استفاده کنم؟', '''
    <p>در Swagger، /auth/login را با شماره و رمز حساب خودت اجرا کن. مقدار access_token را در Authorize قرار بده. سپس GET /vehicles را اجرا و شناسه خودرو را بردار. از availability تعمیرگاه، شناسه یک بازه آینده با OPEN را بگیر.</p>
    <p class="note">شماره‌ها و شناسه‌های خروجی تست، متعلق به دیتابیس موقت‌اند و در دیتابیس اصلی حساب آماده ایجاد نمی‌کنند. در مثال زیر 123 و 456 را با شناسه‌های واقعی خودت جایگزین کن.</p>''' + code('''{
  "vehicle_id": 123,
  "slot_id": 456,
  "customer_note": "بررسی خودرو"
}''') + table(['مسیر', 'ورودی', 'خروجی'], endpoints) + '''
    <p>برای تغییر زمان:</p>''' + code('{"new_slot_id": 789}') + '''<p>برای لغو:</p>''' + code('{"cancel_reason": "تغییر برنامه"}') + '''
    <p>شناسه نوبت را از پاسخ 201 ثبت بردار. مهلت تغییر/لغو و ظرفیت مقصد باید برقرار باشند. فهرست availability بر اساس تاریخ است؛ کنترل نهایی قابل رزرو بودن، در ثبت و تغییر انجام می‌شود.</p>'''))
    trace_rows = [(i + 1, entry['method'] + ' ' + entry['path'], entry['status'])
                  for i, entry in enumerate(lifecycle['trace'])]
    blocks.append(section('outputs', '۹. خروجی واقعی HTTP و تست‌ها', '''
    <p>جدول زیر از فایل JSON تست موفق خوانده شده است؛ درخواست‌ها از TCP به uvicorn جداگانه، سپس احراز هویت و سرویس واقعی و PostgreSQL رسیده‌اند. هیچ dependency یا مجوزی در این تست override نشده است.</p>''' + table(['گام', 'درخواست واقعی', 'کد پاسخ'], trace_rows) + '''
    <details class="raw-evidence"><summary>مشاهده پاسخ‌های کامل چرخه رزرو؛ توکن حذف شده است</summary>''' + code(json.dumps(lifecycle, ensure_ascii=False, indent=2)) + '</details>' + table(['گروه PostgreSQL', 'تعداد تست پاس‌شده'], sorted(categories.items())) + '''
    <h3>خلاصه عین خروجی اجرای کل بک‌اند</h3>''' + code('\n'.join((EVIDENCE / 'backend-sqlite.txt').read_text().splitlines()[-5:])) + '''
    <h3>خلاصه عین خروجی PostgreSQL</h3>''' + code('\n'.join((EVIDENCE / 'bookings-postgres.txt').read_text().splitlines()[-5:])) + '''
    <p class="note">یک warning مربوط به deprecation ترکیب Starlette و httpx است؛ شکست تست نیست. متن کامل و تعداد skipها در شواهد حفظ شده‌اند.</p>''' + ''.join(
        '<details class="raw-evidence"><summary>' + title + '</summary>' + code((EVIDENCE / file).read_text()) + '</details>'
        for title, file in [('لاگ کامل بک‌اند', 'backend-sqlite.txt'), ('لاگ کامل PostgreSQL', 'bookings-postgres.txt')]
    )))
    errors = [
        ('401', 'ورود انجام نشده یا توکن نامعتبر است.'), ('403', 'نقش کاربر مجاز نیست؛ ثبت نوبت مخصوص مشتری است.'),
        ('404', 'نوبت/خودروی مجاز خود کاربر یا بازه پیدا نشد.'), ('409', 'ظرفیت پر، نوبت تکراری، بازه نامعتبر، تعمیرگاه غیرفعال یا عملیات خارج از مهلت.'),
        ('422', 'شناسه یا ورودی معتبر نیست.'), ('CR001 / CR002', 'ظرفیت پر / بازه مسدود در SQL مستقیم.'),
        ('CR003', 'شروع بازه گذشته؛ در مسیر ثبت/تغییر به SlotUnavailableError و 409 تبدیل می‌شود.'),
        ('CR004', 'کاهش ظرفیت به کمتر از تعداد BOOKED؛ این کنترل SQL است و endpoint تازه مدیریت ظرفیت اضافه نشده.'),
        ('23505', 'نقض unique؛ ایندکس یک نوبت فعال، پشتوانه رقابت یک خودرو است.'),
        ('23503 / 23514', 'نقض FK / CHECK؛ مانند مالکیت ناسازگار، حذف مرجع یا وضعیت لغو نامعتبر.'),
    ]
    blocks.append(section('contract', '۱۰. قرارداد تحویل به مریم و صبا', table(['کد', 'معنی'], errors) + '''
    <p>توابع create_appointment، reschedule_appointment و cancel_appointment در service.py قرار دارند و خودشان commit می‌کنند. برای استفاده دستی، Session باید در پایان بسته شود و پس از خطای دامنه rollback/close انجام شود. برای قرارداد کامل ورودی، خروجی، قفل و تفاوت SQLSTATE با HTTP، سند <a href="reservation-data-layer.md">reservation-data-layer.md</a> را بخوان.</p>
    <p>هر خطای SQL الزاماً پاسخ HTTP عمومی نیست. خطاهای غیرمنتظره پنهان یا تبدیل به موفقیت نمی‌شوند. audit_log با تراکنش rollback می‌شود؛ actor_user_id در آن context اختیاری دیتابیس است و سرویس فعلی آن context را تنظیم نمی‌کند. cancelled_by روی نوبت برای لغو ثبت می‌شود.</p>'''))
    blocks.append(section('migrations', '۱۱. migration و وضعیت اجرای محلی', table(['نسخه', 'عمل'], [
        ('0005_booking_start_deadline', 'جایگزینی تابع ظرفیت برای شرط شروع بازه و زمان واقعی؛ داده موجود تغییر نمی‌کند.'),
        ('0006_guard_capacity_reduction', 'افزودن کنترل کاهش ظرفیت؛ نصب تازه نیز قابل ارتقا است.'),
    ]) + '''
    <p>رفت‌وبرگشت هر دو migration در دیتابیس موقت تست شده و نصب تازه، کل زنجیره را در تست HTTP اجرا کرده است. روی دیتابیس محلی تا 0006 اعمال شده؛ نوبت‌های موجود حذف یا بازنویسی نشده‌اند.</p>''' + code(json.dumps(runtime, ensure_ascii=False, indent=2)) + '''
    <p>فایل‌های اصلی تغییرکرده: service.py رزرو، SQL init، دو migration، fixture و تست‌های PostgreSQL، pytest.ini، Dockerfile و Compose، اسکریپت کنترل کیفیت و مستندات. کد پایه API مریم حفظ شده و رفتارهای رقابتی و زمانی آن اصلاح شده‌اند.</p>'''))
    blocks.append(section('help', '۱۲. اگر کار نکرد، چه چیزی بررسی کنم؟', table(['نشانه', 'اقدام'], [
        ('No module named pytest', 'ایمیج محلی را با docker compose up --build -d بساز؛ Compose این نسخه INSTALL_DEV=true دارد.'),
        ('Cannot connect / سرویس unhealthy', 'docker compose ps و docker compose logs --tail=80 backend را بررسی کن.'),
        ('تست PostgreSQL مجوز ساخت دیتابیس ندارد', 'POSTGRES_TEST_SERVER_URL باید کاربر تست با CREATEDB و مجوز افزونه‌ها داشته باشد.'),
        ('بازه پیدا نمی‌شود یا رزرو 409 است', 'تاریخ آینده، شروع بازه، وضعیت OPEN، ظرفیت و نوبت فعال قبلی خودرو را بررسی کن.'),
        ('لغو یا تغییر 409 است', 'وضعیت باید BOOKED و مهلت بر اساس شروع بازه فعلی برقرار باشد.'),
        ('فهرست تست‌ها skip دارد', 'خروجی دو مرحله اسکریپت را جدا بخوان؛ PostgreSQL در اجرای دوم پوشش داده می‌شود.'),
        ('فرانت دکمه یا صفحه رزرو ندارد', 'API و دیتابیس با Swagger قابل بررسی‌اند؛ اتصال UI، کار جداگانه تیم است.'),
    ]) + '''
    <p>برای دیدن دسترسی کاربر دیتابیس از خود کانتینر db استفاده کن:</p>''' + code('''docker compose exec db sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "SELECT current_user, rolcreatedb, rolsuper FROM pg_roles WHERE rolname = current_user;"' ''')))
    blocks.append(section('handover', '۱۳. چه چیزی باقی مانده و چه چیزی آماده است؟', '''
    <p><strong>سهم دیتابیس شایان در این بخش آماده تحویل است:</strong> پیاده‌سازی، تست واقعی، migration، مستندات، ERD و خروجی قابل مطالعه فراهم شده‌اند.</p>
    <ul><li>با مریم: API مدیریت وضعیت نوبت توسط مدیر همان تعمیرگاه و قواعد transitionهای مدیریتی.</li>
    <li>با فرانت‌اند: اتصال صفحات رزرو/تغییر/لغو به قراردادهای فعلی و بررسی UX.</li>
    <li>با تیم: بازبینی و ادغام نهایی برنچ. هیچ پیامی خودکار برای اعضای تیم ارسال نشده است.</li></ul>
    <p>برای بازبینی کارهای محلی:</p>''' + code('''git branch --show-current
git status --short
git log -3 --oneline
git diff''') + '''
    <p>برای بازسازی گزارش پس از اجرای دوباره تست‌ها:</p>''' + code('python3 backend/scripts/build_reservation_report.py') + '''
    <p>گزارش از JUnit، لاگ‌ها و JSONهای همین اجرای موفق ساخته می‌شود؛ در صورت وجود تست ناموفق، سازنده گزارش متوقف می‌شود. ساخت گزارش نیازی به کتابخانه پایتون اضافه ندارد.</p>'''))

    toc = ''.join(f'<a href="#{identifier}">{title}</a>' for identifier, title in [
        ('scope', 'تحویل و پیشرفت'), ('changes', 'تغییرات و ایرادها'), ('run', 'راه‌اندازی'),
        ('tests', 'دستور تست'), ('explain', 'نحوه کار'), ('erd', 'نمودار روابط'),
        ('schema', 'جدول‌ها و قواعد'), ('manual', 'کار با API'), ('outputs', 'خروجی واقعی'),
        ('contract', 'قرارداد خطاها'), ('migrations', 'migration و اجرا'),
        ('help', 'رفع اشکال'), ('handover', 'تحویل تیم'),
    ])
    document = f'''<!doctype html><html lang="fa" dir="rtl"><head><meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>تحویل رزرو نوبت | شایان سلامتی</title>{EXPORT_DEPENDENCIES}
    <style>{TEMPLATE_CSS}\n{REPORT_CSS}</style></head><body>
    <div class="container" id="report-container"><header class="header"><div class="header-row">
    <div class="pulse-dot"></div><h1>تحویل لایه داده و تراکنش‌های رزرو</h1>{TOOLBAR}</div>
    <p class="subtitle">شایان سلامتی · reservation-management-api · {date} · مبنا: commit مریم 969295c</p>
    <p class="intro">از «چی تغییر کرد؟» تا «چی بزنم اجرا شود؟»؛ همراه نمودار، دستورهای قابل کپی و خروجی واقعی تست.</p>
    <div class="metrics"><div><b>۱۳ / ۱۳</b><span>وظیفه دیتابیس پوشش داده شده</span></div>
    <div><b>{sqlite['passed']}</b><span>تست کل بک‌اند پاس‌شده</span></div><div><b>{postgres['passed']}</b><span>تست PostgreSQL پاس‌شده</span></div>
    <div><b>0006</b><span>آخرین migration این تحویل</span></div></div>
    <div class="actions"><button onclick="window.print()">چاپ / ذخیره PDF</button><a href="#run">شروع سریع</a><a href="#outputs">دیدن خروجی‌ها</a></div>
    <p class="note">خواندن و چاپ گزارش بدون اینترنت کار می‌کند. خروجی تصویری اختیاری منوی ⋯ به بارگیری کتابخانه‌های CDN نیاز دارد.</p></header>
    <div class="layout"><nav aria-label="فهرست گزارش">{toc}</nav><main>{''.join(blocks)}</main></div>
    <footer class="footer">منابع: کد همین برنچ، SQL پروژه، JUnit و لاگ‌های backend/docs/evidence · گزارش قابل بازسازی</footer></div>
    <script>{EXPORT_FUNCTIONS}</script><script>{REPORT_JS}</script></body></html>'''
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text("\n".join(line.rstrip() for line in document.splitlines()).rstrip() + "\n", encoding="utf-8")
    print(f"Report: {OUTPUT}")
    print(f"Evidence: {sqlite['passed']} backend + {postgres['passed']} PostgreSQL; zero failures")


REPORT_CSS = """
html{scroll-behavior:smooth;scroll-padding-top:20px}body{font-family:Tahoma,Arial,sans-serif;line-height:1.95;padding:30px 20px;color:#e2e8f0}h1{font-size:26px}h2{font-size:21px;color:#f8fafc;margin:0 0 18px}h3{font-size:16px;margin:14px 0 8px}p{margin:12px 0}a{color:#67e8f9;text-underline-offset:4px}bdi,code{font-family:ui-monospace,Consolas,monospace;unicode-bidi:isolate}li{margin:7px 0}ul,ol{padding-inline-start:25px}.container{max-width:1280px}.subtitle{margin:0;color:#a6b5c9}.intro{font-size:18px;color:#cbd5e1}.header{border-bottom:1px solid #334155;padding-bottom:24px}.header-row{flex-wrap:wrap}.pulse-dot{animation:none}.metrics{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin:24px 0}.metrics>div{border:1px solid #334155;border-radius:10px;padding:14px 18px}.metrics b{display:block;font:600 25px ui-monospace,monospace;color:#67e8f9;direction:ltr;text-align:right}.metrics span{font-size:12px;color:#94a3b8}.actions{display:flex;flex-wrap:wrap;gap:12px;align-items:center}button{font:inherit;cursor:pointer;background:#0f172a;color:#cbd5e1;border:1px solid #334155;border-radius:7px;padding:6px 12px}.layout{display:grid;grid-template-columns:220px minmax(0,1fr);gap:30px;align-items:start}nav{position:sticky;top:20px;display:grid;gap:5px;border-inline-end:1px solid #334155;padding-inline-end:15px}nav a{font-size:13px;text-decoration:none;padding:6px 8px;border-radius:5px}nav a:hover{background:#0f172a}section{margin-bottom:28px;padding:26px;border:1px solid #263449;border-radius:12px;background:rgba(15,23,42,.35);scroll-margin-top:20px}section:target{border-color:#38bdf8}.note{font-size:12px;color:#94a3b8}.status,.callout{border-inline-start:3px solid #34d399;background:#082f29;padding:14px 18px;margin:18px 0;border-radius:5px}.table-scroll{overflow:auto;max-width:100%;margin:16px 0}table{width:100%;border-collapse:collapse;font-size:13px;text-align:right}th{background:#172235;color:#f1f5f9;font-weight:600}th,td{border-bottom:1px solid #334155;padding:12px;vertical-align:top;min-width:100px}td{overflow-wrap:anywhere}pre{background:#07101f;border:1px solid #253247;border-radius:8px;font:12px/1.8 ui-monospace,Consolas,monospace;text-align:left;white-space:pre;overflow:auto;max-height:440px;padding:38px 16px 16px;direction:ltr;unicode-bidi:isolate;margin:16px 0}.codewrap{position:relative;min-width:0}.copy{position:absolute;top:8px;right:9px;font-size:11px;padding:2px 9px;z-index:1}.steps li{padding-bottom:10px}.diagram-container{padding:10px}.diagram-container svg{min-width:700px;font-family:ui-monospace,Consolas,monospace}.cards{grid-template-columns:repeat(auto-fit,minmax(210px,1fr))}.card{padding:16px}.card p{font-size:13px}details{margin:15px 0;border:1px solid #334155;border-radius:8px;padding:12px}summary{cursor:pointer;color:#67e8f9;font-size:13px}.toolbar{margin-right:auto;margin-left:0}.toolbar-actions{direction:ltr}.footer{text-align:center}.layout main{min-width:0}
@media(max-width:850px){.layout{grid-template-columns:1fr}nav{position:static;display:flex;flex-wrap:wrap;border:0;border-bottom:1px solid #334155;padding-bottom:14px}.metrics{grid-template-columns:repeat(2,1fr)}section{padding:18px}body{padding:18px 12px}h1{font-size:22px}.subtitle{font-size:12px;overflow-wrap:anywhere}.intro{font-size:16px}}
@media print{body{background:white;color:#1e293b;padding:0;font-size:11px}h1,h2,h3{color:#0f172a}.layout{display:block}nav,.actions,.copy,.toolbar,.raw-evidence{display:none!important}.metrics{grid-template-columns:repeat(4,1fr)}.metrics b{color:#155e75}.metrics span,.note,.subtitle{color:#475569}section{background:white;border:0;border-top:1px solid #cbd5e1;border-radius:0;padding:20px 0;margin:0}section h2{break-after:avoid}.table-scroll{overflow:visible}table{font-size:10px}th,td{min-width:0;border-color:#cbd5e1}th{background:#f1f5f9;color:#0f172a}tr{break-inside:avoid}pre{white-space:pre-wrap;overflow-wrap:anywhere;max-height:none;background:#f8fafc;color:#0f172a;font-size:10px;padding:12px}.status,.callout{background:#ecfdf5;color:#164e3a}.cards{display:block}.card{background:white;border-color:#cbd5e1;color:#1e293b;break-inside:avoid}.diagram-container{background:#020617;print-color-adjust:exact;break-inside:avoid}.diagram-container svg{min-width:0}.footer{color:#475569}}
"""

REPORT_JS = """
document.querySelectorAll('[data-copy]').forEach(button=>button.addEventListener('click',async()=>{
  const content=document.getElementById(button.dataset.copy).textContent;
  try {await navigator.clipboard.writeText(content);button.textContent='کپی شد';}
  catch {const area=document.createElement('textarea');area.value=content;document.body.appendChild(area);area.select();document.execCommand('copy');area.remove();button.textContent='کپی شد';}
  setTimeout(()=>button.textContent='کپی',1500);
}));
document.documentElement.dataset.reportReady='true';
"""

TEMPLATE_CSS = "\n    * {\n      margin: 0;\n      padding: 0;\n      box-sizing: border-box;\n    }\n    \n    body {\n      font-family: 'JetBrains Mono', ui-monospace, 'SF Mono', SFMono-Regular, Menlo, Consolas, 'Liberation Mono', monospace;\n      background: #020617;\n      min-height: 100vh;\n      padding: 2rem;\n      color: white;\n    }\n    \n    .container {\n      max-width: 1200px;\n      margin: 0 auto;\n    }\n    \n    .header {\n      margin-bottom: 2rem;\n    }\n    \n    .header-row {\n      display: flex;\n      align-items: center;\n      gap: 1rem;\n      margin-bottom: 0.5rem;\n    }\n    \n    .pulse-dot {\n      width: 12px;\n      height: 12px;\n      background: #22d3ee;\n      border-radius: 50%;\n      animation: pulse 2s infinite;\n    }\n    \n    @keyframes pulse {\n      0%, 100% { opacity: 1; }\n      50% { opacity: 0.5; }\n    }\n    \n    h1 {\n      font-size: 1.5rem;\n      font-weight: 700;\n      letter-spacing: -0.025em;\n    }\n    \n    .subtitle {\n      color: #94a3b8;\n      font-size: 0.875rem;\n      margin-left: 1.75rem;\n    }\n    \n    .diagram-container {\n      background: rgba(15, 23, 42, 0.5);\n      border-radius: 1rem;\n      border: 1px solid #1e293b;\n      padding: 1.5rem;\n      overflow-x: auto;\n    }\n    \n    svg {\n      width: 100%;\n      min-width: 900px;\n      display: block;\n    }\n    \n    .cards {\n      display: grid;\n      grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));\n      gap: 1rem;\n      margin-top: 2rem;\n    }\n    \n    .card {\n      background: rgba(15, 23, 42, 0.5);\n      border-radius: 0.75rem;\n      border: 1px solid #1e293b;\n      padding: 1.25rem;\n    }\n    \n    .card-header {\n      display: flex;\n      align-items: center;\n      gap: 0.5rem;\n      margin-bottom: 0.75rem;\n    }\n    \n    .card-dot {\n      width: 8px;\n      height: 8px;\n      border-radius: 50%;\n    }\n    \n    .card-dot.cyan { background: #22d3ee; }\n    .card-dot.emerald { background: #34d399; }\n    .card-dot.violet { background: #a78bfa; }\n    .card-dot.amber { background: #fbbf24; }\n    .card-dot.rose { background: #fb7185; }\n    \n    .card h3 {\n      font-size: 0.875rem;\n      font-weight: 600;\n    }\n    \n    .card ul {\n      list-style: none;\n      color: #94a3b8;\n      font-size: 0.75rem;\n    }\n    \n    .card li {\n      margin-bottom: 0.375rem;\n    }\n    \n    .footer {\n      text-align: center;\n      margin-top: 1.5rem;\n      color: #475569;\n      font-size: 0.75rem;\n    }\n\n    .toolbar {\n      display: flex;\n      gap: 0.5rem;\n      margin-left: auto;\n      flex-shrink: 0;\n      align-items: center;\n    }\n    .toolbar-toggle {\n      background: transparent;\n      border: none;\n      color: #475569;\n      cursor: pointer;\n      font-size: 1.25rem;\n      line-height: 1;\n      padding: 0.25rem 0.5rem;\n      border-radius: 0.375rem;\n      transition: color 0.2s, background 0.2s;\n    }\n    .toolbar-toggle:hover { color: #94a3b8; background: rgba(30, 41, 59, 0.5); }\n    .toolbar-actions {\n      display: none;\n      gap: 0.5rem;\n    }\n    .toolbar.expanded .toolbar-actions { display: flex; }\n    .toolbar-actions button {\n      background: rgba(30, 41, 59, 0.8);\n      border: 1px solid #334155;\n      color: #94a3b8;\n      padding: 0.375rem 0.75rem;\n      border-radius: 0.375rem;\n      font-family: inherit;\n      font-size: 0.75rem;\n      cursor: pointer;\n      transition: all 0.2s;\n      white-space: nowrap;\n    }\n    .toolbar-actions button:hover {\n      background: rgba(51, 65, 85, 0.8);\n      color: white;\n      border-color: #475569;\n    }\n\n    @media print {\n      body { background: #020617; padding: 1rem; }\n      .toolbar { display: none !important; }\n    }\n  "
EXPORT_DEPENDENCIES = '<script async src="https://cdn.jsdelivr.net/npm/html2canvas@1.4.1/dist/html2canvas.min.js" integrity="sha384-ZZ1pncU3bQe8y31yfZdMFdSpttDoPmOZg2wguVK9almUodir1PghgT0eY7Mrty8H" crossorigin="anonymous"></script>\n<script async src="https://cdn.jsdelivr.net/npm/jspdf@2.5.2/dist/jspdf.umd.min.js" integrity="sha384-en/ztfPSRkGfME4KIm05joYXynqzUgbsG5nMrj/xEFAHXkeZfO3yMK8QQ+mP7p1/" crossorigin="anonymous"></script>'
TOOLBAR = '<div class="toolbar">\n          <div class="toolbar-actions">\n            <button onclick="copyAsImage(this)">📋 Copy</button>\n            <button onclick="downloadPNG(this)">🖼️ PNG</button>\n            <button onclick="downloadPDF(this)">📄 PDF</button>\n          </div>\n          <button class="toolbar-toggle" onclick="this.parentElement.classList.toggle(\'expanded\')" title="Export options" aria-label="Export options">⋯</button>\n        </div>'
EXPORT_FUNCTIONS = "\n    async function copyAsImage(btn) {\n      const orig = btn.textContent;\n      try {\n        const el = document.getElementById('report-container');\n        const r = el.getBoundingClientRect();\n        const pad = 32;\n        const canvas = await html2canvas(document.body, { backgroundColor: '#020617', scale: 2, useCORS: true, ignoreElements: (e) => e.classList && e.classList.contains('toolbar'), x: r.left + window.scrollX - pad, y: r.top + window.scrollY - pad, width: r.width + pad * 2, height: r.height + pad * 2 });\n        const blob = await new Promise(r => canvas.toBlob(r, 'image/png'));\n        await navigator.clipboard.write([new ClipboardItem({ 'image/png': blob })]);\n        btn.textContent = '✓ Copied!';\n      } catch (e) {\n        btn.textContent = '✗ Failed';\n      }\n      setTimeout(() => btn.textContent = orig, 2000);\n    }\n\n    async function downloadPNG(btn) {\n      const orig = btn.textContent;\n      btn.textContent = '⏳ ...';\n      try {\n        const el = document.getElementById('report-container');\n        const r = el.getBoundingClientRect();\n        const pad = 32;\n        const canvas = await html2canvas(document.body, { backgroundColor: '#020617', scale: 2, useCORS: true, ignoreElements: (e) => e.classList && e.classList.contains('toolbar'), x: r.left + window.scrollX - pad, y: r.top + window.scrollY - pad, width: r.width + pad * 2, height: r.height + pad * 2 });\n        const link = document.createElement('a');\n        link.download = 'diagram.png';\n        link.href = canvas.toDataURL('image/png');\n        link.click();\n        btn.textContent = '✓ Done!';\n      } catch (e) {\n        btn.textContent = '✗ Failed';\n      }\n      setTimeout(() => btn.textContent = orig, 2000);\n    }\n\n    async function downloadPDF(btn) {\n      const orig = btn.textContent;\n      btn.textContent = '⏳ ...';\n      try {\n        const el = document.getElementById('report-container');\n        const r = el.getBoundingClientRect();\n        const pad = 32;\n        const canvas = await html2canvas(document.body, { backgroundColor: '#020617', scale: 2, useCORS: true, ignoreElements: (e) => e.classList && e.classList.contains('toolbar'), x: r.left + window.scrollX - pad, y: r.top + window.scrollY - pad, width: r.width + pad * 2, height: r.height + pad * 2 });\n        const imgData = canvas.toDataURL('image/png');\n        const { jsPDF } = window.jspdf;\n        const orientation = canvas.width > canvas.height ? 'landscape' : 'portrait';\n        const pdf = new jsPDF({ orientation, unit: 'px', format: [canvas.width, canvas.height], hotfixes: ['px_scaling'] });\n        pdf.addImage(imgData, 'PNG', 0, 0, canvas.width, canvas.height);\n        pdf.save('diagram.pdf');\n        btn.textContent = '✓ Done!';\n      } catch (e) {\n        btn.textContent = '✗ Failed';\n      }\n      setTimeout(() => btn.textContent = orig, 2000);\n    }\n  "

if __name__ == "__main__":
    build()
