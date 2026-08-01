from http.server import HTTPServer, BaseHTTPRequestHandler
import threading
import os
class SimpleHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"Bot is running!")
def run_server():
    port = int(os.environ.get("PORT", 10000))
    server = HTTPServer(('0.0.0.0', port), SimpleHandler)
    server.serve_forever()
threading.Thread(target=run_server, daemon=True).start()
import os
import telebot
from telebot import types
import sqlite3
from datetime import datetime
import requests
import base64

# --- ТАНЗИМОТ ---
ADMIN_ID = 6513213522  # ID-и админ
TOKEN = '8939265747:AAGJPLlewW2TGWIndBajuFc8gLDyzepZMCo'
bot = telebot.TeleBot(TOKEN)

GEMINI_API_KEY = 'AQ.Ab8RN6Kky0BjkW2G7SN14gjJJVDpTGe2WaEeSe1kErK_hnTNYg'
GEMINI_MODEL = "gemini-3.1-flash-lite"

user_ai_chat_state = {}
admin_bulk_data = {}

# --- БАЗАИ MAЪЛУМОТ ---
def init_db():
    conn = sqlite3.connect('cargo.db', check_same_thread=False)
    cursor = conn.cursor()
    cursor.execute('''CREATE TABLE IF NOT EXISTS users
                      (user_id INTEGER, name TEXT, phone TEXT, cabinet_code TEXT UNIQUE)''')
    cursor.execute('''CREATE TABLE IF NOT EXISTS tracks
                      (track_code TEXT PRIMARY KEY, status TEXT, weight TEXT,
                       cub TEXT, city TEXT, method TEXT,
                       owner_id INTEGER, date TEXT, photo_id TEXT)''')
    cursor.execute('''CREATE TABLE IF NOT EXISTS settings
                      (key TEXT PRIMARY KEY, value TEXT)''')
    cursor.execute('''CREATE TABLE IF NOT EXISTS video_lessons
                      (id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT, video_id TEXT)''')

    cursor.execute("INSERT OR IGNORE INTO settings (key, value) VALUES ('banned_goods', 'Рӯйхати молҳои манъшуда ҳоло холӣ аст.')")
    cursor.execute("INSERT OR IGNORE INTO settings (key, value) VALUES ('ai_instruction', 'Шумо ёвари зеҳни сунъии ширкати каргои Smart Cargo мебошед. Ба мизоҷон бо забони тоҷикӣ кӯтоҳ ва хушмуомила ҷавоб диҳед.')")
    conn.commit()
    conn.close()

init_db()

def get_ai_instruction():
    conn = sqlite3.connect('cargo.db')
    res = conn.execute("SELECT value FROM settings WHERE key = 'ai_instruction'").fetchone()
    conn.close()
    return res[0] if res and res[0] else "Ёвари Smart Cargo"

def ask_gemini_direct(prompt_text):
    proxies = {"http": "http://proxy.server:3128", "https": "http://proxy.server:3128"}
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent?key={GEMINI_API_KEY}"
    headers = {"Content-Type": "application/json"}
    system_instruction = get_ai_instruction()
    full_prompt = f"Дастурамал:\n{system_instruction}\n\nСаволи муштарӣ:\n{prompt_text}"
    data = {"contents": [{"parts": [{"text": full_prompt}]}]}
    try:
        response = requests.post(url, json=data, headers=headers, proxies=proxies, timeout=25)
        if response.status_code == 200:
            return response.json()['candidates'][0]['content']['parts'][0]['text']
        return f"❌ Хатои API: {response.status_code}"
    except Exception as e:
        return f"❌ Хатогӣ: {str(e)[:100]}"

def scan_image_via_gemini(image_path):
    proxies = {"http": "http://proxy.server:3128", "https": "http://proxy.server:3128"}
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent?key={GEMINI_API_KEY}"
    headers = {"Content-Type": "application/json"}
    try:
        with open(image_path, "rb") as image_file:
            image_data = base64.b64encode(image_file.read()).decode('utf-8')
        prompt_instruction = "Танҳо рақами трек-кодро ёбед ва нависед. Ҳеҷ калимаи иловагӣ нанависед. Агар набошад: ERROR"
        data = {"contents": [{"parts": [{"text": prompt_instruction}, {"inlineData": {"mimeType": "image/jpeg", "data": image_data}}]}]}
        response = requests.post(url, json=data, headers=headers, proxies=proxies, timeout=25)
        if response.status_code == 200:
            return response.json()['candidates'][0]['content']['parts'][0]['text'].strip()
        return "ERROR"
    except Exception:
        return "ERROR"

