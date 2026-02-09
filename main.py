import random, datetime, os
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, InputMediaPhoto
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, filters, ContextTypes, ConversationHandler

# 讀取 Koyeb 的設定
TOKEN = os.getenv("BOT_TOKEN", "8327985885:AAFEEIXmkzkyhtfPaBHDWly0BCaLTfOsE")
GROUP_ID = int(os.getenv("GROUP_ID", "-5282184700"))

SELECT_PRODUCT, SELECT_SPEC, WAIT_CONTACT_INFO = range(3)
PRODUCTS = {
    "p1": {"name": "潮流單品 A", "price": 500, "specs": ["白色-M", "白色-L"], "img": "https://picsum.photos/400/300"},
    "p2": {"name": "精選單品 B", "price": 850, "specs": ["黑色-S", "黑色-M"], "img": "https://picsum.photos/400/301"},
}

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data['cart'], context.user_data['msgs'] = [], []
    media = [InputMediaPhoto(media=f"https://picsum.photos/400/{300+i}", caption="🔥 推薦商品" if i==0 else "") for i in range(5)]
    m1 = await update.message.reply_media_group(media=media)
    kb = [[InlineKeyboardButton(v['name'], callback_data=f"prod_{k}")] for k, v in PRODUCTS.items()]
    m2 = await update.message.reply_text("「對話1」請選擇購買商品：", reply_markup=InlineKeyboardMarkup(kb))
    context.user_data['msgs'].extend([m.message_id for m in m1] + [m2.message_id])
    return SELECT_PRODUCT

async def product_detail(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query; await query.answer()
    pk = query.data.replace("prod_", ""); context.user_data['current_pk'] = pk; p = PRODUCTS[pk]
    m1 = await query.message.reply_photo(photo=p['img'], caption=f"【{p['name']}】\n單價：${p['price']}")
    kb = [[InlineKeyboardButton(s, callback_data=f"spec_{s}")] for s in p['specs']]
    m2 = await query.message.reply_text("「對話2」請選擇規格：", reply_markup=InlineKeyboardMarkup(kb))
    context.user_data['msgs'].extend([m1.message_id, m2.message_id])
    return SELECT_SPEC

async def add_cart(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query; await query.answer("已加入")
    p = PRODUCTS[context.user_data['current_pk']]
    context.user_data['cart'].append({"name": p['name'], "spec": query.data.replace("spec_", ""), "price": p['price']})
    kb = [[InlineKeyboardButton("繼續選購", callback_data="cont"), InlineKeyboardButton("選購完畢", callback_data="done")]]
    m = await query.message.reply_text("已加入購物車！", reply_markup=InlineKeyboardMarkup(kb))
    context.user_data['msgs'].append(m.message_id)
    return SELECT_PRODUCT

async def checkout(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query; await query.answer()
    cart = context.user_data['cart']; total = sum(i['price'] for i in cart) + 38
    text = f"「對話3」訂單清單：\n" + "\n".join([f"- {i['name']}({i['spec']})" for i in cart]) + f"\n\n運費：$38\n總計金額：${total}"
    m = await query.message.reply_text(text, reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("填寫收件資料", callback_data="fill")]]))
    context.user_data['msgs'].append(m.message_id)
    return WAIT_CONTACT_INFO

async def ask_info(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query; await query.answer()
    m = await query.message.reply_text("「對話4」請直接傳送：姓名(可匿名)、電話(可匿名)、門市、TG ID")
    context.user_data['msgs'].append(m.message_id)
    return WAIT_CONTACT_INFO

async def finish(update: Update, context: ContextTypes.DEFAULT_TYPE):
    sn = f"{datetime.datetime.now().strftime('%y%m%d')}{random.randint(10,99)}"
    await context.bot.send_message(chat_id=GROUP_ID, text=f"📦 新訂單 {sn}\n資料：{update.message.text}")
    for mid in context.user_data.get('msgs', []):
        try: await context.bot.delete_message(chat_id=update.effective_chat.id, message_id=mid)
        except: pass
    await update.message.reply_text(f"「對話5」訂購成功！單號：{sn}\n查詢：https://eservice.7-11.com.tw/e-tracking/search.aspx")
    return ConversationHandler.END

if __name__ == "__main__":
    app = Application.builder().token(TOKEN).build()
    app.add_handler(ConversationHandler(
        entry_points=[CommandHandler("start", start)],
        states={
            SELECT_PRODUCT: [CallbackQueryHandler(product_detail, "^prod_"), CallbackQueryHandler(start, "^cont"), CallbackQueryHandler(checkout, "^done")],
            SELECT_SPEC: [CallbackQueryHandler(add_cart, "^spec_")],
            WAIT_CONTACT_INFO: [CallbackQueryHandler(ask_info, "^fill"), MessageHandler(filters.TEXT & ~filters.COMMAND, finish)],
        },
        fallbacks=[CommandHandler("start", start)],
    ))
    app.run_polling()
