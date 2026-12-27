import os
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler,
    MessageHandler, filters, ContextTypes, ConversationHandler
)
from db import (
    init_db, create_user, get_user, approve_user, reject_user,
    set_welcome, add_balance, deduct_balance, get_pending_users,
    get_all_users, get_stats, add_ticket, get_open_tickets,
    reply_ticket, add_transaction, get_agents
)

BOT_TOKEN = "9115681739:AAGWpFIXrQI4QwLouiTAaPBP0h2jaxmfsVg"
ADMIN_ID = 8697347468
WEBAPP_URL = "https://awetfsehaye21-gif.github.io/clam-bot/"

DEPOSIT_AMOUNT, DEPOSIT_AGENT, WITHDRAW_AMOUNT = range(3)

async def start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    if u.id == ADMIN_ID:
        await admin_panel(update, ctx)
        return
    user = create_user(u.id, u.username, u.first_name)
    if user["approved"]:
        msg = user["welcome_msg"] or f"👋 እንኳን ደህና መጣህ {u.first_name}!\n\n💰 /balance - ብር ማየት\n💵 /deposit - ብር ማስገባት\n💸 /withdraw - ብር ማውጣት"
        kb = [[InlineKeyboardButton("📱 Open App", url=WEBAPP_URL)]]
        await update.message.reply_text(msg, reply_markup=InlineKeyboardMarkup(kb))
    else:
        await update.message.reply_text("⏳ ጥያቄህ ተልኳል!\n\nአስተዳዳሪ ሲያረጋግጥ ይፈቀድልሃል።")
        await ctx.bot.send_message(
            ADMIN_ID,
            f"🆕 <b>አዲስ ተጠቃሚ ጥያቄ</b>\n\n👤 {u.first_name} (@{u.username or 'N/A'})\n🆔 <code>{u.id}</code>\n\n/approve {u.id}",
            parse_mode="HTML"
        )

