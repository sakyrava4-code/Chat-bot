import os
import sqlite3
import telebot
from telebot.types import (
    ReplyKeyboardMarkup, KeyboardButton,
    InlineKeyboardMarkup, InlineKeyboardButton,
    InputMediaPhoto
)

# =========================
# CONFIG
# =========================
TOKEN = os.getenv("BOT_TOKEN", "8664647089:AAGcCm9mrV0zA4eSRPHtuCibwLtpomd00Ck")

# Два админа: ты и сестра (ID из @userinfobot)
ADMIN_IDS = {659138798, 645150463}

bot = telebot.TeleBot(TOKEN)

# =========================
# DB (рядом с bot.py)
# =========================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "bot.db")

def db():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

conn = db()
cur = conn.cursor()

cur.execute("""
CREATE TABLE IF NOT EXISTS users (
  user_id INTEGER PRIMARY KEY,
  lang TEXT DEFAULT 'ru'
);
""")

cur.execute("""
CREATE TABLE IF NOT EXISTS access_codes (
  code TEXT PRIMARY KEY,
  product TEXT NOT NULL,            -- 'guide' or 'course'
  is_used INTEGER DEFAULT 0,
  bound_user_id INTEGER,
  approved INTEGER DEFAULT 0         -- 0 pending/denied, 1 approved
);
""")

cur.execute("""
CREATE TABLE IF NOT EXISTS pending_requests (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL,
  code TEXT NOT NULL,
  product TEXT NOT NULL,
  status TEXT DEFAULT 'pending'      -- pending/approved/denied
);
""")
conn.commit()

# =========================
# i18n
# =========================
T = {
    "ru": {
        "menu": "Выберите формат:",
        "guide": "Гайд",
        "course": "Курс",
        "enter_code": "Введите код-слово доступа:",
        "wait_approval": "Запрос отправлен. Ждём подтверждение от тренера 🙌",
        "denied": "Доступ отклонён. Если это ошибка — свяжитесь с тренером.",
        "approved": "Доступ подтверждён ✅ Открываю материалы…",
        "wrong_code": "Такого кода нет или он неверный.",
        "wrong_code_try_again": "Такого кода нет или он неверный. Попробуйте ещё раз — введите код-слово доступа:",
        "already_bound": "Этот код уже привязан к другому аккаунту.",
        "choose_lang": "Выберите язык / Wybierz język",
        "added": "Код добавлен",
        "format_addcode": "Формат: /addcode CODE guide|course",
        "no_rights": "Нет прав."
    },
    "pl": {
        "menu": "Wybierz формат:",
        "guide": "Poradnik",
        "course": "Kurs",
        "enter_code": "Wpisz kod dostępu:",
        "wait_approval": "Prośba wysłana. Czekamy na akceptację trenera 🙌",
        "denied": "Odmowa dostępu. Jeśli to błąd — skontaktuj się z trenerem.",
        "approved": "Dostęp zaakceptowany ✅ Otwieram materiały…",
        "wrong_code": "Nieprawidłowy kod.",
        "wrong_code_try_again": "Nieprawidłowy kod. Spróbuj jeszcze raz — wpisz kod dostępu:",
        "already_bound": "Ten kod jest już przypisany do innego konta.",
        "choose_lang": "Wybierz język / Выберите язык",
        "added": "Kod dodany",
        "format_addcode": "Format: /addcode CODE guide|course",
        "no_rights": "Brak uprawnień."
    }
}

# =========================
# state + helpers
# =========================
state = {}  # user_id -> {"stage": "...", "product": "guide/course"}

def get_lang(user_id: int) -> str:
    row = conn.execute("SELECT lang FROM users WHERE user_id=?", (user_id,)).fetchone()
    return row[0] if row else "ru"

def set_lang(user_id: int, lang: str):
    conn.execute(
        "INSERT INTO users(user_id, lang) VALUES(?, ?) "
        "ON CONFLICT(user_id) DO UPDATE SET lang=excluded.lang",
        (user_id, lang)
    )
    conn.commit()

def main_menu_markup(lang: str):
    kb = ReplyKeyboardMarkup(resize_keyboard=True)
    kb.add(KeyboardButton(T[lang]["guide"]), KeyboardButton(T[lang]["course"]))
    return kb

def lang_markup():
    kb = ReplyKeyboardMarkup(resize_keyboard=True)
    kb.add(KeyboardButton("Русский"), KeyboardButton("Polski"))
    return kb

