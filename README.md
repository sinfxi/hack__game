# Cyber Arena — ربات گروهی هکری/امنیتی با پنل وب

پیاده‌سازی ماژولار با **Python + aiogram 3 + FastAPI + SQLAlchemy async + APScheduler**.

---

## 1. معماری

```text
              ┌────────────────────────┐
 Telegram ───▶ │ aiogram Bot (group/PV) │
              └───────────┬────────────┘
                          │
                    ┌─────▼──────┐
                    │ Services   │  (منطق بازی، تراکنش، اعتبارسنجی)
                    └─────┬──────┘
                          │
              ┌───────────▼────────────┐
              │ SQLite / PostgreSQL    │
              └───────────▲────────────┘
                          │
              ┌───────────┴────────────┐
              │ FastAPI Personal Panel │◀── /p/<signed_token> از /panel
              └───────────▲────────────┘
                          │
              ┌───────────┴────────────┐
              │ APScheduler            │  استخراج ساعتی + حملات NPC وابسته به Level
              └───────────┴────────────┘
```

- `app.db`: موتور و نشست async (SQLite در dev، `postgresql+asyncpg` در production).
- `app.models`: مدل‌های SQLAlchemy 2.
- `app.game`: فرمول‌های خالص بازی (XP، احتمال نفوذ، سپر، هزینه ارتقا، راکتور، اصلاحات سرورها) بدون وابستگی به Telegram.
- `app.servers_catalog`: کاتالوگ جهانی **۳۱۸ نوع سرور واقعی در ۲۰ Tier** (از سرور خانگی/روتر/NAS تا **سرور ثبت احوال**، ۱۳ ریشهٔ DNS جهانی، بانک و تسویهٔ جهانی، صورت‌فلکی ماهواره‌ای، ابرهای هایپراسکیل و زیرساخت سیاره‌ای)، با بونوس قدرت/دفاع/غنیمت/حرارت و پیش‌نیازها.
- `app.services`: دستکاری تراکنشی دیتابیس (حمله، خرید، انتقال بایت، ارتقا، اسکن، داشبورد).
- `app.restrictions`: اعمال محدودیت ۲۰ دقیقه‌ای چت (`restrict_chat_member`) بدون اخراج از گروه.
- `app.bot`: هندلرها و کیبوردهای کوتاه گروهی.
- `app.web`: پنل شخصی FastAPI با لینک امضاشده `itsdangerous`.
- `app.scheduler`: استخراج ساعتی بایت (با جبران ساعات ازدست‌رفته) و حملات NPC متناسب با Level.
- `Dockerfile` + `wrangler.jsonc` + `cloudflare/worker.js` + `deploy_to_cloudflare.bat`: بستهٔ استقرار روی **Cloudflare Containers + Workers** برای اجرای ۲۴ ساعتهٔ ربات و پنل بدون نیاز به روشن‌بودن PC (بخش ۶ را ببین).

> **نکته امنیتی:** تمام زمان‌ها در دیتابیس به‌صورت **UTC ساده (naive)** ذخیره می‌شوند تا رفتار SQLite و PostgreSQL یکسان باشد.

---

## 2. مدل داده

| جدول | ستون‌های کلیدی | توضیح |
|---|---|---|
| `users` | `tg_id` (PK), `username`, `display_name`, `team`, `level`, `xp`, `bytes_balance`, `score`, `wealth`, `shield_pct`, `firewall_level`, `server_level`, `heat`, `consecutive_losses`, `chat_restricted_until`, `blocked_until`, `last_seen`, `last_group_id`, `active_server_code` | وضعیت هر بازیکن + سرور فعال |
| `user_servers` | `id`, `user_id`, `code`, `level` (1..5), `heat` (0..100), `total_attacks`, `built_at`, `last_used_at` | تک‌تک سرورهای ساخته/خریداری‌شده از کاتالوگ جهانی؛ هر کدام Heat و سطح مستقل دارد و قابلیت اجرای حمله دارد |
| `group_members` | `group_id`, `user_id`, `last_seen`, `is_active` | اعضای شناسایی‌شده گروه و آخرین فعالیت |
| `attack_logs` | `attacker_id`, `defender_id`, `method`, `server_code`, `success`, `bytes_delta`, `xp_delta`, `note`, `created_at` | تاریخچه حملات + سرور مهاجم (برای «هک‌های موفق» فیلتر `success=True`) |
| `inventory` | `user_id`, `item_code`, `qty` | بدافزار/خنک‌کننده/Exploit خریداری‌شده |
| `server_parts` | `user_id`, `cpu`, `cooler`, `network`, `storage`, `firewall`, `tracker` | قطعات کارگاه سرورسازی (Lv 1..10) |
| `reactors` | `user_id`, `level`, `output_per_hour`, `last_collected_at`, `total_mined` | راکتور استخراج بایت |
| `police_actions` | `officer_id`, `suspect_id`, `success`, `note`, `created_at` | اقدامات بلاک پلیس |

