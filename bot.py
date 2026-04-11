import os
import random
import string
import firebase_admin
from firebase_admin import credentials, firestore
from telegram import Update, ReplyKeyboardMarkup, ReplyKeyboardRemove
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, filters, ContextTypes, ConversationHandler

# ── CONFIG ──────────────────────────────

BOT_TOKEN = “8460761814:AAEFKop7-xtiFDBtNhZ6jyfth1AxEuJLi6Q”
ADMIN_CHAT_ID = None  # will be set on first /adminsetup

# ── FIREBASE ────────────────────────────

cred = credentials.Certificate(“firebase-key.json”)
firebase_admin.initialize_app(cred)
db = firestore.client()

# ── STATES ──────────────────────────────

ASK_NAME = 1

# ── HELPERS ─────────────────────────────

def gen_code():
return ‘’.join(random.choices(string.ascii_uppercase + string.digits, k=6))

# ── HANDLERS ────────────────────────────

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
await update.message.reply_text(
“👋 سلام! به WBS CRUSH خوش اومدی.\n\n”
“برای ثبت‌نام اسمت رو توی کالج بنویس:”
)
return ASK_NAME

async def ask_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
name = update.message.text.strip()
user_id = str(update.effective_user.id)

```
# Check if already registered
existing = db.collection('codes').document(user_id).get()
if existing.exists:
    data = existing.to_dict()
    await update.message.reply_text(
        f"✅ قبلاً ثبت‌نام کردی!\n\n"
        f"اسم: {data['name']}\n"
        f"کدت: `{data['code']}`\n\n"
        f"این کد رو توی سایت بزن.",
        parse_mode='Markdown'
    )
    return ConversationHandler.END

# Save pending request
db.collection('pending').document(user_id).set({
    'name': name,
    'user_id': user_id,
    'telegram_username': update.effective_user.username or '',
    'status': 'pending'
})

await update.message.reply_text(
    f"✅ درخواستت ثبت شد!\n\n"
    f"اسم: {name}\n\n"
    f"منتظر تأیید ادمین باش. بعد از تأیید کدت رو میفرستم 🔐"
)

# Notify admin
admin_doc = db.collection('config').document('admin').get()
if admin_doc.exists:
    admin_id = admin_doc.to_dict().get('chat_id')
    if admin_id:
        await context.bot.send_message(
            chat_id=admin_id,
            text=f"📬 درخواست جدید:\n\n"
                 f"اسم: {name}\n"
                 f"آیدی: {user_id}\n"
                 f"یوزرنیم: @{update.effective_user.username or 'ندارد'}\n\n"
                 f"برای تأیید بزن:\n`/approve {user_id}`\n"
                 f"برای رد بزن:\n`/reject {user_id}`",
            parse_mode='Markdown'
        )

return ConversationHandler.END
```

async def approve(update: Update, context: ContextTypes.DEFAULT_TYPE):
# Check admin
user_id_str = str(update.effective_user.id)
admin_doc = db.collection(‘config’).document(‘admin’).get()
if not admin_doc.exists or admin_doc.to_dict().get(‘chat_id’) != user_id_str:
await update.message.reply_text(“❌ دسترسی نداری.”)
return

```
if not context.args:
    await update.message.reply_text("Usage: /approve <user_id>")
    return

target_id = context.args[0]
pending = db.collection('pending').document(target_id).get()
if not pending.exists:
    await update.message.reply_text("❌ درخواست پیدا نشد.")
    return

data = pending.to_dict()
name = data['name']
code = gen_code()

# Save to codes collection
db.collection('codes').document(target_id).set({
    'name': name,
    'code': code,
    'user_id': target_id
})

# Also save to site's codes collection (for site verification)
db.collection('sitecodes').document(name).set({
    'code': code,
    'user_id': target_id
})

# Delete from pending
db.collection('pending').document(target_id).delete()

# Notify user
await context.bot.send_message(
    chat_id=int(target_id),
    text=f"🎉 تأیید شدی!\n\n"
         f"اسمت: *{name}*\n"
         f"کدت: `{code}`\n\n"
         f"برو سایت، اسمت رو انتخاب کن و این کد رو بزن 🔐\n"
         f"کد رو به کسی نده!",
    parse_mode='Markdown'
)

await update.message.reply_text(f"✅ {name} تأیید شد و کد فرستاده شد.")
```

async def reject(update: Update, context: ContextTypes.DEFAULT_TYPE):
user_id_str = str(update.effective_user.id)
admin_doc = db.collection(‘config’).document(‘admin’).get()
if not admin_doc.exists or admin_doc.to_dict().get(‘chat_id’) != user_id_str:
await update.message.reply_text(“❌ دسترسی نداری.”)
return

```
if not context.args:
    await update.message.reply_text("Usage: /reject <user_id>")
    return

target_id = context.args[0]
pending = db.collection('pending').document(target_id).get()
if not pending.exists:
    await update.message.reply_text("❌ درخواست پیدا نشد.")
    return

data = pending.to_dict()
db.collection('pending').document(target_id).delete()

await context.bot.send_message(
    chat_id=int(target_id),
    text="❌ متأسفانه درخواستت تأیید نشد."
)
await update.message.reply_text(f"✅ {data['name']} رد شد.")
```

async def pending_list(update: Update, context: ContextTypes.DEFAULT_TYPE):
user_id_str = str(update.effective_user.id)
admin_doc = db.collection(‘config’).document(‘admin’).get()
if not admin_doc.exists or admin_doc.to_dict().get(‘chat_id’) != user_id_str:
await update.message.reply_text(“❌ دسترسی نداری.”)
return

```
pendings = db.collection('pending').stream()
items = list(pendings)
if not items:
    await update.message.reply_text("📭 درخواست در انتظار نداری.")
    return

text = "📬 درخواست‌های در انتظار:\n\n"
for p in items:
    d = p.to_dict()
    text += f"• {d['name']} (ID: {d['user_id']})\n  `/approve {d['user_id']}`\n\n"

await update.message.reply_text(text, parse_mode='Markdown')
```

async def setup_admin(update: Update, context: ContextTypes.DEFAULT_TYPE):
user_id_str = str(update.effective_user.id)
# Only allow if no admin set yet
admin_doc = db.collection(‘config’).document(‘admin’).get()
if admin_doc.exists:
await update.message.reply_text(“❌ ادمین قبلاً تنظیم شده.”)
return
db.collection(‘config’).document(‘admin’).set({‘chat_id’: user_id_str})
await update.message.reply_text(“✅ تو ادمین شدی!”)

async def mycode(update: Update, context: ContextTypes.DEFAULT_TYPE):
user_id_str = str(update.effective_user.id)
doc = db.collection(‘codes’).document(user_id_str).get()
if doc.exists:
d = doc.to_dict()
await update.message.reply_text(
f”✅ اطلاعاتت:\n\nاسم: {d[‘name’]}\nکد: `{d['code']}`”,
parse_mode=‘Markdown’
)
else:
await update.message.reply_text(“❌ هنوز ثبت‌نام نکردی. /start بزن.”)

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
await update.message.reply_text(“لغو شد.”, reply_markup=ReplyKeyboardRemove())
return ConversationHandler.END

# ── MAIN ────────────────────────────────

if **name** == ‘**main**’:
app = ApplicationBuilder().token(BOT_TOKEN).build()

```
conv = ConversationHandler(
    entry_points=[CommandHandler('start', start)],
    states={ASK_NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, ask_name)]},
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
```