# =========================
# materials (пока заглушки)
# =========================
MATERIALS = {
    "guide": {
        "text_ru": "📘 ГАЙД 📘",
        "text_pl": "📘 PORADNIK 📘",
        "cover_image_file_id": "AgACAgIAAxkBAAOOaaR_DqohGFL2rht0b5biINADNQoAAlwWaxsJvihJzenmZHfLpGoBAAMCAAN5AAM6BA",
        "video_file_ids": [
            "BAACAgIAAxkBAAIBD2m24-jCxWldaPAqD2vFmoIkqMXqAAJrmAACoBG4STgiTQ8PT-_yOgQ",
            "BAACAgIAAxkBAAIBEWm3IuDAMQq-nE9jRi3Ul05Sjz8kAALjmgACoBG4SWHlhS6mWjbuOgQ",
            "BAACAgIAAxkBAAIBEmm3IuDB4ozdDRy16XQUEFGkgXXKAALlmgACoBG4SZM6o180wpTiOgQ",
            "BAACAgIAAxkBAAIBFWm3JZgOHLubMaZny4rLJcUJCOBeAALpmgACoBG4SUalwMNZwlaIOgQ",
            "BAACAgIAAxkBAAIBF2m3JpVJOsZg3KdinZYekE5fqys8AALzmgACoBG4SS4lSMEiHZB8OgQ"
        ],
        "extra_image_file_ids": [
             "AgACAgIAAxkBAAIBc2nAZC-TAQRZ5RDCx1N446r6-evBAAK3F2sbBE0BSlSlWz90MLsOAQADAgADeQADOgQ",
    "AgACAgIAAxkBAAIBcmnAZC9kw-iQEpvYxoIua5r7t9dBAAK2F2sbBE0BSpefDs-IPlU-AQADAgADeQADOgQ",
    "AgACAgIAAxkBAAIBcWnAZC9Yg1QFLUb73r42c72zzUCeAAK1F2sbBE0BSntJF9tl5iSFAQADAgADeQADOgQ",
    "AgACAgIAAxkBAAIBcGnAZC9o6DbR7kdfndSF_EZT4xZdAAK0F2sbBE0BSsGY2juUAo0gAQADAgADeQADOgQ",
    "AgACAgIAAxkBAAIBb2nAZC8Yj92YzECMvSfbx_nuvG7vAAKzF2sbBE0BSq9DVGV3q32WAQADAgADeQADOgQ",
    "AgACAgIAAxkBAAIBbmnAZC-dX7yY4Gole3c68clrOIlGAAKyF2sbBE0BSmoClDFcbnWcAQADAgADeQADOgQ",
    "AgACAgIAAxkBAAIBbWnAZC-kzdtEwxyi_BR7lGbDwsbMAAKxF2sbBE0BSiKHrohSX-50AQADAgADeQADOgQ",
    "AgACAgIAAxkBAAIBbGnAZC-MEG-EQUmljDRiq9dHki8_AAKwF2sbBE0BSuH5ozjkdfZcAQADAgADeQADOgQ",
    "AgACAgIAAxkBAAIBa2nAZC8t1jBK3L19wu3I9BJRGAahAAKvF2sbBE0BSlCIB469tqueAQADAgADeQADOgQ"
        ],
         "gift_image_file_ids": [
        "AgACAgIAAxkBAAIB3WnAbWhWETf2YbZfvlqLZWfDBXGvAALjF2sbBE0BSuKs3KTxb5DZAQADAgADeQADOgQ",
        "AgACAgIAAxkBAAIB3GnAbWgcabLnpCQ4Bd4jNzPcp0oYAALiF2sbBE0BSsyonrqEX93nAQADAgADeQADOgQ",
        "AgACAgIAAxkBAAIB22nAbWirYx7DZx1tYK6QVuap84wKAALhF2sbBE0BSnCEKTrQuNonAQADAgADeQADOgQ",
        "AgACAgIAAxkBAAIB2mnAbWh-VSB4mwfgJEjACNlfCtLuAALgF2sbBE0BSvPPIfhLpYvaAQADAgADeQADOgQ",
        "AgACAgIAAxkBAAIB2WnAbWgHZxv9jqiRU-6khGx98JdSAALfF2sbBE0BSlCeVRlXE-8IAQADAgADeQADOgQ",
        "AgACAgIAAxkBAAIB2GnAbWiwdeZKm7DogYMpCqIo-PkaAALeF2sbBE0BSglT6a4_mTDQAQADAgADeQADOgQ",
        "AgACAgIAAxkBAAIB12nAbWhAkhbyQjv5bf8X92HAHfj-AALdF2sbBE0BSvMxiMYTLEU9AQADAgADeQADOgQ",
        "AgACAgIAAxkBAAIB1mnAbWg4LbpxZuSJ4lpytx6X2CYCAALcF2sbBE0BSvPliaqWJ3ZhAQADAgADeQADOgQ"
    ]
    },
    "course": {
        "text_ru": "🎓 КУРС 🎓 ",
        "text_pl": "🎓 KURS 🎓 ",
        "cover_image_file_id": "AgACAgIAAxkBAAOPaaR_DuPj8HxCInGyE8Vn_5EzIMEAAl0WaxsJvihJDLtruyw9YIcBAAMCAAN5AAM6BA",
        "video_file_ids": [],
        "extra_image_file_ids": []
    }
}
def send_materials(chat_id: int, lang: str, product: str):
    data = MATERIALS[product]

  # Обложка
    if data.get("cover_image_file_id"):
        bot.send_photo(chat_id, data["cover_image_file_id"], protect_content=True)

    # Текст
    bot.send_message(
        chat_id,
        data["text_ru"] if lang == "ru" else data["text_pl"],
        protect_content=True
    )

    # Видео
    if data.get("video_file_ids"):
        for video_id in data["video_file_ids"]:
            bot.send_video(chat_id, video_id, protect_content=True)

    # Доп. картинки
    if data.get("extra_image_file_ids"):
        for photo_id in data["extra_image_file_ids"]:
            bot.send_photo(chat_id, photo_id, protect_content=True) 
     # 🎁 Подарок — фото альбомом
    if data.get("gift_image_file_ids"):
        media = []
        for i, photo_id in enumerate(data["gift_image_file_ids"]):
            if i == 0:
                media.append(InputMediaPhoto(media=photo_id, caption="🎁 Подарок"))
            else:
                media.append(InputMediaPhoto(media=photo_id))
        bot.send_media_group(chat_id, media) 
