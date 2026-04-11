import os
import random
import string
import json
import threading
from http.server import HTTPServer, BaseHTTPRequestHandler
import firebase_admin
from firebase_admin import credentials, firestore
from google.cloud import firestore as google_firestore
from telegram import Update, ReplyKeyboardMarkup, ReplyKeyboardRemove
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes, ConversationHandler

BOT_TOKEN = os.environ.get("BOT_TOKEN")

cred_json = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS_JSON")
cred_dict = json.loads(cred_json)
cred = credentials.Certificate(cred_dict)
firebase_admin.initialize_app(cred)
db = firestore.client()

CHOOSE_LANG, SHOW_DISCLAIMER, ASK_NAME, ASK_GENDER = range(4)

TEXTS = {
    "en": {
        "welcome": "Welcome to WBS CRUSH!\n\nPlease read the disclaimer before continuing:",
        "disclaimer": (
            "DISCLAIMER\n\n"
            "This is an anonymous platform for fun.\n"
            "- Be respectful\n"
            "- Your identity is protected\n"
             "- Do not use real names in confessions\n"
            "- Admin can remove inappropriate content\n\n"
            "Do you agree?"
        ),
        "agree": "I Agree",
        "disagree": "I Disagree",
        "ask_name": "Please enter your full name in english as it appears in the college:",
        "ask_gender": "What is your gender?",
        "male": "Male",
        "female": "Female",
        "submitted": "Request submitted!\n\nName: {name}\nGender: {gender}\n\nWait for admin approval. You will receive your code soon.",
        "already": "Already registered!\n\nName: {name}\nCode: {code}\n\ngo to our website to find your crush:**\n"
    "https://wbscrush.netlify.app\n\n"
    "👉 *You can also use the 'Website' button below.*\n\n"
    "⚠️ **Pay close attention to CAPITAL and lower-case letters in your name. You must enter it exactly as it appears here.**",
        "approved": "Approved!\n\nName: {name}\nCode: {code}\n\ngo to our website to find your crush:**\n"
    "https://wbscrush.netlify.app\n\n"
    "👉 *You can also use the 'Website' button below.*\n\n"
    "⚠️ **Pay close attention to CAPITAL and lower-case letters in your name. You must enter it exactly as it appears here.**",
        "rejected": "Sorry, your request was not approved.",
        "disagreed": "You must agree to the disclaimer to use this service.",
        "access_denied": "Access denied.",
        "no_pending": "No pending requests.",
        "not_found": "Request not found.",
        "admin_set": "You are now the admin!",
        "admin_exists": "Admin already set.",
        "not_registered": "Not registered yet. Use /start",
    },
    "de": {
        "welcome": "Willkommen bei WBS CRUSH!\n\nBitte lese den Haftungsausschluss, bevor du fortfährst:",
        "disclaimer": (
            "HAFTUNGSAUSSCHLUSS\n\n"
            "Dies ist eine anonyme Plattform zum Spaß.\n"
            "- Sei respektvoll\n"
            "- Deine Identität ist geschützt\n"
             "- Verwende keine echten Namen in Geständnissen\n"
            "- Admin kann unangemessene Inhalte entfernen\n\n"
            "Bist du einverstanden?"
        ),
        "agree": "Zustimmen",
        "disagree": "Ablehnen",
        "ask_name": "Bitte gib deinen vollständigen Namen auf english ein, wie er in der Hochschule erscheint:",
        "ask_gender": "Was ist dein Geschlecht?",
        "male": "Männlich",
        "female": "Weiblich",
        "submitted": "Anfrage eingereicht!\n\nName: {name}\nGeschlecht: {gender}\n\nWarte auf die Genehmigung des Admins.",
        "already": "Bereits registriert!\n\nName: {name}\nCode: {code}\n\nGehen Sie jetzt auf unsere Website, um Ihren Schwarm zu finden:**\n"
    "https://wbscrush.netlify.app\n\n"
    "👉 *Sie können auch den 'Website'-Button unten verwenden.*\n\n"
    "⚠️ **Achten Sie genau auf GROSS- und Kleinschreibung in Ihrem Namen. Sie müssen ihn genau so eingeben, wie er hier erscheint.**",
        "approved": "Genehmigt!\n\nName: {name}\nCode: {code}\n\nGehen Sie jetzt auf unsere Website, um Ihren Schwarm zu finden:**\n"
    "https://wbscrush.netlify.app\n\n"
    "👉 *Sie können auch den 'Website'-Button unten verwenden.*\n\n"
    "⚠️ **Achten Sie genau auf GROSS- und Kleinschreibung in Ihrem Namen. Sie müssen ihn genau so eingeben, wie er hier erscheint.**",
        "rejected": "Leider wurde deine Anfrage nicht genehmigt.",
        "disagreed": "Du musst dem Haftungsausschluss zustimmen.",
        "access_denied": "Zugriff verweigert.",
        "no_pending": "Keine ausstehenden Anfragen.",
        "not_found": "Anfrage nicht gefunden.",
        "admin_set": "Du bist jetzt der Admin!",
        "admin_exists": "Admin bereits gesetzt.",
        "not_registered": "Noch nicht registriert. Benutze /start",
    },
    "fa": {
        "welcome": "به WBS CRUSH خوش آمدید!\n\nقبل از ادامه، قوانین را بخوانید:",
        "disclaimer": (
            "قوانین\n\n"
            "این یک پلتفرم ناشناس برای سرگرمی است.\n"
            "- محترمانه رفتار کنید\n"
            "- هویت شما محفوظ است\n"
            "- از اسم واقعی در اعترافات استفاده نکنید\n"
            "- ادمین می‌تواند محتوای نامناسب را حذف کند\n\n"
            "آیا موافقید؟"
        ),
        "agree": "موافقم",
        "disagree": "مخالفم",
        "ask_name": "لطفاً اسم کاملت رو به انگلیسی همونطور که توی کالج هست بنویس:",
        "ask_gender": "جنسیت شما چیست؟",
        "male": "پسر",
        "female": "دختر",
        "submitted": "درخواست ثبت شد!\n\nاسم: {name}\nجنسیت: {gender}\n\nمنتظر تأیید ادمین باش. کدت بهت ارسال میشه.",
        "already": "قبلاً ثبت‌نام کردی!\n\nاسم: {name}\nکد: {code}\n\n**اکنون برای پیدا کردن کراش خود به وب‌سایت بروید:**\n"
    "https://wbscrush.netlify.app\n\n"
    "👉 *همچنین می‌توانید از دکمه 'Website' در پایین استفاده کنید.*\n\n"
    "⚠️ **به حروف بزرگ و کوچک در نام خود دقت کنید. باید آن را دقیقاً همان‌طور که اینجا نوشته شده است وارد کنید.**",
        "approved": "تأیید شدی!\n\nاسم: {name}\nکد: {code}\n\n**اکنون برای پیدا کردن کراش خود به وب‌سایت بروید:**\n"
    "https://wbscrush.netlify.app\n\n"
    "👉 *همچنین می‌توانید از دکمه 'Website' در پایین استفاده کنید.*\n\n"
    "⚠️ **به حروف بزرگ و کوچک در نام خود دقت کنید. باید آن را دقیقاً همان‌طور که اینجا نوشته شده است وارد کنید.**",
        "rejected": "متأسفانه درخواستت تأیید نشد.",
        "disagreed": "باید با قوانین موافقت کنی.",
        "access_denied": "دسترسی ندارید.",
        "no_pending": "درخواست در انتظار وجود ندارد.",
        "not_found": "درخواست پیدا نشد.",
        "admin_set": "شما ادمین شدید!",
        "admin_exists": "ادمین قبلاً تنظیم شده.",
        "not_registered": "هنوز ثبت‌نام نکردی. /start بزن",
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

class HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"OK")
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
        await update.message.reply_text(
            TEXTS[lang]['already'].format(name=data['name'], code=data['code'])
        )
        return ConversationHandler.END

    keyboard = [["English", "Deutsch", "فارسی"]]
    reply_markup = ReplyKeyboardMarkup(keyboard, one_time_keyboard=True, resize_keyboard=True)
    await update.message.reply_text("Please choose your language:\nSprache wählen:\nزبان را انتخاب کنید:", reply_markup=reply_markup)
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
    agree_text = TEXTS[lang]['agree']
    if update.message.text == agree_text:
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
        await update.message.reply_text(
            TEXTS[lang]['already'].format(name=data['name'], code=data['code']),
            reply_markup=ReplyKeyboardRemove()
        )
        return ConversationHandler.END

    db.collection('pending').document(user_id).set({
        'name': name,
        'gender': gender,
        'lang': lang,
        'user_id': user_id,
        'telegram_username': update.effective_user.username or '',
    })

    await update.message.reply_text(
        t(context, 'submitted', name=name, gender=gender_text),
        reply_markup=ReplyKeyboardRemove()
    )

    admin_doc = db.collection('config').document('admin').get()
    if admin_doc.exists:
        admin_id = admin_doc.to_dict().get('chat_id')
        if admin_id:
            await context.bot.send_message(
                chat_id=admin_id,
                text="New request:\n\nName: " + name + "\nGender: " + gender + "\nID: " + user_id + "\nUsername: @" + (update.effective_user.username or 'none') + "\n\nApprove: /approve " + user_id + "\nReject: /reject " + user_id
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

    # 1. Save user code
    db.collection('codes').document(target_id).set({
        'name': name, 'code': code, 'gender': gender, 'lang': lang, 'user_id': target_id
    })
    
    # 2. Save site data with name field
    db.collection('sitecodes').document(name).set({
        'code': code, 'gender': gender, 'user_id': target_id, 'name': name
    })
    
    # 3. Add name to config/names list automatically
    db.collection('config').document('names').set({
        'list': google_firestore.ArrayUnion([name])
    }, merge=True)

    # 4. Cleanup pending
    db.collection('pending').document(target_id).delete()

    await context.bot.send_message(
        chat_id=int(target_id),
        text=TEXTS[lang]['approved'].format(name=name, code=code)
    )
    await update.message.reply_text(f"{name} approved and added to site list.")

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
    await update.message.reply_text(data['name'] + " rejected.")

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

    text = "Pending requests:\n\n"
    for p in pendings:
        d = p.to_dict()
        text += "- " + d['name'] + " (" + d.get('gender','?') + ") ID: " + d['user_id'] + "\n  /approve " + d['user_id'] + "\n\n"
    await update.message.reply_text(text)

async def setup_admin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id_str = str(update.effective_user.id)
    admin_doc = db.collection('config').document('admin').get()
    if admin_doc.exists:
        await update.message.reply_text("Admin already set.")
        return
    db.collection('config').document('admin').set({'chat_id': user_id_str})
    await update.message.reply_text("You are now the admin!")

async def mycode(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id_str = str(update.effective_user.id)
    doc = db.collection('codes').document(user_id_str).get()
    if doc.exists:
        d = doc.to_dict()
        lang = d.get('lang', 'en')
        await update.message.reply_text(TEXTS[lang]['already'].format(name=d['name'], code=d['code']))
    else:
        await update.message.reply_text("Not registered yet. Use /start")

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Cancelled.", reply_markup=ReplyKeyboardRemove())
    return ConversationHandler.END

if __name__ == '__main__':
    t_thread = threading.Thread(target=run_health_server, daemon=True)
    t_thread.start()

    app = Application.builder().token(BOT_TOKEN).build()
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
    app.add_handler(conv)
    app.add_handler(CommandHandler('approve', approve))
    app.add_handler(CommandHandler('reject', reject))
    app.add_handler(CommandHandler('pending', pending_list))
    app.add_handler(CommandHandler('adminsetup', setup_admin))
    app.add_handler(CommandHandler('mycode', mycode))
    print("Bot is running...")
    app.run_polling()
