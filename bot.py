import os
import random
import string
import json
import threading
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, quote
import firebase_admin
from firebase_admin import credentials, firestore, firestore as fs
from telegram import Update, ReplyKeyboardMarkup, ReplyKeyboardRemove, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes, ConversationHandler

BOT_TOKEN = os.environ.get("BOT_TOKEN")
MATCH_SECRET = os.environ.get("MATCH_SECRET", "wbs_match_2024")

cred_json = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS_JSON")
cred_dict = json.loads(cred_json)
cred = credentials.Certificate(cred_dict)
firebase_admin.initialize_app(cred)
db = firestore.client()

bot_app = None

CHOOSE_LANG, SHOW_DISCLAIMER, ASK_NAME, ASK_GENDER = range(4)

MATCH_POEM = "your lips, my lips\napocalypse 🌹"

TEXTS = {
    "en": {
        "welcome": "👋 Welcome to WBS CRUSH!\n\nBefore continuing, please read the following carefully:",
        "disclaimer": (
            "📋 DISCLAIMER & PRIVACY NOTICE\n\n"
            "WBS CRUSH is an anonymous fun platform for students.\n\n"
            "🔒 YOUR PRIVACY:\n"
            "✅ Everything is fully confidential\n"
            "✅ No one will know who you have a crush on\n"
            "✅ Your crush is never revealed unless it's mutual\n\n"
            "🛡️ WHY DO WE VERIFY IDENTITIES?\n"
            "To prevent impersonation. Without verification, anyone could register using someone else's name.\n\n"
            "📌 RULES:\n"
            "• Be respectful — no drama please\n"
            "• Admin can remove inappropriate content\n\n"
            "Do you agree to continue?"
        ),
        "agree": "✅ I Agree",
        "disagree": "❌ I Disagree",
        "ask_name": "Please enter your full name in English, exactly as it appears in the college:",
        "ask_gender": "What is your gender?",
        "male": "Male",
        "female": "Female",
        "submitted": (
            "✅ Request submitted!\n\n"
            "Name: {name}\n"
            "Gender: {gender}\n\n"
            "⏳ Please wait for admin approval.\n"
            "You will receive your code as soon as it's confirmed."
        ),
        "already": (
            "✅ You are already registered!\n\n"
            "Name: {name}\n"
            "Code: {code}\n\n"
            "👉 Go to the website to find your crush:\n"
            "https://wbscrush.netlify.app\n\n"
            "⚠️ Enter your name EXACTLY as shown above (capital letters matter).\n\n"
            "💬 For support: /support"
        ),
        "approved": (
            "🎉 You have been approved!\n\n"
            "Name: {name}\n"
            "Code: {code}\n\n"
            "👉 Go to the website now:\n"
            "https://wbscrush.netlify.app\n\n"
            "⚠️ Enter your name EXACTLY as shown above (capital letters matter).\n\n"
            "💬 For support: /support"
        ),
        "support_ask": "💬 Write your message and we'll get back to you:",
        "support_sent": "✅ Your message has been sent to support.",
        "support_no_admin": "Support is currently unavailable. Try again later.",
        "support_forward": "📩 Support message from @{username} ({name}):\n\n{message}",
        "match_with_username": (
            "💞 IT'S A MATCH!\n\n"
            "your lips, my lips\napocalypse\n\n"
            "قدر این لحظه رو بدونید\n\n"
            "Telegram ID: @{other_username}"
        ),
        "match_no_username": (
            "💞 IT'S A MATCH!\n\n"
            "your lips, my lips\napocalypse\n\n"
            "قدر این لحظه رو بدونید"
        ),
        "song_received": (
            "🎵 Someone sent you a song anonymously!\n\n"
            "🎧 {song_name}\n\n"
            "Listen on Spotify: {spotify_link}\n"
            "Or search on YouTube: {youtube_link}"
        ),
        "rejected": "❌ Sorry, your request was not approved.",
        "disagreed": "You must agree to continue. You can restart anytime with /start",
        "access_denied": "Access denied.",
        "no_pending": "No pending requests.",
        "not_found": "Request not found.",
        "admin_set": "✅ You are now the admin!",
        "admin_exists": "Admin already set.",
        "not_registered": "Not registered yet. Use /start",
    },
    "de": {
        "welcome": "👋 Willkommen bei WBS CRUSH!\n\nBitte lies folgendes sorgfältig durch:",
        "disclaimer": (
            "📋 HAFTUNGSAUSSCHLUSS & DATENSCHUTZ\n\n"
            "WBS CRUSH ist eine anonyme Spaßplattform für Studierende.\n\n"
            "🔒 DEINE PRIVATSPHÄRE:\n"
            "✅ Alles ist vollständig vertraulich\n"
            "✅ Niemand erfährt, auf wen du einen Crush hast\n"
            "✅ Dein Crush wird nie verraten, außer es ist gegenseitig\n\n"
            "🛡️ WARUM VERIFIZIEREN WIR IDENTITÄTEN?\n"
            "Um Identitätsdiebstahl zu verhindern.\n\n"
            "📌 REGELN:\n"
            "• Sei respektvoll — kein Drama bitte\n"
            "• Admin kann unangemessene Inhalte entfernen\n\n"
            "Bist du einverstanden?"
        ),
        "agree": "✅ Zustimmen",
        "disagree": "❌ Ablehnen",
        "ask_name": "Bitte gib deinen vollständigen Namen auf Englisch ein:",
        "ask_gender": "Was ist dein Geschlecht?",
        "male": "Männlich",
        "female": "Weiblich",
        "submitted": (
            "✅ Anfrage eingereicht!\n\n"
            "Name: {name}\n"
            "Geschlecht: {gender}\n\n"
            "⏳ Warte auf die Genehmigung des Admins."
        ),
        "already": (
            "✅ Du bist bereits registriert!\n\n"
            "Name: {name}\n"
            "Code: {code}\n\n"
            "👉 Geh auf die Website:\n"
            "https://wbscrush.netlify.app\n\n"
            "⚠️ Gib deinen Namen GENAU so ein (Groß-/Kleinschreibung beachten).\n\n"
            "💬 Support: /support"
        ),
        "approved": (
            "🎉 Du wurdest genehmigt!\n\n"
            "Name: {name}\n"
            "Code: {code}\n\n"
            "👉 Geh jetzt auf die Website:\n"
            "https://wbscrush.netlify.app\n\n"
            "⚠️ Gib deinen Namen GENAU so ein.\n\n"
            "💬 Support: /support"
        ),
        "support_ask": "💬 Schreib deine Nachricht und wir melden uns:",
        "support_sent": "✅ Deine Nachricht wurde an den Support gesendet.",
        "support_no_admin": "Support ist derzeit nicht verfügbar.",
        "support_forward": "📩 Support von @{username} ({name}):\n\n{message}",
        "match_with_username": (
            "💞 ES IST EIN MATCH!\n\n"
            "your lips, my lips\napocalypse\n\n"
            "قدر این لحظه رو بدونید\n\n"
            "Telegram ID: @{other_username}"
        ),
        "match_no_username": (
            "💞 ES IST EIN MATCH!\n\n"
            "your lips, my lips\napocalypse\n\n"
            "قدر این لحظه رو بدونید"
        ),
        "song_received": (
            "🎵 Jemand hat dir anonym ein Lied geschickt!\n\n"
            "🎧 {song_name}\n\n"
            "Auf Spotify hören: {spotify_link}\n"
            "Oder auf YouTube suchen: {youtube_link}"
        ),
        "rejected": "❌ Leider wurde deine Anfrage nicht genehmigt.",
        "disagreed": "Du musst zustimmen. Du kannst jederzeit neu starten mit /start",
        "access_denied": "Zugriff verweigert.",
        "no_pending": "Keine ausstehenden Anfragen.",
        "not_found": "Anfrage nicht gefunden.",
        "admin_set": "✅ Du bist jetzt der Admin!",
        "admin_exists": "Admin bereits gesetzt.",
        "not_registered": "Noch nicht registriert. Benutze /start",
    },
    "fa": {
        "welcome": "👋 به WBS CRUSH خوش آمدید!\n\nقبل از ادامه، لطفاً موارد زیر را با دقت بخوانید:",
        "disclaimer": (
            "📋 قوانین و حریم خصوصی\n\n"
            "WBS CRUSH یک پلتفرم ناشناس و سرگرم‌کننده برای دانشجویان است.\n\n"
            "🔒 حریم خصوصی شما:\n"
            "✅ همه چیز کاملاً محرمانه است\n"
            "✅ هیچ‌کس نمی‌فهمد شما روی چه کسی کراش دارید\n"
            "✅ کراش شما هرگز فاش نمی‌شود مگر اینکه دوطرفه باشد\n\n"
            "🛡️ چرا هویت‌سنجی لازم است؟\n"
            "برای جلوگیری از جعل هویت.\n\n"
            "📌 قوانین:\n"
            "• محترمانه رفتار کنید — لطفاً دنبال درام نباشید\n"
            "• ادمین می‌تواند محتوای نامناسب را حذف کند\n\n"
            "آیا موافقید؟"
        ),
        "agree": "✅ موافقم",
        "disagree": "❌ مخالفم",
        "ask_name": "لطفاً اسم کامل خود را به انگلیسی، دقیقاً همان‌طور که در کالج ثبت شده وارد کنید:",
        "ask_gender": "جنسیت شما چیست؟",
        "male": "پسر",
        "female": "دختر",
        "submitted": (
            "✅ درخواست ثبت شد!\n\n"
            "اسم: {name}\n"
            "جنسیت: {gender}\n\n"
            "⏳ لطفاً منتظر تأیید ادمین باشید."
        ),
        "already": (
            "✅ قبلاً ثبت‌نام کرده‌اید!\n\n"
            "اسم: {name}\n"
            "کد: {code}\n\n"
            "👉 برای پیدا کردن کراشتان به سایت بروید:\n"
            "https://wbscrush.netlify.app\n\n"
            "⚠️ اسم را دقیقاً همان‌طور که بالا نوشته شده وارد کنید.\n\n"
            "💬 پشتیبانی: /support"
        ),
        "approved": (
            "🎉 تأیید شدید!\n\n"
            "اسم: {name}\n"
            "کد: {code}\n\n"
            "👉 اکنون به سایت بروید:\n"
            "https://wbscrush.netlify.app\n\n"
            "⚠️ اسم را دقیقاً همان‌طور که بالا نوشته شده وارد کنید.\n\n"
            "💬 پشتیبانی: /support"
        ),
        "support_ask": "💬 پیامتان را بنویسید، در اسرع وقت پاسخ داده می‌شود:",
        "support_sent": "✅ پیام شما به پشتیبانی ارسال شد.",
        "support_no_admin": "پشتیبانی در حال حاضر در دسترس نیست.",
        "support_forward": "📩 پیام پشتیبانی از @{username} ({name}):\n\n{message}",
        "match_with_username": (
            "💞 مچ شدید!\n\n"
            "your lips, my lips\napocalypse\n\n"
            "قدر این لحظه رو بدونید\n\n"
            "Telegram ID: @{other_username}"
        ),
        "match_no_username": (
            "💞 مچ شدید!\n\n"
            "your lips, my lips\napocalypse\n\n"
            "قدر این لحظه رو بدونید"
        ),
        "song_received": (
            "🎵 یه نفر ناشناس برات یه آهنگ فرستاد!\n\n"
            "🎧 {song_name}\n\n"
            "گوش بده در Spotify: {spotify_link}\n"
            "یا جستجو در YouTube: {youtube_link}"
        ),
        "rejected": "❌ متأسفانه درخواست شما تأیید نشد.",
        "disagreed": "باید موافقت کنید. هر زمان می‌توانید با /start دوباره شروع کنید.",
        "access_denied": "دسترسی ندارید.",
        "no_pending": "درخواست در انتظار وجود ندارد.",
        "not_found": "درخواست پیدا نشد.",
        "admin_set": "✅ شما ادمین شدید!",
        "admin_exists": "ادمین قبلاً تنظیم شده.",
        "not_registered": "هنوز ثبت‌نام نکرده‌اید. از /start استفاده کنید.",
    }
}

