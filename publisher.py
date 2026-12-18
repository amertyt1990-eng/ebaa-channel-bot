
import os
import json
import asyncio
from pathlib import Path
from datetime import datetime, timezone, timedelta

import httpx
from telegram import Bot
from telegram.request import HTTPXRequest
from telegram.error import NetworkError

TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
CHANNEL = "@Ebaa_q"

BASE_DIR = Path(__file__).resolve().parent
POSTS_FILE = BASE_DIR / "posts.json"
POSTED_FILE = BASE_DIR / "posted.json"


def test_connection():
    try:
        response = httpx.get(
            "https://api.telegram.org",
            timeout=30
        )
        print("Telegram connection status:", response.status_code)
    except Exception as error:
        print("Telegram connection failed:", repr(error))


async def main():

    with open(POSTS_FILE, "r", encoding="utf-8") as file:
        posts = json.load(file)

    if not posts:
        raise ValueError("ملف المنشورات فارغ!")

    for index, post in enumerate(posts):
        if not isinstance(post, dict) or not post.get("text") or not post.get("category"):
            raise ValueError(f"بيانات المنشور رقم {index + 1} غير مكتملة!")

    now = datetime.now(timezone.utc) + timedelta(hours=3)

    slot = (now.hour - 3) // 2
    slot = max(0, min(slot, 9))

    # اختيار المنشورات من كامل الملف، وليس أول 70 منشوراً فقط
    post_index = (
        now.date().toordinal() * 10 + slot
    ) % len(posts)

    if POSTED_FILE.exists():
        with open(POSTED_FILE, "r", encoding="utf-8") as file:
            posted_data = json.load(file)
    else:
        posted_data = {"posted": []}

    post_key = f"{now.date().isoformat()}-{slot}"

    if post_key in posted_data["posted"]:
        print("تم نشر منشور هذا الموعد مسبقاً.")
        return

    post = posts[post_index]

    test_connection()

    for attempt in range(1, 4):
        try:
            request = HTTPXRequest(
                connection_pool_size=8,
                connect_timeout=30,
                read_timeout=60,
                write_timeout=60,
                pool_timeout=30
            )

            async with Bot(TOKEN, request=request) as bot:
                message = await bot.send_message(
                    chat_id=CHANNEL,
                    text=post["text"],
                    connect_timeout=30,
                    read_timeout=60,
                    write_timeout=60,
                    pool_timeout=30
                )

            posted_data["posted"].append(post_key)

            with open(POSTED_FILE, "w", encoding="utf-8") as file:
                json.dump(
                    posted_data,
                    file,
                    ensure_ascii=False,
                    indent=2
                )

            print("تم النشر بنجاح!")
            print("التصنيف:", post["category"])
            print("رقم المنشور:", post_index + 1)
            print("إجمالي المنشورات:", len(posts))
            print("Message ID:", message.message_id)
            return

        except NetworkError as error:
            print(f"فشلت المحاولة {attempt}: {error}")

            if attempt == 3:
                raise

            await asyncio.sleep(10 * attempt)


if __name__ == "__main__":
    asyncio.run(main())