# --- ТУГМАҲО ---
def main_keyboard(uid):
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    markup.add("🔎 Тафтиши бор", "📜 Таърих")
    markup.add("🧮 Ҳисобкунак", "👤 Кабинет")
    markup.add("📍 Адреси склад", "💰 Нархнома")
    markup.add("🚫 Запрещени товар", "🎓 Видеодарсҳо")
    markup.add("❓ Савол ба Админ")
    if uid == ADMIN_ID:
        markup.add("👨‍💻 Панели Админ")
    else:
        markup.add("🤖 Савол ба AI")
    return markup

def admin_keyboard():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    markup.add("📥 Қабули гурӯҳии бор", "➕ Иловаи Коди Кабинет")
    markup.add("🗑 Нест кардани Кодҳо", "📋 Ҳамаи Кодҳо")
    markup.add("📹 Иловаи Видеодарс", "📹 Нест кардани Видеодарс")
    markup.add("🧠 Омӯзонидани AI", "📝 Навиштани Запрет")
    markup.add("📢 Хабар ба ҳама", "🏠 Меню")
    return markup

def cancel_keyboard():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.add("❌ Бекор кардан")
    return markup

def bulk_collect_keyboard():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=1)
    markup.add("✅ Тасдиқ ва дохил кардан ба база", "❌ Бекор кардан")
    return markup

def ai_chat_keyboard():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.add("❌ Хуруҷ аз AI")
    return markup

def phone_keyboard():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.add(types.KeyboardButton(text="📱 Фиристодани рақам", request_contact=True))
    return markup

def check_cancel(message):
    if message.text == "❌ Бекор кардан":
        uid = message.chat.id
        if uid in admin_bulk_data:
            del admin_bulk_data[uid]
        bot.clear_step_handler_by_chat_id(chat_id=uid)
        if uid == ADMIN_ID:
            bot.send_message(uid, "🛠 Панели Админ:", reply_markup=admin_keyboard())
        else:
            bot.send_message(uid, "🏠 Амалиёт бекор карда шуд.", reply_markup=main_keyboard(uid))
        return True
    return False

@bot.message_handler(commands=['start'])
def start(message):
    uid = message.chat.id
    name = message.from_user.first_name or "Муштарӣ"
    if uid in user_ai_chat_state: del user_ai_chat_state[uid]
    if uid in admin_bulk_data: del admin_bulk_data[uid]

    if uid == ADMIN_ID:
        conn = sqlite3.connect('cargo.db')
        conn.execute("INSERT OR REPLACE INTO users (user_id, name, phone, cabinet_code) VALUES (?, ?, ?, ?)", (uid, "Админ", "Админ", "ADMIN"))
        conn.commit(); conn.close()
        bot.send_message(uid, "🛠 Салом, Админ! Панели админ кушода шуд.", reply_markup=admin_keyboard())
        return

    conn = sqlite3.connect('cargo.db')
    existing = conn.execute("SELECT cabinet_code FROM users WHERE user_id = ?", (uid,)).fetchone()
    conn.close()

    if existing and existing[0]:
        bot.send_message(uid, f"Хуш омадед, {name}!", reply_markup=main_keyboard(uid))
    else:
        msg = bot.send_message(uid, f"Салом {name}! Барои истифодаи бот лутфан рақами худро фиристед:", reply_markup=phone_keyboard())
        bot.register_next_step_handler(msg, register_phone)

def register_phone(message):
    uid = message.chat.id
    if message.contact:
        phone = message.contact.phone_number
    elif message.text:
        phone = message.text
    else:
        phone = None

    if not phone:
        msg = bot.send_message(uid, "❌ Рақамро дуруст фиристед:", reply_markup=phone_keyboard())
        bot.register_next_step_handler(msg, register_phone)
        return
    msg = bot.send_message(uid, "🔑 Коди Кабинети худро ворид кунед (масалан: `SC-123`):", reply_markup=cancel_keyboard())
    bot.register_next_step_handler(msg, check_cabinet_code, phone)

