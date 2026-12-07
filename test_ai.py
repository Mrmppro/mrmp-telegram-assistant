"""تست‌ها بدون هیچ تماس واقعی با API یا تلگرام: client با یک کلاس جعلی عوض می‌شود."""
import asyncio
import copy
from types import SimpleNamespace

import pytest

import ai
import bot
import fa

ALLOWED_ID = 111
STRANGER_ID = 999


# ---------- کلاینت جعلی OpenAI ----------

class FakeRawResponse:
    def __init__(self, content, headers):
        self._content = content
        self.headers = headers

    def parse(self):
        message = SimpleNamespace(content=self._content)
        return SimpleNamespace(choices=[SimpleNamespace(message=message)])


class FakeCompletions:
    def __init__(self, reply="سلام از مدل جعلی", headers=None, error=None):
        self.reply = reply
        self.headers = {"X-Routed-Via": "fake-provider/fake-model"} if headers is None else headers
        self.error = error
        self.calls = []
        self.with_raw_response = self  # client.chat.completions.with_raw_response.create

    def create(self, **kwargs):
        self.calls.append(copy.deepcopy(kwargs))
        if self.error:
            raise self.error
        return FakeRawResponse(self.reply, self.headers)


class FakeClient:
    def __init__(self, **kwargs):
        self.chat = SimpleNamespace(completions=FakeCompletions(**kwargs))


# ---------- آپدیت جعلی تلگرام ----------

def make_update(user_id, text="سلام"):
    sent = []

    async def reply_text(msg, **kwargs):
        sent.append(msg)

    message = SimpleNamespace(text=text, caption=None, reply_text=reply_text)
    update = SimpleNamespace(
        effective_user=SimpleNamespace(id=user_id),
        effective_chat=SimpleNamespace(id=user_id),
        effective_message=message,
        message=message,
    )
    return update, sent


def make_context():
    async def send_chat_action(**kwargs):
        pass

    return SimpleNamespace(bot=SimpleNamespace(send_chat_action=send_chat_action), args=[])


@pytest.fixture
def fake_client(monkeypatch):
    client = FakeClient()
    monkeypatch.setattr(ai, "client", client)
    monkeypatch.setattr(fa, "ALLOWED_USERS", [ALLOWED_ID])
    monkeypatch.setattr(ai, "user_histories", ai.defaultdict(list))
    monkeypatch.setattr(ai, "user_models", ai.defaultdict(lambda: fa.DEFAULT_MODEL))
    return client


# ---------- تست‌ها ----------

def test_chat_returns_reply_and_route(fake_client):
    reply, route = ai.chat_with_ai(ALLOWED_ID, "سلام")

    assert reply == "سلام از مدل جعلی"
    assert route == "fake-provider/fake-model"
    call = fake_client.chat.completions.calls[0]
    assert call["model"] == fa.DEFAULT_MODEL
    assert call["messages"][-1]["content"][0]["text"] == "سلام"
    assert ai.user_histories[ALLOWED_ID][-1] == {"role": "assistant", "content": "سلام از مدل جعلی"}


def test_route_falls_back_to_model_without_header(fake_client):
    fake_client.chat.completions.headers = {}
    ai.set_model(ALLOWED_ID, fa.MODES["smart"])
    _, route = ai.chat_with_ai(ALLOWED_ID, "سلام")
    assert route == fa.MODES["smart"]


def test_bot_reply_has_route_line(fake_client):
    update, sent = make_update(ALLOWED_ID, "حالت چطوره؟")
    asyncio.run(bot.handle_message(update, make_context()))

    assert len(sent) == 1
    assert sent[0].startswith("سلام از مدل جعلی")
    assert "🤖 جواب از: fake-provider/fake-model" in sent[0]


def test_unauthorized_user_is_blocked(fake_client):
    update, sent = make_update(STRANGER_ID, "سلام")
    asyncio.run(bot.handle_message(update, make_context()))

    assert sent == [fa.UNAUTHORIZED_MSG]
    assert fake_client.chat.completions.calls == []  # هیچ درخواستی به مدل نرفت
    assert STRANGER_ID not in ai.user_histories


def test_unauthorized_user_cannot_change_mode_or_reset(fake_client):
    for handler in (bot.make_mode_handler("fast"), bot.new_chat, bot.start):
        update, sent = make_update(STRANGER_ID)
        asyncio.run(handler(update, make_context()))
        assert sent == [fa.UNAUTHORIZED_MSG]
    assert STRANGER_ID not in ai.user_models


def test_api_error_gives_persian_message(fake_client):
    fake_client.chat.completions.error = RuntimeError("boom")
    update, sent = make_update(ALLOWED_ID, "سلام")
    asyncio.run(bot.handle_message(update, make_context()))

    assert sent == [fa.API_ERROR_MSG]
    assert ai.user_histories[ALLOWED_ID] == []  # پیام بی‌جواب در حافظه نماند


def test_history_is_trimmed_in_place(fake_client):
    for i in range(30):
        ai.chat_with_ai(ALLOWED_ID, f"پیام {i}")

    assert len(ai.user_histories[ALLOWED_ID]) == fa.MAX_HISTORY
    sent_messages = fake_client.chat.completions.calls[-1]["messages"]
    assert len(sent_messages) <= fa.MAX_HISTORY


def test_mode_command_sets_model_and_reports_it(fake_client):
    update, sent = make_update(ALLOWED_ID)
    asyncio.run(bot.make_mode_handler("fusion")(update, make_context()))

    assert ai.get_model_name(ALLOWED_ID) == fa.MODES["fusion"]
    assert "ترکیبی" in sent[0]


def test_new_clears_history(fake_client):
    ai.chat_with_ai(ALLOWED_ID, "سلام")
    update, sent = make_update(ALLOWED_ID)
    asyncio.run(bot.new_chat(update, make_context()))

    assert ai.user_histories[ALLOWED_ID] == []
    assert sent == [fa.HISTORY_CLEARED_MSG]
