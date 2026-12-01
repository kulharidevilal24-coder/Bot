import os
import telebot
from telebot.types import ReplyKeyboardMarkup, KeyboardButton
from dotenv import load_dotenv

from database import init_db, add_user, list_projects, get_project, delete_project
from hosting import upload_project_file, start_project, stop_project, restart_project, project_status, project_logs, project_resources

load_dotenv()
TOKEN = os.getenv("BOT_TOKEN", "").strip()
ADMIN_ID = int(os.getenv("ADMIN_ID", "0") or 0)
SUPPORT = os.getenv("SUPPORT_USERNAME", "@KG_HOSTING_SUPPORT")
OWNER = os.getenv("OWNER_USERNAME", "@KG_HOSTING_OWNER")

if not TOKEN:
    raise SystemExit("BOT_TOKEN missing. Copy .env.example to .env and add your token.")

bot = telebot.TeleBot(TOKEN, parse_mode="HTML")
init_db()

MENU = [
    ["📤 Upload File", "📂 My Files"],
    ["⚡ Bot Speed", "📊 Statistics"],
    ["💎 Buy Subscription", "👤 My Plan"],
    ["💾 Backups", "🔔 Alerts"],
    ["💬 Support", "🛡️ Owner / Developer"],
    ["📈 Live Resources", "🧩 Versions"],
    ["🌐 Platform Center"],
    ["🎛️ Control Center"],
    ["🚀 Future Control"],
    ["⚙️ Runtime", "📜 Live Logs"],
    ["🔗 Referral Center"],
    ["📁 Project Manager", "🏆 Referral Levels"],
    ["🎬 Animation Preview", "🔔 Notifications"],
]
WAITING = {}

def menu():
    kb = ReplyKeyboardMarkup(resize_keyboard=True)
    for row in MENU:
        kb.row(*[KeyboardButton(x) for x in row])
    return kb

def user_id(m):
    return str(m.from_user.id)

def is_admin(uid):
    return ADMIN_ID and int(uid) == ADMIN_ID

def project_picker(uid, action):
    projects = list_projects(uid)
    if not projects:
        bot.send_message(int(uid), "Abhi koi project nahi hai. 📤 Upload File se pehle Python file upload karo.")
        return
    kb = telebot.types.InlineKeyboardMarkup()
    for p in projects:
        kb.add(telebot.types.InlineKeyboardButton(p["name"], callback_data=f"{action}:{p['id']}"))
    bot.send_message(int(uid), "Project select karo:", reply_markup=kb)

@bot.message_handler(commands=["start"])
def start(m):
    add_user(user_id(m), m.from_user.username or "")
    bot.send_message(m.chat.id,
        "🚀 <b>KG_HOSTING SERVER</b>\n\nWelcome! Apni Python files upload karke VPS par host karo.\n\n"
        "⚠️ Uploaded code isolated Docker containers mein run hota hai. Sirf trusted code upload karo.",
        reply_markup=menu())

@bot.message_handler(commands=["help"])
def help_cmd(m):
    bot.send_message(m.chat.id, "📤 Upload File: .py file bhejo. Optional requirements.txt alag se bhej sakte ho.\n"
                     "📂 My Files: projects dekho.\nStart/Stop/Restart ke liye Control Center use karo.", reply_markup=menu())

@bot.message_handler(content_types=["document"])
def document(m):
    uid = user_id(m)
    state = WAITING.get(uid, "new")
    name = m.document.file_name or "upload.bin"
    if state == "requirements":
        if not name.lower().endswith(".txt") or name.lower() != "requirements.txt":
            bot.reply_to(m, "requirements file ka naam requirements.txt hona chahiye.")
            return
        info = bot.get_file(m.document.file_id)
        raw = bot.download_file(info.file_path)
        pid = WAITING.get(uid + ":project")
        try:
            upload_project_file(uid, pid, "requirements.txt", raw)
            WAITING.pop(uid, None); WAITING.pop(uid + ":project", None)
            bot.reply_to(m, "✅ requirements.txt save ho gayi. Control Center se project start karo.", reply_markup=menu())
        except Exception as e:
            bot.reply_to(m, f"❌ Error: {e}")
        return
    if not name.lower().endswith(".py"):
        bot.reply_to(m, "Abhi ek .py file upload karo. requirements.txt baad mein bhej sakte ho.")
        return
    info = bot.get_file(m.document.file_id)
    raw = bot.download_file(info.file_path)
    try:
        pid = upload_project_file(uid, None, name, raw, create=True)
        WAITING[uid] = "requirements"
        WAITING[uid + ":project"] = pid
        bot.reply_to(m, f"✅ <b>{name}</b> upload ho gayi!\nProject ID: <code>{pid}</code>\n\n"
                    "Agar dependencies hain to ab <code>requirements.txt</code> bhejo. Nahi hain to /done bhejo.")
    except Exception as e:
        bot.reply_to(m, f"❌ Upload failed: {e}")

@bot.message_handler(commands=["done"])
def done(m):
    uid = user_id(m)
    WAITING.pop(uid, None); WAITING.pop(uid + ":project", None)
    bot.send_message(m.chat.id, "✅ Upload step complete. Control Center → Start Project.", reply_markup=menu())