def check_cabinet_code(message, phone):
    uid = message.chat.id
    if check_cancel(message): return
    input_code = message.text.strip().upper()
    name = message.from_user.first_name or "Муштарӣ"

    conn = sqlite3.connect('cargo.db')
    code_data = conn.execute("SELECT user_id FROM users WHERE cabinet_code = ?", (input_code,)).fetchone()
    if code_data and (code_data[0] is None or code_data[0] == uid):
        conn.execute("UPDATE users SET user_id = ?, phone = ?, name = ? WHERE cabinet_code = ?", (uid, phone, name, input_code))
        conn.commit(); conn.close()
        bot.send_message(uid, "✅ Тасдиқ шуд!", reply_markup=main_keyboard(uid))
        bot.send_message(ADMIN_ID, f"📱 Ворид шуд: {name} | {phone} | {input_code}")
        return
    conn.close()
    msg = bot.send_message(uid, "❌ Код ёфт нашуд ё ба каси дигар тааллуқ дорад. Аз нав нависед:", reply_markup=cancel_keyboard())
    bot.register_next_step_handler(msg, check_cabinet_code, phone)

# --- ИДОРАКУНИИ ФУНКСИЯҲОИ АДМИН ---

def bulk_add_start(message):
    msg = bot.send_message(ADMIN_ID, "📝 Статуси борҳоро нависед (масалан: `Дар Склад` ё `Дар роҳ`):", reply_markup=cancel_keyboard())
    bot.register_next_step_handler(msg, get_status_for_bulk)

def get_status_for_bulk(message):
    if check_cancel(message): return
    status = message.text.strip()
    admin_bulk_data[ADMIN_ID] = {"status": status, "tracks": []}

    msg = bot.send_message(ADMIN_ID, f"📊 Статус муқаррар шуд: **{status}**.\n\nАкнун треккодаҳоро яктогӣ ё чандтогӣ фиристед. Вақте ҳамаашро тамом кардед, тугмаи **«✅ Тасдиқ ва дохил кардан ба база»**-ро пахш кунед:", reply_markup=bulk_collect_keyboard(), parse_mode="Markdown")
    bot.register_next_step_handler(msg, collect_bulk_tracks)

def collect_bulk_tracks(message):
    if check_cancel(message): return
    uid = message.chat.id
    text = message.text.strip()

    if text == "✅ Тасдиқ ва дохил кардан ба база":
        save_collected_bulk_tracks(uid)
        return

    raw_text = text.replace(',', '\n').replace(';', '\n').replace(' ', '\n')
    new_codes = [c.strip().upper() for c in raw_text.split('\n') if c.strip()]

    if uid in admin_bulk_data:
        for code in new_codes:
            if code and code not in admin_bulk_data[uid]["tracks"]:
                admin_bulk_data[uid]["tracks"].append(code)

        total_count = len(admin_bulk_data[uid]["tracks"])
        msg = bot.send_message(ADMIN_ID, f"📥 Илова шуданд. Ҳоло ҷамъ шуд: **{total_count}** трек.\n\nТрекҳои дигарро фиристед ё тугмаи тасдиқро пахш кунед:", reply_markup=bulk_collect_keyboard(), parse_mode="Markdown")
        bot.register_next_step_handler(msg, collect_bulk_tracks)
    else:
        bot.send_message(ADMIN_ID, "❌ Хатогӣ рух дод. Аз нав оғоз кунед.", reply_markup=admin_keyboard())

def save_collected_bulk_tracks(uid):
    if uid not in admin_bulk_data or not admin_bulk_data[uid]["tracks"]:
        bot.send_message(ADMIN_ID, "❌ Ягон трек ворид нашудааст.", reply_markup=admin_keyboard())
        if uid in admin_bulk_data: del admin_bulk_data[uid]
        return

    status = admin_bulk_data[uid]["status"]
    codes = admin_bulk_data[uid]["tracks"]
    now = datetime.now().strftime("%d.%m.%Y %H:%M")

    conn = sqlite3.connect('cargo.db')
    count = 0
    for code in codes:
        res = conn.execute("SELECT owner_id FROM tracks WHERE track_code = ?", (code,)).fetchone()
        oid = res[0] if res else None
        conn.execute("INSERT OR REPLACE INTO tracks (track_code, status, date, owner_id) VALUES (?,?,?,?)", (code, status, now, oid))
        count += 1
        if oid:
            try: bot.send_message(oid, f"🔔 Навигарии бор!\n📦 Трек: `{code}`\n📊 Статус: {status}")
            except: pass
    conn.commit(); conn.close()

    del admin_bulk_data[uid]
    bot.send_message(ADMIN_ID, f"✅ Муваффақона **{count}** трек бо статуси '{status}' ба база дохил карда шуданд!", reply_markup=admin_keyboard(), parse_mode="Markdown")