def gen_code():
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))

def get_lang(context):
    return context.user_data.get('lang', 'en')

def t(context, key, **kwargs):
    lang = get_lang(context)
    text = TEXTS[lang].get(key, TEXTS['en'].get(key, key))
    return text.format(**kwargs) if kwargs else text

async def send_match_notifications(from_name, to_name):
    try:
        from_data = db.collection('sitecodes').document(from_name).get()
        to_data = db.collection('sitecodes').document(to_name).get()
        if not from_data.exists or not to_data.exists:
            return
        from_d = from_data.to_dict()
        to_d = to_data.to_dict()
        from_user_id = from_d.get('user_id')
        to_user_id = to_d.get('user_id')
        from_username = from_d.get('telegram_username', '')
        to_username = to_d.get('telegram_username', '')

        from_lang = 'en'
        to_lang = 'en'
        if from_user_id:
            doc = db.collection('codes').document(from_user_id).get()
            if doc.exists:
                from_lang = doc.to_dict().get('lang', 'en')
        if to_user_id:
            doc = db.collection('codes').document(to_user_id).get()
            if doc.exists:
                to_lang = doc.to_dict().get('lang', 'en')

        global bot_app
        if not bot_app:
            return

        # Notify from_user
        if from_user_id:
            if to_username:
                msg = TEXTS[from_lang]['match_with_username'].format(
                    other_username=to_username
                )
            else:
                msg = TEXTS[from_lang]['match_no_username']
            try:
                await bot_app.bot.send_message(chat_id=int(from_user_id), text=msg)
            except Exception as e:
                print(f"Failed to notify from_user: {e}")

        # Notify to_user
        if to_user_id:
            if from_username:
                msg = TEXTS[to_lang]['match_with_username'].format(
                    other_username=from_username
                )
            else:
                msg = TEXTS[to_lang]['match_no_username']
            try:
                await bot_app.bot.send_message(chat_id=int(to_user_id), text=msg)
            except Exception as e:
                print(f"Failed to notify to_user: {e}")

    except Exception as e:
        print(f"Match notification error: {e}")

