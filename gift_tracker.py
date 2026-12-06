import os
import json
import urllib.request
from pathlib import Path

TOKEN = os.environ["8851190552:AAHnWhaDkO-moFpIE_gw_1ewiFbgIpkRyRg"]
CHAT_ID = str(os.environ["8969655998"])

BASE = f"https://api.telegram.org/bot{TOKEN}"
STATE_FILE = Path("data/gifts.json")
CONTROL_FILE = Path("data/control.json")
OFFSET_FILE = Path("data/telegram_offset.json")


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


def read_json(path, default):
    if path.exists():
        return json.loads(path.read_text())
    return default


def save_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2))


def process_commands(enabled):
    offset_data = read_json(OFFSET_FILE, {"offset": 0})
    offset = offset_data.get("offset", 0)

    updates = api("getUpdates", {
        "offset": offset,
        "timeout": 0,
        "allowed_updates": ["message"]
    })

    for update in updates:
        offset = update["update_id"] + 1
        message = update.get("message", {})
        chat = message.get("chat", {})

        if str(chat.get("id")) != CHAT_ID:
            continue

        command = message.get("text", "").split()[0].split("@")[0]

        if command == "/track_on":
            enabled = True
            notify("🟢 Отслеживание включено!")

        elif command == "/track_off":
            enabled = False
            notify("🔴 Отслеживание выключено.")

        elif command == "/status":
            status = "включено 🟢" if enabled else "выключено 🔴"
            notify(f"Сейчас отслеживание {status}.")

    save_json(OFFSET_FILE, {"offset": offset})
    return enabled


def main():
    CONTROL_FILE.parent.mkdir(parents=True, exist_ok=True)

    control = read_json(CONTROL_FILE, {"enabled": True})
    was_enabled = control.get("enabled", True)

    enabled = process_commands(was_enabled)

    save_json(CONTROL_FILE, {"enabled": enabled})

    if not enabled:
        print("Отслеживание выключено.")
        return

    result = api("getAvailableGifts")
    gifts = result.get("gifts", [])

    old_data = read_json(STATE_FILE, None)
    first_run = old_data is None
    old_ids = set(old_data.get("ids", [])) if old_data else set()

    current_ids = {str(gift["id"]) for gift in gifts}

    if first_run or not was_enabled:
        notify(
            "🎁 Gift Tracker активен!\n"
            f"Подарков в каталоге: {len(gifts)}\n"
            "Отслеживание новых появлений продолжается."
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

    save_json(STATE_FILE, {"ids": sorted(current_ids)})
    print(f"Проверка завершена. Подарков: {len(gifts)}")


if __name__ == "__main__":
    main()