def process_manual_cabinet_only(message):
    if check_cancel(message): return
    raw_text = message.text.replace(',', '\n').replace(' ', '\n')
    codes = [c.strip().upper() for c in raw_text.split('\n') if c.strip()]
    if not codes:
        bot.send_message(ADMIN_ID, "❌ Ҳеҷ коде ёфт нашуд.", reply_markup=admin_keyboard())
        return

    added, skipped = 0, 0
    conn = sqlite3.connect('cargo.db')
    for cab in codes:
        try:
            conn.execute("INSERT INTO users (cabinet_code, name, phone) VALUES (?, ?, ?)", (cab, "Муштарӣ", "Сабт нашудааст"))
            added += 1
        except:
            skipped += 1
    conn.commit(); conn.close()
    bot.send_message(ADMIN_ID, f"📊 **Натиҷа:**\n\n✅ Илова шуд: {added}\n⚠️ Такрор/Хатогӣ: {skipped}", reply_markup=admin_keyboard(), parse_mode="Markdown")

def delete_cabinet_codes_start(message):
    msg = bot.send_message(ADMIN_ID, "🗑 Кодҳоеро, ки мехоҳед нест кунед, нависед (бо сатри нав ё вергул):", reply_markup=cancel_keyboard())
    bot.register_next_step_handler(msg, process_delete_cabinet_codes)

def process_delete_cabinet_codes(message):
    if check_cancel(message): return
    raw_text = message.text.replace(',', '\n').replace(' ', '\n')
    codes = [c.strip().upper() for c in raw_text.split('\n') if c.strip()]
    if not codes:
        bot.send_message(ADMIN_ID, "❌ Ҳеҷ коде нишон дода нашуд.", reply_markup=admin_keyboard())
        return

    conn = sqlite3.connect('cargo.db')
    deleted = 0
    for cab in codes:
        res = conn.execute("DELETE FROM users WHERE cabinet_code = ? AND cabinet_code != 'ADMIN'", (cab,))
        if res.rowcount > 0:
            deleted += 1
    conn.commit(); conn.close()
    bot.send_message(ADMIN_ID, f"✅ Муваффақона нест карда шуд: {deleted} код.", reply_markup=admin_keyboard())

def delete_video_lesson_start(message):
    conn = sqlite3.connect('cargo.db')
    lessons = conn.execute("SELECT id, title FROM video_lessons").fetchall()
    conn.close()
    if not lessons:
        bot.send_message(ADMIN_ID, "📭 Ҳоло ягон видеодарс нест.", reply_markup=admin_keyboard())
        return

    text = "🗑 **Барои нест кардан рақами видеодарсро нависед:**\n\n"
    for l in lessons:
        text += f"📹 ID: `{l[0]}` - {l[1]}\n"
    msg = bot.send_message(ADMIN_ID, text, reply_markup=cancel_keyboard(), parse_mode="Markdown")
    bot.register_next_step_handler(msg, process_delete_video_lesson)

def process_delete_video_lesson(message):
    if check_cancel(message): return
    val = message.text.strip()
    if not val.isdigit():
        msg = bot.send_message(ADMIN_ID, "❌ Танҳо рақами ID-ро ворид кунед:", reply_markup=cancel_keyboard())
        bot.register_next_step_handler(msg, process_delete_video_lesson)
        return

    conn = sqlite3.connect('cargo.db')
    res = conn.execute("DELETE FROM video_lessons WHERE id = ?", (val,))
    conn.commit(); conn.close()
    if res.rowcount > 0:
        bot.send_message(ADMIN_ID, f"✅ Видеодарси рақами {val} нест карда шуд!", reply_markup=admin_keyboard())
    else:
        bot.send_message(ADMIN_ID, "❌ Видео бо чунин ID ёфт нашуд.", reply_markup=admin_keyboard())

def process_update_banned_goods(message):
    if check_cancel(message): return
    new_text = message.text.strip()
    conn = sqlite3.connect('cargo.db')
    conn.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('banned_goods', ?)", (new_text,))
    conn.commit(); conn.close()
    bot.send_message(ADMIN_ID, "✅ Рӯйхати молҳои манъшуда навсозӣ шуд!", reply_markup=admin_keyboard())