async def send_song_notification(to_name, song_name):
    """Send anonymous song to a user."""
    try:
        to_data = db.collection('sitecodes').document(to_name).get()
        if not to_data.exists:
            return False
        to_d = to_data.to_dict()
        to_user_id = to_d.get('user_id')
        if not to_user_id:
            return False

        to_lang = 'en'
        doc = db.collection('codes').document(to_user_id).get()
        if doc.exists:
            to_lang = doc.to_dict().get('lang', 'en')

        encoded = quote(song_name)
        spotify_link = f"https://open.spotify.com/search/{encoded}"
        youtube_link = f"https://www.youtube.com/results?search_query={encoded}"

        global bot_app
        if not bot_app:
            return False

        # Try iTunes API for artwork and metadata
        import urllib.request
        itunes_url = f"https://itunes.apple.com/search?term={encoded}&media=music&limit=1"
        artwork_url = None
        display_name = song_name
        artist_name = None
        try:
            with urllib.request.urlopen(itunes_url, timeout=5) as resp:
                itunes_data = json.loads(resp.read().decode())
                if itunes_data.get('resultCount', 0) > 0:
                    result = itunes_data['results'][0]
                    display_name = result.get('trackName', song_name)
                    artist_name = result.get('artistName', '')
                    artwork_url = result.get('artworkUrl100', '').replace('100x100', '600x600')
        except Exception:
            pass

        # Build caption
        if artist_name:
            caption = TEXTS[to_lang]['song_received'].format(
                song_name=f"{display_name} — {artist_name}",
                spotify_link=spotify_link,
                youtube_link=youtube_link
            )
        else:
            caption = TEXTS[to_lang]['song_received'].format(
                song_name=display_name,
                spotify_link=spotify_link,
                youtube_link=youtube_link
            )

        # Send with photo if available
        if artwork_url:
            try:
                await bot_app.bot.send_photo(
                    chat_id=int(to_user_id),
                    photo=artwork_url,
                    caption=caption
                )
                return True
            except Exception:
                pass

        # Fallback to text only
        await bot_app.bot.send_message(chat_id=int(to_user_id), text=caption)
        return True

    except Exception as e:
        print(f"Song notification error: {e}")
        return False

class HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(b'{"status":"ok"}')

    def do_POST(self):
        parsed = urlparse(self.path)
        content_length = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(content_length)

        try:
            data = json.loads(body)
        except Exception:
            self.send_response(400)
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(b'{"error":"invalid json"}')
            return

        if parsed.path == '/match':
            if data.get('secret') != MATCH_SECRET:
                self.send_response(403)
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                self.wfile.write(b'{"error":"forbidden"}')
                return
            from_name = data.get('from_name', '')
            to_name = data.get('to_name', '')
            if from_name and to_name:
                import asyncio
                loop = asyncio.new_event_loop()
                loop.run_until_complete(send_match_notifications(from_name, to_name))
                loop.close()
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(b'{"status":"sent"}')

        elif parsed.path == '/song':
            if data.get('secret') != MATCH_SECRET:
                self.send_response(403)
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                self.wfile.write(b'{"error":"forbidden"}')
                return
            to_name = data.get('to_name', '')
            song_name = data.get('song_name', '')
            if to_name and song_name:
                import asyncio
                loop = asyncio.new_event_loop()
                result = loop.run_until_complete(send_song_notification(to_name, song_name))
                loop.close()
                if result:
                    self.send_response(200)
                    self.send_header('Access-Control-Allow-Origin', '*')
                    self.end_headers()
                    self.wfile.write(b'{"status":"sent"}')
                else:
                    self.send_response(404)
                    self.send_header('Access-Control-Allow-Origin', '*')
                    self.end_headers()
                    self.wfile.write(b'{"error":"user not found"}')
            else:
                self.send_response(400)
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                self.wfile.write(b'{"error":"missing fields"}')
        else:
            self.send_response(404)
            self.end_headers()

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'POST, GET, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()

    def log_message(self, format, *args):
        pass

