# ربات دستیار من (mrmp-telegram-assistant)

این یک ربات تلگرام شخصی است که با استفاده از مدل‌های زبانی هوش مصنوعی (از طریق یک API محلی) به سوالات شما پاسخ می‌دهد.

**راهنمای کامل فارسی، روی کامپیوتر و روی سرور، با ربات و خبرنامهٔ صبحگاهی n8n: [GUIDE-FA.md](GUIDE-FA.md)**

### نحوه نصب
1. پایتون ۳.۱۰ یا بالاتر را نصب داشته باشید.
2. مخزن را دانلود کنید.
3. فایل `.env.example` را به `.env` تغییر نام دهید و مقادیر زیر را در آن تنظیم کنید:
   - `TELEGRAM_BOT_TOKEN`: توکن ربات از @BotFather
   - `ALLOWED_USER_IDS`: آیدی عددی تلگرام خود (از @userinfobot)
   - `OPENAI_API_KEY`: اگر نیاز است (برای APIهای محلی معمولاً اختیاری است)
   - `OPENAI_BASE_URL`: آدرس API محلی (پیش‌فرض `http://127.0.0.1:31415/v1`)
   - `DEFAULT_MODEL`: حالت پیش‌فرض (پیش‌فرض `auto`)
   - اختیاری: `MODEL_FAST`، `MODEL_SMART`، `MODEL_FUSION`، `MODEL_AUTO` اگر نام مدل‌ها در API شما با `auto:fast`، `auto:smart`، `fusion` و `auto` فرق دارد
4. فایل `start.bat` را اجرا کنید.

### دستورها
| دستور | کار |
|---|---|
| `/start` یا `/help` | خوش‌آمد، راهنما و حالت فعلی |
| `/new` | پاک کردن حافظهٔ گفتگو |
| `/fast` | حالت سریع |
| `/smart` | حالت هوشمند |
| `/fusion` | حالت ترکیبی |
| `/auto` | حالت خودکار |
| `/img <متن>` | ساخت عکس از روی متن |
| `/search <متن>` | جستجو در وب و جواب کوتاه فارسی با لینک منبع |

### امکانات دیگر
- **پیام متنی:** جواب با حافظهٔ ۲۰ پیام آخر؛ زیر هر جواب نوشته می‌شود از کدام مدل آمده («🤖 جواب از: …»).
- **وویس و فایل صوتی:** به متن تبدیل می‌شود، متن نشان داده می‌شود و بعد به آن جواب داده می‌شود.
- **عکس:** عکس همراه کپشن (یا «این عکس رو توضیح بده.» اگر کپشن نداشت) به مدل داده می‌شود.
- فقط کاربرهای `ALLOWED_USER_IDS` می‌توانند از ربات استفاده کنند.

### اجرای تست‌ها
```
.venv\Scripts\python -m pytest
```
تست‌ها با یک کلاینت جعلی اجرا می‌شوند و به API یا تلگرام وصل نمی‌شوند.

### محدودیت‌ها
- این ربات فقط زمانی کار می‌کند که کامپیوتر شما روشن باشد.
- کیفیت و سرعت پاسخ‌دهی به سهمیه و مدل‌های API انتخابی شما بستگی دارد.
- این ربات صرفاً برای استفاده شخصی طراحی شده است.

---

# Mrmp Telegram Assistant

A personal Telegram bot that uses a local LLM API for chat, voice, and image tasks.

### Installation
1. Install Python 3.10+.
2. Rename `.env.example` to `.env` and configure your credentials
   (`TELEGRAM_BOT_TOKEN`, `ALLOWED_USER_IDS`, `OPENAI_BASE_URL`, `OPENAI_API_KEY`, `DEFAULT_MODEL`).
   Optionally set `MODEL_FAST`, `MODEL_SMART`, `MODEL_FUSION`, `MODEL_AUTO` if your API uses
   model names other than `auto:fast`, `auto:smart`, `fusion` and `auto`.
3. Run `start.bat`.

### Commands
| Command | Description |
|---|---|
| `/start`, `/help` | Welcome message, help and current mode |
| `/new` | Clear chat memory |
| `/fast` | Fast mode |
| `/smart` | Smart mode |
| `/fusion` | Fusion mode |
| `/auto` | Auto mode |
| `/img <prompt>` | Generate an image |
| `/search <query>` | Web search with a short Persian answer and source links |

### Features
- Text chat with memory of the last 20 messages; each reply shows which model answered.
- Voice messages and audio files are transcribed, the transcript is shown, then answered.
- Photos are sent to the model with their caption (or a default prompt).
- Restricted to allowed users.
- Personalized for private usage.

### Tests
```
.venv\Scripts\python -m pytest
```
Tests use a fake client and make no real API or Telegram calls.