def process_save_ai_instruction(message):
    if check_cancel(message): return
    new_inst = message.text.strip()
    conn = sqlite3.connect('cargo.db')
    conn.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('ai_instruction', ?)", (new_inst,))
    conn.commit(); conn.close()
    bot.send_message(ADMIN_ID, "✅ Дастурамали AI бомуваффақият навсозӣ шуд!", reply_markup=admin_keyboard())

# --- ROUTER (АМАЛИЁТИ ТУГМАҲО) ---
@bot.message_handler(func=lambda m: True)
def router(message):
    uid = message.chat.id
    t = message.text

    if uid == ADMIN_ID:
        if t == "🏠 Меню":
            bot.send_message(uid, "🛠 Панели Админ фаъол аст:", reply_markup=admin_keyboard())
            return
        elif t == "👨‍💻 Панели Админ":
            bot.send_message(uid, "🛠 Панели Админ:", reply_markup=admin_keyboard())
            return
        elif t == "📥 Қабули гурӯҳии бор":
            bulk_add_start(message)
            return
        elif t == "➕ Иловаи Коди Кабинет":
            msg = bot.send_message(ADMIN_ID, "📝 Кодҳоро фиристед:", reply_markup=cancel_keyboard())
            bot.register_next_step_handler(msg, process_manual_cabinet_only)
            return
        elif t == "🗑 Нест кардани Кодҳо":
            delete_cabinet_codes_start(message)
            return
        elif t == "📹 Нест кардани Видеодарс":
            delete_video_lesson_start(message)
            return
        elif t == "📝 Навиштани Запрет":
            msg = bot.send_message(ADMIN_ID, "📝 Рӯйхати молҳои манъшударо нависед:", reply_markup=cancel_keyboard())
            bot.register_next_step_handler(msg, process_update_banned_goods)
            return
        elif t == "🧠 Омӯзонидани AI":
            current_inst = get_ai_instruction()
            msg = bot.send_message(ADMIN_ID, f"ℹ️ **Дастурамал:**\n`{current_inst}`\n\n✍️ Дастури навро нависед:", reply_markup=cancel_keyboard())
            bot.register_next_step_handler(msg, process_save_ai_instruction)
            return
        elif t == "📢 Хабар ба ҳама":
            broadcast_start(message)
            return
        elif t == "📹 Иловаи Видеодарс":
            add_video_lesson_start(message)
            return
        elif t == "📋 Ҳамаи Кодҳо":
            conn = sqlite3.connect('cargo.db')
            codes = conn.execute("SELECT cabinet_code, user_id, name, phone FROM users WHERE cabinet_code != 'ADMIN'").fetchall()
            conn.close()
            if codes:
                text = "📋 **Рӯйхати кодҳо:**\n\n"
                for r in codes:
                    st = "🟢 Сабтшуда" if r[1] else "🔴 Холӣ"
                    text += f"🔹 `{r[0]}` | {r[2] or 'Нест'} | {r[3] or 'Нест'} | {st}\n"
                bot.send_message(ADMIN_ID, text, parse_mode="Markdown", reply_markup=admin_keyboard())
            else:
                bot.send_message(ADMIN_ID, "📭 Холӣ аст.", reply_markup=admin_keyboard())
            return

    # САНҶИШИ САБТИ НОМИ МИЗОҶ
    conn = sqlite3.connect('cargo.db')
    user_check = conn.execute("SELECT cabinet_code FROM users WHERE user_id = ?", (uid,)).fetchone()
    conn.close()

    if not user_check or not user_check[0]:
        bot.send_message(uid, "❌ Шумо ҳанӯз сабти ном нашудаед ва коди кабинет надоред!\n\nБарои оғоз кардан ва сабти ном шудан /start -ро пахш кунед.", reply_markup=types.ReplyKeyboardRemove())
        return

    if uid in user_ai_chat_state:
        if t == "❌ Хуруҷ аз AI":
            del user_ai_chat_state[uid]
            bot.send_message(uid, "🏠 Менюи асосӣ:", reply_markup=main_keyboard(uid))
            return
        bot.send_chat_action(uid, 'typing')
        resp = ask_gemini_direct(t)
        bot.send_message(uid, f"🤖 {resp}", reply_markup=ai_chat_keyboard())
        return

    if t in ["❌ Бекор кардан", "🏠 Меню"]:
        bot.send_message(uid, "🏠 Менюи асосӣ:", reply_markup=main_keyboard(uid))
        return

    # МИЗОҶОНИ САБТШУДА
    if t == "🔎 Тафтиши бор":
        msg = bot.send_message(uid, "🔢 Трек-кодро ворид кунед (метавонед якто ё якчандторо бо фосила/сатри нав ворид кунед):", reply_markup=cancel_keyboard())
        bot.register_next_step_handler(msg, check_tracks_batch)
    elif t == "📜 Таърих":
        conn = sqlite3.connect('cargo.db')
        res = conn.execute("SELECT track_code, status FROM tracks WHERE owner_id = ?", (uid,)).fetchall()
        conn.close()
        if res: bot.send_message(uid, "📜 Таърих:\n" + "\n".join([f"🔹 `{r[0]}` - {r[1]}" for r in res]), parse_mode="Markdown")
        else: bot.send_message(uid, "📭 Холӣ аст.")
    elif t == "👤 Кабинет":
        conn = sqlite3.connect('cargo.db')
        u = conn.execute("SELECT name, phone, cabinet_code FROM users WHERE user_id = ?", (uid,)).fetchone()
        conn.close()
        if u:
            markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
            markup.add("❌ Тоза кардани профил", "🏠 Меню")
            bot.send_message(uid, f"👤 Профил:\n📦 Код: `{u[2]}`\n📝 Ном: {u[0]}\n📞 Тел: {u[1]}\n\nАгар хоҳед профилатонро тоза карда аз нав сабти ном шавед, тугмаи поёнро пахш кунед:", parse_mode="Markdown", reply_markup=markup)
        else:
            bot.send_message(uid, "📭 Профил ёфт нашуд. /start -ро пахш кунед.")
    elif t == "❌ Тоза кардани профил":
        conn = sqlite3.connect('cargo.db')
        conn.execute("UPDATE users SET user_id = NULL, phone = NULL, name = NULL WHERE user_id = ?", (uid,))
        conn.commit(); conn.close()
        bot.send_message(uid, "✅ Профили шумо нест карда шуд. Барои аз нав сабти ном шудан /start -ро пахш кунед.", reply_markup=types.ReplyKeyboardRemove())
    elif t == "📍 Адреси склад":
        bot.send_message(uid, f"📍 Маълумот барои склад:\nНом, Тел ва ID-и худро (`{uid}`) ба админ фиристед.", parse_mode="Markdown")
    elif t == "💰 Нархнома":
        bot.send_message(uid, "💰 Нархнома:\n⚖️ 1кг = 30 сомонӣ\n📦 1 куб = $255")
    elif t == "🚫 Запрещени товар":
        conn = sqlite3.connect('cargo.db')
        res = conn.execute("SELECT value FROM settings WHERE key = 'banned_goods'").fetchone()
        conn.close()
        bot.send_message(uid, f"🚫 Манъшуда:\n{res[0] if res else 'Холӣ'}")
    elif t == "🎓 Видеодарсҳо":
        show_video_lessons(message)
    elif t == "❓ Савол ба Админ":
        ask_admin_start(message)
    elif t == "🤖 Савол ба AI":
        user_ai_chat_state[uid] = True
        bot.send_message(uid, "🤖 Чат бо AI кушода шуд! Саволи худро нависед.", reply_markup=ai_chat_keyboard())

    # 🧮 ҲИСОБКУНАК
    elif t == "🧮 Ҳисобкунак":
        m = types.ReplyKeyboardMarkup(resize_keyboard=True)
        m.add("⚖️ КГ", "📦 КУБ", "❌ Бекор кардан")
        bot.send_message(uid, "Интихоб кунед:", reply_markup=m)
    elif t == "⚖️ КГ":
        msg = bot.send_message(uid, "Вазнро ба КГ ворид кунед (масалан: 2.5):", reply_markup=cancel_keyboard())
        bot.register_next_step_handler(msg, calc_kg)
    elif t == "📦 КУБ":
        msg = bot.send_message(uid, "Ҳаҷмро ба КУБ ворид кунед (масалан: 0.5):", reply_markup=cancel_keyboard())
        bot.register_next_step_handler(msg, calc_cub)