@bot.message_handler(func=lambda m: True, content_types=["text"])
def text_router(m):
    uid = user_id(m); t = m.text
    if t == "📤 Upload File":
        bot.send_message(m.chat.id, "Apni main Python file (.py) document ke roop mein bhejo.\n"
                         "Upload ke baad optional requirements.txt bhej sakte ho, ya /done likho.")
    elif t == "📂 My Files" or t == "📁 Project Manager":
        ps = list_projects(uid)
        if not ps:
            bot.send_message(m.chat.id, "📂 Koi project nahi mila.")
        else:
            msg = "📂 <b>Your Projects</b>\n"
            for p in ps:
                msg += f"\n• <b>{p['name']}</b> | ID: <code>{p['id']}</code> | {p['status']}"
            bot.send_message(m.chat.id, msg)
    elif t in ("🎛️ Control Center", "⚙️ Runtime"):
        project_picker(uid, "ctl")
    elif t == "📜 Live Logs":
        project_picker(uid, "logs")
    elif t == "📈 Live Resources" or t == "⚡ Bot Speed":
        project_picker(uid, "res")
    elif t == "📊 Statistics":
        ps = list_projects(uid)
        bot.send_message(m.chat.id, f"📊 <b>KG_HOSTING Statistics</b>\nYour projects: {len(ps)}\nRunning: {sum(p['status']=='running' for p in ps)}")
    elif t == "👤 My Plan":
        bot.send_message(m.chat.id, "👤 Plan: Free / Local VPS limits apply.\nPaid subscription integration is not configured yet.")
    elif t == "💎 Buy Subscription":
        bot.send_message(m.chat.id, "💎 Subscription payments are not enabled in this starter build. Contact support.")
    elif t == "💾 Backups":
        bot.send_message(m.chat.id, "💾 Project files are stored in data/users/. VPS-level backups are recommended.")
    elif t == "🔔 Alerts" or t == "🔔 Notifications":
        bot.send_message(m.chat.id, "🔔 Alerts are currently basic. Container start/stop errors are shown in chat.")
    elif t == "💬 Support":
        bot.send_message(m.chat.id, f"Support: {SUPPORT}")
    elif t == "🛡️ Owner / Developer":
        bot.send_message(m.chat.id, f"Owner / Developer: {OWNER}")
    elif t == "🧩 Versions":
        bot.send_message(m.chat.id, "Python runtime: python:3.12-slim (Docker image).")
    elif t == "🌐 Platform Center":
        bot.send_message(m.chat.id, "🌐 Hosting platform: Docker containers on your own VPS.")
    elif t == "🚀 Future Control":
        bot.send_message(m.chat.id, "🚀 Advanced features can be added in future versions.")
    elif t == "🔗 Referral Center" or t == "🏆 Referral Levels":
        bot.send_message(m.chat.id, "🔗 Referral system UI placeholder. Referral rewards are not enabled.")
    elif t == "🎬 Animation Preview":
        bot.send_message(m.chat.id, "🎬 Animation preview is not enabled in this version.")
    else:
        bot.send_message(m.chat.id, "Menu se option select karo.", reply_markup=menu())

@bot.callback_query_handler(func=lambda c: not c.data.startswith("do:"))
def callbacks(c):
    uid = str(c.from_user.id)
    try:
        action, pid = c.data.split(":", 1)
        p = get_project(uid, pid)
        if not p:
            bot.answer_callback_query(c.id, "Project nahi mila", show_alert=True); return
        if action == "ctl":
            kb = telebot.types.InlineKeyboardMarkup()
            for label, cmd in [("▶️ Start", "start"), ("⏹ Stop", "stop"), ("🔄 Restart", "restart"), ("📊 Status", "status")]:
                kb.add(telebot.types.InlineKeyboardButton(label, callback_data=f"do:{cmd}:{pid}"))
            bot.send_message(c.message.chat.id, f"🎛️ <b>{p['name']}</b>", reply_markup=kb)
        elif action == "logs":
            bot.send_message(c.message.chat.id, f"<b>📜 Logs: {p['name']}</b>\n<pre>{project_logs(uid,pid)[:3500]}</pre>")
        elif action == "res":
            bot.send_message(c.message.chat.id, f"📈 {p['name']}\n{project_resources(uid,pid)}")
        bot.answer_callback_query(c.id)
    except Exception as e:
        bot.answer_callback_query(c.id, str(e)[:180], show_alert=True)

@bot.callback_query_handler(func=lambda c: c.data.startswith("do:"))
def do_action(c):
    _, action, pid = c.data.split(":", 2)
    uid = str(c.from_user.id)
    try:
        if action == "start": result = start_project(uid, pid)
        elif action == "stop": result = stop_project(uid, pid)
        elif action == "restart": result = restart_project(uid, pid)
        else: result = project_status(uid, pid)
        bot.answer_callback_query(c.id, "Done")
        bot.send_message(c.message.chat.id, result)
    except Exception as e:
        bot.answer_callback_query(c.id, "Error", show_alert=True)
        bot.send_message(c.message.chat.id, f"❌ {e}")

if __name__ == "__main__":
    print("KG_HOSTING bot is running...")
    bot.infinity_polling(skip_pending=True, timeout=30, long_polling_timeout=30)
