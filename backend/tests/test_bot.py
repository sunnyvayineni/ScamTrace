from app.telegram_bot import Bot


def test_bot_answers_reports_and_subscribes(client, monkeypatch):
    sent = []
    bot = Bot("test")
    monkeypatch.setattr(bot, "call", lambda method, **body: sent.append((method, body)))
    bot.handle({"message": {"message_id": 5, "chat": {"id": 77}, "text": "You are under digital arrest, transfer money now"}})
    method, body = sent[-1]
    assert method == "sendMessage" and "Looks like a scam" in body["text"] and "डिजिटल अरेस्ट" in body["text"]
    data = body["reply_markup"]["inline_keyboard"][0][0]["callback_data"]
    assert len(data.encode()) <= 64         # Telegram's limit
    bot.handle({"callback_query": {"id": "1", "from": {"id": 77}, "data": data}})
    assert "Thank you" in sent[-1][1]["text"]
    bot.handle({"callback_query": {"id": "2", "from": {"id": 77}, "data": data}})
    assert "Already reported" in sent[-1][1]["text"]
    for command in ("/start", "/alerts", "/alerts", "/stop", "/stop"):
        bot.handle({"message": {"message_id": 6, "chat": {"id": 77}, "text": command}})
    bot.handle({"message": {"message_id": 7, "chat": {"id": 77}, "photo": []}})
    assert "cannot read pictures" in sent[-1][1]["text"]