def calc_kg(message):
    if check_cancel(message): return
    val = message.text.replace(',', '.')
    if val.replace('.', '', 1).isdigit():
        res = float(val) * 30
        bot.send_message(message.chat.id, f"💰 Нархи шумо: {res} сомонӣ", reply_markup=main_keyboard(message.chat.id))
    else:
        bot.send_message(message.chat.id, "❌ Танҳо рақам ворид кунед.", reply_markup=main_keyboard(message.chat.id))

def calc_cub(message):
    if check_cancel(message): return
    val = message.text.replace(',', '.')
    if val.replace('.', '', 1).isdigit():
        res = float(val) * 255
        bot.send_message(message.chat.id, f"💰 Нархи шумо: ${res}", reply_markup=main_keyboard(message.chat.id))
    else:
        bot.send_message(message.chat.id, "❌ Танҳо рақам ворид кунед.", reply_markup=main_keyboard(message.chat.id))

def check_tracks_batch(message):
    if check_cancel(message): return
    raw_text = message.text.replace(',', '\n').replace(';', '\n').replace(' ', '\n')
    codes = [c.strip().upper() for c in raw_text.split('\n') if c.strip()]

    if not codes:
        bot.send_message(message.chat.id, "❌ Ҳеҷ трек-коде ворид карда нашуд.", reply_markup=main_keyboard(message.chat.id))
        return

    uid = message.chat.id
    conn = sqlite3.connect('cargo.db')

    response_text = "📦 **Натиҷаи санҷиши борҳо:**\n\n"
    for code in codes:
        r = conn.execute("SELECT * FROM tracks WHERE track_code = ?", (code,)).fetchone()
        if r and r[1]:
            response_text += f"🔹 `{r[0]}`\n   ↳ Статус: {r[1]} | Вазн: {r[2] or 0} кг\n\n"
        else:
            conn.execute("INSERT OR REPLACE INTO tracks (track_code, owner_id) VALUES (?, ?)", (code, uid))
            response_text += f"🔹 `{code}`\n   ↳ 🔔 Дар база ёфт нашуд. Сабт кардем!\n\n"

    conn.commit()
    conn.close()
    bot.send_message(uid, response_text, parse_mode="Markdown", reply_markup=main_keyboard(uid))