---

## 3. منطق بازی

- **تیم**: `/start` → دکمه «Hacker» یا «Police». پلیس علاوه بر دیوار آتش قوی‌تر (`+8 defense`) می‌تواند با `/block @hacker` یا دکمه پنل، سرور یک هکر را ۱۰ دقیقه بلاک کند.
- **سپر**: سه سطح `10% / 50% / 80%` جلوگیری؛ خرید از `/shop` یا `/shield <10|50|80|off>`.
- **متدها**: `phone`, `infil`, `ddos`, `trojan`, `ransom`, `spark` با قدرت/پاداش/XP/داغی متفاوت.
- **احتمال موفقیت**:
  ```
  power   = base_power + level*2 + server_power(atk_server, srv_lvl) + cpu*3 + (network-1)*2
            + (tracker-1) + (8 if malware) + (10 if exploit)
  defense = def.level*2 + def.firewall*4 + def.server_level*2 + def.cooler + def.tracker
            + server_defense(def_server, srv_lvl) + (8 if def.team == police else 0)
  P = clamp(0.50 + (power - defense)/120, 0.12, 0.90)
  ```
  پیش از آن، سپر هدف با احتمال `shield_pct%` حمله را بلاک می‌کند.
- **کاتالوگ جهانی سرورها (Tier 1..20، ۳۱۸ نوع)**: همهٔ دسته‌های سرور واقعی دنیا پوشش داده شده‌اند:
  - Tier 1–4: خانگی/شخصی (روتر، NAS، NVR، ابر شخصی)، هاست و سرویس‌های شبکه (FTP، DHCP، DNS، LDAP/AD، VoIP PBX، Exchange)، میزبانی و PaaS (Kubernetes، CDN Edge، Redis، Elasticsearch، صف پیام، S3، CI/CD).
  - Tier 5–7: بیمارستان HIS، دانشگاه، شهر هوشمند، ISP/تلکام، هستهٔ بانک/SWIFT، درگاه پرداخت، پرتال دولتی، پلیس/CCTV، SCADA، **`civil_registry` (سرور ثبت احوال)**، پاسپورت، مالیات، گمرک، شبکه برق، تأمین اجتماعی، قضاییه، PKI ملی و...
  - Tier 8–10: کنترل ترافیک هوایی، ریلی، دریایی و مترو؛ فرماندهی نظامی/سایبری/پدافند؛ رادار، GNSS، ماهواره؛ ابررایانه، AI، ریشهٔ DNS جهانی، SWIFT، بانک مرکزی، IXP، رجیستری TLD، مرجع گواهی ریشه، ابر دولتی، دیتاسنتر GPU و...
  - Tier 11–20: ۱۳ ریشهٔ DNS جهانی (`root_a` تا `root_m`) و سرویس‌های غول‌پیکر وب؛ تسویهٔ جهانی (RTGS/ACH/FX/CBDC)؛ کابل‌های زیردریایی، 5G/SS7/رومینگ و فیبر بین‌قاره‌ای؛ شبکهٔ فضای عمیق DSN، GNSS، پرتاب، ماه/مریخ؛ دیسپاچینگ انرژی و صنعت جهانی؛ SIGINT/هوش تهدید/فرماندهی سایبری؛ پروژه‌های علمی سیاره‌ای (ژنوم، اقلیم، برخورددهنده، همجوشی، کوانتوم)؛ و ردهٔ نهایی زیرساخت تمدنی/سیاره‌ای.
  - خرید/ساخت با `/build <code>` (بایت + Level + تعداد هک موفق + پیش‌نیاز؛ مثلاً ثبت احوال نیاز به `gov_portal` دارد).
  - هر سرور `power`، `defense`، `heat_factor`، `loot_mult` و سطح ۱ تا ۵ مستقل دارد.
  - `/use <code>` سرور Active را عوض می‌کند؛ `/hack @user <method> [server_code]` یا selectbox پنل، حمله را با همان سرور اجرا می‌کند.
  - `/upserver [code]` ارتقای لول سرور (بایت + هک موفق)؛ `/coolserver [code]` خنک‌سازی همان سرور.
