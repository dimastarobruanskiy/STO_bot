import sqlite3

def init_db():
    # Підключаємося до файлу бази даних (якщо його немає, він створиться автоматично)
    conn = sqlite3.connect('sto_base.db')
    cursor = conn.cursor()

    # Створюємо таблицю користувачів
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            telegram_id INTEGER UNIQUE,
            full_name TEXT,
            phone TEXT
        )
    ''')

    # Створюємо таблицю для записів на СТО
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS appointments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            telegram_id INTEGER,
            service TEXT,
            car_info TEXT,
            date_time TEXT,
            FOREIGN KEY (telegram_id) REFERENCES users (telegram_id)
        )
    ''')

    # Зберігаємо зміни та закриваємо з'єднання
    conn.commit()
    conn.close()

# Зручна функція для додавання нового користувача
def add_user(telegram_id, full_name):
    conn = sqlite3.connect('sto_base.db')
    cursor = conn.cursor()
    # Використовуємо OR IGNORE, щоб не було помилки, якщо користувач вже є в базі
    cursor.execute('INSERT OR IGNORE INTO users (telegram_id, full_name) VALUES (?, ?)', (telegram_id, full_name))
    conn.commit()
    conn.close()

def add_appointment(telegram_id, service, car_info, date_time):
    conn = sqlite3.connect('sto_base.db')
    cursor = conn.cursor()
    # Записуємо дані у таблицю appointments
    cursor.execute('''
        INSERT INTO appointments (telegram_id, service, car_info, date_time) 
        VALUES (?, ?, ?, ?)
    ''', (telegram_id, service, car_info, date_time))
    conn.commit()
    conn.close()