# =========================
# admin notify
# =========================
def notify_admin_request(user, code: str, product: str):
    username = f"@{user.username}" if user.username else "(no username)"
    text = (
        "🔐 Запрос доступа\n"
        f"• Пользователь: {user.first_name} {user.last_name or ''}\n"
        f"• Username: {username}\n"
        f"• user_id: {user.id}\n"
        f"• Продукт: {product}\n"
        f"• Код: {code}\n\n"
        "Разрешить?"
    )
    ikb = InlineKeyboardMarkup()
    ikb.add(
        InlineKeyboardButton("✅ Разрешить", callback_data=f"approve|{user.id}|{code}|{product}"),
        InlineKeyboardButton("❌ Запретить", callback_data=f"deny|{user.id}|{code}|{product}")
    )
    for admin_id in ADMIN_IDS:
        bot.send_message(admin_id, text, reply_markup=ikb)

# =========================
# handlers (ВАЖНО: addcode ДО all_text)
# =========================
@bot.message_handler(commands=["start"])
def start(m):
    bot.send_message(m.chat.id, T[get_lang(m.from_user.id)]["choose_lang"], reply_markup=lang_markup())
    state[m.from_user.id] = {"stage": "choose_lang"}

@bot.message_handler(func=lambda m: m.text in ["Русский", "Polski"])
def choose_lang(m):
    lang = "ru" if m.text == "Русский" else "pl"
    set_lang(m.from_user.id, lang)
    state[m.from_user.id] = {"stage": "choose_product"}
    bot.send_message(m.chat.id, T[lang]["menu"], reply_markup=main_menu_markup(lang))

@bot.message_handler(commands=["addcode"])
def addcode(m):
    if m.from_user.id not in ADMIN_IDS:
        return

    lang = get_lang(m.from_user.id)
    parts = (m.text or "").split()
    if len(parts) != 3:
        bot.send_message(m.chat.id, T[lang]["format_addcode"])
        return

    code = parts[1].strip()
    product = parts[2].strip().lower()

    if product not in ["guide", "course"]:
        bot.send_message(m.chat.id, T[lang]["format_addcode"])
        return

    conn.execute(
        "INSERT OR REPLACE INTO access_codes(code, product, is_used, bound_user_id, approved) "
        "VALUES(?, ?, 0, NULL, 0)",
        (code, product)
    )
    conn.commit()
    bot.send_message(m.chat.id, f"✅ {T[lang]['added']}: {code} -> {product}")


