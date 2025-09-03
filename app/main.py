import asyncio
import os

from aiogram import Bot, Dispatcher, types
from aiogram.filters import CommandStart, Text
from aiogram.utils.keyboard import ReplyKeyboardBuilder
from aiogram.webhook.fastapi import FastAPISetup
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse

# --- Конфигурация ---
BOT_TOKEN = os.environ.get("BOT_TOKEN")  # Получаем токен из переменной окружения
if not BOT_TOKEN:
    print("Ошибка: Не найден BOT_TOKEN в переменных окружения!")
    exit()

WEBHOOK_PATH = "/webhook"
WEBHOOK_URL = "https://your-render-app.onrender.com" + WEBHOOK_PATH  # Замените!

# --- Инициализация ---
bot = Bot(token=BOT_TOKEN, parse_mode="HTML") # Добавил parse_mode для форматирования текста
dp = Dispatcher()
app = FastAPI()
fastapi = FastAPISetup(dp, bot)
fastapi.attach_router(app, webhook_path=WEBHOOK_PATH)

# --- База данных (Временная, для примера) ---
categories = {
    "1": {"name": "Кофе", "description": "Ароматный кофе на любой вкус"},
    "2": {"name": "Чай", "description": "Различные сорта чая"},
    "3": {"name": "Десерты", "description": "Сладкие угощения"}
}

products = {
    "1": {"category_id": "1", "name": "Эспрессо", "price": 150, "description": "Крепкий черный кофе"},
    "2": {"category_id": "1", "name": "Капучино", "price": 180, "description": "Кофе с молочной пенкой"},
    "3": {"category_id": "2", "name": "Черный чай", "price": 100, "description": "Классический чай"},
    "4": {"category_id": "2", "name": "Зеленый чай", "price": 120, "description": "Освежающий чай"},
    "5": {"category_id": "3", "name": "Тирамису", "price": 250, "description": "Итальянский десерт"},
    "6": {"category_id": "3", "name": "Чизкейк", "price": 280, "description": "Нежный десерт"}
}

user_carts = {}  # {user_id: [product_id, ...]}

# --- Клавиатуры ---
def create_main_keyboard():
    kb = ReplyKeyboardBuilder()
    kb.button(text="🛒 Магазин")
    kb.button(text="🧺 Корзина")
    return kb.as_markup(resize_keyboard=True, one_time_keyboard=True)  # one_time_keyboard

def create_categories_keyboard():
    kb = ReplyKeyboardBuilder()
    for cat_id, category in categories.items():
        kb.button(text=f"➡️ {category['name']}")
    kb.button(text="🔙 Назад")
    kb.adjust(2)
    return kb.as_markup(resize_keyboard=True, one_time_keyboard=True)

def create_products_keyboard(category_id):
    kb = ReplyKeyboardBuilder()
    for prod_id, product in products.items():
        if product["category_id"] == category_id:
            kb.button(text=f"➕ {product['name']} ({product['price']} руб.)")
    kb.button(text="🔙 Назад")
    kb.adjust(1)
    return kb.as_markup(resize_keyboard=True, one_time_keyboard=True)

# --- Хендлеры ---
@dp.message(CommandStart())
async def cmd_start(message: types.Message):
    await message.answer(
        "Добро пожаловать в наш магазин! 👋",
        reply_markup=create_main_keyboard()
    )

@dp.message(Text(text="🛒 Магазин"))
async def shop_handler(message: types.Message):
    await message.answer(
        "Выберите категорию:",
        reply_markup=create_categories_keyboard()
    )

@dp.message(Text(text="🧺 Корзина"))
async def cart_handler(message: types.Message):
    user_id = message.from_user.id
    if user_id not in user_carts or not user_carts[user_id]:
        await message.answer("Ваша корзина пуста.")
    else:
        cart_items = user_carts[user_id]
        total_price = 0
        cart_text = "<b>Ваша корзина:</b>\n"
        for item_id in cart_items:
            product = products[item_id]
            cart_text += f"- {product['name']} ({product['price']} руб.)\n"
            total_price += product['price']
        cart_text += f"\n<b>Итого:</b> {total_price} руб."
        await message.answer(cart_text, parse_mode="HTML")  # Отправляем с HTML разметкой

@dp.message(Text(startswith="➡️ "))
async def category_handler(message: types.Message):
    category_name = message.text[3:]
    category_id = next((k for k, v in categories.items() if v['name'] == category_name), None) # Более эффективно
    if category_id:
        await message.answer(
            f"Товары в категории '{category_name}':",
            reply_markup=create_products_keyboard(category_id)
        )
    else:
        await message.answer("Категория не найдена.")

@dp.message(Text(startswith="➕ "))
async def add_to_cart_handler(message: types.Message):
    product_name = message.text[2:].split(" (")[0] #Извлекаем имя товара из текста кнопки
    product_id = next((k for k, v in products.items() if v['name'] == product_name), None)
    if product_id:
        user_id = message.from_user.id
        if user_id not in user_carts:
            user_carts[user_id] = []
        user_carts[user_id].append(product_id)
        await message.answer(f"Товар '{product_name}' добавлен в корзину.")
    else:
        await message.answer("Товар не найден.")

@dp.message(Text(text="🔙 Назад"))
async def back_handler(message: types.Message):
    await message.answer("Вы вернулись назад.", reply_markup=create_main_keyboard())

# --- Webhook ---
@app.on_event("startup")
async def on_startup():
    webhook_url = WEBHOOK_URL
    webhook_info = await bot.get_webhook_info()
    if webhook_info.url != webhook_url:
        await bot.set_webhook(url=webhook_url)

# --- Запуск ---
async def main():
    # FastAPI запускается через Uvicorn, поэтому здесь ничего запускать не нужно
    pass
    # Убрал dp.start_polling(bot)

if __name__ == "__main__":
    import uvicorn
    asyncio.run(main()) # Запускаем асинхронную функцию main
    uvicorn.run(app, host="0.0.0.0", port=8080)
