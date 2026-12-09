import asyncio
import os
from aiohttp import web
from aiogram import Bot, Dispatcher, types
from aiogram.filters import CommandStart
from openai import AsyncOpenAI

BOT_TOKEN = "9289159560:AAFzknQD97GLhCGYBzRbZHhX43aCNZQpPFU"
API_KEY = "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"

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()
client = AsyncOpenAI(
    api_key=API_KEY,
    base_url="https://openrouter.ai/api/v1",
)

SYSTEM_PROMPT = "Ты полезный ИИ-помощник НейроКент в Telegram. Отвечай кратко и по делу."
FREE_LIMIT = 5
user_requests = {}


@dp.message(CommandStart())
async def cmd_start(message: types.Message):
    left = max(0, FREE_LIMIT - user_requests.get(message.from_user.id, 0))
    await message.answer(
        f"Привет! Я НейроКент. Напиши любой вопрос — я отвечу.\n"
        f"Осталось бесплатных запросов: {left}"
    )


@dp.message()
async def handle_message(message: types.Message):
    if not message.text:
        return

    user_id = message.from_user.id
    used = user_requests.get(user_id, 0)

    if used >= FREE_LIMIT:
        await message.answer("Бесплатные запросы закончились.")
        return

    await bot.send_chat_action(chat_id=message.chat.id, action="typing")

    try:
        response = await client.chat.completions.create(
            model="openrouter/free",
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": message.text},
            ],
            max_tokens=800,
        )
        user_requests[user_id] = used + 1
        await message.answer(response.choices[0].message.content)
    except Exception as e:
        await message.answer("Ошибка при обращении к нейросети. Попробуй ещё раз чуть позже.")
        print(f"Ошибка: {e}")


# Мини-сервер для Render и UptimeRobot (анти-сон)
async def handle_ping(request):
    return web.Response(text="Bot is running 24/7!")


async def start_web_server():
    app = web.Application()
    app.router.add_get("/", handle_ping)
    runner = web.AppRunner(app)
    await runner.setup()
    port = int(os.environ.get("PORT", 10000))
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()


async def main():
    await start_web_server()
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