@bot.message_handler(func=lambda m: m.text is not None)
def all_text(m):
    # команды сюда не пускаем
    if (m.text or "").startswith("/"):
        return

    user_id = m.from_user.id
    lang = get_lang(user_id)
    st = state.get(user_id, {"stage": "idle"})

    # выбор продукта
    if m.text in [T[lang]["guide"], T[lang]["course"]]:
        product = "guide" if m.text == T[lang]["guide"] else "course"
        state[user_id] = {"stage": "enter_code", "product": product}
        bot.send_message(m.chat.id, T[lang]["enter_code"])
        return

    # ввод кода
    if st.get("stage") == "enter_code":
        code = (m.text or "").strip()

        row = conn.execute(
            "SELECT code, product, is_used, bound_user_id, approved FROM access_codes WHERE code=?",
            (code,)
        ).fetchone()

        if not row:
            # остаёмся в enter_code и просим ввести снова
            bot.send_message(m.chat.id, T[lang]["wrong_code_try_again"])
            return

        _, code_product, is_used, bound_user_id, approved = row

        if code_product != st["product"]:
            bot.send_message(m.chat.id, T[lang]["wrong_code_try_again"])
            return

        if bound_user_id and bound_user_id != user_id:
            bot.send_message(m.chat.id, T[lang]["already_bound"])
            # остаёмся в enter_code
            bot.send_message(m.chat.id, T[lang]["enter_code"])
            return

        if approved == 1 and bound_user_id == user_id:
            bot.send_message(m.chat.id, T[lang]["approved"])
            send_materials(m.chat.id, lang, st["product"])
            return

        if not bound_user_id:
            conn.execute("UPDATE access_codes SET bound_user_id=?, is_used=1, approved=0 WHERE code=?", (user_id, code))
            conn.execute(
                "INSERT INTO pending_requests(user_id, code, product, status) VALUES(?,?,?, 'pending')",
                (user_id, code, st["product"])
            )
            conn.commit()

        notify_admin_request(m.from_user, code, st["product"])
        bot.send_message(m.chat.id, T[lang]["wait_approval"])
        return

    bot.send_message(m.chat.id, T[lang]["menu"], reply_markup=main_menu_markup(lang))

@bot.callback_query_handler(func=lambda c: c.data and (c.data.startswith("approve|") or c.data.startswith("deny|")))
def callbacks(call):
    # права
    if call.from_user.id not in ADMIN_IDS:
        bot.answer_callback_query(call.id, T[get_lang(call.from_user.id)]["no_rights"])
        return

    action, user_id_str, code, product = call.data.split("|", 3)
    user_id = int(user_id_str)

    # ✅ АНТИ-ДУБЛИ: проверяем статус последней заявки
    row = conn.execute(
        "SELECT status FROM pending_requests "
        "WHERE user_id=? AND code=? AND product=? "
        "ORDER BY id DESC LIMIT 1",
        (user_id, code, product)
    ).fetchone()

    # если заявки нет или она уже обработана — больше ничего не делаем
    if not row:
        bot.answer_callback_query(call.id, "Уже обработано.")
        try:
            bot.edit_message_reply_markup(call.message.chat.id, call.message.message_id, reply_markup=None)
        except Exception:
            pass
        return

    if row[0] != "pending":
        bot.answer_callback_query(call.id, "Уже обработано.")
        try:
            bot.edit_message_reply_markup(call.message.chat.id, call.message.message_id, reply_markup=None)
        except Exception:
            pass
        return

    # обновляем статус по кнопке
    if action == "approve":
        conn.execute("UPDATE access_codes SET approved=1 WHERE code=? AND product=?", (code, product))
        conn.execute(
            "UPDATE pending_requests SET status='approved' "
            "WHERE user_id=? AND code=? AND product=? AND status='pending'",
            (user_id, code, product)
        )
        conn.commit()

        bot.answer_callback_query(call.id, "Одобрено ✅")

        lang = get_lang(user_id)
        bot.send_message(user_id, T[lang]["approved"])
        send_materials(user_id, lang, product)

    else:
        conn.execute("UPDATE access_codes SET approved=0 WHERE code=? AND product=?", (code, product))
        conn.execute(
            "UPDATE pending_requests SET status='denied' "
            "WHERE user_id=? AND code=? AND product=? AND status='pending'",
            (user_id, code, product)
        )
        conn.commit()

        bot.answer_callback_query(call.id, "Отклонено ❌")

        lang = get_lang(user_id)
        bot.send_message(user_id, T[lang]["denied"])

    # ✅ Убираем кнопки у админского сообщения, чтобы не нажимали снова
    try:
        bot.edit_message_reply_markup(call.message.chat.id, call.message.message_id, reply_markup=None)
    except Exception:
        pass

@bot.message_handler(content_types=['video'])
def get_video_id(m):
    bot.reply_to(m, m.video.file_id)

@bot.message_handler(content_types=['photo'])
def get_photo_id(m):
    file_id = m.photo[-1].file_id
    bot.reply_to(m, file_id)


# =========================
# START BOT
# =========================
if __name__ == "__main__":
    print("Бот запускается...")
    bot.infinity_polling(skip_pending=True, timeout=60, long_polling_timeout=60)

