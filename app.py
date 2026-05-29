import warnings
warnings.filterwarnings("ignore")

import os
import time
import base64
import hashlib
import random
import string
import socket
import re
import requests
import telebot
import phonenumbers
import wikipediaapi
from datetime import datetime
from urllib.parse import quote
from concurrent.futures import ThreadPoolExecutor
from faker import Faker
from gtts import gTTS
from phonenumbers import carrier, geocoder
from PIL import Image
from io import BytesIO
from flask import Flask
from threading import Thread

# =========================================
# 1. CONFIGURATION & SETUP
# =========================================
BOT_TOKEN = "8954334041:AAFumc8k9lVOsyhjjFd2eCpdyvgXukmtpb8" 
bot = telebot.TeleBot(BOT_TOKEN)

telebot.apihelper.READ_TIMEOUT = 90
telebot.apihelper.CONNECT_TIMEOUT = 90
telebot.apihelper.RETRY_ON_ERROR = True

fk = Faker()
wiki_wiki = wikipediaapi.Wikipedia(user_agent='AToolsXBot/5.0', language='en')

API_KEYS = {
    "ipinfo": "c5b71db5f62783"
}

def safe_req(url, method='GET', **kwargs):
    try:
        kwargs['timeout'] = kwargs.get('timeout', 30)
        return requests.request(method, url, **kwargs)
    except Exception:
        return None

# =========================================
# 2. BOT COMMANDS
# =========================================
@bot.message_handler(commands=['start', 'help'])
def send_welcome(m):
    help_text = """
⚡ **Databasehacker Unkillable Bot** ⚡
*(Server: GitHub Cloud 24/7 | No Limits)*

🛠 **OSINT:** /ss, /sub, /whois, /shodan, /scan, /mac, /ipinfo, /myip, /vt, /urlscan
🧠 **AI & Learn:** /gen, /wiki, /analyze, /crypto, /tr, /math, /dict, /weather
🔐 **Cyber:** /bin, /hash, /proxy, /github, /cc
🔧 **Media:** /yt, /speak, /pass, /encode, /decode, /fake, /short, /ping, /age, /qr

*(Send an Image to convert to WebP or a Phone No directly)*
    """
    bot.reply_to(m, help_text, parse_mode="Markdown")

@bot.message_handler(commands=['gen'])
def generate_image(m):
    prompt = m.text.replace('/gen', '').strip()
    if not prompt:
        return bot.reply_to(m, "⚠️ Usage: /gen A futuristic cyber city")
    wait = bot.reply_to(m, "🎨 Generating AI Image, please wait...")
    try:
        api_url = f"https://image.pollinations.ai/prompt/{quote(prompt)}"
        res = safe_req(api_url, timeout=40)
        if res and res.status_code == 200:
            bot.send_photo(m.chat.id, res.content, reply_to_message_id=m.message_id)
            bot.delete_message(m.chat.id, wait.message_id)
        else:
            bot.edit_message_text("❌ AI Image Generation failed.", m.chat.id, wait.message_id)
    except Exception:
        bot.edit_message_text("❌ Error occurred.", m.chat.id, wait.message_id)

@bot.message_handler(commands=['crypto'])
def get_crypto_price(m):
    args = m.text.split()
    if len(args) < 2:
        return bot.reply_to(m, "⚠️ Usage: /crypto btc")
    coin = args[1].lower()
    res = safe_req(f"https://api.coingecko.com/api/v3/simple/price?ids={coin}&vs_currencies=usd")
    if res and res.status_code == 200 and coin in res.json():
        return bot.reply_to(m, f"💰 **{coin.upper()} Price:** `${res.json()[coin]['usd']}` USD", parse_mode="Markdown")
    bot.reply_to(m, "❌ Coin not found.")

@bot.message_handler(commands=['wiki'])
def wiki_search(m):
    query = m.text.replace('/wiki', '').strip()
    if not query:
        return bot.reply_to(m, "⚠️ Usage: /wiki Python")
    try:
        page = wiki_wiki.page(query)
        if page.exists():
            bot.reply_to(m, f"📖 **{page.title}**\n\n{page.summary[:900]}...\n\n🔗 [Read more]({page.fullurl})", parse_mode="Markdown")
        else:
            bot.reply_to(m, "❌ No Wikipedia page found.")
    except Exception:
        bot.reply_to(m, "❌ Wikipedia Connection Error.")

