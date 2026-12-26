import os
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler,
    MessageHandler, filters, ContextTypes
)
from db import (
    init_db, create_user, get_user, approve_user, reject_user,
    set_welcome, add_balance, get_pending_users, get_all_users,
    get_stats, add_ticket, get_open_tickets, reply_ticket
)

BOT_TOKEN = "9115681739:AAGWpFIXrQI4QwLouiTAaPBP0h2jaxmfsVg"
ADMIN_ID = 8697347468
WEBAPP_URL = "https://awetfsehaye21-gif.github.io/clam-bot/"

async def start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    if u.id == ADMIN_ID:
        await admin_panel(update, ctx)
        return
    user = create_user(u.id, u.username, u.first_name)
    if user["approved"]:
        msg = user["welcome_msg"] or f"👋 እንኳን ደህና መጣህ {u.first_name}!\n\n🎮 ጨዋታ ለመጀመር Open App ተጭን"
        kb = [[InlineKeyboardButton("📱 Open App", url=WEBAPP_URL)]]
        await update.message.reply_text(msg, reply_markup=InlineKeyboardMarkup(kb))
    else:
        await update.message.reply_text(
            "⏳ ጥያቄህ ተልኳል!\n\nአስተዳዳሪ ሲያረጋግጥ ይፈቀድልሃል።"
        )
        await ctx.bot.send_message(
            ADMIN_ID,
            f"🆕 <b>አዲስ ተጠቃሚ ጥያቄ</b>\n\n"
            f"👤 {u.first_name} (@{u.username or 'N/A'})\n"
            f"🆔 <code>{u.id}</code>\n\n"
            f"ለማፅደቅ: /approve {u.id}\nለውድቅ: /reject {u.id}",
            parse_mode="HTML"
        )

