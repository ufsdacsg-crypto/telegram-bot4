import os
import random
from datetime import datetime, timedelta
from threading import Thread

from flask import Flask
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.constants import ParseMode
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    MessageHandler,
    filters,
    ContextTypes,
)

TOKEN = os.getenv("9196232269:AAGVtGJ53z-1OgSJbpu53lQIkwOtB2745RA")
ADMIN_ID = 8099172296  # آیدی ادمین شما

WAR_IMAGE_URL = (
    "https://upload.wikimedia.org/wikipedia/commons/9/9b/"
    "Battle_of_Austerlitz_by_Francois_Gerard.jpg"
)

COUNTRIES = {
    "فرانسه": {"leader": "ناپلئون", "units": [10000, 2000, 100, 20], "treasury": 50000, "farms": 10, "factories": 5, "stability": 85, "welfare": 70, "pop": 15000000},
    "بریتانیا": {"leader": "جورج", "units": [8000, 3000, 120, 15], "treasury": 70000, "farms": 12, "factories": 8, "stability": 90, "welfare": 80, "pop": 12000000},
    "روسیه": {"leader": "الکساندر", "units": [12000, 1500, 150, 30], "treasury": 40000, "farms": 15, "factories": 3, "stability": 75, "welfare": 60, "pop": 20000000},
    "ایران (قاجار)": {"leader": "فتحعلی‌شاه", "units": [5000, 2500, 40, 5], "treasury": 30000, "farms": 20, "factories": 1, "stability": 80, "welfare": 65, "pop": 8000000},
    "عثمانی": {"leader": "سلطان", "units": [9000, 1800, 80, 10], "treasury": 45000, "farms": 18, "factories": 4, "stability": 70, "welfare": 55, "pop": 15000000},
    "چین": {"leader": "چیانگ", "units": [15000, 1000, 200, 50], "treasury": 90000, "farms": 40, "factories": 10, "stability": 95, "welfare": 85, "pop": 300000000},
    "ژاپن": {"leader": "امپراتور", "units": [4000, 3500, 30, 2], "treasury": 35000, "farms": 10, "factories": 6, "stability": 90, "welfare": 75, "pop": 3000000},
}

player_countries = {}
user_data = {}
game_news = ["🌍 جهان در آستانهٔ جنگ‌های بزرگ سال ۱۸۰۵ است."]

def calculate_combat_power(units):
    return units[0] + units[1] * 5 + units[2] * 20 + units[3] * 100

web_app = Flask(__name__)

@web_app.route("/")
def health_check():
    return "Grand Strategy 1805 bot is running."

def run_web_server():
    port = int(os.environ.get("PORT", "8080"))
    web_app.run(host="0.0.0.0", port=port, use_reloader=False)

