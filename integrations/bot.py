import os

import requests

from integrations.quality import report

API = f"https://api.telegram.org/bot{os.environ['TELEGRAM_BOT_TOKEN']}/"
CHAT_ID = int(os.environ["TELEGRAM_CHAT_ID"])


def call(method, **params):
    response = requests.post(API + method, data=params, timeout=70)
    response.raise_for_status()
    return response.json()["result"]


def main():
    offset = 0
    while True:
        for update in call("getUpdates", offset=offset, timeout=60):
            offset = update["update_id"] + 1
            if update.get("message", {}).get("chat", {}).get("id") == CHAT_ID:
                call("sendMessage", chat_id=CHAT_ID, text=report())


if __name__ == "__main__":
    main()
