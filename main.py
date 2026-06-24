import asyncio
import logging
import os
from dotenv import load_dotenv
import google.generativeai as genai
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters.command import Command
from aiogram.fsm.state import StatesGroup, State
from aiogram.fsm.context import FSMContext

from database import init_db, add_user, add_appointment
from keyboards import get_main_menu

logging.basicConfig(level=logging.INFO)

load_dotenv()
API_TOKEN = os.getenv("API_TOKEN")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
ADMIN_ID = int(os.getenv("ADMIN_ID"))

# 3. Ініціалізація Telegram-бота
bot = Bot(token=API_TOKEN)
dp = Dispatcher()

# 4. ГЛОБАЛЬНА ініціалізація AI (саме тут має бути ai_model!)
genai.configure(api_key=GEMINI_API_KEY)
ai_model = genai.GenerativeModel('gemini-2.5-flash')

# 5. Класи станів
class BookingState(StatesGroup):
    choosing_service = State()
    entering_car = State()
    choosing_date = State()
    entering_phone = State()

class AIState(StatesGroup):
    waiting_for_question = State()

@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    add_user(message.from_user.id, message.from_user.full_name)
    
    # Додаємо клавіатуру до повідомлення через параметр reply_markup
    await message.answer(
        f"Привіт, {message.from_user.first_name}! Я віртуальний менеджер СТО.\n"
        "Обери потрібну дію в меню нижче 👇",
        reply_markup=get_main_menu()
    )

# 2. Обробник натискання на кнопку "Записатися на СТО"
@dp.callback_query(F.data == "book_appointment")
async def start_booking(callback: types.CallbackQuery, state: FSMContext):
    # Прибираємо "годинник" завантаження на кнопці в Telegram
    await callback.answer() 
    
    # Переводимо користувача в стан вибору послуги
    await state.set_state(BookingState.choosing_service)
    
    await callback.message.answer(
        "🛠 Чудово! Давай оформимо запис.\n\n"
        "Напиши коротко, яка послуга тебе цікавить? (Наприклад: Заміна мастила, Діагностика ходової, тощо)"
    )
@dp.message(BookingState.choosing_service)
async def process_service(message: types.Message, state: FSMContext):
    # Зберігаємо введену послугу в тимчасову пам'ять
    await state.update_data(service=message.text)
    
    # Перемикаємо на наступний стан
    await state.set_state(BookingState.entering_car)
    await message.answer("Зрозумів. Напиши марку, модель та рік випуску авто (наприклад: VW Tiguan або Audi Q5):")

# 4. Обробник стану: Введення авто
@dp.message(BookingState.entering_car)
async def process_car(message: types.Message, state: FSMContext):
    await state.update_data(car_info=message.text)
    
    await state.set_state(BookingState.choosing_date)
    await message.answer("Прийнято. На яку дату та час хочеш записатися? (наприклад: 25 червня о 14:00)")

# 5. Обробник стану: Вибір дати
@dp.message(BookingState.choosing_date)
async def process_date(message: types.Message, state: FSMContext):
    await state.update_data(date_time=message.text)
    
    await state.set_state(BookingState.entering_phone)
    await message.answer("Залишився останній крок! Напиши свій контактний номер телефону:")

async def set_default_commands(bot: Bot):
    commands = [
        types.BotCommand(command="start", description="Головне меню / Перезапуск")
    ]
    await bot.set_my_commands(commands)
# 6. Обробник стану: Введення телефону (Фінал)
@dp.message(BookingState.entering_phone)
async def process_phone(message: types.Message, state: FSMContext):
    # Витягуємо всі накопичені дані з тимчасової пам'яті
    user_data = await state.get_data()
    service = user_data['service']
    car_info = user_data['car_info']
    date_time = user_data['date_time']
    phone = message.text

    # Зберігаємо запис у нашу базу SQLite
    add_appointment(message.from_user.id, service, car_info, date_time)

    # Очищаємо стан, бо діалог завершено
    await state.clear()
    
    # 1. Відправляємо підтвердження самому клієнту
    await message.answer(
        f"✅ Запис успішно створено!\n\n"
        f"🚗 Авто: {car_info}\n"
        f"🛠 Послуга: {service}\n"
        f"📅 Час: {date_time}\n\n"
        f"Ми зателефонуємо на номер {phone} для підтвердження."
    )

    # 2. Відправляємо сповіщення АДМІНІСТРАТОРУ (тобто тобі)
    # Формуємо текст з username, щоб адміну було зручно перейти в профіль клієнта
    username = f"@{message.from_user.username}" if message.from_user.username else "Прихований"
    
    admin_text = (
        f"🚨 <b>НОВИЙ ЗАПИС НА СТО!</b> 🚨\n\n"
        f"👤 <b>Клієнт:</b> {message.from_user.full_name} ({username})\n"
        f"📞 <b>Телефон:</b> {phone}\n"
        f"🚗 <b>Авто:</b> {car_info}\n"
        f"🛠 <b>Послуга:</b> {service}\n"
        f"📅 <b>Час:</b> {date_time}"
    )
    
    try:
        # Відправляємо повідомлення на твій ADMIN_ID з підтримкою HTML-тегів (для жирного шрифту)
        await bot.send_message(chat_id=ADMIN_ID, text=admin_text, parse_mode="HTML")
    except Exception as e:
        logging.error(f"Не вдалося відправити сповіщення адміну: {e}")
    # Обробник натискання на кнопку "Задати питання"
@dp.callback_query(F.data == "ask_ai")
async def ask_ai_start(callback: types.CallbackQuery, state: FSMContext):
    await callback.answer()
    
    # Переводимо користувача в режим спілкування з AI
    await state.set_state(AIState.waiting_for_question)
    
    await callback.message.answer(
        "🤖 Я уважно слухаю! Опиши проблему з авто своїми словами "
        "або задай будь-яке питання щодо ремонту."
    )

# Обробник самого текстового запиту до AI
@dp.message(AIState.waiting_for_question)
async def process_ai_question(message: types.Message, state: FSMContext):
    # Відправляємо тимчасове повідомлення
    processing_msg = await message.answer("⏳ Аналізую запит, зачекай хвилинку...")
    
    try:
        # Формуємо промпт
        prompt = (
            "Ти — професійний автомеханік та ввічливий менеджер СТО. "
            "Клієнт ставить тобі питання. Відповідай коротко, професійно "
            "та українською мовою. Не пропонуй записатися на СТО, просто відповідай на питання. "
            "Щоб вийти з режиму діалогу, клієнт може натиснути /start. "
            f"Питання клієнта: {message.text}"
        )
        
        # ВИКОРИСТОВУЄМО НОВУ ЗМІННУ ai_model
        response = await ai_model.generate_content_async(prompt)
        
        # Змінюємо тимчасове повідомлення на готову відповідь від AI.
        # Стан не скидаємо, щоб можна було продовжити діалог.
        await processing_msg.edit_text(response.text)
        
    except Exception as e:
        await processing_msg.edit_text("🔧 Вибач, мій 'мозок' зараз перевантажений. Спробуй трохи пізніше!")
        logging.error(f"Помилка AI: {e}")
        # У разі помилки виходимо зі стану AI та показуємо головне меню
        await state.clear()
        await message.answer("Чим ще можу допомогти?", reply_markup=get_main_menu())
async def main():
    init_db()
    await set_default_commands(bot)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())