- **XP و Level**: `xp_needed(L) = 100 * L`؛ هر هک موفق XP می‌دهد و آستانه‌ها را طی می‌کند.
- **داغی**: بسته به متد و `heat_factor` سرور (پایه ~۲۰٪). در `100%` حمله با آن سرور مسدود است؛ `/cool` یا `/buy cooler` Heat سرور فعال را ۴۰٪ کاهش می‌دهد، یا با `/use <code>` سرور سرد دیگری انتخاب کنید. ارتقای `cooler` هم در کارگاه مفید است.
- **۲۰ باخت پیاپی** → `restrict_chat_member(..., can_send_messages=False, until_date=now+20min)` (فقط محدودیت چت، بدون اخراج). هم مهاجم و هم مدافع می‌توانند مشمول شوند.
- **سطح بالاتر = هدف پرترددتر**: کار `ambient_threat_tick` هر ۱۵ دقیقه با احتمال `min(0.20, 0.02 * level)` برای کاربران `Lv>=3` probeهای NPC ارسال می‌کند (فقط PV، بدون شلوغی گروه).
- **راکتور**: پایه `200 B/h`، هر ارتقا `+15%`؛ ارتقا نیازمند بایت + تعداد هک موفق است. حداکثر جبران ۲۴ ساعت.
- **کارگاه**: ۶ قطعه، ارتقا با بایت + تعداد هک موفق؛ هزینهٔ هر قطعه با لول فعلی رشد می‌کند.

---

## 4. ربات تلگرام (پیام‌های کوتاه)

نمونه خروجی در گروه:
```text
✅ Infiltration موفق | سرور ثبت احوال → @target (سرور خانگی) | +78B +32XP ⬆️Lv4 | Heat 18%
🛡️ DDoS دفع | سرور بانک / SWIFT Shield 80% | IP هدف امن | -14B | Heat 20%
🚓 @hacker تا 10 دقیقه بلاک شد (+60B).
```

دستورات: `/start`, `/panel`, `/status`, `/shop`, `/buy`, `/cool`, `/shield`, `/scan`, `/hack`, `/block`, `/send`, `/upgrade`, `/reactor`, `/servers`, `/catalog <1-20>`, `/build <code>`, `/use <code>`, `/upserver [code]`, `/coolserver [code]`, `/help`.

---

## 5. پنل وب شخصی

`/panel` در PV (یا گروه → لینک به PV) یک لینک امضاشده می‌دهد:
```text
https://your-domain/p/<signed-token>
```
نمایش: ثروت، سطح، XP، امتیاز، وضعیت دیوار آتش/سپر، داغی، **فهرست سرورهای مالکیت‌شده (Activate / Upgrade / Cool)**، **کاتالوگ جهانی ۳۱۸ سرور در ۲۰ Tier با Build/Buy**، تاریخچه هک‌های موفق (با `server_code`)، راکتور زنده با شمارش معکوس، فهرست اعضای گروه (ID، username، Level، آنلاین/آفلاین، آخرین آنلاین)، اسکن هدف (Team/Level/Shield/Firewall/سرور هدف) و آغاز حمله با سرور انتخاب‌شده یا بلاک پلیس.

---

## 6. راه‌اندازی

### یک‌کلیکه با تونل کلودفلر (توصیه‌شده — پنل از هر جا باز می‌شود)
1. فایل `run_on_cloudflare.bat` (یا `run_bot.bat` برای اجرای محلی) را با **Notepad** باز کن و فقط خط `set "BOT_TOKEN=..."` را با توکن `@BotFather` جایگزین کن.
2. روی `run_on_cloudflare.bat` **دوبار کلیک** کن:
   - از `.venv\Scripts\python.exe` استفاده می‌کند (نیازی به `py`/`python` در PATH ندارد)، وابستگی‌ها را نصب می‌کند، `.env` را می‌سازد/به‌روزرسانی می‌کند،
   - `cloudflared.exe` را از کلودفلر می‌گیرد و یک **Quick Tunnel** به `http://127.0.0.1:8000` باز می‌کند،
   - آدرس `https://<name>.trycloudflare.com` را در `WEB_BASE_URL` می‌نویسد و سپس ربات + پنل را اجرا می‌کند.