@bot.message_handler(content_types=['photo'])
def handle_photo(m):
    wait = bot.reply_to(m, "📸 Optimizing to WebP...")
    try:
        file_info = bot.get_file(m.photo[-1].file_id)
        downloaded_file = bot.download_file(file_info.file_path)
        img = Image.open(BytesIO(downloaded_file))
        output = BytesIO()
        img.save(output, format="WebP", quality=80)
        output.seek(0)
        bot.send_document(m.chat.id, output, visible_file_name="optimized.webp", reply_to_message_id=m.message_id)
        bot.delete_message(m.chat.id, wait.message_id)
    except Exception:
        bot.edit_message_text("❌ Conversion error.", m.chat.id, wait.message_id)

@bot.message_handler(func=lambda m: True)
def process_all_commands(m):
    text = m.text.strip()
    chat_id = m.chat.id
    
    if re.match(r"^\+?[0-9]{10,20}$", text.replace(" ", "").replace("-", "")):
        try:
            p = phonenumbers.parse(text, None)
            return bot.reply_to(m, f"📞 *Phone Info:*\nCountry: {geocoder.description_for_number(p, 'en')}\nCarrier: {carrier.name_for_number(p, 'en')}", parse_mode="Markdown")
        except Exception:
            return bot.reply_to(m, "❌ Invalid Phone Number")
        
    if not text.startswith("/"):
        return

    parts = text.split(maxsplit=1)
    cmd = parts[0].lower()
    data = parts[1].strip() if len(parts) > 1 else ""

    req_target = ["/ss", "/ping", "/sub", "/mac", "/scan", "/ipinfo", "/tr", "/math", "/dict", "/weather", "/bin", "/hash", "/github"]
    if cmd in req_target and not data:
        return bot.reply_to(m, f"⚠️ Provide data after {cmd}")

    dm = data.replace("http://", "").replace("https://", "").split('/')[0].split(':')[0]
    wait = bot.reply_to(m, "🔄 Processing...")

    try:
        if cmd == "/tr":
            res = safe_req(f"https://translate.googleapis.com/translate_a/single?client=gtx&sl=auto&tl=bn&dt=t&q={quote(data)}")
            if res and res.status_code == 200:
                bot.edit_message_text(f"🈯 *Translation:*\n`{res.json()[0][0][0]}`", chat_id, wait.message_id, parse_mode="Markdown")
            else:
                bot.edit_message_text("❌ Translation failed", chat_id, wait.message_id)
                
        elif cmd == "/weather":
            res = safe_req(f"https://wttr.in/{quote(data)}?format=%l:+%c+%t,+%h+Humidity,+%w+Wind")
            if res and res.status_code == 200:
                bot.edit_message_text(f"🌤️ *Weather:*\n`{res.text}`", chat_id, wait.message_id, parse_mode="Markdown")
            else:
                bot.edit_message_text("❌ Not found", chat_id, wait.message_id)
                
        elif cmd == "/math":
            res = safe_req(f"https://api.mathjs.org/v4/?expr={quote(data.replace('+', '%2B'))}")
            if res and res.status_code == 200:
                bot.edit_message_text(f"🧮 *Result:*\n`{data} = {res.text}`", chat_id, wait.message_id, parse_mode="Markdown")
            else:
                bot.edit_message_text("❌ Invalid Math", chat_id, wait.message_id)
                
        elif cmd == "/dict":
            res = safe_req(f"https://api.dictionaryapi.dev/api/v2/entries/en/{quote(data)}")
            if res and res.status_code == 200:
                bot.edit_message_text(f"📖 *Dictionary:*\n**{data.capitalize()}**: `{res.json()[0]['meanings'][0]['definitions'][0]['definition']}`", chat_id, wait.message_id, parse_mode="Markdown")
            else:
                bot.edit_message_text("❌ Word not found", chat_id, wait.message_id)
                
        elif cmd == "/bin":
            res = safe_req(f"https://lookup.binlist.net/{data[:6]}")
            if res and res.status_code == 200:
                j = res.json()
                bot.edit_message_text(f"💳 *BIN:*\nBrand: {j.get('scheme')}\nType: {j.get('type')}\nBank: {j.get('bank', {}).get('name')}", chat_id, wait.message_id, parse_mode="Markdown")
            else:
                bot.edit_message_text("❌ BIN not found", chat_id, wait.message_id)
                
        elif cmd == "/github":
            res = safe_req(f"https://api.github.com/users/{quote(data)}")
            if res and res.status_code == 200:
                j = res.json()
                bot.edit_message_text(f"🐙 *GitHub: {j.get('login')}*\nName: {j.get('name')}\nRepos: {j.get('public_repos')}\nLink: {j.get('html_url')}", chat_id, wait.message_id, parse_mode="Markdown", disable_web_page_preview=True)
            else:
                bot.edit_message_text("❌ User not found", chat_id, wait.message_id)
                
        elif cmd == "/hash":
            bot.edit_message_text(f"🔐 *Hash:*\n*MD5:* `{hashlib.md5(data.encode()).hexdigest()}`\n*SHA256:* `{hashlib.sha256(data.encode()).hexdigest()}`", chat_id, wait.message_id, parse_mode="Markdown")
            
        elif cmd == "/id":
            bot.edit_message_text(f"👤 *Info:*\nID: `{m.from_user.id}`\nUser: @{m.from_user.username}\nChat ID: `{chat_id}`", chat_id, wait.message_id, parse_mode="Markdown")
            
        elif cmd == "/cc":
            cc = f"4{random.randint(100000000000000, 999999999999999)}"
            bot.edit_message_text(f"💳 *Fake CC:*\n`{cc}|{str(random.randint(1, 12)).zfill(2)}|{random.randint(25, 30)}|{random.randint(100, 999)}`", chat_id, wait.message_id, parse_mode="Markdown")
            
        elif cmd == "/ping":
            res = safe_req(f"https://{dm}")
            if res and res.status_code < 500:
                bot.edit_message_text(f"📡 *{dm} is UP!*", chat_id, wait.message_id, parse_mode="Markdown")
            else:
                bot.edit_message_text("❌ DOWN!", chat_id, wait.message_id)
                
        elif cmd == "/ipinfo":
            res = safe_req(f"https://ipinfo.io/{dm}/json?token={API_KEYS['ipinfo']}")
            if res and res.status_code == 200:
                j = res.json()
                bot.edit_message_text(f"📍 *IP Info:*\nIP: {j.get('ip')}\nCity: {j.get('city')}\nCountry: {j.get('country')}", chat_id, wait.message_id)
            else:
                bot.edit_message_text("❌ Not Found", chat_id, wait.message_id)
                
        elif cmd == "/myip":
            res = safe_req("https://api.ipify.org?format=json")
            if res and res.status_code == 200:
                bot.edit_message_text(f"🌐 *Server IP:* {res.json().get('ip')}", chat_id, wait.message_id)
        else:
            bot.delete_message(chat_id, wait.message_id)
    except Exception:
        try:
            bot.edit_message_text("❌ Server Error.", chat_id, wait.message_id)
        except Exception:
            pass

# =========================================
# 3. DYNAMIC CLOUD WEB SERVER 
# =========================================
app = Flask(__name__)

@app.route('/')
def home():
    return "Bot Engine is ALIVE and RUNNING on Cloud!"

def run_bot():
    try:
        bot.remove_webhook()
        time.sleep(1)
    except Exception:
        pass
    
    while True:
        try:
            print("🚀 Bot is polling...")
            bot.infinity_polling(timeout=20, long_polling_timeout=10, skip_pending=True)
        except Exception as e:
            print(f"⚠️ Polling crashed: {e}. Restarting...")
            time.sleep(2)

if __name__ == "__main__":
    bot_thread = Thread(target=run_bot, daemon=True)
    bot_thread.start()
    
    # GitHub deployments need dynamic ports, it will grab the correct port automatically
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