async def admin_panel(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    s = get_stats()
    text = (
        f"👑 <b>ENBLA BET - Admin Panel</b>\n\n"
        f"👥 Total: {s['total']}\n✅ Approved: {s['approved']}\n⏳ Pending: {s['pending']}\n"
        f"💰 Balance: {s['balance']:.2f} ETB\n📜 Tx: {s['tx']}\n💬 Tickets: {s['tickets']}"
    )
    kb = InlineKeyboardMarkup([
        [InlineKeyboardButton("📋 Pending", callback_data="pending"),
         InlineKeyboardButton("👥 Users", callback_data="users")],
        [InlineKeyboardButton("📊 Stats", callback_data="stats"),
         InlineKeyboardButton("🎫 Tickets", callback_data="tickets")],
    ])
    await update.message.reply_text(text, parse_mode="HTML", reply_markup=kb)

async def cb_pending(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query; await q.answer()
    users = get_pending_users()
    if not users:
        await q.edit_message_text("✅ ምንም ጠባበቂያ የለም")
        return
    text = "⏳ <b>ጠባበቂያ ተጠቃሚዎች</b>\n\n"
    for u in users:
        text += f"👤 {u['first_name']} | 🆔 <code>{u['tg_id']}</code>\n"
    await q.edit_message_text(text, parse_mode="HTML")

async def cb_users(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query; await q.answer()
    users = get_all_users()
    text = f"👥 <b>ተፈቃድ ያላቸው ({len(users)})</b>\n\n"
    for u in users[:20]:
        text += f"👤 {u['first_name']} | 💰 {u['balance']:.2f} | 🆔 <code>{u['tg_id']}</code>\n"
    await q.edit_message_text(text, parse_mode="HTML")

async def cb_tickets(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query; await q.answer()
    tickets = get_open_tickets()
    if not tickets:
        await q.edit_message_text("✅ ምንም ticket የለም")
        return
    text = "💬 <b>Open Tickets</b>\n\n"
    for t in tickets[:10]:
        text += f"🎫 #{t['id']} | 🆔 <code>{t['tg_id']}</code>\n💬 {t['message'][:80]}\n\n"
    await q.edit_message_text(text, parse_mode="HTML")

async def cb_stats(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query; await q.answer()
    s = get_stats()
    text = (
        f"📊 <b>Stats</b>\n\n👥 {s['total']}\n✅ {s['approved']}\n⏳ {s['pending']}\n"
        f"💰 {s['balance']:.2f} ETB\n📜 {s['tx']}\n💬 {s['tickets']}"
    )
    await q.edit_message_text(text, parse_mode="HTML")

async def cmd_pending(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID: return
    users = get_pending_users()
    if not users:
        await update.message.reply_text("✅ ምንም ጠባበቂያ የለም")
        return
    text = "⏳ <b>Pending</b>\n\n"
    for u in users:
        text += f"👤 {u['first_name']} | 🆔 <code>{u['tg_id']}</code>\n"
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
    reject_user(int(ctx.args[0]))
    await update.message.reply_text(f"❌ ተወግዷል")

async def cmd_setwelcome(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID: return
    if len(ctx.args) < 2:
        await update.message.reply_text("አጠቃቀም: /setwelcome USER_ID MESSAGE")
        return
    set_welcome(int(ctx.args[0]), " ".join(ctx.args[1:]))
    await update.message.reply_text("✅ Welcome set")

async def cmd_addbalance(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID: return
    if len(ctx.args) < 2:
        await update.message.reply_text("አጠቃቀም: /addbalance USER_ID AMOUNT")
        return
    uid = int(ctx.args[0]); amt = float(ctx.args[1])
    add_balance(uid, amt)
    await update.message.reply_text(f"✅ {uid} +{amt} ETB")
    try: await ctx.bot.send_message(uid, f"✅ እንኳን ደስ አለዎት!\n💰 {amt} ብር ገቢ ሆኗል!")
    except: pass

async def cmd_reply(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID: return
    if len(ctx.args) < 2:
        await update.message.reply_text("አጠቃቀም: /reply TICKET_ID MESSAGE")
        return
    tid = int(ctx.args[0]); msg = " ".join(ctx.args[1:])
    t = reply_ticket(tid, msg)
    if not t:
        await update.message.reply_text("❌ Ticket አልተገኘም")
        return
    await update.message.reply_text(f"✅ Reply sent")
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
    await update.message.reply_text(f"✅ {sent} ተልኳል")

async def cmd_balance(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    u = get_user(update.effective_user.id)
    if not u or not u["approved"]:
        return
    await update.message.reply_text(
        f"💰 <b>Balance</b>\n\n💳 {u['balance']:.2f} ETB\n🆔 BET ID: <code>{u['bet_id']}</code>",
        parse_mode="HTML"
    )

async def cmd_deposit(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    u = get_user(update.effective_user.id)
    if not u or not u["approved"]:
        return
    if ctx.args:
        try:
            amt = float(ctx.args[0])
            if amt < 10:
                await update.message.reply_text("❌ ቢያንስ 10 ETB")
                return
            ctx.user_data["dep_amt"] = amt
            agents = get_agents()
            kb = [[InlineKeyboardButton(f"{a['username']} ({a['agent_id']})", callback_data=f"dep_{a['username']}_{a['agent_id']}")] for a in agents]
            await update.message.reply_text(f"💰 <b>Deposit {amt} ETB</b>\n\nAgent ይምረጡ፦", parse_mode="HTML", reply_markup=InlineKeyboardMarkup(kb))
            return DEPOSIT_AGENT
        except: pass
    await update.message.reply_text("💰 <b>Deposit</b>\n\nመጠን ጻፍ፦ /deposit 100", parse_mode="HTML")

async def cb_deposit_agent(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query; await q.answer()
    parts = q.data.split("_")
    agent = parts[1]; agent_id = parts[2]
    amt = ctx.user_data.get("dep_amt", 0)
    u = q.from_user
    add_transaction(u.id, "deposit", amt, "Telebirr", agent, agent_id, "")
    await q.edit_message_text(
        f"✅ <b>Deposit ጥያቄ ተልኳል!</b>\n\n"
        f"💰 {amt} ETB\n👤 Agent: {agent}\n🆔 {agent_id}\n\n"
        f"እባክዎ {agent} ጋር ይነጋገሩ።\n"
        f"Agent ሲያረጋግጥ ብር ይጨመራል።",
        parse_mode="HTML"
    )
    await ctx.bot.send_message(
        ADMIN_ID,
        f"📩 <b>አዲስ Deposit ጥያቄ</b>\n\n"
        f"👤 {u.first_name} (@{u.username or 'N/A'})\n🆔 <code>{u.id}</code>\n"
        f"💰 {amt} ETB\n👤 Agent: {agent}\n\n"
        f"ለማረጋገጥ: /addbalance {u.id} {amt}",
        parse_mode="HTML"
    )

async def cmd_withdraw(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    u = get_user(update.effective_user.id)
    if not u or not u["approved"]:
        return
    if not ctx.args:
        await update.message.reply_text("💸 <b>Withdraw</b>\n\nመጠን ጻፍ፦ /withdraw 100", parse_mode="HTML")
        return
    try:
        amt = float(ctx.args[0])
    except:
        await update.message.reply_text("❌ ትክክለኛ መጠን")
        return
    if amt < 350:
        await update.message.reply_text("❌ ቢያንስ 350 ETB")
        return
    if amt > u["balance"]:
        await update.message.reply_text(f"❌ ብር የለህም!\n💳 Balance: {u['balance']:.2f} ETB")
        return
    deduct_balance(u.id, amt)
    await update.message.reply_text(f"✅ Withdraw ጥያቄ ተልኳል!\n💰 {amt} ETB ተቀንሷል።")
    await ctx.bot.send_message(
        ADMIN_ID,
        f"💸 <b>Withdraw ጥያቄ</b>\n\n👤 {u['first_name']} | 🆔 <code>{u.id}</code>\n💰 {amt} ETB",
        parse_mode="HTML"
    )

async def cmd_help(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "📖 <b>Help</b>\n\n"
        "💰 /balance - ብር ማየት\n"
        "💵 /deposit - ብር ማስገባት\n"
        "💸 /withdraw - ብር ማውጣት\n"
        "📩 ማንኛውም መልእክት → Support",
        parse_mode="HTML"
    )

async def handle_message(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    if u.id == ADMIN_ID: return
    user = get_user(u.id)
    if not user or not user["approved"]: return
    tid = add_ticket(u.id, update.message.text)
    await update.message.reply_text(f"✅ መልእክትህ ተልኳል! Ticket #{tid}")
    await ctx.bot.send_message(
        ADMIN_ID,
        f"📩 <b>አዲስ መልእክት</b>\n\n👤 {u.first_name} (@{u.username or 'N/A'})\n🆔 <code>{u.id}</code>\n🎫 #{tid}\n\n💬 {update.message.text}\n\n/reply {tid} MESSAGE",
        parse_mode="HTML"
    )

def main():
    init_db()
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", cmd_help))
    app.add_handler(CommandHandler("balance", cmd_balance))
    app.add_handler(CommandHandler("deposit", cmd_deposit))
    app.add_handler(CommandHandler("withdraw", cmd_withdraw))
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
    app.add_handler(CallbackQueryHandler(cb_deposit_agent, pattern="^dep_"))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    print("Bot ተጀምሯል ✅")
    app.run_polling()

if __name__ == "__main__":
    main()
