"""Telegram bot: forward it a message and it replies with the verdict.

1. Create a bot with @BotFather in Telegram and copy its token.
2. Set TELEGRAM_BOT_TOKEN, then run: python -m app.telegram_bot
"""
import logging
import time
from collections import OrderedDict

import httpx

from .config import get_settings
from .db import SessionLocal, session_scope
from .models import TelegramSubscriber
from .queue import broker
from .security import one_way
from .service import check, submit_report

log = logging.getLogger("scamtrace.telegram")
WELCOME = ("Forward me any SMS or WhatsApp message you are not sure about. I will tell you if it looks like a scam.\n"
           "जिस संदेश पर शक हो, मुझे भेजें। मैं बताऊंगा कि वह ठगी लगता है या नहीं।\n\n"
           "/alerts  get a warning when a new scam spreads\n/stop  end the warnings\n\nI do not save messages you check.")
HEAD = {"high": "🔴 Looks like a scam / यह ठगी लगती है", "suspicious": "🟠 Be careful / सावधान रहें", "low": "⚪ No known warning signs / कोई ज्ञात खतरे का संकेत नहीं"}


def verdict_text(result) -> str:
    lines = [HEAD[result.verdict]]
    if result.category_name:
        lines.append(f"{result.category_name['en']} / {result.category_name['hi']}")
    for reason in [r for r in result.reasons if r.id != "model"][:3] if result.verdict != "low" else []:
        lines += ["", f"• {reason.title['en']}. {reason.why['en']}", reason.why["hi"]]
    if result.caution:
        lines += ["", f"⚠️ {result.caution['en']}", result.caution["hi"]]
    lines += ["", *result.advice["en"][:3], "", *result.advice["hi"][:3]]
    return "\n".join(lines)


class Bot:
    def __init__(self, token: str) -> None:
        self.api = httpx.Client(base_url=f"https://api.telegram.org/bot{token}/", timeout=40)
        self.waiting: OrderedDict[str, tuple[float, str]] = OrderedDict()   # kept in memory for 1 hour, only for the Report button

    def call(self, method: str, **body) -> dict:
        response = self.api.post(method, json=body)
        response.raise_for_status()
        return response.json()["result"]

    def remember(self, key: str, message: str) -> None:
        self.waiting[key] = (time.time(), message)
        while self.waiting and (len(self.waiting) > 5000 or next(iter(self.waiting.values()))[0] < time.time() - 3600):
            self.waiting.popitem(last=False)

    def handle(self, update: dict) -> None:
        if button := update.get("callback_query"):
            return self.report(button)
        message = update.get("message") or {}
        chat, content = message.get("chat", {}).get("id"), (message.get("text") or message.get("caption") or "").strip()
        if not chat:
            return None
        if content.split("@")[0] in ("/start", "/help"):
            self.call("sendMessage", chat_id=chat, text=WELCOME)
        elif content.startswith("/alerts"):
            with session_scope() as db:
                db.merge(TelegramSubscriber(chat_id=chat))
            self.call("sendMessage", chat_id=chat, text="Done. I will warn you when a new scam spreads. / नई ठगी फैलने पर मैं आपको बताऊंगा।")
        elif content.startswith("/stop"):
            with session_scope() as db:
                if found := db.get(TelegramSubscriber, chat):
                    db.delete(found)
            self.call("sendMessage", chat_id=chat, text="Alerts are off. / अलर्ट बंद कर दिए गए।")
        elif len(content) < 3:
            self.call("sendMessage", chat_id=chat, text="Please send the words of the message. I cannot read pictures yet. / कृपया संदेश के शब्द भेजें। मैं अभी तस्वीर नहीं पढ़ सकता।")
        elif not broker().allow(f"telegram:{chat}", 20, 60):
            self.call("sendMessage", chat_id=chat, text="Please wait a minute and try again. / कृपया एक मिनट बाद फिर कोशिश करें।")
        else:
            with SessionLocal() as db:
                result, _ = check(db, content[:4000], "telegram")
            key = f"{chat}:{message['message_id']}"
            extra = {}
            if result.verdict != "low":
                self.remember(key, content[:4000])
                extra = {"reply_markup": {"inline_keyboard": [[{"text": "Report to warn others / रिपोर्ट करें", "callback_data": f"report:{key}"}]]}}
            self.call("sendMessage", chat_id=chat, text=verdict_text(result), reply_parameters={"message_id": message["message_id"]}, **extra)
        return None

    def report(self, button: dict) -> None:
        saved = self.waiting.pop(button.get("data", "").removeprefix("report:"), None)
        if saved:
            with SessionLocal() as db:
                submit_report(db, saved[1], "telegram", one_way("reporter", f"telegram:{button['from']['id']}"))
        self.call("answerCallbackQuery", callback_query_id=button["id"], show_alert=True,
                  text="Thank you. Your report helps warn others. / धन्यवाद, आपकी रिपोर्ट से दूसरों को मदद मिलेगी।" if saved else "Already reported, or too old. Please send the message again.")

    def run(self) -> None:
        offset = 0
        while True:
            try:
                for update in self.call("getUpdates", offset=offset, timeout=30, allowed_updates=["message", "callback_query"]):
                    offset = update["update_id"] + 1
                    try:
                        self.handle(update)
                    except Exception:
                        log.exception("could not answer one message")
            except httpx.HTTPError as error:
                log.warning("Telegram is not reachable (%s), trying again", type(error).__name__)
                time.sleep(5)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)   # its messages would include the bot token
    bot_token = get_settings().telegram_bot_token
    if not bot_token:
        raise SystemExit("Set TELEGRAM_BOT_TOKEN first. Create a bot with @BotFather in Telegram to get one.")
    log.info("bot started")
    Bot(bot_token).run()
