"""Sends a text file to a Telegram chat. Env: TG_BOT_TOKEN, TG_CHAT_ID. Usage: python tg_send.py message.txt"""
import json, os, sys, urllib.parse, urllib.request

token, chat = os.environ["TG_BOT_TOKEN"], os.environ["TG_CHAT_ID"]
text = open(sys.argv[1], encoding="utf-8").read()
data = urllib.parse.urlencode({"chat_id": chat, "text": text}).encode()
with urllib.request.urlopen(f"https://api.telegram.org/bot{token}/sendMessage", data, timeout=30) as r:
    print("sent" if json.load(r).get("ok") else "error")