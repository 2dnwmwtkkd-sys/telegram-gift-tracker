
import os
import json
import urllib.request
from pathlib import Path

TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]

BASE = f"https://api.telegram.org/bot{TOKEN}"
STATE_FILE = Path("data/gifts.json")


def api(method, payload=None):
    request = urllib.request.Request(
        f"{BASE}/{method}",
        data=json.dumps(payload or {}).encode(),
        headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        result = json.loads(response.read())

    if not result.get("ok"):
        raise RuntimeError(f"Telegram API error: {result}")

    return result["result"]


def notify(message):
    api("sendMessage", {
        "chat_id": CHAT_ID,
        "text": message
    })


def main():
    result = api("getAvailableGifts")
    gifts = result.get("gifts", [])

    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)

    if STATE_FILE.exists():
        old_data = json.loads(STATE_FILE.read_text())
        old_ids = set(old_data.get("ids", []))
        first_run = False
    else:
        old_ids = set()
        first_run = True

    current_ids = {str(gift["id"]) for gift in gifts}

    if first_run:
        notify(
            "🎁 Gift Tracker запущен!\n"
            f"Получено подарков в каталоге: {len(gifts)}\n"
            "Начинаю отслеживание новых появлений."
        )
    else:
        new_gifts = [
            gift for gift in gifts
            if str(gift["id"]) not in old_ids
        ]

        for gift in new_gifts:
            sticker = gift.get("sticker", {})
            emoji = sticker.get("emoji", "🎁")
            stars = gift.get("star_count", "?")

            notify(
                f"🆕 Новый подарок!\n\n"
                f"{emoji} ID: {gift['id']}\n"
                f"⭐ Цена: {stars} Stars"
            )

    STATE_FILE.write_text(json.dumps({
        "ids": sorted(current_ids)
    }, ensure_ascii=False, indent=2))

    print(f"Проверка завершена. Подарков: {len(gifts)}")


if __name__ == "__main__":
    main()
