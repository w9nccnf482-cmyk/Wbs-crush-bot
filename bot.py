import os
import random
import string
import json
import firebase_admin
from firebase_admin import credentials, firestore
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, filters, ContextTypes, ConversationHandler

BOT_TOKEN = os.environ.get("BOT_TOKEN")

cred_json = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS_JSON")
cred_dict = json.loads(cred_json)
cred = credentials.Certificate(cred_dict)
firebase_admin.initialize_app(cred)
db = firestore.client()

ASK_NAME = 1

def gen_code():
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.effective_user.id)
    existing = db.collection('codes').document(user_id).get()
    if existing.exists:
        data = existing.to_dict()
        await update.message.reply_text(
            "You are already registered!\n\nName: " + data['name'] + "\nYour code: " + data['code'] + "\n\nUse this code on the website."
        )
        return ConversationHandler.END
    await update.message.reply_text("Welcome to WBS CRUSH!\n\nPlease enter your name as it appears in the college:")
    return ASK_NAME

async def ask_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    name = update.message.text.strip()
    user_id = str(update.effective_user.id)

    existing = db.collection('codes').document(user_id).get()
    if existing.exists:
        data = existing.to_dict()
        await update.message.reply_text("Already registered!\nName: " + data['name'] + "\nCode: " + data['code'])
        return ConversationHandler.END

    db.collection('pending').document(user_id).set({
        'name': name,
        'user_id': user_id,
        'telegram_username': update.effective_user.username or '',
        'status': 'pending'
    })

    await update.message.reply_text("Request submitted!\n\nName: " + name + "\n\nPlease wait for admin approval. You will receive your code soon.")

    admin_doc = db.collection('config').document('admin').get()
    if admin_doc.exists:
        admin_id = admin_doc.to_dict().get('chat_id')
        if admin_id:
            await context.bot.send_message(
                chat_id=admin_id,
                text="New request:\n\nName: " + name + "\nID: " + user_id + "\nUsername: @" + (update.effective_user.username or 'none') + "\n\nApprove: /approve " + user_id + "\nReject: /reject " + user_id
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
    code = gen_code()

    db.collection('codes').document(target_id).set({'name': name, 'code': code, 'user_id': target_id})
    db.collection('sitecodes').document(name).set({'code': code, 'user_id': target_id})
    db.collection('pending').document(target_id).delete()

    await context.bot.send_message(
        chat_id=int(target_id),
        text="Approved!\n\nName: " + name + "\nYour code: " + code + "\n\nGo to the website, select your name, and enter this code. Do not share your code!"
    )
    await update.message.reply_text(name + " approved and code sent.")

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
    db.collection('pending').document(target_id).delete()
    await context.bot.send_message(chat_id=int(target_id), text="Sorry, your request was not approved.")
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
        text += "- " + d['name'] + " (ID: " + d['user_id'] + ")\n  /approve " + d['user_id'] + "\n\n"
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
        await update.message.reply_text("Your info:\n\nName: " + d['name'] + "\nCode: " + d['code'])
    else:
        await update.message.reply_text("Not registered yet. Use /start")

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Cancelled.")
    return ConversationHandler.END

if __name__ == '__main__':
    app = ApplicationBuilder().token(BOT_TOKEN).build()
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
