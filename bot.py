import os
import math
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler,
    MessageHandler, filters, ContextTypes, ConversationHandler
)

TOKEN = os.environ.get("BOT_TOKEN", "ВАШ_ТОКЕН_ТУТ")

# --- Стани розмови ---
MAIN_MENU, TRICHO_MODE, TRICHO_VALUE, WORM_MENU = range(4)

# --- Тексти ---
STORE_URL = "https://grubu.in.ua/ua/"
TRICHO_URL = "https://grubu.in.ua/ua/p2512849606-trihoderma-komplekt-myco.html"
WORM_URL   = "https://grubu.in.ua/ua/p2724375072-krasnyj-kalifornijskij-cherv.html"
CONTACTS   = "+380 (68) 919-05-21\n+380 (50) 910-36-37\nTelegram: @pp_mykhailovskyi"

TBSP_ML  = 15
BOTTLE   = 500   # мл у флаконі 0.5 л


# ──────────────────────────────────────────────
# ДОПОМІЖНІ ФУНКЦІЇ
# ──────────────────────────────────────────────

def fmt_ml(ml: float) -> str:
    if ml >= 1000:
        l = ml / 1000
        return f"{round(l, 2)} л".replace(".0 ", " ")
    return f"{round(ml)} мл"

def fmt_tbsp(ml: float) -> str:
    t = ml / TBSP_ML
    return f"{round(t, 1)} ст. л."

def kits_badge(kits: int) -> str:
    return "✅ 1 комплект" if kits <= 1 else f"⚠️ {kits} комплекти"

def build_result(ml_per_strain: float, mode_label: str, area_label: str) -> str:
    tbsp       = ml_per_strain / TBSP_ML
    bottles    = ml_per_strain / BOTTLE
    kits       = max(1, math.ceil(bottles))

    lines = [
        f"📊 *Результат розрахунку*",
        f"Режим: {mode_label}",
        f"Параметр: {area_label}",
        f"",
        f"На кожен штам (Viride / Koningii / Harzianum):",
        f"  • {fmt_tbsp(ml_per_strain)}",
        f"  • {fmt_ml(ml_per_strain)}",
        f"  • {round(bottles, 2)} флаконів 0.5 л",
        f"",
        f"Комплектів 3×0.5 л: {kits_badge(kits)}",
    ]

    if kits == 1:
        lines.append("Залишок зберігайте в холодильнику 🧊")
    elif kits <= 3:
        lines.append(f"Або замовте 3×4 л — вигідніше 💡")
    else:
        lines.append("Рекомендуємо формат 3×4 л (3 450 грн) 💡")

    if mode_label == "Обприскування":
        lines += [
            "",
            "💡 *Порада:* Додайте 20 мл Біоприлипача Green Keeper — спори краще тримаються на листі й не змиваються дощем.",
            "🔁 Повторювати кожні 5–7 днів.",
        ]
    else:
        lines += [
            "",
            "💡 Зерно після фільтрації вносьте під корінь — присипте землею.",
            "🔁 Повторювати 1 раз на 2 тижні.",
        ]

    return "\n".join(lines)


# ──────────────────────────────────────────────
# КЛАВІАТУРИ
# ──────────────────────────────────────────────

def kb_main():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🌿 Триходерма Myco Guardian", callback_data="tricho")],
        [InlineKeyboardButton("🪱 Каліфорнійський черв'як",  callback_data="worm")],
        [InlineKeyboardButton("📞 Контакти",                 callback_data="contacts")],
        [InlineKeyboardButton("🛒 Перейти в магазин",        url=STORE_URL)],
    ])

def kb_tricho_mode():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("💧 Обприскування",          callback_data="mode_spray")],
        [InlineKeyboardButton("🏡 Полив теплиці",          callback_data="mode_greenhouse")],
        [InlineKeyboardButton("🌾 Полив відкритого ґрунту", callback_data="mode_openfield")],
        [InlineKeyboardButton("⬅️ Назад",                  callback_data="back_main")],
    ])

def kb_back_tricho():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🔄 Розрахувати ще раз", callback_data="tricho")],
        [InlineKeyboardButton("🛒 Замовити комплект",   url=TRICHO_URL)],
        [InlineKeyboardButton("🏠 Головне меню",        callback_data="back_main")],
    ])

def kb_worm():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🛒 Замовити (600 грн)", url=WORM_URL)],
        [InlineKeyboardButton("⬅️ Назад",              callback_data="back_main")],
    ])


# ──────────────────────────────────────────────
# ХЕНДЛЕРИ
# ──────────────────────────────────────────────

async def start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    ctx.user_data.clear()
    text = (
        "👋 Вітаємо в *ПП Михайловський — Myco Guardian*!\n\n"
        "Тут ви можете:\n"
        "• Розрахувати дозування Триходерми для свого поля чи теплиці\n"
        "• Дізнатись про наші товари\n"
        "• Зв'язатись з нами\n\n"
        "Оберіть розділ 👇"
    )
    await update.message.reply_text(text, parse_mode="Markdown", reply_markup=kb_main())
    return MAIN_MENU


