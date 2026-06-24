from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

def get_main_menu():
    # Створюємо клавіатуру, де кожна кнопка — це окремий рядок (список у списку)
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📅 Записатися на СТО", callback_data="book_appointment")],
        [InlineKeyboardButton(text="❓ Задати питання помічнику", callback_data="ask_ai")],
        [InlineKeyboardButton(text="📋 Мої записи", callback_data="my_appointments")]
    ])
    return keyboard