def ask_admin_start(message):
    msg = bot.send_message(message.chat.id, "✍️ Саволи худро ба Админ нависед:", reply_markup=cancel_keyboard())
    bot.register_next_step_handler(msg, process_ask_admin)

def process_ask_admin(message):
    uid = message.chat.id
    if check_cancel(message): return
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("💬 Ҷавоб додан", callback_data=f"reply_{uid}"))
    bot.send_message(ADMIN_ID, f"❓ **Савол аз муштарӣ!**\n\n👤 Ном: {message.from_user.first_name}\n🆔 ID: `{uid}`\n💬 Савол: {message.text}", reply_markup=markup, parse_mode="Markdown")
    bot.send_message(uid, "✅ Саволи шумо ба админ фиристода шуд!", reply_markup=main_keyboard(uid))

def show_video_lessons(message):
    uid = message.chat.id
    conn = sqlite3.connect('cargo.db')
    lessons = conn.execute("SELECT id, title FROM video_lessons").fetchall()
    conn.close()
    if not lessons:
        bot.send_message(uid, "📭 Ҳоло ягон видеодарс илова нашудааст.")
        return

    markup = types.InlineKeyboardMarkup(row_width=4)
    btn_list = []
    text = "🎓 **Рӯйхати видеодарсҳо:**\n\n"
    for l in lessons:
        text += f"📹 **{l[0]}**. {l[1]}\n"
        btn_list.append(types.InlineKeyboardButton(f"🎬 {l[0]}", callback_data=f"video_{l[0]}"))

    markup.add(*btn_list)
    bot.send_message(uid, text + "\n👇 Видеоро интихоб кунед:", reply_markup=markup, parse_mode="Markdown")

@bot.callback_query_handler(func=lambda call: call.data.startswith("video_"))
def send_lesson_video(call):
    lesson_id = call.data.split("_")[1]
    conn = sqlite3.connect('cargo.db')
    res = conn.execute("SELECT title, video_id FROM video_lessons WHERE id = ?", (lesson_id,)).fetchone()
    conn.close()
    if res:
        bot.send_video(call.message.chat.id, res[1], caption=f"🎓 **Дарси №{lesson_id}: {res[0]}**", parse_mode="Markdown")
    else:
        bot.answer_callback_query(call.id, "❌ Видео ёфт нашуд.")

def broadcast_start(message):
    msg = bot.send_message(ADMIN_ID, "📢 Паёмро фиристед:", reply_markup=cancel_keyboard())
    bot.register_next_step_handler(msg, process_broadcast)