def run_health_server():
    port = int(os.environ.get("PORT", 10000))
    server = HTTPServer(("0.0.0.0", port), HealthHandler)
    server.serve_forever()

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.effective_user.id)
    existing = db.collection('codes').document(user_id).get()
    if existing.exists:
        data = existing.to_dict()
        lang = data.get('lang', 'en')
        context.user_data['lang'] = lang
        keyboard = InlineKeyboardMarkup([[InlineKeyboardButton("🌐 Website", url="https://wbscrush.netlify.app")]])
        await update.message.reply_text(
            TEXTS[lang]['already'].format(name=data['name'], code=data['code']),
            reply_markup=keyboard
        )
        return ConversationHandler.END

    keyboard = [["English", "Deutsch", "فارسی"]]
    reply_markup = ReplyKeyboardMarkup(keyboard, one_time_keyboard=True, resize_keyboard=True)
    await update.message.reply_text(
        "Please choose your language:\nSprache wählen:\nزبان را انتخاب کنید:",
        reply_markup=reply_markup
    )
    return CHOOSE_LANG

async def choose_lang(update: Update, context: ContextTypes.DEFAULT_TYPE):
    choice = update.message.text
    if choice == "Deutsch":
        context.user_data['lang'] = 'de'
    elif choice == "فارسی":
        context.user_data['lang'] = 'fa'
    else:
        context.user_data['lang'] = 'en'

    keyboard = [[t(context, 'agree'), t(context, 'disagree')]]
    reply_markup = ReplyKeyboardMarkup(keyboard, one_time_keyboard=True, resize_keyboard=True)
    await update.message.reply_text(t(context, 'welcome'), reply_markup=ReplyKeyboardRemove())
    await update.message.reply_text(t(context, 'disclaimer'), reply_markup=reply_markup)
    return SHOW_DISCLAIMER