3. در تلگرام `/panel` بزن؛ لینک امضاشده با آدرسکلودفلر برایت فرستاده می‌شود و از گوشی/هر شبکه‌ای باز می‌شود.
   - تونل Quick موقت است و تا وقتی پنجره و PC روشن باشند زنده است؛ برای آدرس دائمی از تونل Named (`cloudflared tunnel --config ...`) استفاده کن.

### یک‌کلیکه محلی (بدون کلودفلر)
روی `run_bot.bat` دوبار کلیک کن → پنل در `http://127.0.0.1:8000` اجرا می‌شود.
برای دسترسی از گوشی در LAN، در `.env` بگذار `HOST=0.0.0.0` و `WEB_BASE_URL=http://IP_کامپیوتر:8000`؛ اجرای دوبارهٔ `.bat` خط `BOT_TOKEN` (و در حالت محلی `WEB_BASE_URL`) را به‌روزرسانی می‌کند و بقیهٔ تنظیماتت را حفظ می‌کند.

### استقرار کامل روی Cloudflare Containers (ربات ۲۴ ساعته، بدون نیاز به روشن‌بودن PC)
در این روش خودِ ربات، پنل و زمان‌بند روی زیرساخت Cloudflare اجرا می‌شوند (فایل‌های `Dockerfile`، `wrangler.jsonc`، `cloudflare/worker.js`، `package.json`، `deploy_to_cloudflare.bat`). معماری: یک Worker + یک Container (Durable Object) که `python -m app.main` را اجرا می‌کند؛ یک Cron Trigger هر دقیقه کانتینر را بیدار/زنده نگه می‌دارد و درخواست‌های پنل از `https://cyber-arena.<subdomain>.workers.dev` به پورت داخلی `8000` پروکسی می‌شوند.

**پیش‌نیازها**
1. حساب Cloudflare با پلن **Workers Paid** (حداقل ۵ دلار در ماه) — Containers روی پلن رایگان نیست: `https://dash.cloudflare.com/?to=/:account/workers/plans`
2. یک دیتابیس **PostgreSQL** برای ماندگاری داده‌ها (رایگان: Neon یا Supabase). بدون آن SQLite داخل کانتینر موقتی است و با هر ری‌استارت/دیپلوی پاک می‌شود. نمونهٔ `DATABASE_URL` در `.env`:
   `DATABASE_URL=postgresql+asyncpg://USER:PASSWORD@HOST/DBNAME?ssl=require`
3. همان توکن ربات را همزمان در PC اجرا نکن؛ پیش از استقرار روی Cloudflare پنجرهٔ `run_on_cloudflare.bat` / `run_bot.bat` را ببند (وگرنه خطای polling conflict).

**روش A — از داشبورد Cloudflare (بدون نصب Docker/Node، پیشنهادی)**
1. در داشبورد: **Workers & Pages → Create → Workers → Import a repository** (Workers Builds) و مخزن `sinfxi/hack__game` با شاخهٔ `main` را وصل کن. نام Worker `cyber-arena` است و دستور deploy پیش‌فرض `npx wrangler deploy`؛ Cloudflare خودش Docker image را می‌سازد.
2. در **Settings → Variables and Secrets** این‌ها را اضافه کن (نوع Secret): `BOT_TOKEN`، `WEB_SECRET` (یک رشتهٔ تصادفی طولانی) و در صورت داشتن Postgres، `DATABASE_URL`. (اختیاری: `OWNER_TG_ID`، `DEFAULT_GROUP_CHAT_ID`.)
3. اولین Build/Deploy را اجرا کن. آدرس Worker چیزی شبیه `https://cyber-arena.<your-subdomain>.workers.dev` است (چند دقیقهٔ اول ممکن است کانتینر در حال provision باشد).
4. در `wrangler.jsonc` مقدار `WEB_BASE_URL` را با همان آدرس جایگزین کن و commit کن تا Build بعدی انجام شود؛ سپس یک بار `https://cyber-arena.<your-subdomain>.workers.dev/health` را باز کن تا کانتینر بیدار شود. حالا در تلگرام `/panel` بزن؛ لینک پنل با همین دامنه ساخته می‌شود.

