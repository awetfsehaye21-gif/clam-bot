import os
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler,
    MessageHandler, filters, ContextTypes
)
from db import (
    init_db, create_user, get_user, approve_user, reject_user,
    set_welcome, add_balance, deduct_balance, get_pending_users,
    get_all_users, get_stats, add_ticket, get_open_tickets,
    reply_ticket, add_transaction, get_agents
)

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
ADMIN_ID = 8697347468
WEBAPP_URL = "https://awetfsehaye21-gif.github.io/clam-bot/"

# ============= AGENT USERNAMES =============
AGENT_USERNAMES = ["awetfsehaye1", "awetfsehaye", "Enblabet", "Aaron_The_KV"]

def is_agent(update):
    u = update.effective_user
    if u.id == ADMIN_ID:
        return True
    if u.username and u.username in AGENT_USERNAMES:
        return True
    return False

def is_admin(update):
    return update.effective_user.id == ADMIN_ID

# ============= START =============
async def start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    if is_admin(update):
        await admin_panel(update, ctx)
        return
    if is_agent(update):
        await agent_panel(update, ctx)
        return
    user = create_user(u.id, u.username, u.first_name)
    if user["approved"]:
        msg = user["welcome_msg"] or f"👋 እንኳን ደህና መጣህ {u.first_name}!\n\n💰 /balance - ብር ማየት\n💵 /deposit - ብር ማስገባት\n💸 /withdraw - ብር ማውጣት\n📩 ማንኛውም መልእክት → Support"
        kb = [[InlineKeyboardButton("📱 Open App", url=WEBAPP_URL)]]
        await update.message.reply_text(msg, reply_markup=InlineKeyboardMarkup(kb))
    else:
        await update.message.reply_text("⏳ ጥያቄህ ተልኳል!\n\nAdmin ሲያረጋግጥ ይፈቀድልሃል።")
        await ctx.bot.send_message(
            ADMIN_ID,
            f"🆕 <b>አዲስ ተጠቃሚ</b>\n\n👤 {u.first_name} (@{u.username or 'N/A'})\n🆔 <code>{u.id}</code>\n\n/approve {u.id}",
            parse_mode="HTML"
        )

# ============= PANELS =============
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

async def agent_panel(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👨‍💼 <b>Agent Panel</b>\n\n"
        "💰 /deposit USER_ID AMOUNT\n"
        "💸 /deduct USER_ID AMOUNT\n"
        "💬 /reply USER_ID MESSAGE\n"
        "📢 /broadcast MESSAGE\n"
        "👥 /users",
        parse_mode="HTML"
    )

# ============= CALLBACKS =============
async def cb_pending(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update): return
    q = update.callback_query; await q.answer()
    users = get_pending_users()
    if not users:
        await q.edit_message_text("✅ ምንም ጠባበቂያ የለም")
        return
    text = "⏳ <b>Pending</b>\n\n"
    for u in users:
        text += f"👤 {u['first_name']} | 🆔 <code>{u['tg_id']}</code>\n"
    await q.edit_message_text(text, parse_mode="HTML")

async def cb_users(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update) and not is_agent(update): return
    q = update.callback_query; await q.answer()
    users = get_all_users()
    text = f"👥 <b>Users ({len(users)})</b>\n\n"
    for u in users[:20]:
        text += f"👤 {u['first_name']} | 💰 {u['balance']:.2f} | 🆔 <code>{u['tg_id']}</code>\n"
    await q.edit_message_text(text, parse_mode="HTML")

async def cb_tickets(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update): return
    q = update.callback_query; await q.answer()
    tickets = get_open_tickets()
    if not tickets:
        await q.edit_message_text("✅ ምንም ticket የለም")
        return
    text = "💬 <b>Open Tickets</b>\n\n"
    for t in tickets[:10]:
        text += f"🎫 #{t['id']} | 🆔 <code>{t['tg_id']}</code>\n💬 {t['message'][:80]}\n\n/reply {t['tg_id']} MESSAGE\n\n"
    await q.edit_message_text(text, parse_mode="HTML")

async def cb_stats(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update): return
    q = update.callback_query; await q.answer()
    s = get_stats()
    text = (
        f"📊 <b>Stats</b>\n\n👥 {s['total']}\n✅ {s['approved']}\n⏳ {s['pending']}\n"
        f"💰 {s['balance']:.2f} ETB\n📜 {s['tx']}\n💬 {s['tickets']}"
    )
    await q.edit_message_text(text, parse_mode="HTML")

# ============= ADMIN COMMANDS =============
async def cmd_pending(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update): return
    users = get_pending_users()
    if not users:
        await update.message.reply_text("✅ ምንም ጠባበቂያ የለም")
        return
    text = "⏳ <b>Pending</b>\n\n"
    for u in users:
        text += f"👤 {u['first_name']} | 🆔 <code>{u['tg_id']}</code>\n"
    await update.message.reply_text(text, parse_mode="HTML")