async def button_handler(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data

    # ── Головне меню ──
    if data == "back_main":
        ctx.user_data.clear()
        await query.edit_message_text(
            "🏠 *Головне меню*\n\nОберіть розділ 👇",
            parse_mode="Markdown",
            reply_markup=kb_main()
        )
        return MAIN_MENU

    # ── Триходерма — вибір режиму ──
    if data == "tricho":
        text = (
            "🌿 *Триходерма Myco Guardian*\n"
            "Комплект: Viride + Koningii + Harzianum (3×0.5 л — 650 грн)\n\n"
            "Оберіть режим застосування 👇"
        )
        await query.edit_message_text(text, parse_mode="Markdown", reply_markup=kb_tricho_mode())
        return TRICHO_MODE

    # ── Вибір режиму ──
    if data in ("mode_spray", "mode_greenhouse", "mode_openfield"):
        ctx.user_data["mode"] = data
        prompts = {
            "mode_spray":       ("💧 *Обприскування*\n\nВведіть об'єм робочого розчину в літрах.\n\nПриклад: `15` або `100`", "Обприскування"),
            "mode_greenhouse":  ("🏡 *Полив теплиці*\n\nВведіть площу теплиці в *сотках*.\n\nПриклад: `5` або `20`", "Полив теплиці"),
            "mode_openfield":   ("🌾 *Полив відкритого ґрунту*\n\nВведіть площу в *сотках*.\n\nПриклад: `50` (= 0.5 га) або `100` (= 1 га)", "Відкритий ґрунт"),
        }
        prompt, label = prompts[data]
        ctx.user_data["mode_label"] = label
        await query.edit_message_text(prompt, parse_mode="Markdown")
        return TRICHO_VALUE

    # ── Черв'як ──
    if data == "worm":
        text = (
            "🪱 *Червоний Каліфорнійський черв'як*\n"
            "Маточне поголів'я 2000+ особин — 600 грн\n\n"
            "*Склад:* 30% дорослі · 35% підлітки · 35% мальки\n"
            "*Вага:* до 1 кг черв'яків + 10 кг субстрату\n\n"
            "*Продуктивність:*\n"
            "• Потомство кожні 7–10 днів\n"
            "• Переробляє до 50% власної ваги на добу\n"
            "• Готовий вермікомпост через 2–3 місяці\n\n"
            "*Умови утримання:*\n"
            "• Температура: 15–25°C\n"
            "• Вологість: 70%\n"
            "• Годування: овочеві та фруктові відходи, чай, кава\n"
            "• ❌ Не давати: м'ясо, молочне, солоне\n\n"
            "*Через 3 місяці ви отримаєте:*\n"
            "📦 10–15 кг вермікомпосту\n"
            "💧 5–10 л вермічаю\n"
            "🔄 Популяція зросте у 3–5 разів"
        )
        await query.edit_message_text(text, parse_mode="Markdown", reply_markup=kb_worm())
        return WORM_MENU

    # ── Контакти ──
    if data == "contacts":
        text = (
            "📞 *Контакти ПП Михайловський*\n\n"
            f"{CONTACTS}\n\n"
            "📧 grubu0405@gmail.com\n"
            "🌐 grubu.in.ua\n\n"
            "⏰ Пн–Пт: 08:00–18:00"
        )
        back_kb = InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ Назад", callback_data="back_main")]])
        await query.edit_message_text(text, parse_mode="Markdown", reply_markup=back_kb)
        return MAIN_MENU

    return MAIN_MENU


async def value_handler(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.strip().replace(",", ".")
    try:
        val = float(text)
        if val <= 0:
            raise ValueError
    except ValueError:
        await update.message.reply_text("⚠️ Введіть число більше нуля. Наприклад: `15`", parse_mode="Markdown")
        return TRICHO_VALUE

    mode       = ctx.user_data.get("mode")
    mode_label = ctx.user_data.get("mode_label", "")

    if mode == "mode_spray":
        ml = (val / 15) * TBSP_ML
        area_label = f"{val} л розчину"

    elif mode == "mode_greenhouse":
        ml = val * 0.8 * TBSP_ML
        area_label = f"{val} соток (теплиця)"

    else:  # openfield
        ha = val / 100
        ml = (500 + ha * 1000)
        area_label = f"{val} соток ({round(ha, 2)} га)"

    result = build_result(ml, mode_label, area_label)
    await update.message.reply_text(result, parse_mode="Markdown", reply_markup=kb_back_tricho())
    return TRICHO_MODE


async def fallback(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Натисніть /start щоб почати 👇"
    )
    return MAIN_MENU


# ──────────────────────────────────────────────
# ЗАПУСК
# ──────────────────────────────────────────────

def main():
    app = Application.builder().token(TOKEN).build()

    conv = ConversationHandler(
        entry_points=[CommandHandler("start", start)],
        states={
            MAIN_MENU:   [CallbackQueryHandler(button_handler)],
            TRICHO_MODE: [CallbackQueryHandler(button_handler)],
            TRICHO_VALUE:[
                MessageHandler(filters.TEXT & ~filters.COMMAND, value_handler),
                CallbackQueryHandler(button_handler),
            ],
            WORM_MENU:   [CallbackQueryHandler(button_handler)],
        },
        fallbacks=[
            CommandHandler("start", start),
            MessageHandler(filters.ALL, fallback),
        ],
    )

    app.add_handler(conv)
    print("Бот запущено ✅")
    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()