**روش B — یک‌کلیکی از PC (`deploy_to_cloudflare.bat`)**
- نیاز به **Node.js 20+** و **Docker Desktop روشن** دارد (Wrangler image را روی PC می‌سازد).
- روی `deploy_to_cloudflare.bat` دوبار کلیک کن: لاگین Cloudflare (باز شدن مرورگر)، خواندن `BOT_TOKEN` / `WEB_SECRET` / `DATABASE_URL` از `.env` و ثبت آن‌ها به‌عنوان Secret (بدون چاپ مقدار)، اولین deploy، نوشتن خودکار `WEB_BASE_URL` در `wrangler.jsonc` و deploy نهایی.
- اگر Docker نداری از روش A استفاده کن.

**نکته‌ها**
- Cron Trigger (`* * * * *`) هر دقیقه `/health` را از داخل Worker صدا می‌زند؛ اگر کانتینر کرش کند دوباره راه می‌افتد و از خواب‌رفتن آن جلوگیری می‌شود.
- کانتینر با کاربر غیر root اجرا می‌شود و فقط `app/` و `requirements.txt` وارد image می‌شوند؛ `.env` و دیتابیس محلی با `.dockerignore` حذف می‌شوند.
- لاگ‌ها: داشبورد → Workers & Pages → cyber-arena → Logs (یا `npx wrangler tail`).
- پیام «BOT_TOKEN secret is not set» از Worker یعنی هنوز Secret را در داشبورد/CLI ثبت نکرده‌ای.
- برای دامنهٔ اختصاصی، در داشبورد Workers → Settings → Domains & Routes دامنه را اضافه کن و `WEB_BASE_URL` را به همان تغییر بده.
- با هر push به `main` در روش A به‌طور خودکار deploy جدید انجام می‌شود.

### دیباگ و عیب‌یابی
- **`doctor.bat`** را دوبار کلیک کن: نسخه پایتون، نصب پکیج‌ها، اعتبار توکن (بدون نمایش کامل توکن)، پاسخ `api.telegram.org/getMe`، وضعیت پورت 8000، تونل کلودفلر و جدول‌های دیتابیس را بررسی و در `doctor_report.txt` ذخیره می‌کند.
- برای فعال‌سازی `/debug` در تلگرام، `OWNER_TG_ID=` را در `.env` با آیدی عددی خودت پر کن؛ سپس `/debug` وضعیت بات، تونل، دسترسی ادمین گروه (`can_restrict_members`) و آمار دیتابیس را نشان می‌دهد (توکن هرگز نمایش داده نمی‌شود).
- نشانه «Another bot instance is polling» یعنی همان توکن در پنجره دیگری در حال اجراست؛ پنجره قبلی را ببند یا از `@BotFather` `/revoke` بگیر و توکن جدید را در `.bat` و `.env` بگذار.
- در گروه می‌توانی به‌جای `@username` از **آیدی عددی** یا **ریپلای روی پیام هدف** هم در `/hack`، `/scan`، `/block` و `/send` استفاده کنی.

### دستی
```bash
pip install -r requirements.txt
copy .env.example .env
# BOT_TOKEN, WEB_SECRET, WEB_BASE_URL را تنظیم کنید
python -m app.main
```

ربات باید **مدیر گروه** با دسترسی `can_restrict_members` باشد تا محدودیت ۲۰ دقیقه‌ای اعمال شود.
برای دیتابیس‌های قدیمی، `on_startup` به‌صورت idempotent جدول `user_servers` و ستون‌های `active_server_code` / `server_code` را اضافه می‌کند.

تست قوانین بازی:
```bash
python -m pytest -q
```

---

## 7. مسیرهای بهبود Production
- مهاجرت‌های Alembic به‌جای `create_all`
- Redis برای rate-limit و anti-cheat
- لاگ‌گیری ساختاریافته و متریک
- جدا کردن فرآیند Bot / Web / Scheduler با قفل توزیع‌شده
- تست‌های یکپارچه و سخت‌سازی امنیتی (بررسی Origin/CSRF، محدودیت تلاش ورود، اعتبارسنجی کامل ورودی‌ها)