async def cmd_approve(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update): return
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
    if not is_admin(update): return
    if not ctx.args:
        await update.message.reply_text("አጠቃቀም: /reject USER_ID")
        return
    reject_user(int(ctx.args[0]))
    await update.message.reply_text("❌ ተወግዷል")

async def cmd_setwelcome(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update): return
    if len(ctx.args) < 2:
        await update.message.reply_text("አጠቃቀም: /setwelcome USER_ID MESSAGE")
        return
    set_welcome(int(ctx.args[0]), " ".join(ctx.args[1:]))
    await update.message.reply_text("✅ Welcome set")

# ============= AGENT COMMANDS =============
async def cmd_agent_deposit(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Agent only: /deposit USER_ID AMOUNT"""
    if not is_admin(update) and not is_agent(update):
        return
    if len(ctx.args) < 2:
        await update.message.reply_text("አጠቃቀም: /deposit USER_ID AMOUNT")
        return
    try:
        uid = int(ctx.args[0]); amt = float(ctx.args[1])
    except:
        await update.message.reply_text("❌ ትክክለኛ ቁጥር")
        return
    add_balance(uid, amt)
    await update.message.reply_text(f"✅ {uid} +{amt} ETB")
    try:
        u = get_user(uid)
        await ctx.bot.send_message(uid, f"✅ እንኳን ደስ አለዎት!\n💰 {amt} ብር ገቢ ሆኗል!\n💳 አሁን ያለዎ: {u['balance']:.2f} ETB")
    except: pass

async def cmd_agent_deduct(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Agent only: /deduct USER_ID AMOUNT"""
    if not is_admin(update) and not is_agent(update):
        return
    if len(ctx.args) < 2:
        await update.message.reply_text("አጠቃቀም: /deduct USER_ID AMOUNT")
        return
    try:
        uid = int(ctx.args[0]); amt = float(ctx.args[1])
    except:
        await update.message.reply_text("❌ ትክክለኛ ቁጥር")
        return
    u = get_user(uid)
    if not u:
        await update.message.reply_text("❌ ተጠቃሚ አልተገኘም")
        return
    if amt > u["balance"]:
        await update.message.reply_text(f"❌ Balance በቂ አይደለም! (Balance: {u['balance']:.2f})")
        return
    deduct_balance(uid, amt)
    await update.message.reply_text(f"✅ {uid} -{amt} ETB")
    try:
        await ctx.bot.send_message(uid, f"⚠️ {amt} ብር ተቀንሷል!\n💳 አሁን ያለዎ: {get_user(uid)['balance']:.2f} ETB")
    except: pass

async def cmd_agent_reply(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Agent only: /reply USER_ID MESSAGE"""
    if not is_admin(update) and not is_agent(update):
        return
    if len(ctx.args) < 2:
        await update.message.reply_text("አጠቃቀም: /reply USER_ID MESSAGE")
        return
    try:
        uid = int(ctx.args[0])
    except:
        await update.message.reply_text("❌ ትክክለኛ ID")
        return
    msg = " ".join(ctx.args[1:])
    try:
        await ctx.bot.send_message(uid, f"📩 <b>ምላሽ ከ Agent:</b>\n\n{msg}", parse_mode="HTML")
        await update.message.reply_text(f"✅ ወደ {uid} ተልኳል!")
    except Exception as e:
        await update.message.reply_text(f"❌ Error: {e}")

async def cmd_agent_broadcast(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Agent only: /broadcast MESSAGE"""
    if not is_admin(update) and not is_agent(update):
        return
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

async def cmd_agent_users(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Agent only: /users"""
    if not is_admin(update) and not is_agent(update):
        return
    users = get_all_users()
    text = f"👥 <b>Users ({len(users)})</b>\n\n"
    for u in users[:30]:
        text += f"👤 {u['first_name']} | 💰 {u['balance']:.2f} | 🆔 <code>{u['tg_id']}</code>\n"
    await update.message.reply_text(text, parse_mode="HTML")

# ============= USER COMMANDS =============
async def cmd_balance(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    u = get_user(update.effective_user.id)
    if not u or not u["approved"]:
        return
    await update.message.reply_text(
        f"💰 <b>Balance</b>\n\n💳 {u['balance']:.2f} ETB\n🆔 BET ID: <code>{u['bet_id']}</code>",
        parse_mode="HTML"
    )

async def cmd_user_deposit(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """User only: /deposit AMOUNT"""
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
            return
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
        f"እባክዎ {agent} ጋር ይነጋገሩ።",
        parse_mode="HTML"
    )
    await ctx.bot.send_message(
        ADMIN_ID,
        f"📩 <b>አዲስ Deposit ጥያቄ</b>\n\n"
        f"👤 {u.first_name} (@{u.username or 'N/A'})\n🆔 <code>{u.id}</code>\n"
        f"💰 {amt} ETB\n👤 Agent: {agent}\n\n"
        f"ለማረጋገጥ: /deposit {u.id} {amt}",
        parse_mode="HTML"
    )

async def cmd_withdraw(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    u = get_user(update.effective_user.id)
    if not u or not u["approved"]:
        return
    if not ctx.args:
        await update.message.reply_text("💸 <b>Withdraw</b>\n\nመጠን ጻፍ፦ /withdraw 350", parse_mode="HTML")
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
        f"💸 <b>Withdraw ጥያቄ</b>\n\n👤 {u['first_name']} | 🆔 <code>{u.id}</code>\n💰 {amt} ETB\n💳 {u['phone'] or 'N/A'}",
        parse_mode="HTML"
    )

async def cmd_help(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "📖 <b>Help</b>\n\n"
        "💰 /balance - ብር ማየት\n"
        "💵 /deposit - ብር ማስገባት\n"
        "💸 /withdraw - ብር ማውጣት\n"
        "📩 ማንኛውም መልእክት/ፎቶ → Support",
        parse_mode="HTML"
    )

# ============= MESSAGE HANDLER =============
async def handle_message(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    if is_admin(update) or is_agent(update): return
    user = get_user(u.id)
    if not user or not user["approved"]: return
    
    if update.message.text:
        tid = add_ticket(u.id, update.message.text)
        await update.message.reply_text(f"✅ መልእክትህ ተልኳል!")
        await ctx.bot.send_message(
            ADMIN_ID,
            f"📩 <b>አዲስ መልእክት</b>\n\n👤 {u.first_name} (@{u.username or 'N/A'})\n🆔 <code>{u.id}</code>\n🎫 Ticket #{tid}\n\n💬 {update.message.text}\n\n/reply {u.id} MESSAGE",
            parse_mode="HTML"
        )
    if update.message.photo:
        photo = update.message.photo[-1].file_id
        caption = update.message.caption or ""
        tid = add_ticket(u.id, f"[Photo] {caption}")
        await update.message.reply_text("✅ ፎቶ ተልኳል!")
        await ctx.bot.send_photo(
            ADMIN_ID, photo,
            caption=f"📸 <b>ፎቶ ከ {u.first_name}</b>\n👤 @{u.username or 'N/A'}\n🆔 <code>{u.id}</code>\n🎫 #{tid}\n\n{caption}",
            parse_mode="HTML"
        )
    if update.message.document:
        doc = update.message.document.file_id
        caption = update.message.caption or ""
        tid = add_ticket(u.id, f"[Document] {caption}")
        await update.message.reply_text("✅ ፋይል ተልኳል!")
        await ctx.bot.send_document(
            ADMIN_ID, doc,
            caption=f"📎 <b>ፋይል ከ {u.first_name}</b>\n👤 @{u.username or 'N/A'}\n🆔 <code>{u.id}</code>\n🎫 #{tid}\n\n{caption}",
            parse_mode="HTML"
        )

# ============= MAIN =============
def main():
    if not BOT_TOKEN:
        raise SystemExit("BOT_TOKEN is not set. Add it to this service's variables.")
    init_db()
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", cmd_help))
    app.add_handler(CommandHandler("balance", cmd_balance))
    app.add_handler(CommandHandler("withdraw", cmd_withdraw))
    app.add_handler(CommandHandler("pending", cmd_pending))
    app.add_handler(CommandHandler("approve", cmd_approve))
    app.add_handler(CommandHandler("reject", cmd_reject))
    app.add_handler(CommandHandler("setwelcome", cmd_setwelcome))
    # Agent-only
    app.add_handler(CommandHandler("deduct", cmd_agent_deduct))
    app.add_handler(CommandHandler("reply", cmd_agent_reply))
    app.add_handler(CommandHandler("broadcast", cmd_agent_broadcast))
    app.add_handler(CommandHandler("users", cmd_agent_users))
    # Deposit: user vs agent
    async def deposit_router(update, ctx):
        if is_admin(update) or is_agent(update):
            await cmd_agent_deposit(update, ctx)
        else:
            await cmd_user_deposit(update, ctx)
    app.add_handler(CommandHandler("deposit", deposit_router))
    app.add_handler(CallbackQueryHandler(cb_pending, pattern="^pending$"))
    app.add_handler(CallbackQueryHandler(cb_users, pattern="^users$"))
    app.add_handler(CallbackQueryHandler(cb_tickets, pattern="^tickets$"))
    app.add_handler(CallbackQueryHandler(cb_stats, pattern="^stats$"))
    app.add_handler(CallbackQueryHandler(cb_deposit_agent, pattern="^dep_"))
    app.add_handler(MessageHandler(filters.TEXT | filters.PHOTO | filters.Document.ALL, handle_message))
    print("Bot ተጀምሯል ✅")
    app.run_polling()

if __name__ == "__main__":
    main()