class GameBot:
    @staticmethod
    def back_keyboard():
        return InlineKeyboardMarkup([[InlineKeyboardButton("🔙 بازگشت", callback_data="back")]])

    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_id = update.effective_user.id
        if user_id in user_data:
            await self.menu(update, context)
            return
        keyboard = [[InlineKeyboardButton("🌍 انتخاب کشور", callback_data="select_country")]]
        await update.message.reply_text(
            "👑 به بازی استراتژی سال ۱۸۰۵ خوش آمدید!\nبرای شروع، کشور خود را انتخاب کنید.",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )

    async def menu(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        keyboard = [
            [InlineKeyboardButton("📊 وضعیت", callback_data="status"), InlineKeyboardButton("💰 اقتصاد", callback_data="economy")],
            [InlineKeyboardButton("🛒 بازار پولی", callback_data="market"), InlineKeyboardButton("📜 اخبار", callback_data="news")],
            [InlineKeyboardButton("⚔️ راهنمای حمله", callback_data="attack_help"), InlineKeyboardButton("⏳ پایان نوبت", callback_data="next_turn")],
        ]
        text = "🏰 مرکز فرماندهی امپراتوری"
        if update.callback_query:
            await update.callback_query.message.edit_text(text, reply_markup=InlineKeyboardMarkup(keyboard))
        else:
            await update.message.reply_text(text, reply_markup=InlineKeyboardMarkup(keyboard))

    async def attack(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_id = update.effective_user.id
        if user_id not in user_data:
            await update.message.reply_text("اول /start را بزن و کشور انتخاب کن.")
            return
        if not update.message.reply_to_message:
            await update.message.reply_text("روی پیام بازیکن هدف ریپلای کن و بعد /attack را بفرست.")
            return

        last_attack = user_data[user_id].get("last_attack")
        now = datetime.now()
        if last_attack and now - last_attack < timedelta(minutes=10):
            remaining = 10 - int((now - last_attack).total_seconds() // 60)
            await update.message.reply_text(f"⏳ برای حملهٔ بعدی حدود {remaining} دقیقه صبر کن.")
            return

        target_user = update.message.reply_to_message.from_user
        target_country = next((name for name, uid in player_countries.items() if uid == target_user.id), None)
        if not target_country:
            await update.message.reply_text("این بازیکن هنوز کشوری انتخاب نکرده است.")
            return

        attacker = user_data[user_id]["country"]
        if attacker == target_country:
            await update.message.reply_text("نمی‌توانی به کشور خودت حمله کنی.")
            return

        if context.job_queue is None:
            await update.message.reply_text("صف زمان‌بندی فعال نیست.")
            return

        user_data[user_id]["last_attack"] = now
        await update.message.reply_photo(
            photo=WAR_IMAGE_URL,
            caption=f"⚔️ ارتش {attacker} به سوی {target_country} حرکت کرد.\n⏱ نتیجهٔ نبرد ۶۰ ثانیهٔ دیگر اعلام می‌شود.",
        )

        context.job_queue.run_once(
            self.resolve_battle, 60,
            data={"chat_id": update.effective_chat.id, "attacker": attacker, "defender": target_country}
        )

    async def resolve_battle(self, context: ContextTypes.DEFAULT_TYPE):
        data = context.job.data
        attacker, defender = data["attacker"], data["defender"]
        a, d = COUNTRIES[attacker], COUNTRIES[defender]

        a_power = calculate_combat_power(a["units"])
        d_power = calculate_combat_power(d["units"])
        attacker_wins = random.random() < a_power / (a_power + d_power)

        if attacker_wins:
            losses = min(a["units"][0], random.randint(300, 1000))
            a["units"][0] -= losses
            loot = min(d["treasury"], random.randint(2000, 8000))
            d["treasury"] -= loot
            a["treasury"] += loot
            result = f"🏆 پیروزی {attacker}!\nتلفات پیاده‌نظام مهاجم: {losses:,}\nغنیمت منتقل‌شده: {loot:,} سکه"
            game_news.append(f"⚔️ {attacker} در نبردی بزرگ بر {defender} پیروز شد.")
        else:
            losses = min(a["units"][0], random.randint(500, 1200))
            a["units"][0] -= losses
            result = f"🛡️ مدافعان {defender} حملهٔ {attacker} را دفع کردند.\nتلفات پیاده‌نظام مهاجم: {losses:,}"
            game_news.append(f"🛡️ {defender} حملهٔ {attacker} را دفع کرد.")

        await context.bot.send_message(
            chat_id=data["chat_id"],
            text=f"📜 گزارش نبرد سال ۱۸۰۵\nمهاجم: {attacker} | مدافع: {defender}\nقدرت پیش از نبرد: {a_power:,} در برابر {d_power:,}\n\n{result}"
        )

    async def callbacks(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        await query.answer()
        user_id = query.from_user.id
        action = query.data

        if action == "select_country":
            keyboard = [[InlineKeyboardButton(name, callback_data=f"join:{name}")] for name in COUNTRIES if name not in player_countries]
            await query.message.edit_text("کشور موردنظرت را انتخاب کن:", reply_markup=InlineKeyboardMarkup(keyboard))
            return

        if action.startswith("join:"):
            country = action.split(":", 1)[1]
            user_data[user_id] = {"country": country}
            player_countries[country] = user_id
            await query.message.edit_text(f"✅ تو فرمانروای {country} شدی.\nحالا دستور /menu را بزن.")
            return

        if action == "back":
            await self.menu(update, context)
            return

        if user_id not in user_data:
            await query.message.edit_text("اول /start را بزن و کشور انتخاب کن.")
            return

        country_name = user_data[user_id]["country"]
        country = COUNTRIES[country_name]

        if action == "status":
            units = country["units"]
            text = (
                f"📊 وضعیت {country_name}\nرهبر: {country['leader']}\n"
                f"قدرت جنگی: {calculate_combat_power(units):,}\n"
                f"پیاده‌نظام: {units[0]:,}\nسواره‌نظام: {units[1]:,}\n"
                f"توپخانه: {units[2]:,}\nتجهیزات سنگین: {units[3]:,}\nثبات: {country['stability']}%"
            )
            await query.message.edit_text(text, reply_markup=self.back_keyboard())

        elif action == "economy":
            text = (
                f"💰 اقتصاد {country_name}\nخزانه: {country['treasury']:,} سکه\n"
                f"مزارع: {country['farms']}\nکارخانه‌ها: {country['factories']}\n"
                f"رفاه: {country['welfare']}%\nجمعیت: {country['pop']:,}"
            )
            await query.message.edit_text(text, reply_markup=self.back_keyboard())

        elif action == "market":
            keyboard = [
                [InlineKeyboardButton("💰 1000 سکه — 10 تومان", callback_data="buy:coin")],
                [InlineKeyboardButton("🐎 1000 سواره‌نظام — 50 تومان", callback_data="buy:cavalry")],
                [InlineKeyboardButton("💣 2000 توپخانه — 150 تومان", callback_data="buy:artillery")],
                [InlineKeyboardButton("🔙 بازگشت", callback_data="back")]
            ]
            await query.message.edit_text(
                "🛒 **فروشگاه پولی امپراتوری**\n\n"
                "محصول موردنظر را انتخاب کنید و سپس عکس رسید واریزی را به ربات بفرستید:",
                reply_markup=InlineKeyboardMarkup(keyboard), parse_mode=ParseMode.MARKDOWN
            )

        elif action.startswith("buy:"):
            item = action.split(":")[1]
            names = {"coin": "1000 سکه (10 تومانی)", "cavalry": "1000 سواره‌نظام (50 تومانی)", "artillery": "2000 توپخانه (150 تومانی)"}
            context.user_data['pending_purchase'] = {'type': item, 'user_id': user_id}
            await query.message.edit_text(
                f"✅ درخواست خرید **{names[item]}** ثبت شد.\n\n"
                "📸 حالا عکس فیش واریزی را همینجا بفرست تا برای ادمین ارسال شود.",
                parse_mode=ParseMode.MARKDOWN
            )

        elif action == "news":
            text = "📜 اخبار جهانی\n\n" + "\n".join(f"• {item}" for item in game_news[-5:])
            await query.message.edit_text(text, reply_markup=self.back_keyboard())

        elif action == "next_turn":
            for item in COUNTRIES.values():
                item["treasury"] += item["farms"] * 150 + item["factories"] * 400
            game_news.append("⏳ نوبت جدید آغاز شد و درآمدها به خزانه‌ها افزوده شد.")
            await query.message.edit_text("⏳ نوبت جدید آغاز شد؛ درآمد مزارع و کارخانه‌ها واریز شد.", reply_markup=self.back_keyboard())

        elif action == "attack_help":
            await query.message.edit_text(
                "⚔️ برای حمله به دیگران:\n"
                "۱. روی پیام بازیکن هدف در گروه ریپلای کنید.\n"
                "۲. دستور /attack را بفرستید.\n"
                "فاصلهٔ حمله‌ها: ۱۰ دقیقه؛ زمان حرکت نیروها: ۶۰ ثانیه.",
                reply_markup=self.back_keyboard(),
            )

        elif action.startswith("approve:"):
            if user_id != ADMIN_ID:
                return
            _, target_id, item_type = action.split(":")
            target_id = int(target_id)
            if target_id in user_data:
                tc = COUNTRIES[user_data[target_id]["country"]]
                if item_type == "coin":
                    tc["treasury"] += 1000
                    msg = "💰 1000 سکه به خزانه اضافه شد."
                elif item_type == "cavalry":
                    tc["units"][1] += 1000
                    msg = "🐎 1000 سواره‌نظام به ارتش اضافه شد."
                elif item_type == "artillery":
                    tc["units"][2] += 2000
                    msg = "💣 2000 توپخانه به ارتش اضافه شد."

                await context.bot.send_message(chat_id=target_id, text=f"🎉 تراکنش شما تایید شد!\n{msg}")
                await query.edit_message_caption(caption="✅ تایید شد و جوایز به کاربر واریز گردید.")
            else:
                await query.edit_message_caption(caption="❌ کاربر دیگر در بازی نیست.")

    async def handle_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_id = update.effective_user.id

        # اگر ادمین عکس رسید را تایید کرد
        if user_id == ADMIN_ID and update.message.photo:
            pending = context.user_data.get('last_pending_order')
            if not pending:
                await update.message.reply_text("هیچ سفارش فعالی در صف نیست.")
                return
            t_id = pending['user_id']
            i_type = pending['type']
            keyboard = [[InlineKeyboardButton("✅ تایید و واریز به کاربر", callback_data=f"approve:{t_id}:{i_type}")]]
            await update.message.reply_photo(
                photo=update.message.photo[-1].file_id,
                caption=f"🧾 رسید کاربر `{t_id}` برای محصول `{i_type}`\nبرای واریز روی دکمه بزنید:",
                reply_markup=InlineKeyboardMarkup(keyboard), parse_mode=ParseMode.MARKDOWN
            )
            return

        # اگر کاربر عادی رسید فرستاد
        if user_id in user_data:
            if 'pending_purchase' in context.user_data:
                order = context.user_data['pending_purchase']
                context.user_data['last_pending_order'] = order
                await update.message.reply_text("✅ رسید شما با موفقیت برای ادمین ارسال شد. منتظر بررسی باشید.")
                await context.bot.send_message(
                    chat_id=ADMIN_ID,
                    text=f"🔔 رسید جدید از کاربر `{user_id}` برای محصول `{order['type']}` رسید:"
                )
                await context.bot.send_photo(chat_id=ADMIN_ID, photo=update.message.photo[-1].file_id)
                del context.user_data['pending_purchase']
            else:
                await update.message.reply_text("دستور نامعتبر است. ابتدا از /menu بخش بازار پولی را انتخاب کنید.")

def main():
    if not TOKEN:
        raise RuntimeError("BOT_TOKEN تنظیم نشده است.")

    Thread(target=run_web_server, daemon=True).start()

    application = Application.builder().token(TOKEN).build()
    game = GameBot()

    application.add_handler(CommandHandler("start", game.start))
    application.add_handler(CommandHandler("menu", game.menu))
    application.add_handler(CommandHandler("attack", game.attack))
    application.add_handler(CallbackQueryHandler(game.callbacks))
    application.add_handler(MessageHandler(filters.PHOTO & ~filters.COMMAND, game.handle_message))

    application.run_polling()

if __name__ == "__main__":
    main()
    
