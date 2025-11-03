#!/usr/bin/env python3
"""Get your Telegram chat ID"""

import os
from dotenv import load_dotenv
import requests

load_dotenv()

bot_token = os.getenv('TELEGRAM_BOT_TOKEN')

if not bot_token:
    print("❌ Missing TELEGRAM_BOT_TOKEN in .env")
    exit(1)

print("Getting recent messages from your bot...\n")

url = f"https://api.telegram.org/bot{bot_token}/getUpdates"
response = requests.get(url, verify=False)

if response.status_code != 200:
    print(f"❌ Error: {response.text}")
    exit(1)

data = response.json()

if not data.get('result'):
    print("❌ No messages found!")
    print("\n📱 To fix this:")
    print("1. Open Telegram")
    print("2. Search for your bot")
    print("3. Send it a message (like /start or 'hello')")
    print("4. Run this script again")
    exit(1)

print("✅ Found chats:\n")
seen_chats = set()

for update in data['result']:
    if 'message' in update:
        chat = update['message']['chat']
        chat_id = chat['id']
        
        if chat_id not in seen_chats:
            seen_chats.add(chat_id)
            chat_type = chat.get('type', 'unknown')
            username = chat.get('username', 'N/A')
            first_name = chat.get('first_name', 'N/A')
            
            print(f"Chat ID: {chat_id}")
            print(f"  Type: {chat_type}")
            print(f"  Name: {first_name}")
            print(f"  Username: @{username}")
            print()

print("\n📝 Update your .env file with:")
print(f"TELEGRAM_CHAT_ID={list(seen_chats)[0]}")
