import configparser
import json
import re
import requests
from telegram import BotCommand, Update
from telegram.ext import Application, ApplicationBuilder, CommandHandler, ContextTypes, MessageHandler, filters

# 1. Load Telegram token from config.ini
config = configparser.ConfigParser()
config.read("config.ini")
TOKEN = config["telegram"]["token"]


def load_products():
    """Always reads the latest products.json directly from disk."""
    with open("products.json", "r", encoding="utf-8") as f:
        return json.load(f)


def fetch_ctf_product(product):
    reader_url = f"https://r.jina.ai/{product['url']}"
    headers = {
        "X-No-Cache": "true",
        "User-Agent": "Mozilla/5.0",
    }

    try:
        resp = requests.get(reader_url, headers=headers, timeout=25)
        text = resp.text

        if resp.status_code == 403 or "Access Denied" in text or "Just a moment" in text:
            return "🚫 Blocked by CTF Firewall", "N/A"

        body_start = text.find("# ")
        product_section = text[body_start:] if body_start != -1 else text

        if "找不到此頁面" in product_section or "Page Not Found" in product_section:
            return "❌ Page Not Found (404)", "N/A"

        if "加入購物袋" in product_section or "立即購買" in product_section or "Add to Bag" in product_section:
            if "售罄" in product_section:
                stock_status = "✅ In Stock (Some weights sold out)"
            else:
                stock_status = "✅ In Stock"
        elif "售罄" in product_section or "暫時缺貨" in product_section or "Out of Stock" in product_section:
            stock_status = "❌ Out of Stock (售罄)"
        else:
            stock_status = "❌ Out of Stock / Unavailable Online"

        discount_match = re.search(r"to\s+(HK\$\s?[\d,]+)", product_section)
        if discount_match:
            latest_price = discount_match.group(1)
        else:
            prices = re.findall(r"HK\$\s?[\d,]+", product_section)
            valid_prices = [p for p in prices if int(re.sub(r"[^\d]", "", p)) > 1500]
            latest_price = valid_prices[0] if valid_prices else "Price hidden while sold out"

        return stock_status, latest_price
    except Exception as e:
        return f"Error: {str(e)}", "N/A"


async def sync_telegram_menu(bot):
    """Pushes the latest products.json commands to Telegram's Menu button."""
    products = load_products()
    commands = [
        BotCommand(item["command"].lower(), f"Check {item['name']}")
        for item in products
    ]
    commands.append(BotCommand("checkall", "Check stock & price for all items"))
    commands.append(BotCommand("reload", "Refresh menu after editing products.json"))
    await bot.set_my_commands(commands)


async def reload_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        await sync_telegram_menu(context.bot)
        products = load_products()
        await update.message.reply_text(
            f"✅ Reloaded **{len(products)}** items from `products.json` and updated the menu!\n"
            f"*(Reopen Telegram if the blue Menu button hasn't refreshed yet.)*",
            parse_mode="Markdown",
        )
    except Exception as e:
        await update.message.reply_text(f"❌ Error reading `products.json`: {e}")


async def check_all_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    products = load_products()
    msg = await update.message.reply_text("🔍 Checking all items in your list...")
    results = []
    for item in products:
        stock_status, latest_price = fetch_ctf_product(item)
        results.append(
            f"**{item['name']}**\n"
            f"Stock: {stock_status}\n"
            f"Price: {latest_price}\n"
            f"[Product Link]({item['url']})"
        )
    reply_text = "\n\n---\n\n".join(results)
    await msg.edit_text(reply_text, parse_mode="Markdown", disable_web_page_preview=True)


async def dynamic_product_router(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Matches any /command dynamically against the latest products.json."""
    if not update.message or not update.message.text:
        return

    # Extract command word without '/' or '@botname'
    cmd = update.message.text.split()[0].lstrip("/").split("@")[0].lower()
    products = load_products()

    matched_product = next((p for p in products if p["command"].lower() == cmd), None)
    if not matched_product:
        return

    msg = await update.message.reply_text(f"🔍 Checking {matched_product['name']}...")
    stock_status, latest_price = fetch_ctf_product(matched_product)

    reply_text = (
        f"**{matched_product['name']}**\n\n"
        f"**Stock:** {stock_status}\n"
        f"**Latest Price:** {latest_price}\n\n"
        f"[View Product Page]({matched_product['url']})"
    )
    await msg.edit_text(reply_text, parse_mode="Markdown", disable_web_page_preview=True)


async def post_init(application: Application):
    await sync_telegram_menu(application.bot)
    print("Dynamic Telegram menu updated!")


if __name__ == "__main__":
    app = ApplicationBuilder().token(TOKEN).post_init(post_init).build()

    app.add_handler(CommandHandler("checkall", check_all_command))
    app.add_handler(CommandHandler("reload", reload_command))
    app.add_handler(MessageHandler(filters.COMMAND, dynamic_product_router))

    print("Bot is running...")
    app.run_polling()