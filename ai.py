import base64
import json
import logging
from collections import defaultdict

import openai
import requests

import fa

logger = logging.getLogger(__name__)

# کلید خالی باعث خطای ساخت کلاینت می‌شود؛ برای API محلی یک مقدار ساختگی کافی است
client = openai.OpenAI(base_url=fa.BASE_URL, api_key=fa.API_KEY or "not-needed")
user_histories = defaultdict(list)
user_models = defaultdict(lambda: fa.DEFAULT_MODEL)


def get_model_name(user_id):
    return user_models[user_id]


def set_model(user_id, model):
    user_models[user_id] = model


def clear_history(user_id):
    user_histories[user_id] = []


def _trim_history(user_id):
    """فقط MAX_HISTORY پیام آخر را در خود user_histories نگه می‌دارد."""
    user_histories[user_id] = user_histories[user_id][-fa.MAX_HISTORY:]


def _complete(model, messages):
    """یک درخواست چت می‌فرستد و (جواب، مسیر) را برمی‌گرداند. خطاها را بالا می‌دهد."""
    response = client.chat.completions.with_raw_response.create(model=model, messages=messages)
    data = response.parse()
    reply = data.choices[0].message.content
    route = response.headers.get("X-Routed-Via") or model
    return reply, route


def chat_with_ai(user_id, message, image_data=None):
    model = user_models[user_id]

    content = [{"type": "text", "text": message}]
    if image_data:
        content.append({"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{image_data}"}})

    user_histories[user_id].append({"role": "user", "content": content})
    _trim_history(user_id)

    try:
        reply, route = _complete(model, user_histories[user_id])
    except Exception:
        logger.exception("AI chat error")
        # پیام بی‌جواب را از حافظه برمی‌داریم تا تاریخچه به‌هم نریزد
        if user_histories[user_id] and user_histories[user_id][-1]["content"] is content:
            user_histories[user_id].pop()
        return None, None

    if not reply:
        return None, None

    user_histories[user_id].append({"role": "assistant", "content": reply})
    _trim_history(user_id)
    return reply, route


def transcribe_audio(file_path):
    with open(file_path, "rb") as f:
        return client.audio.transcriptions.create(model="auto", file=f).text


def generate_image(prompt):
    """bytes تصویر (اگر b64_json برگشت) یا رشتهٔ url را برمی‌گرداند."""
    result = client.images.generate(model="auto", prompt=prompt, response_format="b64_json")
    item = result.data[0]
    if getattr(item, "b64_json", None):
        return base64.b64decode(item.b64_json)
    if getattr(item, "url", None):
        return item.url
    raise ValueError("Image API returned neither b64_json nor url")


def _api_v1_url():
    base = (fa.BASE_URL or "http://127.0.0.1:31415/v1").rstrip("/")
    return base if base.endswith("/v1") else base + "/v1"


def search_web(query):
    """نتیجهٔ خام /v1/search را برمی‌گرداند. در صورت خطا exception می‌دهد."""
    r = requests.post(
        f"{_api_v1_url()}/search",
        headers={"Authorization": f"Bearer {fa.API_KEY or ''}"},
        json={"query": query},
        timeout=30,
    )
    r.raise_for_status()
    return r.json()


def _format_search_results(results, limit=8):
    items = results
    if isinstance(results, dict):
        items = results.get("results") or results.get("data") or results.get("items")
    if not isinstance(items, list):
        return json.dumps(results, ensure_ascii=False)[:6000]

    lines = []
    for i, item in enumerate(items[:limit], 1):
        if not isinstance(item, dict):
            lines.append(f"{i}. {item}")
            continue
        title = item.get("title", "")
        url = item.get("url") or item.get("link", "")
        snippet = item.get("snippet") or item.get("content") or item.get("description", "")
        lines.append(f"{i}. {title}\n{url}\n{str(snippet)[:500]}")
    return "\n\n".join(lines)


def answer_from_search(user_id, query, results):
    """نتایج جستجو را به مدل می‌دهد تا جواب فارسی کوتاه با لینک منبع بنویسد."""
    model = user_models[user_id]
    messages = [
        {
            "role": "system",
            "content": (
                "تو یک دستیار فارسی‌زبان هستی. فقط بر اساس نتایج جستجوی داده‌شده جواب بده. "
                "جواب کوتاه و فارسی بنویس و در پایان، لینک منبع(ها)ی استفاده‌شده را بیاور. "
                "اگر نتایج برای جواب کافی نبود، صادقانه بگو."
            ),
        },
        {
            "role": "user",
            "content": f"سؤال: {query}\n\nنتایج جستجو:\n{_format_search_results(results)}",
        },
    ]
    return _complete(model, messages)
