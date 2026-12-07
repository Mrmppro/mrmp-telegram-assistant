import os
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
ALLOWED_USERS = [int(i.strip()) for i in os.getenv("ALLOWED_USER_IDS", "").split(",") if i.strip()]
BASE_URL = os.getenv("OPENAI_BASE_URL")
API_KEY = os.getenv("OPENAI_API_KEY")
DEFAULT_MODEL = os.getenv("DEFAULT_MODEL", "auto")

WELCOME_MSG = "سلام! من دستیار شخصی شما هستم. آماده‌ام تا به سوالات شما پاسخ بدهم."
HELP_MSG = """دستورات ربات:
/start - شروع
/help - راهنما
/new - پاک کردن حافظه گفتگو
/fast - مدل سریع
/smart - مدل هوشمند
/fusion - مدل ترکیبی
/auto - مدل خودکار
/img <متن> - ساخت عکس
/search <متن> - جستجو در وب
"""
# حالت‌ها: نام دستور -> نام مدل در API (با متغیر محیطی قابل تغییر)
MODES = {
    "fast": os.getenv("MODEL_FAST", "auto:fast"),
    "smart": os.getenv("MODEL_SMART", "auto:smart"),
    "fusion": os.getenv("MODEL_FUSION", "fusion"),
    "auto": os.getenv("MODEL_AUTO", "auto"),
}
MODE_NAMES = {"fast": "سریع", "smart": "هوشمند", "fusion": "ترکیبی", "auto": "خودکار"}
MAX_HISTORY = 20

MODE_SET_MSG = "حالت عوض شد. الان روی حالت «{name}» ({mode}) هستی."
CURRENT_MODE_MSG = "حالت فعلی: «{name}» ({mode})"
HISTORY_CLEARED_MSG = "حافظهٔ گفتگو پاک شد. از اول شروع می‌کنیم."
TRANSCRIPT_MSG = "🎙 متن پیام صوتی:\n{text}"
EMPTY_TRANSCRIPT_MSG = "چیزی از این پیام صوتی متوجه نشدم."
DEFAULT_PHOTO_PROMPT = "این عکس رو توضیح بده."
IMG_USAGE_MSG = "بعد از /img توضیح عکس رو بنویس. مثال:\n/img یک گربه روی پشت‌بام در شب"
SEARCH_USAGE_MSG = "بعد از /search متن جستجو رو بنویس. مثال:\n/search قیمت طلا امروز"
ROUTE_LINE = "🤖 جواب از: {route}"
UNAUTHORIZED_MSG = "این ربات شخصیه."
API_ERROR_MSG = "الان هیچ مدل رایگانی جواب نداد، چند لحظه بعد دوباره امتحان کن."
SEARCH_ERROR_MSG = "سرویس جستجو در دسترس نیست."