async def show_disclaimer(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = get_lang(context)
    if update.message.text == TEXTS[lang]['agree']:
        await update.message.reply_text(t(context, 'ask_name'), reply_markup=ReplyKeyboardRemove())
        return ASK_NAME
    else:
        await update.message.reply_text(t(context, 'disagreed'), reply_markup=ReplyKeyboardRemove())
        return ConversationHandler.END

async def ask_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data['name'] = update.message.text.strip()
    lang = get_lang(context)
    keyboard = [[TEXTS[lang]['male'], TEXTS[lang]['female']]]
    reply_markup = ReplyKeyboardMarkup(keyboard, one_time_keyboard=True, resize_keyboard=True)
    await update.message.reply_text(t(context, 'ask_gender'), reply_markup=reply_markup)
    return ASK_GENDER

async def ask_gender(update: Update, context: ContextTypes.DEFAULT_TYPE):
    name = context.user_data.get('name', '')
    gender_text = update.message.text.strip()
    lang = get_lang(context)
    user_id = str(update.effective_user.id)

    if gender_text in [TEXTS[lang]['female'], TEXTS['en']['female'], TEXTS['de']['female'], "دختر"]:
        gender = 'female'
    else:
        gender = 'male'

    existing = db.collection('codes').document(user_id).get()
    if existing.exists:
        data = existing.to_dict()
        keyboard = InlineKeyboardMarkup([[InlineKeyboardButton("🌐 Website", url="https://wbscrush.netlify.app")]])
        await update.message.reply_text(
            TEXTS[lang]['already'].format(name=data['name'], code=data['code']),
            reply_markup=keyboard
        )
        return ConversationHandler.END

    db.collection('pending').document(user_id).set({
        'name': name, 'gender': gender, 'lang': lang,
        'user_id': user_id,
        'telegram_username': update.effective_user.username or '',
        'telegram_id': user_id,
    })

    await update.message.reply_text(
        t(context, 'submitted', name=name, gender=gender_text),
        reply_markup=ReplyKeyboardRemove()
    )

    admin_doc = db.collection('config').document('admin').get()
    if admin_doc.exists:
        admin_id = admin_doc.to_dict().get('chat_id')
        if admin_id:
            username = update.effective_user.username or 'none'
            await context.bot.send_message(
                chat_id=admin_id,
                text=(
                    f"📬 New registration request:\n\n"
                    f"Name: {name}\n"
                    f"Gender: {gender}\n"
                    f"ID: {user_id}\n"
                    f"Username: @{username}\n\n"
                    f"Approve: /approve {user_id}\n"
                    f"Reject: /reject {user_id}"
                )
            )
    return ConversationHandler.END

async def approve(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id_str = str(update.effective_user.id)
    admin_doc = db.collection('config').document('admin').get()
    if not admin_doc.exists or admin_doc.to_dict().get('chat_id') != user_id_str:
        await update.message.reply_text("Access denied.")
        return

    if not context.args:
        await update.message.reply_text("Usage: /approve <user_id>")
        return

    target_id = context.args[0]
    pending = db.collection('pending').document(target_id).get()
    if not pending.exists:
        await update.message.reply_text("Request not found.")
        return

    data = pending.to_dict()
    name = data['name']
    gender = data.get('gender', 'male')
    lang = data.get('lang', 'en')
    code = gen_code()

    db.collection('codes').document(target_id).set({
        'name': name, 'code': code, 'gender': gender,
        'lang': lang, 'user_id': target_id,
        'telegram_username': data.get('telegram_username', ''),
    })
    db.collection('sitecodes').document(name).set({
        'code': code, 'gender': gender,
        'user_id': target_id, 'name': name,
        'telegram_username': data.get('telegram_username', ''),
    })
    db.collection('config').document('names').set(
        {'list': fs.ArrayUnion([name])}, merge=True
    )
    db.collection('pending').document(target_id).delete()

    keyboard = InlineKeyboardMarkup([[InlineKeyboardButton("🌐 Website", url="https://wbscrush.netlify.app")]])
    await context.bot.send_message(
        chat_id=int(target_id),
        text=TEXTS[lang]['approved'].format(name=name, code=code),
        reply_markup=keyboard
    )
    await update.message.reply_text(f"✅ {name} approved.")

async def reject(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id_str = str(update.effective_user.id)
    admin_doc = db.collection('config').document('admin').get()
    if not admin_doc.exists or admin_doc.to_dict().get('chat_id') != user_id_str:
        await update.message.reply_text("Access denied.")
        return

    if not context.args:
        await update.message.reply_text("Usage: /reject <user_id>")
        return

    target_id = context.args[0]
    pending = db.collection('pending').document(target_id).get()
    if not pending.exists:
        await update.message.reply_text("Request not found.")
        return

    data = pending.to_dict()
    lang = data.get('lang', 'en')
    db.collection('pending').document(target_id).delete()
    await context.bot.send_message(chat_id=int(target_id), text=TEXTS[lang]['rejected'])
    await update.message.reply_text(f"❌ {data['name']} rejected.")

async def pending_list(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id_str = str(update.effective_user.id)
    admin_doc = db.collection('config').document('admin').get()
    if not admin_doc.exists or admin_doc.to_dict().get('chat_id') != user_id_str:
        await update.message.reply_text("Access denied.")
        return

    pendings = list(db.collection('pending').stream())
    if not pendings:
        await update.message.reply_text("No pending requests.")
        return

    text = "📬 Pending requests:\n\n"
    for p in pendings:
        d = p.to_dict()
        text += f"• {d['name']} ({d.get('gender','?')}) @{d.get('telegram_username','—')}\n  /approve {d['user_id']}\n  /reject {d['user_id']}\n\n"
    await update.message.reply_text(text)

async def setup_admin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id_str = str(update.effective_user.id)
    admin_doc = db.collection('config').document('admin').get()
    if admin_doc.exists:
        await update.message.reply_text("Admin already set.")
        return
    db.collection('config').document('admin').set({'chat_id': user_id_str})
    await update.message.reply_text("✅ You are now the admin!")

async def mycode(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id_str = str(update.effective_user.id)
    doc = db.collection('codes').document(user_id_str).get()
    if doc.exists:
        d = doc.to_dict()
        lang = d.get('lang', 'en')
        keyboard = InlineKeyboardMarkup([[InlineKeyboardButton("🌐 Website", url="https://wbscrush.netlify.app")]])
        await update.message.reply_text(
            TEXTS[lang]['already'].format(name=d['name'], code=d['code']),
            reply_markup=keyboard
        )
    else:
        await update.message.reply_text("Not registered yet. Use /start")

async def broadcast(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Send a message to all registered users."""
    user_id_str = str(update.effective_user.id)
    admin_doc = db.collection('config').document('admin').get()
    if not admin_doc.exists or admin_doc.to_dict().get('chat_id') != user_id_str:
        await update.message.reply_text("Access denied.")
        return

    if not context.args:
        await update.message.reply_text("Usage: /broadcast <message>")
        return

    message = ' '.join(context.args)
    users = list(db.collection('codes').stream())

    if not users:
        await update.message.reply_text("No registered users found.")
        return

    sent = 0
    failed = 0
    for user in users:
        uid = user.to_dict().get('user_id')
        if uid:
            try:
                await context.bot.send_message(
                    chat_id=int(uid),
                    text=f"📢 {message}"
                )
                sent += 1
            except Exception:
                failed += 1

    await update.message.reply_text(
        f"✅ Broadcast done!\nSent: {sent}\nFailed: {failed}"
    )

async def msg_user(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Send a message to a specific user by name."""
    user_id_str = str(update.effective_user.id)
    admin_doc = db.collection('config').document('admin').get()
    if not admin_doc.exists or admin_doc.to_dict().get('chat_id') != user_id_str:
        await update.message.reply_text("Access denied.")
        return

    if not context.args or len(context.args) < 2:
        await update.message.reply_text("Usage: /msg <name> <message>")
        return

    target_name = context.args[0]
    message = ' '.join(context.args[1:])

    site_doc = db.collection('sitecodes').document(target_name).get()
    if not site_doc.exists:
        await update.message.reply_text(f"User '{target_name}' not found.")
        return

    target_uid = site_doc.to_dict().get('user_id')
    if not target_uid:
        await update.message.reply_text(f"No Telegram ID for '{target_name}'.")
        return

    try:
        await context.bot.send_message(
            chat_id=int(target_uid),
            text=f"📩 {message}"
        )
        await update.message.reply_text(f"✅ Message sent to {target_name}.")
    except Exception as e:
        await update.message.reply_text(f"❌ Failed to send: {e}")

async def countdown(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Set site to countdown mode."""
    user_id_str = str(update.effective_user.id)
    admin_doc = db.collection('config').document('admin').get()
    if not admin_doc.exists or admin_doc.to_dict().get('chat_id') != user_id_str:
        await update.message.reply_text("Access denied.")
        return

    if not context.args:
        await update.message.reply_text("Usage: /countdown <hours>\nExample: /countdown 48")
        return

    try:
        hours = int(context.args[0])
    except ValueError:
        await update.message.reply_text("Please provide a number. Example: /countdown 48")
        return

    import time
    launch_ts = int(time.time()) + (hours * 3600)

    db.collection('config').document('launch').set({
        'mode': 'countdown',
        'launch_time': launch_ts,
        'hours': hours
    })

    await update.message.reply_text(
        f"✅ Countdown set!\n\n"
        f"⏳ Site will go live in {hours} hours.\n"
        f"Use /golive to open the site early."
    )

async def golive(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Set site to live mode."""
    user_id_str = str(update.effective_user.id)
    admin_doc = db.collection('config').document('admin').get()
    if not admin_doc.exists or admin_doc.to_dict().get('chat_id') != user_id_str:
        await update.message.reply_text("Access denied.")
        return

    db.collection('config').document('launch').set({'mode': 'live'})
    await update.message.reply_text("🚀 Site is now LIVE!")

async def support(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id_str = str(update.effective_user.id)
    user_doc = db.collection('codes').document(user_id_str).get()
    lang = 'en'
    name = update.effective_user.first_name or 'Unknown'
    if user_doc.exists:
        lang = user_doc.to_dict().get('lang', 'en')
        name = user_doc.to_dict().get('name', name)

    if not context.args:
        await update.message.reply_text(TEXTS[lang]['support_ask'])
        return

    message = ' '.join(context.args)
    admin_doc = db.collection('config').document('admin').get()
    if not admin_doc.exists:
        await update.message.reply_text(TEXTS[lang]['support_no_admin'])
        return

    admin_id = admin_doc.to_dict().get('chat_id')
    username = update.effective_user.username or 'no_username'

    await context.bot.send_message(
        chat_id=admin_id,
        text=TEXTS['en']['support_forward'].format(
            username=username, name=name, message=message
        )
    )
    await update.message.reply_text(TEXTS[lang]['support_sent'])

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Cancelled.", reply_markup=ReplyKeyboardRemove())
    return ConversationHandler.END

if __name__ == '__main__':
    t_thread = threading.Thread(target=run_health_server, daemon=True)
    t_thread.start()

    bot_app = Application.builder().token(BOT_TOKEN).build()
    conv = ConversationHandler(
        entry_points=[CommandHandler('start', start)],
        states={
            CHOOSE_LANG: [MessageHandler(filters.TEXT & ~filters.COMMAND, choose_lang)],
            SHOW_DISCLAIMER: [MessageHandler(filters.TEXT & ~filters.COMMAND, show_disclaimer)],
            ASK_NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, ask_name)],
            ASK_GENDER: [MessageHandler(filters.TEXT & ~filters.COMMAND, ask_gender)],
        },
        fallbacks=[CommandHandler('cancel', cancel)]
    )
    bot_app.add_handler(conv)
    bot_app.add_handler(CommandHandler('approve', approve))
    bot_app.add_handler(CommandHandler('reject', reject))
    bot_app.add_handler(CommandHandler('pending', pending_list))
    bot_app.add_handler(CommandHandler('adminsetup', setup_admin))
    bot_app.add_handler(CommandHandler('mycode', mycode))
    bot_app.add_handler(CommandHandler('broadcast', broadcast))
    bot_app.add_handler(CommandHandler('msg', msg_user))
    bot_app.add_handler(CommandHandler('countdown', countdown))
    bot_app.add_handler(CommandHandler('golive', golive))
    bot_app.add_handler(CommandHandler('support', support))
    print("Bot is running...")
    bot_app.run_polling()