async def admin_panel(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    s = get_stats()
    text = (
        f"👑 <b>ENBLA BET - Admin Panel</b>\n\n"
        f"📊 <b>Statistics:</b>\n"
        f"👥 Total: {s['total']}\n"
        f"✅ Approved: {s['approved']}\n"
        f"⏳ Pending: {s['pending']}\n"
        f"💰 Balance: {s['balance']:.2f} ETB\n"
        f"📜 Tx: {s['tx']}\n"
        f"💬 Tickets: {s['tickets']}"
    )
    kb = InlineKeyboardMarkup([
        [InlineKeyboardButton(f"📋 Pending ({s['pending']})", callback_data="pending"),
         InlineKeyboardButton(f"👥 Users ({s['approved']})", callback_data="users")],
        [InlineKeyboardButton(f"💬 Support ({s['tickets']})", callback_data="tickets"),
         InlineKeyboardButton("📊 Stats", callback_data="stats")],
    ])
    await update.message.reply_text(text, parse_mode="HTML", reply_markup=kb)

async def cb_pending(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query; await q.answer()
    users = get_pending_users()
    if not users:
        await q.edit_message_text("✅ ምንም ጠባበቂያ ተጠቃሚ የለም")
        return
    text = "⏳ <b>ጠባበቂያ ተጠቃሚዎች</b>\n\n"
    for u in users:
        text += f"👤 {u['first_name']} (@{u['username'] or 'N/A'})\n🆔 <code>{u['tg_id']}</code>\n\n"
    await q.edit_message_text(text, parse_mode="HTML")

async def cb_users(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query; await q.answer()
    users = get_all_users()
    text = f"👥 <b>ተፈቃድ ያላቸው ተጠቃሚዎች ({len(users)})</b>\n\n"
    for u in users[:20]:
        text += f"👤 {u['first_name']} | 💰 {u['balance']:.2f} ETB | 🆔 <code>{u['tg_id']}</code>\n"
    await q.edit_message_text(text, parse_mode="HTML")

async def cb_tickets(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query; await q.answer()
    tickets = get_open_tickets()
    if not tickets:
        await q.edit_message_text("✅ ምንም open ticket የለም")
        return
    text = "💬 <b>Open Tickets</b>\n\n"
    for t in tickets[:10]:
        text += f"🎫 #{t['id']} | 🆔 <code>{t['tg_id']}</code>\n💬 {t['message'][:80]}\n\n"
    await q.edit_message_text(text, parse_mode="HTML")

async def cb_stats(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query; await q.answer()
    s = get_stats()
    text = (
        f"📊 <b>Statistics</b>\n\n"
        f"👥 Total: {s['total']}\n"
        f"✅ Approved: {s['approved']}\n"
        f"⏳ Pending: {s['pending']}\n"
        f"💰 Total Balance: {s['balance']:.2f} ETB\n"
        f"📜 Transactions: {s['tx']}\n"
        f"💬 Tickets: {s['tickets']}"
    )
    await q.edit_message_text(text, parse_mode="HTML")

async def cmd_pending(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID: return
    users = get_pending_users()
    if not users:
        await update.message.reply_text("✅ ምንም ጠባበቂያ ተጠቃሚ የለም")
        return
    text = "⏳ <b>ጠባበቂያ ተጠቃሚዎች</b>\n\n"
    for u in users:
        text += f"👤 {u['first_name']} (@{u['username'] or 'N/A'})\n🆔 <code>{u['tg_id']}</code>\n\n"
    await update.message.reply_text(text, parse_mode="HTML")

async def cmd_approve(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID: return
    if not ctx.args:
        await update.message.reply_text("አጠቃቀም: /approve USER_ID")
        return
    uid = int(ctx.args[0])
    approve_user(uid)
    await update.message.reply_text(f"✅ {uid} ተፈቅዷል!")
    try:
        await ctx.bot.send_message(uid, "✅ ተፈቅዷል! ጨዋታ ጀምር 🎮",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("📱 Open App", url=WEBAPP_URL)]]))
    except: pass

async def cmd_reject(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID: return
    if not ctx.args:
        await update.message.reply_text("አጠቃቀም: /reject USER_ID")
        return
    uid = int(ctx.args[0])
    reject_user(uid)
    await update.message.reply_text(f"❌ {uid} ተወግዷል")

async def cmd_setwelcome(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID: return
    if len(ctx.args) < 2:
        await update.message.reply_text("አጠቃቀም: /setwelcome USER_ID MESSAGE")
        return
    uid = int(ctx.args[0])
    msg = " ".join(ctx.args[1:])
    set_welcome(uid, msg)
    await update.message.reply_text(f"✅ Welcome set for {uid}")

async def cmd_addbalance(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID: return
    if len(ctx.args) < 2:
        await update.message.reply_text("አጠቃቀም: /addbalance USER_ID AMOUNT")
        return
    uid = int(ctx.args[0]); amt = float(ctx.args[1])
    add_balance(uid, amt)
    await update.message.reply_text(f"✅ {uid} +{amt} ETB")
    try: await ctx.bot.send_message(uid, f"💰 +{amt} ETB ተጨምሯል!")
    except: pass

async def cmd_reply(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID: return
    if len(ctx.args) < 2:
        await update.message.reply_text("አጠቃቀም: /reply TICKET_ID MESSAGE")
        return
    tid = int(ctx.args[0])
    msg = " ".join(ctx.args[1:])
    t = reply_ticket(tid, msg)
    if not t:
        await update.message.reply_text("❌ Ticket አልተገኘም")
        return
    await update.message.reply_text(f"✅ Reply sent for ticket #{tid}")
    try: await ctx.bot.send_message(t["tg_id"], f"📩 <b>ምላሽ ከ Admin:</b>\n\n{msg}", parse_mode="HTML")
    except: pass

async def cmd_broadcast(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID: return
    if not ctx.args:
        await update.message.reply_text("አጠቃቀም: /broadcast MESSAGE")
        return
    msg = " ".join(ctx.args)
    users = get_all_users()
    sent = 0
    for u in users:
        try:
            await ctx.bot.send_message(u["tg_id"], f"📢 <b>ማስታወቂያ:</b>\n\n{msg}", parse_mode="HTML")
            sent += 1
        except: pass
    await update.message.reply_text(f"✅ ወደ {sent} ተጠቃሚዎች ተልኳል")

async def handle_message(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    if u.id == ADMIN_ID: return
    user = get_user(u.id)
    if not user or not user["approved"]: return
    tid = add_ticket(u.id, update.message.text)
    await update.message.reply_text(f"✅ መልእክትህ ተልኳል! Ticket #{tid}\n\nAdmin ሲመልስ ማሳወቂያ ይደርስሃል።")
    await ctx.bot.send_message(
        ADMIN_ID,
        f"📩 <b>አዲስ መልእክት</b>\n\n"
        f"👤 {u.first_name} (@{u.username or 'N/A'})\n"
        f"🆔 <code>{u.id}</code>\n"
        f"🎫 Ticket #{tid}\n\n"
        f"💬 {update.message.text}\n\n"
        f"ለመመለስ: /reply {tid} MESSAGE",
        parse_mode="HTML"
    )

def main():
    init_db()
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("pending", cmd_pending))
    app.add_handler(CommandHandler("approve", cmd_approve))
    app.add_handler(CommandHandler("reject", cmd_reject))
    app.add_handler(CommandHandler("setwelcome", cmd_setwelcome))
    app.add_handler(CommandHandler("addbalance", cmd_addbalance))
    app.add_handler(CommandHandler("reply", cmd_reply))
    app.add_handler(CommandHandler("broadcast", cmd_broadcast))
    app.add_handler(CallbackQueryHandler(cb_pending, pattern="^pending$"))
    app.add_handler(CallbackQueryHandler(cb_users, pattern="^users$"))
    app.add_handler(CallbackQueryHandler(cb_tickets, pattern="^tickets$"))
    app.add_handler(CallbackQueryHandler(cb_stats, pattern="^stats$"))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    print("Bot ተጀምሯል ✅")
    app.run_polling()

if __name__ == "__main__":
    main()