def process_broadcast(message):
    if check_cancel(message): return
    conn = sqlite3.connect('cargo.db')
    users = conn.execute("SELECT user_id FROM users WHERE user_id IS NOT NULL AND cabinet_code != 'ADMIN'").fetchall()
    conn.close()
    success, failed = 0, 0
    bot.send_message(ADMIN_ID, "⏳ Ирсол шуда истодааст...")
    for u in users:
        uid = u[0]
        try:
            if message.content_type == 'photo':
                bot.send_photo(uid, message.photo[-1].file_id, caption=message.caption or "")
            elif message.content_type == 'text':
                bot.send_message(uid, message.text)
            success += 1
        except:
            failed += 1
    bot.send_message(ADMIN_ID, f"📊 Натиҷа:\n✅ Расид: {success}\n❌ Нарасид: {failed}", reply_markup=admin_keyboard())

def add_video_lesson_start(message):
    msg = bot.send_message(ADMIN_ID, "📹 Видеоро фиристед:", reply_markup=cancel_keyboard())
    bot.register_next_step_handler(msg, process_get_video)

def process_get_video(message):
    if check_cancel(message): return
    if message.content_type != 'video':
        msg = bot.send_message(ADMIN_ID, "❌ Лутфан видео фиристед:", reply_markup=cancel_keyboard())
        bot.register_next_step_handler(msg, process_get_video)
        return
    video_id = message.video.file_id
    msg = bot.send_message(ADMIN_ID, "📝 Номи видеодарсро нависед:", reply_markup=cancel_keyboard())
    bot.register_next_step_handler(msg, process_save_video, video_id)

def process_save_video(message, video_id):
    if check_cancel(message): return
    title = message.text.strip()
    conn = sqlite3.connect('cargo.db')
    conn.execute("INSERT INTO video_lessons (title, video_id) VALUES (?, ?)", (title, video_id))
    conn.commit(); conn.close()
    bot.send_message(ADMIN_ID, f"✅ Видеодарси «{title}» илова шуд!", reply_markup=admin_keyboard())

@bot.callback_query_handler(func=lambda call: call.data.startswith("reply_"))
def reply_callback(call):
    user_id = call.data.split("_")[1]
    msg = bot.send_message(ADMIN_ID, "✍️ Ҷавобро нависед:")
    bot.register_next_step_handler(msg, send_final_reply, user_id)

def send_final_reply(message, user_id):
    try:
        bot.send_message(user_id, f"👨‍💻 **Ҷавоб аз Админ:**\n\n{message.text}")
        bot.send_message(ADMIN_ID, "✅ Расонида шуд.", reply_markup=admin_keyboard())
    except:
        bot.send_message(ADMIN_ID, "❌ Хатогӣ дар фиристодан.", reply_markup=admin_keyboard())

@bot.message_handler(content_types=['photo'], func=lambda m: m.from_user.id == ADMIN_ID)
def handle_photo_scanner_admin(message):
    bot.send_message(ADMIN_ID, f"⏳ Акс қабул шуд. Скан тавассути {GEMINI_MODEL}...")
    file_info = bot.get_file(message.photo[-1].file_id)
    downloaded_file = bot.download_file(file_info.file_path)
    image_path = "temp_scan.jpg"
    with open(image_path, 'wb') as new_file: new_file.write(downloaded_file)
    detected_code = scan_image_via_gemini(image_path)
    if os.path.exists(image_path): os.remove(image_path)

    if detected_code == "ERROR" or len(detected_code) < 5:
        bot.send_message(ADMIN_ID, "❌ Скан карда натавонист.")
        return

    now = datetime.now().strftime("%d.%m.%Y %H:%M")
    conn = sqlite3.connect('cargo.db')
    res = conn.execute("SELECT owner_id FROM tracks WHERE track_code = ?", (detected_code,)).fetchone()
    oid = res[0] if res else None
    conn.execute("INSERT OR REPLACE INTO tracks (track_code, status, date, owner_id, photo_id) VALUES (?,?,?,?,?)",
                 (detected_code, "Дар Склад", now, oid, message.photo[-1].file_id))
    conn.commit(); conn.close()

    bot.send_message(ADMIN_ID, f"✅ **БОР СКАН ШУД!**\n\n🆔 Код: `{detected_code}`")
    if oid:
        try: bot.send_photo(oid, message.photo[-1].file_id, caption=f"🔔 **Навигарии бор!**\n\n📦 Трек: `{detected_code}`\n📊 Статус: Дар Склад")
        except: pass

if __name__ == "__main__":
    bot.infinity_polling()
